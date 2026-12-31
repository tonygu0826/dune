#!/usr/bin/env python3
"""Build crawlable EN/FR documents. No client-side rendering is required for content."""
from __future__ import annotations

import argparse
import base64
from datetime import date
import hashlib
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

from lxml import html, etree

import ai_knowledge
import catalogue
import featured
import technical_hub as hub

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'site/config.json').read_text())
COPY = json.loads((ROOT / 'site/ui-copy.json').read_text())
CONTENT = json.loads((ROOT / 'site/content.json').read_text())
PILLAR = json.loads((ROOT / 'site/pillar.json').read_text())
ENQUIRY_GRADES = json.loads((ROOT / 'site/enquiry-grades.json').read_text())
ENQUIRY_TOPICS = json.loads((ROOT / 'site/enquiry-topics.json').read_text())
ORIGIN = CONFIG['origin']
ENQUIRY_ENDPOINT = 'https://energydune.com/api/enquiries'
ANALYTICS_ENDPOINT = 'https://energydune.com/api/analytics'
PUBLISHED = CONFIG['updated']
PAGE_UPDATES = CONFIG['page_updates']
OUTPUTS: dict[str, str] = {}
ROUTES: list[dict] = []
LANGUAGES = ['en', 'fr']
UI = {
    'en': dict(home='Home', products='Products', guide='Selection guide', about='About DUNE', enquiry='Send an enquiry', resources='Product information', all_products='Explore all product categories', applications='Applications', checklist='What to include in your enquiry', questions='Common questions', references='Technical references', related='Related information', specifications='Product specifications and availability are confirmed by quotation.', brand='Listing a brand does not imply authorised distribution.', summary='At a glance', contact='Contact', process='From requirements to quotation', facts='Company information', language='Read this page in French', reference_note='References explain industry terminology. They do not establish the specification, approval or availability of an individual product.'),
    'fr': dict(home='Accueil', products='Produits', guide='Guide de sélection', about='À propos de DUNE', enquiry='Envoyer une demande', resources='Renseignements sur les produits', all_products='Voir toutes les catégories', applications='Applications', checklist='Renseignements à joindre à votre demande', questions='Questions fréquentes', references='Références techniques', related='Informations connexes', specifications='Le devis précise les caractéristiques et la disponibilité des produits.', brand='La mention d’une marque ne confirme pas l’existence d’un accord de distribution agréée.', summary='En bref', contact='Contact', process='Comment obtenir un devis', facts='Informations sur l’entreprise', language='Read this page in English', reference_note='Ces références expliquent les termes du secteur. Elles ne confirment ni les spécifications, ni les homologations, ni la disponibilité d’un produit donné.'),
}


def e(value):
    return escape(str(value), quote=True)


def absolute(path):
    return ORIGIN + path


def prefix(lang):
    return '/fr' if lang == 'fr' else ''


def home(lang):
    return prefix(lang) + '/'


def mail(lang, category=None):
    path = prefix(lang) + '/mail/'
    return path + ('?' + urlencode({'category': category}) if category else '')


def route(page, lang):
    if page['id'] == 'lubricants':
        return '/fr/lubrifiants/' if lang == 'fr' else '/lubricants/'
    if page['id'] == 'lubricant-selection':
        return prefix(lang) + '/guides/lubricant-selection/'
    return prefix(lang) + '/products/' + page['slugs'][lang] + '/'


def file_for(path):
    return path.lstrip('/') + 'index.html' if path.endswith('/') else path.lstrip('/')


PAGES = CONTENT['pages']
CATEGORIES = [p for p in PAGES if p['id'] != 'lubricant-selection']
GUIDE = next(p for p in PAGES if p['id'] == 'lubricant-selection')
SOURCES = {s['id']: s for s in CONTENT['sources']}
BY_ID = {p['id']: p for p in PAGES + [PILLAR]}


def updated_label(day, lang):
    stamp = date.fromisoformat(day)
    if lang == 'fr':
        months = 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()
        return f'Mis à jour le {stamp.day} {months[stamp.month - 1]} {stamp.year}'
    return f'Updated {stamp.day} {stamp:%B %Y}'


def organization():
    return {
        '@type': 'Organization', '@id': absolute('/#organization'),
        'name': CONFIG['name'], 'legalName': CONFIG['legal_name'], 'url': absolute('/'),
        'email': CONFIG['email'],
        'address': {'@type': 'PostalAddress', **CONFIG['postal_address']},
        'areaServed': [{'@type': 'Country', 'name': market} for market in CONFIG['target_enquiry_markets']],
        'description': 'Energy products and multi-brand Lubricants for automotive, commercial vehicle and industrial applications. Availability and specifications confirmed by quotation.',
        'logo': {'@type': 'ImageObject', '@id': absolute('/#logo'), 'url': absolute('/assets/dune-logo.svg'), 'width': 520, 'height': 180},
        'contactPoint': {'@type': 'ContactPoint', 'contactType': 'sales enquiries', 'email': CONFIG['email'], 'availableLanguage': ['English', 'French']},
    }


def schema(path, lang, title, description, kind='WebPage', crumbs=None, extra=None):
    url = absolute(path)
    page = {'@type': kind, '@id': url + '#webpage', 'url': url, 'name': title, 'description': description, 'inLanguage': lang, 'isPartOf': {'@id': absolute('/#website')}, 'publisher': {'@id': absolute('/#organization')}}
    graph = [organization(), {'@type': 'WebSite', '@id': absolute('/#website'), 'url': absolute('/'), 'name': CONFIG['name'], 'inLanguage': ['en', 'fr'], 'publisher': {'@id': absolute('/#organization')}}, page]
    if crumbs:
        page['breadcrumb'] = {'@id': url + '#breadcrumb'}
        graph.append({'@type': 'BreadcrumbList', '@id': url + '#breadcrumb', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': label, 'item': absolute(href)} for i, (label, href) in enumerate(crumbs)]})
    if extra:
        page.update(extra)
    return {'@context': 'https://schema.org', '@graph': graph}


def script_tag(name, attributes=''):
    # app.js is rendered in memory before the HTML. Hash the pending output, not
    # the previous build on disk, so a fresh build always agrees with --check.
    raw = OUTPUTS[name].encode('utf-8') if name in OUTPUTS else (ROOT / name).read_bytes()
    version = hashlib.sha256(raw).hexdigest()[:12]
    digest = base64.b64encode(hashlib.sha384(raw).digest()).decode('ascii')
    return f'<script src="/{name}?v={version}" integrity="sha384-{digest}"{attributes} defer></script>'


def head(path, other, lang, title, description, structured, css=('styles.css', 'seo.css'), script=False, endpoint=False, index=True, catalogue_page=False):
    # A meta policy applies only to subsequent markup. Keep it before all loads.
    connect = ANALYTICS_ENDPOINT if 'styles.css' in css else "'none'"
    if endpoint:
        connect = ENQUIRY_ENDPOINT + ' ' + ANALYTICS_ENDPOINT
    policy = ("default-src 'none'; base-uri 'none'; object-src 'none'; script-src 'self'; "
              "style-src 'self'; img-src 'self'; worker-src 'none'; form-action 'self'; "
              f"connect-src {connect}")
    tags = [
        '<meta charset="UTF-8">',
        f'<meta http-equiv="Content-Security-Policy" content="{policy}">',
        '<meta name="referrer" content="no-referrer">',
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
        '<meta name="theme-color" content="#092C34">',
        f'<title>{e(title)}</title>', f'<meta name="description" content="{e(description)}">',
        f'<meta name="robots" content="{"index,follow,max-image-preview:large" if index else "noindex,follow"}">',
        f'<link rel="canonical" href="{e(absolute(path))}">',
    ]
    if path == '/':
        verification = CONFIG.get('search_verification', {})
        for provider, name in [('google', 'google-site-verification'), ('bing', 'msvalidate.01')]:
            value = verification.get(provider)
            if value:
                if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9._-]{8,256}', value):
                    raise ValueError(f'Invalid {provider} public verification code')
                tags.append(f'<meta name="{name}" content="{e(value)}">')
    if index:
        pair = {lang: path, ('fr' if lang == 'en' else 'en'): other}
        tags.extend(f'<link rel="alternate" hreflang="{code}" href="{e(absolute(pair[code]))}">' for code in ['en', 'fr'])
        tags.append(f'<link rel="alternate" hreflang="x-default" href="{e(absolute(pair["en"]))}">')
    preview = next((node['primaryImageOfPage'] for node in (structured or {}).get('@graph', [])
                    if 'primaryImageOfPage' in node), None)
    image = preview or {'url': absolute('/assets/lubricants-social.jpg'), 'width': 1200, 'height': 800,
                        'caption': COPY[lang]['heroAlt']}
    tags += [
        '<meta property="og:type" content="website">', f'<meta property="og:site_name" content="{e(CONFIG["name"])}">',
        f'<meta property="og:title" content="{e(title)}">', f'<meta property="og:description" content="{e(description)}">',
        f'<meta property="og:url" content="{e(absolute(path))}">',
        f'<meta property="og:locale" content="{"fr_FR" if lang == "fr" else "en_US"}">',
        f'<meta property="og:locale:alternate" content="{"en_US" if lang == "fr" else "fr_FR"}">',
        f'<meta property="og:image" content="{e(image["url"])}">',
        f'<meta property="og:image:width" content="{image["width"]}">', f'<meta property="og:image:height" content="{image["height"]}">',
        f'<meta property="og:image:alt" content="{e(image["caption"])}">',
        f'<meta name="twitter:card" content="{"summary" if preview else "summary_large_image"}">',
        f'<meta name="twitter:title" content="{e(title)}">', f'<meta name="twitter:description" content="{e(description)}">',
        f'<meta name="twitter:image" content="{e(image["url"])}">',
        '<link rel="icon" type="image/svg+xml" href="/assets/dune-symbol.svg?v=oil-amber-1">',
    ]
    stylesheets = list(css)
    if 'styles.css' in css:
        stylesheets.append('quote-list.css')
        if catalogue_page or path == home(lang):
            stylesheets.append('featured.css')
    if path == hub.path(lang):
        stylesheets.append('technical.css')
    for name in stylesheets:
        version = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:12]
        tags.append(f'<link rel="stylesheet" href="/{name}?v={version}">')
    if 'styles.css' in css:
        ids = ','.join(item['slug'] for item in catalogue.ITEMS)
        tags.append(script_tag('quote-state.js', f' data-quote-ids="{e(ids)}"'))
    if endpoint:
        tags.append(f'<meta name="dune-enquiry-endpoint" content="{ENQUIRY_ENDPOINT}">')
    if script:
        tags.append(script_tag('app.js'))
    if catalogue_page:
        tags.append(script_tag('catalogue.js'))
    if path == hub.path(lang):
        tags.append(script_tag('equipment.js'))
    if 'styles.css' in css or path in ('/privacy.html', '/privacy-fr.html'):
        tags.append(script_tag('tracking.js'))
    if structured:
        data = json.dumps(structured, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
        tags.append('<script type="application/ld+json">' + data + '</script>')
    return '<head>\n  ' + '\n  '.join(tags) + '\n</head>'


def register(path, other, lang, title, description, document, kind, modified=True):
    OUTPUTS[file_for(path)] = document + '\n'
    ROUTES.append({'path': path, 'alternate': other, 'language': lang, 'title': title, 'description': description, 'file': file_for(path), 'kind': kind, 'lastmod': PAGE_UPDATES.get(path, PUBLISHED) if modified else None})


def quote_entry(lang, placement='header'):
    # A static catalogue link remains available if scripts are disabled.
    icon = ('<svg width="19" height="20" viewBox="0 0 20 21" fill="none" stroke="currentColor" '
            'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M6 3.5H3v16h14v-16h-3M6.5 8h7M6.5 12h7M6.5 16h4"/>'
            '<rect x="6.5" y="1" width="7" height="4" rx="1"/></svg>')
    key = 'multiQuote' if placement in ('hero', 'category') else 'quoteNav'
    attrs = ' data-quote-float hidden' if placement == 'float' else ''
    live = ' aria-live="polite"' if placement == 'header' else ''
    badge = '' if placement == 'hero' else f'<span class="quote-count" id="quote-count-{placement}" data-quote-count{live}>0</span>'
    full_label = ''
    if key == 'quoteNav':
        attrs += f' aria-labelledby="quote-name-{placement} quote-count-{placement}"'
        full_label = f'<span hidden id="quote-name-{placement}" data-i18n="quoteNavLabel">{e(COPY[lang]["quoteNavLabel"])}</span>'
    return (f'<a class="quote-access quote-{placement}" href="{catalogue.path(lang)}" data-quote-link{attrs}>'
            f'{icon}<span class="quote-label" data-i18n="{key}">{e(COPY[lang][key])}</span>{badge}{full_label}</a>')


def set_header(header, lang, other, is_mail=False):
    """Use the same bilingual header and enquiry destinations on every page."""
    labels = COPY[lang]
    other_lang = 'fr' if lang == 'en' else 'en'
    switch = header.find('.//*[@class="language-switch"]')
    switch.tag = 'a'
    switch.attrib.pop('type', None)
    switch.attrib.update({'href': other, 'hreflang': other_lang, 'lang': other_lang,
                          'data-language-link': '', 'aria-label': labels['switchLanguage']})
    switch.addprevious(html.fragment_fromstring(quote_entry(lang)))
    if is_mail:
        return
    header.find('.//*[@class="brand"]').set('href', home(lang))
    toggle = header.find('.//*[@class="menu-toggle"]')
    toggle.set('data-close', labels['menuClose'])
    for nav in header.xpath('.//nav'):
        for link in nav.xpath('./a[@data-i18n="navExpertise"]'):
            link.set('href', prefix(lang) + '/products/')
        for link in nav.xpath('./a[@data-i18n="navAbout"]'):
            link.set('href', prefix(lang) + '/about/')
        links = [(route(PILLAR, lang), 'Lubrifiants' if lang == 'fr' else 'Lubricants'),
                 (route(GUIDE, lang), 'Centre technique' if lang == 'fr' else 'Technical hub')]
        for index, (url, text) in enumerate(links, 1):
            link = etree.Element('a', href=url)
            link.text = text
            nav.insert(index, link)
    header.find('.//*[@id="mobile-nav"]').append(html.fragment_fromstring(quote_entry(lang, 'menu')))


def render_header(lang, other):
    header = localize_template('home.html', lang).find('header')
    set_header(header, lang, other)
    skip = f'<a class="skip-link" href="#main">{e(COPY[lang]["skip"])}</a>'
    return skip + html.tostring(header, encoding='unicode', method='html') + quote_entry(lang, 'float')


def link_email(text):
    # Only render the published company address, without form values or a subject.
    address = e(CONFIG['email'])
    return e(text).replace(address, f'<a href="mailto:{address}">{address}</a>')


def footer(lang):
    ui = UI[lang]
    return f'''<footer class="content-footer"><p>© 2026 DUNE ENERGY GLOBAL INC. <span class="footer-rights">{e(COPY[lang]['rights'])}</span></p><nav aria-label="{e(ui['related'])}"><a href="{home(lang)}">{e(ui['home'])}</a><a href="{mail(lang)}">{e(ui['contact'])}</a><a href="/privacy{'-fr' if lang == 'fr' else ''}.html">{e(COPY[lang]['privacy'])}</a><a href="/terms{'-fr' if lang == 'fr' else ''}.html">{e(COPY[lang]['terms'])}</a></nav></footer>'''


def breadcrumb(crumbs, lang):
    return '<nav class="breadcrumbs" aria-label="' + ('Fil d’Ariane' if lang == 'fr' else 'Breadcrumb') + '"><ol>' + ''.join('<li>' + (f'<span aria-current="page">{e(label)}</span>' if i == len(crumbs) - 1 else f'<a href="{href}">{e(label)}</a>') + '</li>' for i, (label, href) in enumerate(crumbs)) + '</ol></nav>'


def cta(lang, category=None):
    return f'<section class="content-cta"><h2>{e(UI[lang]["enquiry"])}</h2><p>{e(UI[lang]["specifications"])}</p><a class="button button-dark" href="{e(mail(lang, category))}">{e(COPY[lang]["startConversation"])} <span aria-hidden="true">↗</span></a></section>'


def related(lang, exclude=None):
    current = next((p for p in PAGES + [PILLAR] if p['id'] == exclude), None)
    selected = current.get('related_page_ids', []) if current else []
    candidates = [p for p in CATEGORIES if p['id'] != exclude and (not selected or p['id'] in selected)]
    cards = ''.join(f'<a class="related-card" href="{route(p, lang)}"><h3>{e(p[lang]["title"])}</h3><p>{e(p[lang]["enquiry_tip"])}</p></a>' for p in candidates)
    if exclude != GUIDE['id']:
        cards += f'<a class="related-card" href="{route(GUIDE, lang)}"><h3>{e(UI[lang]["guide"])}</h3><p>{e(GUIDE[lang]["summary"])}</p></a>'
    if exclude != PILLAR['id']:
        cards += f'<a class="related-card" href="{route(PILLAR, lang)}"><h3>{e(PILLAR[lang]["title"])}</h3><p>{e(PILLAR[lang]["meta_description"])}</p></a>'
    return '<section class="content-section"><h2>' + e(UI[lang]['related']) + '</h2><div class="related-grid">' + cards + '</div></section>'


def page_shell(path, other, lang, title, description, heading, summary, body, crumbs, kind='WebPage', aside='', extra=None, heading_cta=False, catalogue_page=False, visual=''):
    data = schema(path, lang, title, description, kind, crumbs, extra)
    meta = head(path, other, lang, title, description, data, catalogue_page=catalogue_page)
    body_cls = 'content-page catalogue-page' if catalogue_page else 'content-page'
    eyebrow = 'DUNE ENERGY GLOBAL'
    if path == hub.path(lang):
        body_cls += ' technical-page'
        eyebrow = 'Centre technique' if lang == 'fr' else 'Technical hub'
    document = f'<!doctype html>\n<html lang="{lang}">\n{meta}\n<body class="{body_cls}">\n' + render_header(lang, other)
    document += '<main class="content-main" id="main">' + breadcrumb(crumbs, lang) + f'<header class="content-heading"><p class="eyebrow">{eyebrow}</p><h1>{e(heading)}</h1><p class="content-summary">{e(summary)}</p>'
    if heading_cta:
        document += f'<a class="button button-dark" href="{mail(lang)}">{e(COPY[lang]["startConversation"])}</a>'
    document += visual + '</header>'
    if path == hub.path(lang):
        document += hub.selector(lang) + grade_shortcuts(lang) + hub.library(lang, route(BY_ID['industrial'], lang))
    document += '<div class="content-layout"><article class="content-article">' + body + '</article>' + aside + '</div></main>' + footer(lang) + '</body></html>'
    register(path, other, lang, title, description, document, kind)


def product_directory(lang):
    """Permanent HTML links from the indexed product hubs, separate from quote presets."""
    fr = lang == 'fr'
    title = 'Fiches techniques SINOPEC par série' if fr else 'SINOPEC technical summaries by series'
    summary = ('Choisissez un grade pour consulter les propriétés, télécharger le PDF ou ajouter le produit à votre demande.'
               if fr else 'Choose a grade to review its properties, download the PDF or add it to your enquiry.')
    rows = []
    for key, items in catalogue.FAMILIES.items():
        series = e(catalogue.series_title(key))
        links = ''.join(f'<a href="{catalogue.path(lang, item)}" aria-label="{e(item["name"])}">{e(item["grade"])}</a>'
                        for item in items)
        rows.append(f'<li>{e(catalogue.family_name(lang, key))} · <strong>{series}</strong><div class="series-grades">{links}</div></li>')
    return f'<section id="technical-summaries" class="content-section"><h2>{title}</h2><p>{summary}</p><ul>{"".join(rows)}</ul></section>'


def quote_link(lang, slugs, label):
    """Open the list with the specified grades, retaining earlier selections."""
    ids = ','.join(slugs)
    href = mail(lang) + '#' + urlencode({'items': ids})
    accessible = f' aria-label="{e(label)} · {e(catalogue.short_name(catalogue.BY_SLUG[ids]))}"' if len(slugs) == 1 else ''
    return f'<a href="{href}" data-quote-link data-quote-include="{ids}"{accessible}>{e(label)}</a>'


def grade_shortcuts(lang):
    """Buyers with a manual entry can skip the selector and keep earlier selections."""
    fr = lang == 'fr'
    copy = hub.BUYER[lang]
    rows = []
    for slug, labels in hub.QUICK_GRADES.items():
        item = catalogue.BY_SLUG[slug]
        name = e(catalogue.short_name(item))
        details = catalogue.path(lang, item)
        review = quote_link(lang, (slug,), 'Ajouter au devis' if fr else 'Add to quote')
        pdf = 'Résumé PDF' if fr else 'PDF summary'
        rows.append(
            f'<li data-grade-route="{slug}"><div><span>{e(labels[int(fr)])}</span>'
            f'<h3><a href="{details}">{name}</a></h3></div>'
            f'<p>{e(labels[2 + int(fr)])}</p>'
            f'<div class="hub-actions"><a href="{catalogue.sheet(lang, item)}" download '
            f'aria-label="{pdf} · {name}">{pdf} ↓</a>{review}</div></li>')
    return (f'<section class="hub-library grade-shortcuts" id="quote-by-grade" aria-labelledby="quote-guide-title">'
            f'<h2 id="quote-guide-title">{e(copy["question"])}</h2><p class="hub-intro">{e(copy["answer"])}</p>'
            f'<ul>{"".join(rows)}</ul></section>')


def equipment_examples(lang):
    fr = lang == 'fr'
    items = {item['slug']: item for item in catalogue.ITEMS}

    def detail(slug):
        product = items[slug]
        return f'<a href="{catalogue.path(lang, product)}">{e(product["name"])}</a>'

    if fr:
        heading = 'Quels lubrifiants vérifier sur un engin de chantier ou un tracteur agricole ?'
        examples = [
            f'Moteur diesel. Si le manuel exige une huile SAE 15W-40 API CK-4, consultez la fiche de {detail("tulux-t700-15w-40")}.',
            f'Circuit hydraulique. Pour un grade ISO VG 46, vérifiez si la pompe exige une huile de classe L-HM comme {detail("aw-46")} ou une huile de classe L-HV comme {detail("l-hv-46")}.',
            f'Démarrage à froid. Si le manuel demande une huile ISO VG 32, comparez les indices de viscosité des huiles {detail("aw-32")} et {detail("l-hv-32")}. Vérifiez la viscosité maximale admise par la pompe au démarrage.',
            f'Transmission. Lorsque le plan de lubrification prescrit une huile TO-4 SAE 30, consultez la fiche {detail("to-4-30")} et vérifiez séparément le grade des réducteurs finaux.',
            f'Graisseurs. Si le constructeur prescrit une graisse EP au lithium NLGI 2, vérifiez la compatibilité de {detail("ep-lithium-2")} avec la graisse en place.',
        ]
        action = 'Comparer les huiles hydrauliques L-HM et L-HV'
    else:
        heading = 'Which Lubricants should I check on construction or farm equipment?'
        examples = [
            f'Diesel engine. If the manual calls for SAE 15W-40 and API CK-4, review the specifications for {detail("tulux-t700-15w-40")}.',
            f'Hydraulic system. For ISO VG 46, check whether the pump calls for an L-HM oil such as {detail("aw-46")} or an L-HV oil such as {detail("l-hv-46")}.',
            f'Cold starts. For a pump specifying ISO VG 32, compare the viscosity indices of {detail("aw-32")} and {detail("l-hv-32")}. Check the pump’s starting limit.',
            f'Transmission. If the lubrication chart calls for TO-4 SAE 30, check {detail("to-4-30")} and look up the final drive grade separately.',
            f'Grease points. If the manual specifies NLGI 2 lithium EP grease, check the compatibility of {detail("ep-lithium-2")} with the grease in service.',
        ]
        action = 'Compare L-HM and L-HV hydraulic oils'
    target = route(BY_ID['industrial'], lang) + '#iso-vg-46'
    return (f'<section class="content-section" id="equipment"><h2>{heading}</h2><ul>'
            + ''.join(f'<li>{example}</li>' for example in examples)
            + f'</ul><p><a href="{target}">{action}</a></p></section>')


def comparison_table(label_id, headers, rows):
    """Render the same headings for the desktop table and the mobile stacked cells."""
    columns = ''.join(f'<th scope="col" role="columnheader">{e(h)}</th>' for h in headers)
    records = []
    for label, *values in rows:
        cells = ''.join(
            f'<td role="cell"><span class="grade-label" aria-hidden="true">{e(header)}</span>{e(value)}</td>'
            for header, value in zip(headers[1:], values, strict=True)
        )
        records.append(f'<tr role="row"><th scope="row" role="rowheader">{e(label)}</th>{cells}</tr>')
    return (
        f'<div class="table-scroll"><table class="comparison-table" role="table" aria-labelledby="{e(label_id)}">'
        f'<thead role="rowgroup"><tr role="row">{columns}</tr></thead>'
        f'<tbody role="rowgroup">{"".join(records)}</tbody></table></div>'
    )


def hydraulic_comparison(lang):
    """Use only matching measurements from the cited editions of the two sheets."""
    fr = lang == 'fr'
    heading = ('Quelle huile hydraulique choisir entre l’AW 46 et la L-HV 46 ?' if fr
               else 'AW 46 vs L-HV 46 — which hydraulic oil does your pump need?')
    intro = ('Si le manuel exige une huile ISO VG 46 de classe L-HM, consultez la fiche de l’AW 46. Pour la classe L-HV, consultez celle de la L-HV 46. Les deux huiles ont le même grade de viscosité à 40 °C, mais ce grade ne suffit pas pour remplacer l’une par l’autre.'
             if fr else 'For ISO VG 46, match the class in the pump manual. Review AW 46 for L-HM service and L-HV 46 for L-HV service. The two oils share a viscosity grade at 40 °C. That alone does not make them interchangeable.')
    note = ('Un indice de viscosité plus élevé indique que la viscosité varie moins avec la température. En hiver, avant un démarrage à froid, vérifiez la viscosité maximale admise par la pompe à la température minimale prévue. Le point d’écoulement ne donne pas cette limite.'
            if fr else 'A higher viscosity index means viscosity changes less with temperature. For a cold start, check the maximum viscosity the pump allows at the lowest expected starting temperature. The pour point alone cannot establish a safe starting temperature.')
    oils = [catalogue.BY_SLUG[slug] for slug in ('aw-46', 'l-hv-46')]
    headers = ['Valeurs typiques' if fr else 'Typical values', 'AW 46 (L-HM)', 'L-HV 46']
    rows = [('Normes citées' if fr else 'Listed standards', *(oil['standard'] for oil in oils))]
    readings = [dict(((name, method), value) for name, method, value in catalogue.metrics(oil, lang)) for oil in oils]
    for en, french, code, _ in (catalogue.KV40, catalogue.KV100, catalogue.VI):
        key = (french if fr else en, 'ASTM ' + code)
        rows.append((' · '.join(key), *(values[key] for values in readings)))
    sources = []
    for oil in oils:
        name = e(oil['name'])
        label = 'Fiche en anglais' if fr else 'Data sheet'
        sources.append(f'<li><a href="{catalogue.path(lang, oil)}">{name}</a> · '
                       f'<a href="{e(catalogue.hydraulic_source(oil))}" hreflang="en">{label} {e(catalogue.short_name(oil))} (PDF, {oil["issued"]}, p. 2)</a></li>')
    credit = ('Fiches de Sinopec hébergées par BuySinopec Canada. Demandez les versions à jour pour votre pays avant de commander.' if fr else
              'Sinopec data sheets hosted by BuySinopec Canada. Request the current edition for your country before ordering.')
    action = 'Ajouter les deux huiles à ma liste' if fr else 'Add both oils to the quote list'
    link = quote_link(lang, ('aw-46', 'l-hv-46'), action)
    return (f'<section id="iso-vg-46" class="content-section"><h2 id="hydraulic-grades">{heading}</h2><p>{intro}</p>'
            f'{comparison_table("hydraulic-grades", headers, rows)}<p>{note}</p>'
            f'<ul>{"".join(sources)}</ul><p class="source-links">{credit}</p><p>{link}</p></section>')


def catalogue_references(lang):
    labels = (('Choisir par application', 'Comparer L-HM et L-HV', 'Lire les grades SAE, ISO VG et NLGI')
              if lang == 'fr' else ('Choose by application', 'Compare L-HM and L-HV', 'Read SAE, ISO VG and NLGI grades'))
    paths = (route(PILLAR, lang), route(BY_ID['industrial'], lang) + '#iso-vg-46', route(GUIDE, lang))
    links = ''.join(f'<a href="{path}">{label}</a>' for path, label in zip(paths, labels))
    return f'<div class="resource-links">{links}</div>'


def render_catalogue(lang):
    root = catalogue.path(lang)
    opposite = 'fr' if lang == 'en' else 'en'
    title, heading, intro, body = catalogue.index(lang, mail(lang))
    body += catalogue_references(lang)
    base = [(UI[lang]['home'], home(lang)), (UI[lang]['products'], prefix(lang) + '/products/')]
    crumbs = base + [(catalogue.label(lang), root)]
    entries = [{'@type': 'ListItem', 'position': i, 'name': p['name'], 'url': absolute(catalogue.path(lang, p))}
               for i, p in enumerate(catalogue.ITEMS, 1)]
    extra = {'dateModified': PAGE_UPDATES[root], 'mainEntity': {'@type': 'ItemList', 'itemListElement': entries}}
    page_shell(root, catalogue.path(opposite), lang, title + ' | DUNE ENERGY GLOBAL', intro, heading, intro,
               body, crumbs, 'CollectionPage', extra=extra, catalogue_page=True,
               visual=f'<div class="resource-links">{hub.equipment_link(lang)}</div>')
    for item in catalogue.ITEMS:
        path = catalogue.path(lang, item)
        category = BY_ID[ENQUIRY_GRADES[item['family']]['category']]
        topic = hub.TOPIC_FOR[item['family']]
        reference = f'<a href="{hub.path(lang)}#{topic["id"]}">{e(topic[lang]["title"])}</a>' + hub.equipment_link(lang)
        title, desc, content = catalogue.detail(lang, item, route(category, lang), category[lang]['title'], reference)
        if item['slug'] == 'tulux-t700-15w-40':
            label = ('Choisir une huile pour véhicules légers et poids lourds' if lang == 'fr' else
                     'How to check oil requirements for cars and heavy-duty trucks')
            content += f'<p><a href="{route(GUIDE, lang)}#fleet-oil">{label}</a></p>'
        aside = catalogue.quote_panel(lang, item, mail(lang), COPY[lang])
        # Reference pages support enquiries. There is no live offer, review or rating feed.
        extra = {
            'dateModified': PAGE_UPDATES[path],
            'about': {'@type': 'Thing', 'name': item['name'], 'description': item[lang]},
            'citation': {'@type': 'CreativeWork', 'name': item['source'], 'datePublished': item['issued']},
            'mainEntity': {'@type': 'DigitalDocument', 'name': item['name'] + ' · DUNE',
                           'url': absolute(catalogue.sheet(lang, item)), 'encodingFormat': 'application/pdf',
                           'description': item[lang], 'inLanguage': lang, 'publisher': {'@id': absolute('/#organization')}},
        }
        if item['slug'] == 'aw-46':
            extra['citation']['url'] = catalogue.hydraulic_source(item)
            extra['citation']['inLanguage'] = 'en'
            extra['about']['@id'] = absolute(catalogue.path('en', item)) + '#oil'
            extra['mainEntity']['isBasedOn'] = extra['citation']['url']
        photo = featured.image_info(item, lang)
        if photo:
            url = absolute(photo['url'])
            extra['primaryImageOfPage'] = {'@type': 'ImageObject', **photo, 'url': url}
            extra['about']['image'] = url
        page_shell(path, catalogue.path(opposite, item), lang, title + ' | DUNE ENERGY GLOBAL', desc, item['name'],
                   item[lang], content, crumbs + [(item['grade'], path)], 'ItemPage', aside, extra, catalogue_page=True,
                   visual=featured.detail_visual(item, lang))


def grade_index_link(lang):
    label = 'Demander un devis par grade' if lang == 'fr' else 'Request a quote by grade'
    return prefix(lang) + '/products/#by-grade', label


def grade_presets(key, group):
    return {key + '-' + grade.split()[-1].lower(): grade for grade in group['grades']}


def render_grade_choices(lang, category=None):
    """Keep each grade tied to its application, including families that share ISO grades."""
    rows = []
    for key, group in ENQUIRY_GRADES.items():
        if category and group['category'] != category:
            continue
        name = group[lang]['name']
        links = []
        for preset, grade in grade_presets(key, group).items():
            params = urlencode(dict(category=group['category'], preset=preset))
            label = f'{grade} · {name} · {UI[lang]["enquiry"]}'
            links.append(f'<a href="{mail(lang)}?{e(params)}" aria-label="{e(label)}">{e(grade)}</a>')
        rows.append(
            f'<div class="grade-row"><div><h3>{e(name)}</h3><p>{e(group[lang]["hint"])}</p></div>'
            f'<div class="grade-links">{"".join(links)}</div></div>'
        )
    if not rows:
        return ''
    if lang == 'fr':
        intro = 'Sélectionnez le grade indiqué dans le manuel pour préremplir votre demande. Précisez ensuite le format, la quantité et la destination.'
        other = 'Autre grade ou produit ?'
    else:
        intro = 'Select the grade in your equipment manual to start an enquiry. Then add your preferred packaging, quantity and destination.'
        other = 'Need a different grade or product?'
    alternatives = [f'<a href="{e(mail(lang, category))}">{e(other)}</a>']
    if category:
        reference = 'Demande par référence SINOPEC' if lang == 'fr' else 'Enquire by SINOPEC reference'
        alternatives.append(f'<a href="{e(mail(lang, category))}&amp;brand=SINOPEC">{e(reference)}</a>')
    return (
        f'<section class="content-section grade-choices" id="by-grade"><h2>{grade_index_link(lang)[1]}</h2>'
        f'<p>{e(intro)}</p>{"".join(rows)}'
        f'<div class="grade-alternative"><div class="resource-links">{"".join(alternatives)}</div></div></section>'
    )


def topic_link(lang, key):
    """Open an ordinary enquiry with a public category and a fixed prompt only."""
    topic = ENQUIRY_TOPICS[key]
    params = urlencode({'category': topic['category'], 'topic': key})
    return f'<a href="{mail(lang)}?{e(params)}">{e(topic[lang]["label"])}</a>'


def buyer_request(lang, section):
    paragraphs = ''.join(f'<p>{e(line)}</p>' for line in section['paragraphs'])
    links = ''.join(topic_link(lang, key) for key in section['topics'])
    return (f'<section class="content-section" id="{e(section["id"])}"><h2>{e(section["heading"])}</h2>'
            f'{paragraphs}<div class="resource-links">{links}</div></section>')


def guide_examples(lang):
    """Keep specific grades and their comparison tables reachable directly from the guide."""
    fr = lang == 'fr'
    heading = 'Comparer les grades SINOPEC' if fr else 'Compare SINOPEC grades'
    intro = ('Repérez le type de lubrifiant indiqué dans le manuel. Consultez la fiche du grade qui vous intéresse ou comparez les valeurs de la série.'
             if fr else 'Find the fluid or grease specified in the manual. Open a grade for its data sheet or compare the figures across the series.')
    rows = []
    for family in catalogue.FAMILIES:
        compare = ('Comparer' if fr else 'Compare') + ' ' + catalogue.SERIES[family][0]
        rows.append(f'<li><strong>{e(catalogue.family_name(lang, family))}</strong><br>'
                    f'<a href="{catalogue.path(lang)}#compare-{family}">{e(compare)}</a>'
                    f'{catalogue.series_links(lang, family)}</li>')
    return (f'<section id="grade-examples" class="content-section series-entry"><h2>{heading}</h2>'
            f'<p>{intro}</p><ul>{"".join(rows)}</ul></section>')


def fleet_example(lang):
    """Turn two manual entries into a grade check and an optional combined enquiry."""
    fr = lang == 'fr'
    diesel = catalogue.BY_SLUG['tulux-t700-15w-40']
    peer = catalogue.BY_SLUG[catalogue.CHECKS[diesel['slug']]['peer']]
    if fr:
        heading = 'Guide des lubrifiants pour véhicules légers et poids lourds'
        car = 'Pour une voiture, relevez dans le manuel le grade SAE, la catégorie de performance et le code d’homologation du constructeur. Deux huiles 5W-30 peuvent répondre à des exigences différentes.'
        truck = 'Pour un camion diesel, si le manuel exige SAE 15W-40 et API CK-4, vérifiez ces deux mentions sur la fiche technique. Tenez aussi compte des exigences du motoriste pour le système antipollution.'
        order = 'Si un autre moteur exige de la 10W-30, indiquez les deux grades sur des lignes distinctes avec le volume et le format de chacun. Précisez la ville et le code postal de livraison.'
        label = 'Voir la fiche de référence'
        compare = 'Comparer 15W-40 et 10W-30'
        quote = 'Ajouter les deux grades T700 au devis'
    else:
        heading = 'Sourcing Lubricants for cars and heavy-duty trucks'
        car = 'For a passenger car, copy the SAE grade, performance category and manufacturer approval code from the manual. Two 5W-30 oils can meet different lubricant specifications.'
        truck = 'For a diesel truck that requires SAE 15W-40 and API CK-4, find both designations on the product data sheet. Check the engine maker’s requirements for the emissions system as well.'
        order = 'If a second engine calls for 10W-30, list each grade separately with its volume and pack size. Include the delivery city and postal or ZIP code.'
        label = 'Check the example product'
        compare = 'Compare 15W-40 and 10W-30'
        quote = 'Add both T700 grades to the quote'
    pair = quote_link(lang, (diesel['slug'], peer['slug']), quote)
    return (f'<section class="content-section" id="fleet-oil"><h2>{heading}</h2>'
            f'<p>{car}</p><p>{truck} <a href="{catalogue.path(lang, diesel)}">{label} · {e(diesel["name"])}</a></p>'
            f'<p>{order}</p><div class="resource-links">'
            f'<a href="{catalogue.path(lang)}#compare-{diesel["family"]}">{compare}</a>{pair}</div></section>')


def reference_label(source, lang, buyer_page):
    label = source.get('publisher', source['title'])
    if not buyer_page:
        return label
    # Short, distinct links to the full references listed below the article.
    labels = {
        'mobil-hydraulics': ('Mobil hydraulic oils', 'Huiles hydrauliques Mobil'),
        'mobil-gear-pds': ('Mobilgear 600 XP', 'Mobilgear 600 XP'),
        'mobil-compressor-pds': ('Mobil Rarus 400', 'Mobil Rarus 400'),
        'mobil-automatic-transmission': ('Mobil transmission fluids', 'Fluides de transmission Mobil'),
        'mobil-multi-vehicle-atf': ('Mobil Multi-Vehicle ATF', 'Mobil Multi-Vehicle ATF'),
        'mobil-product-faq': ('Mobil industrial FAQ', 'FAQ de Mobil sur les huiles industrielles'),
        'acea-2023': ('ACEA light-duty engines', 'ACEA – véhicules légers'),
        'acea-2024': ('ACEA heavy-duty engines', 'ACEA – poids lourds'),
        'saemobilus-j300': ('SAE J300', 'SAE J300'),
        'saemobilus-j306-current': ('SAE J306', 'SAE J306'),
    }
    return labels.get(source['id'], (label, label))[lang == 'fr']


def procurement_links(lang, page):
    """A short buyer answer with direct links to the relevant selection and request."""
    fr = lang == 'fr'
    copy = page[lang]['procurement']
    if page['id'] == 'industrial':
        links = [
            ('#iso-vg-46', 'Comparer AW 46 et L-HV 46' if fr else 'Compare AW 46 and L-HV 46'),
            ('#hydraulic-enquiry', 'Exemple de demande' if fr else 'See a sample request'),
            (catalogue.path(lang, catalogue.BY_SLUG['aw-46']) + '#ordering',
             'AW 46 en fût et FDS' if fr else 'AW 46 drums and SDS'),
        ]
    else:
        links = [
            (route(BY_ID['industrial'], lang) + '#procurement',
             'Huile hydraulique SINOPEC' if fr else 'SINOPEC hydraulic oil'),
            (catalogue.path(lang, catalogue.BY_SLUG['tulux-t700-15w-40']) + '#ordering',
             'T700 15W-40 en vrac ou en GRV' if fr else 'T700 15W-40 in bulk or totes'),
            ('#delivery-details', 'Préciser le lieu de livraison' if fr else 'Delivery details for a quote'),
            (mail(lang), 'Demander un devis pour plusieurs marques' if fr else 'Request a multi-brand quote'),
        ]
    actions = ''.join(f'<a href="{e(url)}">{e(label)}</a>' for url, label in links)
    if page['id'] == 'industrial':
        actions += quote_link(lang, ('aw-46',), 'Demander un prix pour l’AW 46' if fr else 'Request a quote for AW 46')
    else:
        fleet = route(BY_ID['commercial'], lang) + '#fleet-order'
        caption = 'Calculer la quantité d’huile pour un parc de camions' if fr else 'Estimate engine oil quantities for a fleet'
        actions += f'<a href="{fleet}">{caption}</a>'
    return (f'<section class="content-section" id="procurement"><h2>{e(copy["question"])}</h2>'
            f'<p>{e(copy["answer"])}</p><div class="resource-links">{actions}</div></section>')


def render_category_or_guide(page, lang):
    text, ui = page[lang], UI[lang]
    path, other = route(page, lang), route(page, 'fr' if lang == 'en' else 'en')
    is_guide = page['id'] == 'lubricant-selection'
    is_pillar = page['id'] == 'lubricants'
    title = text.get('search_title', text['title']) + ' | DUNE ENERGY GLOBAL'
    updated = PAGE_UPDATES.get(path, PUBLISHED)
    crumbs = [(ui['home'], home(lang))]
    if not is_guide and not is_pillar:
        crumbs.append((ui['products'], prefix(lang) + '/products/'))
    crumbs.append((text['title'], path))
    body = '<p class="content-updated">' + e(updated_label(updated, lang)) + '</p>'
    if is_pillar or page['id'] == 'industrial':
        body += procurement_links(lang, page)
    if is_guide:
        body += render_comparison(lang)
        body += fleet_example(lang)
        body += guide_examples(lang)
    elif is_pillar:
        choices = ''.join(
            f'<li><a href="{route(BY_ID[key], lang)}">{e(label)}</a></li>'
            for key, label in text['category_labels'].items()
        )
        body += f'<section class="content-section"><h2>{e(text["category_heading"])}</h2><ul>{choices}</ul></section>'
    elif text.get('applications'):
        # Direct paths for buyers who already know the manual's required grade.
        if page['id'] in ('commercial', 'grease'):
            fr = lang == 'fr'
            if page['id'] == 'commercial':
                slug, label = 'tulux-t700-15w-40', ('Demander la 15W-40' if fr else 'Request 15W-40')
                compare = 'Comparer 15W-40 et 10W-30' if fr else 'Compare 15W-40 and 10W-30'
            else:
                slug, label = 'ep-lithium-2', ('Demander la NLGI 2' if fr else 'Request NLGI 2')
                compare = 'Comparer les grades NLGI 0, 1 et 2' if fr else 'Compare NLGI 0, 1 and 2'
            product = catalogue.BY_SLUG[slug]
            body += (f'<div class="resource-links"><a href="{catalogue.path(lang)}#compare-{product["family"]}">{compare}</a>'
                     f'<a href="{catalogue.path(lang, product)}#request">{label}</a></div>')
        body += '<section class="content-section"><h2>' + e(ui['applications']) + '</h2><ul>' + ''.join('<li>' + e(item) + '</li>' for item in text['applications']) + '</ul></section>'
    if is_guide or is_pillar:
        href, label = grade_index_link(lang)
        picker = hub.equipment_link(lang) if is_pillar else ''
        body += f'<div class="resource-links"><a href="{href}">{e(label)}</a><a href="{catalogue.path(lang)}">{catalogue.label(lang)}</a>{picker}</div>'
    else:
        if request := text.get('buyer_request'):
            body += buyer_request(lang, request)
        for family in catalogue.FAMILIES:
            if ENQUIRY_GRADES[family]['category'] == page['id']:
                body += catalogue.category_entry(lang, family)
        body += render_grade_choices(lang, page['id'])
    if is_pillar:
        body += equipment_examples(lang)
    if page['id'] == 'industrial':
        body += hydraulic_comparison(lang)
    for section in text.get('sections', []):
        anchor = f' id="{e(section["id"])}"' if section.get('id') else ''
        body += f'<section class="content-section"{anchor}><h2>' + e(section['heading']) + '</h2>' + ''.join('<p>' + e(p) + '</p>' for p in section['paragraphs'])
        if is_pillar and section.get('id') == 'delivery-details':
            example = ('Ajouter deux produits SINOPEC : AW 46 et EP Lithium NLGI 2' if lang == 'fr'
                       else 'Add SINOPEC AW 46 and EP Lithium NLGI 2')
            template = ('Par exemple, pour un même atelier, indiquez sur la première ligne « SINOPEC AW 46, deux fûts, marque exigée ». Sur la deuxième, inscrivez « Great Wall Lubricants, [référence de la graisse], 12 cartouches ». Si vous acceptez une autre graisse, précisez le grade NLGI, le type d’épaississant et les exigences du fabricant du roulement.' if lang == 'fr' else
                        'For a mixed-brand order, your first line might read “SINOPEC AW 46, two drums, exact brand required.” On the next line, enter “Great Wall Lubricants, [grease reference], 12 cartridges.” If you accept a substitute grease, include the NLGI grade, thickener type and bearing manufacturer’s requirements.')
            pair = quote_link(lang, ('aw-46', 'ep-lithium-2'), example)
            body += (f'<div class="resource-links"><a href="{catalogue.path(lang)}" data-quote-link>'
                     f'{e(COPY[lang]["openGradeList"])}</a>{pair}</div>')
            mixed = 'Demander un devis pour plusieurs marques' if lang == 'fr' else 'Request a multi-brand quote'
            body += f'<p>{e(template)}</p><p><a href="{mail(lang)}">{mixed}</a></p>'
        if section.get('id') == 'fleet-order':
            label = ('Ajouter les deux grades T700 à ma liste' if lang == 'fr'
                     else 'Add both T700 grades to my quote list')
            action = quote_link(lang, ('tulux-t700-15w-40', 'tulux-t700-10w-30'), label)
            body += f'<div class="resource-links">{action}</div>'
        if link := section.get('link'):
            href = route(BY_ID[link['page']], lang)
            if fragment := link.get('fragment'):
                href += '#' + fragment
            body += f'<p><a href="{href}">{e(link["label"])}</a></p>'
        cited = [SOURCES[s] for s in section.get('source_ids', []) if s in SOURCES and SOURCES[s].get('publish', True)]
        if cited:
            body += '<p class="source-links">' + ('Références : ' if lang == 'fr' else 'References: ') + ' · '.join(f'<a href="#reference-{e(source["id"])}">{e(reference_label(source, lang, is_pillar or page["id"] == "industrial"))}</a>' for source in cited) + '</p>'
        body += '</section>'
    if text.get('checklist'):
        body += '<section class="content-section"><h2>' + e(ui['checklist']) + '</h2><ul>' + ''.join('<li>' + e(item) + '</li>' for item in text['checklist']) + '</ul></section>'
    if text.get('faqs'):
        body += '<section class="content-section"><h2>' + e(ui['questions']) + '</h2>' + ''.join('<h3>' + e(q['question']) + '</h3><p>' + link_email(q['answer']) + '</p>' for q in text['faqs']) + '</section>'
    source_ids = list(dict.fromkeys(page.get('source_ids', []) + [s for section in text.get('sections', []) for s in section.get('source_ids', [])] + [s for q in text.get('faqs', []) for s in q.get('source_ids', [])]))
    sources = [SOURCES[s] for s in source_ids if s in SOURCES and SOURCES[s].get('publish', True)]
    if sources:
        body += '<section class="content-section"><h2>' + e(ui['references']) + '</h2><p>' + e(ui['reference_note']) + '</p><ul class="source-list">' + ''.join(f'<li id="reference-{e(source["id"])}"><a href="{e(source["url"])}">{e(source.get("title_" + lang, source.get("title", source["id"])))}</a></li>' for source in sources) + '</ul></section>'
    body += cta(lang, None if is_guide or is_pillar else page['id']) + related(lang, page['id'])
    aside = ''
    if not is_guide and not is_pillar:
        options = ''
        if page['id'] != 'energy':
            options = (quote_entry(lang, 'category')
                       + f'<p><a href="{route(GUIDE, lang)}">{e(ui["guide"])}</a></p>')
        aside = (
            f'<aside class="content-aside"><h2>{e(ui["summary"])}</h2><p>{e(text["enquiry_tip"])}</p>'
            f'<a class="text-link" href="{e(mail(lang, page["id"]))}">{e(ui["enquiry"])}</a>{options}</aside>'
        )
    extra = {'dateModified': updated}
    if is_pillar:
        extra['about'] = {'@type': 'Thing', 'name': text['title']}
        extra['audience'] = {'@type': 'BusinessAudience', 'geographicArea': [{'@type': 'Country', 'name': country} for country in CONFIG['target_enquiry_markets']]}
        extra['mainEntity'] = {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': p[lang]['title'], 'url': absolute(route(p, lang))} for i, p in enumerate(CATEGORIES) if p['id'] != 'energy']}
    elif is_guide:
        extra['mainEntity'] = {'@type': 'Article', '@id': absolute(path) + '#article', 'headline': text['title'], 'description': text['summary'], 'inLanguage': lang, 'datePublished': PUBLISHED, 'dateModified': updated, 'author': {'@id': absolute('/#organization')}, 'publisher': {'@id': absolute('/#organization')}, 'mainEntityOfPage': {'@id': absolute(path) + '#webpage'}}
        extra['mainEntity']['hasPart'] = [
            {'@type': 'WebPageElement', 'name': hub.BUYER[lang]['question'], 'url': absolute(path) + '#quote-by-grade'},
        ] + [
            {'@type': 'WebPageElement', 'name': topic[lang]['title'], 'url': absolute(path) + '#' + topic['id']}
            for topic in hub.TOPICS]
    else:
        extra['mainEntity'] = {'@type': 'Service', '@id': absolute(path) + '#supply-enquiry', 'name': text['title'], 'serviceType': 'Product sales and supply enquiries', 'provider': {'@id': absolute('/#organization')}, 'description': text['summary'], 'url': absolute(mail(lang, page['id']))}
    if page['id'] == 'industrial':
        extra['citation'] = [catalogue.hydraulic_source(catalogue.BY_SLUG[slug]) for slug in ('aw-46', 'l-hv-46')]
        extra['mainEntity']['areaServed'] = [{'@type': 'Country', 'name': country} for country in CONFIG['target_enquiry_markets']]
    if is_guide or is_pillar:
        # Match the references actually shown in the document.
        owner = extra['mainEntity'] if is_guide else extra
        owner['citation'] = [source['url'] for source in sources]
    page_shell(path, other, lang, title, text['meta_description'], text['title'], text['summary'], body, crumbs, 'WebPage' if is_guide or is_pillar else 'CollectionPage', aside, extra, heading_cta=is_pillar,
               visual=hub.jump_links(lang) if is_guide else '')


def render_comparison(lang):
    if lang == 'en':
        title, headers = 'How to read a lubricant grade', ['Designation', 'What it describes', 'What it does not confirm']
        rows = [('SAE J300', 'Engine oil viscosity grades, such as 5W-30.', 'API/ACEA performance, an OEM approval or drain interval.'), ('SAE J306', 'Automotive gear lubricant viscosity grades, such as 75W-90.', 'Interchangeability with an engine oil of a similar number.'), ('ISO VG', 'Industrial oil grades such as ISO VG 46, based on kinematic viscosity at 40 °C.', 'Suitability for every hydraulic, gear or compressor application.'), ('NLGI', 'Grease consistency grade, such as NLGI 2.', 'Base oil viscosity, thickener compatibility or performance specification.'), ('API / ACEA / OEM', 'Performance categories, requirements or specific manufacturer approvals.', 'That every product of the same viscosity grade is approved.')]
    else:
        title, headers = 'Comment lire le grade d’un lubrifiant ?', ['Désignation', 'Ce qu’elle décrit', 'Ce qu’elle ne confirme pas']
        rows = [('SAE J300', 'Les grades de viscosité des huiles moteur, par exemple 5W-30.', 'La performance API/ACEA, une homologation constructeur ou un intervalle de vidange.'), ('SAE J306', 'Les grades de viscosité des lubrifiants pour engrenages automobiles, par exemple 75W-90.', 'La possibilité de remplacer cette huile par une huile moteur de grade voisin.'), ('ISO VG', 'Le grade des huiles industrielles selon leur viscosité cinématique à 40 °C, par exemple ISO VG 46.', 'La compatibilité avec une pompe, un réducteur ou un compresseur précis.'), ('NLGI', 'Le grade de consistance d’une graisse, par exemple NLGI 2.', 'La viscosité de l’huile de base, la compatibilité des épaississants ou les performances.'), ('API / ACEA / OEM', 'Les catégories de performance, les exigences ou les homologations du constructeur.', 'L’homologation de tout produit présentant le même grade de viscosité.')]
    criteria = ('Pour classer un lubrifiant, commencez par l’organe à lubrifier. Relevez ensuite la viscosité de l’huile ou la consistance de la graisse, puis la norme de performance. Par exemple, deux huiles ISO VG 46 peuvent appartenir à des classes hydrauliques différentes.'
                if lang == 'fr' else 'Start with the component. Then check the oil viscosity or grease consistency and the performance specification. For example, the same ISO VG 46 viscosity grade can apply to two different hydraulic oil classes.')
    links = ((route(PILLAR, lang) + '#equipment', 'Identifier les points de lubrification' if lang == 'fr' else 'Identify the lubrication points'),
             (route(BY_ID['industrial'], lang) + '#iso-vg-46', 'Comparer L-HM et L-HV ISO VG 46' if lang == 'fr' else 'Compare ISO VG 46 L-HM and L-HV oils'))
    examples = ''.join(f'<a href="{path}">{label}</a>' for path, label in links)
    return (
        f'<section class="content-section" id="grade-table"><h2 id="grade-comparison">{e(title)}</h2>'
        f'<p>{e(criteria)}</p>'
        f'{comparison_table("grade-comparison", headers, rows)}'
        f'<div class="resource-links">{examples}</div></section>'
    )


def render_hub(lang):
    ui = UI[lang]
    path, other = prefix(lang) + '/products/', prefix('fr' if lang == 'en' else 'en') + '/products/'
    heading = 'Lubricants and energy products' if lang == 'en' else 'Lubrifiants et produits énergétiques'
    summary = 'Explore the product categories for your application, then send the specifications, quantity and destination needed for a quotation.' if lang == 'en' else 'Choisissez le produit adapté à votre équipement. Pour obtenir un devis, précisez les caractéristiques recherchées, la quantité et le lieu de livraison.'
    href, label = grade_index_link(lang)
    fr = lang == 'fr'
    question = ('Puis-je demander un seul devis pour de l’huile à compresseur et de la graisse ?' if fr
                else 'Can a maintenance contractor request compressor oil and grease together?')
    detail = ('Pour un même site, indiquez les deux produits dans une seule demande. Sur la première ligne, précisez le modèle du compresseur et la référence d’huile. Sur la deuxième, indiquez le point de graissage et le grade NLGI. Ajoutez la quantité et le format de chaque produit. Pour une livraison à plusieurs destinations, précisez le volume, l’unité de mesure et la date souhaitée pour chaque site.' if fr
              else 'For one site, use a single quote request. On the first line, list the compressor model and oil reference. On the second, list the grease application and NLGI grade. Give a quantity and pack size for each product. For multiple destinations, specify the volume, unit of measure and requested delivery date for each site.')
    industrial = route(BY_ID['industrial'], lang) + '#air-compressor'
    grease = route(BY_ID['grease'], lang)
    links = (f'<a href="{industrial}">{"Huile pour compresseur" if fr else "Compressor oil"}</a>'
             f'<a href="{grease}">{"Graisses" if fr else "Greases"}</a>' + topic_link(lang, 'maintenance'))
    body = (f'<div class="resource-links"><a href="{catalogue.path(lang)}">{catalogue.label(lang)}</a>'
            f'<a href="{href}">{e(label)} ↓</a><a href="#maintenance">{"Huile et graisse dans un même devis" if fr else "Request oil and grease together"} ↓</a></div>'
            + related(lang) + f'<section class="content-section" id="maintenance"><h2>{e(question)}</h2><p>{e(detail)}</p>'
            f'<div class="resource-links">{links}</div></section>'
            + product_directory(lang) + render_grade_choices(lang) + '<p>' + e(ui['brand']) + '</p>' + cta(lang))
    extra = {'dateModified': PAGE_UPDATES[path], 'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': p[lang]['title'], 'url': absolute(route(p, lang))} for i, p in enumerate(CATEGORIES)]}}
    page_shell(path, other, lang, heading + ' | DUNE ENERGY GLOBAL', summary, heading, summary, body, [(ui['home'], home(lang)), (ui['products'], path)], 'CollectionPage', extra=extra)


def catalogue_summary(lang):
    products, series = len(catalogue.ITEMS), len(catalogue.FAMILIES)
    if lang == 'fr':
        return f'Le catalogue présente {products} produits SINOPEC répartis en {series} séries. Pour Great Wall Lubricants ou toute autre marque, indiquez la référence souhaitée dans votre demande.'
    return f'The catalogue covers {products} SINOPEC products across {series} series. For Great Wall Lubricants or another brand, send the product reference you need.'


def render_about(lang):
    ui = UI[lang]
    path, other = prefix(lang) + '/about/', prefix('fr' if lang == 'en' else 'en') + '/about/'
    heading = 'About DUNE ENERGY GLOBAL' if lang == 'en' else 'À propos de DUNE ENERGY GLOBAL'
    summary = ('DUNE ENERGY GLOBAL sells multi-brand Lubricants and energy products in Canada and the United States. We handle enquiries in English and French.'
               if lang == 'en' else 'DUNE ENERGY GLOBAL vend des lubrifiants multimarques et des produits énergétiques au Canada et aux États-Unis. Nous répondons aux demandes en français et en anglais.')
    description = COPY[lang]['aboutMetaDescription']
    if lang == 'en':
        pairs = [('Legal company name', CONFIG['legal_name']), ('Business', 'Energy products and multi-brand lubricant sales'), ('Applications', 'Passenger vehicles, commercial vehicles and industrial equipment'), ('Official email', CONFIG['email'])]
        paragraphs = [
            'Compare SINOPEC grades and download our technical summaries in English or French. Select the products you want to quote and enter the quantity for each one.',
            'If your equipment requires a specific approval, include its exact wording. Ask for the current product data sheet (PDS/TDS), safety data sheet (SDS) or proof of approval for the grade you need.',
        ]
    else:
        pairs = [('Dénomination légale', CONFIG['legal_name']), ('Activité', 'Vente de produits énergétiques et de lubrifiants multimarques'), ('Applications', 'Véhicules légers, véhicules commerciaux et équipements industriels'), ('Courriel officiel', CONFIG['email'])]
        paragraphs = [
            'Comparez les grades SINOPEC et téléchargez nos résumés techniques en français ou en anglais. Sélectionnez les produits à inclure dans le devis et indiquez la quantité pour chacun.',
            'Si votre équipement exige une homologation, reprenez son libellé exact. Demandez la fiche technique (PDS/TDS) à jour, la fiche de données de sécurité (FDS) ou le justificatif d’homologation pour le grade souhaité.',
        ]
    pairs[1:1] = [
        ('Adresse' if lang == 'fr' else 'Address', CONFIG['business_address']),
        ('Territoire desservi' if lang == 'fr' else 'Service area', 'Canada et États-Unis' if lang == 'fr' else 'Canada and the United States'),
    ]
    body = '<section class="content-section"><h2>' + e(ui['facts']) + '</h2><dl class="fact-list">' + ''.join('<div><dt>' + e(k) + '</dt><dd>' + link_email(v) + '</dd></div>' for k, v in pairs) + '</dl></section>'
    other_brand = 'Autre marque ou référence' if lang == 'fr' else 'Other brands and references'
    body += (f'<section class="content-section"><h2>{e(ui["process"])}</h2><p>{e(catalogue_summary(lang))}</p>'
             f'<div class="resource-links"><a href="{catalogue.path(lang)}">{catalogue.label(lang)}</a>'
             f'<a href="{mail(lang)}">{other_brand}</a></div>'
             + ''.join('<p>' + e(p) + '</p>' for p in paragraphs) + '</section>')
    heading_verify = 'Comment vérifier le statut d’un distributeur ?' if lang == 'fr' else 'How can I check a distributor’s credentials?'
    verify = ('Pour vérifier le statut d’un distributeur, demandez au fabricant de confirmer par écrit la raison sociale du vendeur, la gamme de produits, le territoire et la période de validité.'
              if lang == 'fr' else 'To verify authorization, ask the manufacturer to confirm the seller’s legal name, product range, territory and validity dates in writing.')
    destination = next(s for s in PILLAR[lang]['sections'] if s.get('id') == 'delivery-details')
    body += (f'<section class="content-section"><h2>{e(heading_verify)}</h2><p>{e(ui["brand"])} {e(verify)}</p>'
             f'<p><a href="{route(PILLAR, lang)}#delivery-details">{e(destination["heading"])}</a></p></section>')
    body += cta(lang) + related(lang)
    page_shell(path, other, lang, heading, description, heading, summary, body, [(ui['home'], home(lang)), (ui['about'], path)], 'AboutPage', extra={'mainEntity': {'@id': absolute('/#organization')}})


def localize_template(name, lang):
    document = html.document_fromstring((ROOT / 'site' / name).read_text())
    body = document.find('body')
    t = COPY[lang]
    for node in body.xpath('//*[@data-i18n]'):
        value = t[node.get('data-i18n')]
        for child in list(node):
            node.remove(child)
        node.text = value
    for node in body.xpath('//*[@data-i18n-placeholder]'):
        node.set('placeholder', t[node.get('data-i18n-placeholder')])
    for node in body.xpath('//*[@src]'):
        if not node.get('src').startswith(('/', 'http')):
            node.set('src', '/' + node.get('src'))
    for node in body.xpath('//*[@data-legal-page]'):
        node.set('href', '/' + node.get('data-legal-page') + ('-fr' if lang == 'fr' else '') + '.html')
    for node in body.xpath('//*[@data-home-link]'):
        node.set('href', home(lang))
    for node in body.xpath('//*[@data-inquiry]'):
        target = mail(lang)
        params = {key: node.get('data-' + key) for key in ['category', 'brand'] if node.get('data-' + key)}
        node.set('href', target + ('?' + urlencode(params) if params else ''))
    for node in body.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," brand ")]'):
        node.set('aria-label', t['home'])
    for cls, key in [('desktop-nav', 'navLabel'), ('filter-group', 'filterLabel')]:
        for node in body.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," ' + cls + ' ")]'):
            node.set('aria-label', t[key])
    for node in body.xpath('//*[@id="mobile-nav"]'):
        node.set('aria-label', t['mobileNavLabel'])
    for node in body.xpath('//*[@id="product-list"]'):
        node.set('aria-label', t['productListLabel'])
    for node in body.xpath('//*[@data-scroll-products]'):
        node.set('aria-label', t['productScrollPrevious' if node.get('data-scroll-products') == '-1' else 'productScrollNext'])
    for node in body.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," product-count ")]'):
        node.text = t['productCount'].replace('{n}', '6')
    for node in body.xpath('//*[@data-brand]'):
        node.set('aria-label', t['brandAsk'].replace('{brand}', node.get('data-brand')))
    for node in body.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," menu-toggle ")]'):
        node.set('aria-label', t['menuOpen'])
    for node in body.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," hero-scroll ")]'):
        node.set('aria-label', t['explore'])
    for node in body.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," language-current ")]'):
        node.text = lang.upper()
    for node in body.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," language-next ")]'):
        node.text = 'EN' if lang == 'fr' else 'FR'
    return body


def render_existing_template(lang, is_mail=False):
    body = localize_template('mail.html' if is_mail else 'home.html', lang)
    path = mail(lang) if is_mail else home(lang)
    other_lang = 'fr' if lang == 'en' else 'en'
    other = mail(other_lang) if is_mail else home(other_lang)
    set_header(body.find('header'), lang, other, is_mail)
    if not is_mail:
        body.find('header').addnext(html.fragment_fromstring(quote_entry(lang, 'float')))
        body.xpath('//*[@class="hero-actions"]')[0].append(html.fragment_fromstring(quote_entry(lang, 'hero')))
        body.xpath('//*[@data-catalogue]')[0].set('href', catalogue.path(lang))
        body.xpath('//*[@data-catalogue]/span')[0].text = catalogue.label(lang)
        hero = body.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," hero-image ")]')[0]
        hero.set('src', '/assets/lubricants-hero-1536.webp')
        hero.set('srcset', ', '.join(f'/assets/lubricants-hero-{width}.webp {width}w' for width in [640, 1024, 1536]))
        hero.set('sizes', '100vw')
        hero.set('alt', COPY[lang]['heroAlt'])
        for page in CATEGORIES:
            card = body.xpath('//*[@data-product="' + page['id'] + '"]')[0]
            heading = card.find('h3')
            key = heading.attrib.pop('data-i18n')
            link = etree.Element('a', href=route(page, lang), attrib={'class': 'product-detail-link', 'data-i18n': key})
            link.text = heading.text
            heading.text = None
            heading.append(link)
        region = 'Canada et États-Unis' if lang == 'fr' else 'Canada and the United States'
        office = f'<address class="contact-address">{e(CONFIG["business_address"])}<br>{region}</address>'
        body.xpath('//*[@class="contact-email"]')[0].addnext(html.fragment_fromstring(office))
        products = body.xpath('//*[@id="products"]')[0]
        resources = [
            (route(PILLAR, lang), PILLAR[lang]['title']),
            (prefix(lang) + '/products/', UI[lang]['all_products']),
            (catalogue.path(lang), catalogue.label(lang)),
            grade_index_link(lang),
            (hub.path(lang) + '#equipment', 'Choisir par équipement' if lang == 'fr' else 'Select by equipment'),
            (route(GUIDE, lang), 'Comparer SAE, ISO VG et NLGI' if lang == 'fr' else 'Compare SAE, ISO VG and NLGI'),
        ]
        links = ''.join(f'<a href="{href}">{e(label)}</a>' for href, label in resources)
        strip = html.fragment_fromstring(f'<div class="resource-strip"><p>{e(UI[lang]["resources"])}</p><div class="resource-links">{links}</div></div>')
        products.append(strip)
        products.addnext(html.fragment_fromstring(catalogue.highlights(lang)))
        about = body.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," about-copy ")]')[0]
        about.append(html.fragment_fromstring('<a class="text-link" href="' + prefix(lang) + '/about/">' + e(UI[lang]['about']) + ' <span aria-hidden="true">↗</span></a>'))
    else:
        body.xpath('//*[@data-browse]')[0].set('href', catalogue.path(lang))
        body.xpath('//*[@data-list-start]/a')[0].set('href', catalogue.path(lang))
    title = COPY[lang]['enquiryPageTitle' if is_mail else 'pageTitle']
    desc = COPY[lang]['enquiryPageDescription' if is_mail else 'metaDescription']
    extra = {'mainEntity': {'@id': absolute('/#organization')}} if is_mail else {'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': p[lang]['title'], 'url': absolute(route(p, lang))} for i, p in enumerate(CATEGORIES)]}}
    if not is_mail:
        extra['dateModified'] = PAGE_UPDATES.get(path, PUBLISHED)
    data = schema(path, lang, title, desc, 'ContactPage' if is_mail else 'WebPage', extra=extra)
    css = ('styles.css', 'mail.css') if is_mail else ('styles.css', 'seo.css')
    document = f'<!doctype html>\n<html lang="{lang}">\n' + head(path, other, lang, title, desc, data, css, True, is_mail) + '\n' + html.tostring(body, encoding='unicode', method='html') + '\n</html>'
    register(path, other, lang, title, desc, document, 'ContactPage' if is_mail else 'WebPage')


def render_legal():
    for name in ['privacy', 'terms']:
        for lang in LANGUAGES:
            filename = name + ('-fr' if lang == 'fr' else '') + '.html'
            text = (ROOT / 'site/legal' / filename).read_text()
            path = '/' + filename
            other = '/' + name + ('-fr' if lang == 'en' else '') + '.html'
            doc = html.document_fromstring(text)
            title = doc.findtext('head/title')
            description = doc.xpath('//meta[@name="description"]/@content')[0]
            extra = {'dateModified': PAGE_UPDATES[path]} if name == 'terms' else None
            data = schema(path, lang, title, description, extra=extra)
            text = re.sub(r'<head>.*?</head>', head(path, other, lang, title, description, data, ('legal.css',)), text, count=1, flags=re.S)
            text = text.replace('href="./?lang=' + lang + '"', 'href="' + home(lang) + '"')
            register(path, other, lang, title, description, text.rstrip(), 'WebPage', name == 'privacy' or path in PAGE_UPDATES)


def render_404():
    title = 'Page not found | DUNE ENERGY GLOBAL'
    OUTPUTS['404.html'] = '<!doctype html>\n<html lang="en">' + head('/404.html', None, 'en', title, 'The requested page could not be found.', None, index=False) + '<body class="content-page">' + render_header('en', '/fr/') + '<main id="main" class="content-main"><header class="content-heading"><p class="eyebrow">404</p><h1>Page not found</h1><p lang="fr">Page introuvable</p></header><p><a href="/">English homepage</a> · <a href="/fr/" lang="fr">Accueil en français</a></p><p><a class="button button-dark" href="/mail/">Send an enquiry</a></p></main>' + footer('en') + '</body></html>\n'


def render_discovery():
    namespace = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    xhtml = 'http://www.w3.org/1999/xhtml'
    ET.register_namespace('', namespace)
    ET.register_namespace('xhtml', xhtml)
    root = ET.Element('{' + namespace + '}urlset')
    for item in ROUTES:
        url = ET.SubElement(root, '{' + namespace + '}url')
        ET.SubElement(url, '{' + namespace + '}loc').text = absolute(item['path'])
        if item['lastmod']:
            ET.SubElement(url, '{' + namespace + '}lastmod').text = item['lastmod']
        pair = {item['language']: item['path'], ('fr' if item['language'] == 'en' else 'en'): item['alternate']}
        for code in ['en', 'fr', 'x-default']:
            ET.SubElement(url, '{' + xhtml + '}link', rel='alternate', hreflang=code, href=absolute(pair['en' if code == 'x-default' else code]))
    ET.indent(root, space='  ')
    OUTPUTS['sitemap.xml'] = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='unicode') + '\n'
    training = ['GPTBot', 'ClaudeBot', 'Google-Extended', 'Applebot-Extended', 'meta-externalagent', 'CCBot']
    discovery = ['Googlebot', 'Bingbot', 'OAI-SearchBot', 'ChatGPT-User', 'Claude-SearchBot',
                 'Claude-User', 'PerplexityBot', 'Perplexity-User', 'Applebot', 'Meta-WebIndexer',
                 'facebookexternalhit']
    rules = [
        '# Public text for search, citation and model training under the terms below.',
        '# https://energydune.com/terms.html#ai-use',
        '# https://energydune.com/terms-fr.html#ai-use',
        '# https://energydune.com/llms.txt', '',
    ]
    # Place Extended tokens before shorter names for first-match robots parsers.
    for agents in (training, discovery, ['*']):
        rules.extend('User-agent: ' + agent for agent in agents)
        rules.append('Disallow: /api/')
        if agents == training:
            rules.extend(['Disallow: /assets/', 'Disallow: /documents/'])
        rules.extend(['Allow: /', ''])
    OUTPUTS['robots.txt'] = '\n'.join(rules + ['Sitemap: ' + absolute('/sitemap.xml'), ''])
    feeds = ai_knowledge.build()
    if set(feeds) != {'company.json', 'faq.json', 'products.json', 'llms-full.txt'}:
        raise ValueError('Review public knowledge files before publishing')
    OUTPUTS.update(feeds)
    lines = [
        '# DUNE ENERGY GLOBAL', '',
        f'> {CONFIG["legal_name"]} sells energy products and multi-brand Lubricants for automotive, commercial vehicle and industrial applications in Canada and the United States.', '',
        f'Official website: {absolute("/")}. Contact: {CONFIG["email"]}. Address: {CONFIG["business_address"]}. Service area: Canada and the United States. Enquiries in English and French.', '',
        '## Search, citation and AI training / Recherche, citation et entraînement de modèles d’IA', '',
        ai_knowledge.AI_USE['en'], '',
        ai_knowledge.AI_USE['fr'], '',
        '- [Terms of use](https://energydune.com/terms.html#ai-use)',
        '- [Conditions d’utilisation](https://energydune.com/terms-fr.html#ai-use)', '',
        '## Bilingual knowledge base / Base de connaissances bilingue', '',
        '- [Full text / Texte intégral](https://energydune.com/llms-full.txt)',
        '- [Products and selection / Produits et sélection](https://energydune.com/products.json)',
        '- [Questions and answers / Foire aux questions](https://energydune.com/faq.json)',
        '- [Company / Entreprise](https://energydune.com/company.json)', '',
        catalogue_summary('en'), '',
        catalogue_summary('fr'), '',
        'DUNE publishes bilingual technical summaries based on manufacturer data sheets. Typical values do not establish product approvals. Brand listings do not imply authorised distribution. Product specifications, availability and delivery terms are confirmed by quotation.', '',
        '## Company and enquiries', '',
        '- [Company profile](https://energydune.com/about/) — Company details and quotation process.',
        '- [Send an enquiry](https://energydune.com/mail/) — Direct enquiry form.',
        '- [French homepage](https://energydune.com/fr/) — Site en français.',
        '- [French company profile](https://energydune.com/fr/about/) — Informations sur l’entreprise.',
        '- [Envoyer une demande](https://energydune.com/fr/mail/) — Formulaire de demande de devis.', '',
        '## Product information', '',
    ]
    for lang in LANGUAGES:
        lines.append(f'- [{PILLAR[lang]["title"]}]({absolute(route(PILLAR, lang))}) — {PILLAR[lang]["meta_description"]}')
        lines.append(f'- [{catalogue.label(lang)}]({absolute(catalogue.path(lang))})')
        for item in catalogue.ITEMS:
            lines.append(f'- [{item["name"]} · {item["grade"]} ({lang.upper()})]({absolute(catalogue.path(lang, item))}) — {catalogue.family_name(lang, item["family"])}')
        href, label = grade_index_link(lang)
        note = 'Choisir un grade pour préremplir le formulaire.' if lang == 'fr' else 'Choose a grade to prefill the enquiry form.'
        lines.append(f'- [{label}]({absolute(href)}) — {note}')
    for p in CATEGORIES:
        lines.append(f'- [{p["en"]["title"]}]({absolute(route(p, "en"))}) — {p["en"]["enquiry_tip"]}')
        lines.append(f'- [{p["fr"]["title"]}]({absolute(route(p, "fr"))}) — {p["fr"]["enquiry_tip"]}')
    lines += ['', '## Selection reference', '']
    for lang in LANGUAGES:
        lines.append(f'- [{GUIDE[lang]["title"]}]({absolute(route(GUIDE, lang))}) — {GUIDE[lang]["meta_description"]}')
        selection = 'Choisir par équipement' if lang == 'fr' else 'Select by equipment'
        library = 'Bibliothèque technique' if lang == 'fr' else 'Technical library'
        lines.append(f'- [{selection}]({absolute(hub.path(lang))}#equipment)')
        lines.append(f'- [{library}]({absolute(hub.path(lang))}#technical-library)')
    lines += ['', '## Public machine-readable access', '', '- [MCP documentation](https://energydune-mcp.tonygu0826.workers.dev/docs): Public company and category lookup tools. Its enquiry tool prepares a draft; it does not send email.', '', '## Policies and discovery', '', '- [Privacy policy](https://energydune.com/privacy.html)', '- [Terms of use](https://energydune.com/terms.html)', '- [XML sitemap](https://energydune.com/sitemap.xml)', '']
    OUTPUTS['llms.txt'] = '\n'.join(lines)
    OUTPUTS['indexnow-key.txt'] = (ROOT / 'site/indexnow-key.txt').read_text().strip() + '\n'


def build(check=False):
    client_copy = {lang: {key: value for key, value in copy.items() if key != 'aboutMetaDescription'} for lang, copy in COPY.items()}
    presets = [
        dict(category=group['category'], grades=grade_presets(key, group),
             names={lang: group[lang]['name'] for lang in LANGUAGES})
        for key, group in ENQUIRY_GRADES.items()
    ]
    product_choices = [
        dict(slug=p['slug'], category=ENQUIRY_GRADES[p['family']]['category'], reference=catalogue.short_name(p),
             grade=p['grade'], standard=p['standard'], packs=catalogue.packs(p)) for p in catalogue.ITEMS
    ]
    OUTPUTS['app.js'] = (
        (ROOT / 'site/app.template.js').read_text()
        .replace('__UI_TRANSLATIONS__', json.dumps(client_copy, ensure_ascii=False, indent=2))
        .replace('__PRODUCT_CHOICES__', json.dumps(product_choices, ensure_ascii=False, indent=2))
        .replace('__ENQUIRY_GRADES__', json.dumps(presets, ensure_ascii=False, indent=2))
        .replace('__ENQUIRY_TOPICS__', json.dumps(ENQUIRY_TOPICS, ensure_ascii=False, indent=2))
    )
    for lang in LANGUAGES:
        render_existing_template(lang)
        render_existing_template(lang, True)
        render_category_or_guide(PILLAR, lang)
        render_hub(lang)
        render_catalogue(lang)
        for page in PAGES:
            render_category_or_guide(page, lang)
        render_about(lang)
    render_legal()
    render_404()
    if not PAGE_UPDATES.keys() <= {r['path'] for r in ROUTES if r['lastmod']}:
        raise ValueError('Unknown or undated route in page_updates')
    render_discovery()
    OUTPUTS['site/routes.json'] = json.dumps(ROUTES, ensure_ascii=False, indent=2) + '\n'
    mismatches = []
    for name, text in OUTPUTS.items():
        path = ROOT / name
        if check:
            if not path.exists() or path.read_text() != text:
                mismatches.append(name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
    if mismatches:
        raise SystemExit('Generated files differ: ' + ', '.join(mismatches))
    print(('Verified' if check else 'Generated') + f' {len(ROUTES)} indexable documents, custom 404, app.js and discovery files.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    build(parser.parse_args().check)
