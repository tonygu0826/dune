"""Bilingual, fully linked SINOPEC catalogue. Product identity comes from site/sinopec.json."""
from collections import defaultdict
from html import escape as esc
import json
from pathlib import Path

import featured
from properties import HTHS, KV40, KV100, PEN60, PROPERTIES, VI

ITEMS = json.loads((Path(__file__).resolve().parents[1] / 'site/sinopec.json').read_text())
BY_SLUG = {product['slug']: product for product in ITEMS}
CHECKS = json.loads((Path(__file__).resolve().parents[1] / 'site/grade-checks.json').read_text())
if CHECKS.keys() != BY_SLUG.keys():
    raise ValueError('Every grade needs a bilingual selection check')
FAMILIES = defaultdict(list)
for product in ITEMS:
    FAMILIES[product['family']].append(product)


# Sinopec PDS editions verified against the grade 46 column on page two.
# These are external references, separate from the DUNE summaries and AI feeds.
HYDRAULIC_SHEETS = {
    'aw-46': ('2017-03', 'https://buysinopec.ca/cdn/shop/files/PDS_SINOPEC_Antiwear_Hydraulic_Oil_L-HM.pdf?v=9038076163483841020'),
    'l-hv-46': ('2025-07', 'https://buysinopec.ca/cdn/shop/files/PDS_SINOPEC_L-HV_Hydraulic_Oil.pdf?v=11687666509890103085'),
}


def hydraulic_source(item):
    date, url = HYDRAULIC_SHEETS[item['slug']]
    if date != item['issued'] or item['grade'] != 'ISO VG 46':
        raise ValueError('Reverify the hydraulic data sheet before changing the source edition or grade')
    return url + '#page=2'


def hydraulic_evidence(lang, item):
    fr = lang == 'fr'
    reference = 'Fiche de Sinopec en anglais (PDF, p. 2)' if fr else 'Sinopec data sheet (PDF, p. 2)'
    host = 'hébergée par BuySinopec Canada' if fr else 'hosted by BuySinopec Canada'
    current = 'Demander la fiche technique à jour' if fr else 'Request the current AW 46 data sheet'
    hint = ('Cochez « Fiche technique (PDS) » et précisez le pays d’utilisation dans votre demande.' if fr else
            'Select Product data sheet (PDS) and specify the country of use in your enquiry.')
    return (f'<p class="source-links"><a href="{esc(hydraulic_source(item))}" hreflang="en">{reference}</a> · {host}</p>'
            f'<p><a href="#request">{current}</a>. {hint}</p>')


def path(lang, item=None):
    root = ('/fr' if lang == 'fr' else '') + '/products/sinopec/'
    return root + (item['slug'] + '/' if item else '')


def sheet(lang, item):
    return '/documents/sinopec/' + item['slug'] + '-' + lang + '.pdf'


def label(lang):
    return 'Catalogue SINOPEC' if lang == 'fr' else 'SINOPEC catalogue'


# Short filter, series title, English and French application, selection guidance.
SERIES = {
    'diesel': ('TULUX T700', 'TULUX T700 E11/CK-4', 'Diesel engine oil', 'Huile moteur diesel',
               'Check the engine specification and the SAE grade for your climate.',
               'Vérifiez les normes d’huile prescrites par le motoriste et le grade SAE adapté à votre climat.'),
    'hydraulic': ('AW / L-HM', 'AW · L-HM', 'Anti-wear hydraulic oil', 'Huile hydraulique antiusure',
                  'Check for L-HM on the pump specification. L-HV oils can share the same ISO grade.',
                  'Vérifiez si le fabricant de la pompe exige une huile L-HM. Une huile L-HV peut porter le même grade ISO VG.'),
    'hvi': ('L-HV', 'L-HV · HVLP', 'Low-temperature hydraulic oil', 'Huile hydraulique basse température',
            'Check cold-start viscosity limits with the pump maker. The pour point is not a starting temperature.',
            'Vérifiez la viscosité maximale que la pompe accepte au démarrage à froid. Le point d’écoulement ne suffit pas pour déterminer cette limite.'),
    'industrial-gear': ('L-CKD', 'L-CKD', 'Industrial gear oil', 'Huile pour réducteurs industriels',
                        'For enclosed gear drives. Confirm the CKD class and viscosity on the gearbox nameplate.',
                        'Pour les réducteurs fermés, vérifiez la classe CKD et la viscosité prescrite sur la plaque signalétique.'),
    'grease': ('EP Lithium', 'EP Lithium', 'Extreme-pressure lithium grease', 'Graisse au lithium extrême pression',
               'A lower NLGI grade indicates a softer grease. Check thickener compatibility before changing products.',
               'Plus le grade NLGI est bas, plus la graisse est souple. Avant de changer de graisse, vérifiez la compatibilité des épaississants.'),
    'transmission': ('TO-4', 'TO-4', 'Off-highway transmission fluid', 'Huile de transmission hors route',
                     'Check the specified grade for each compartment. TO-4 is for heavy equipment, not passenger car ATF.',
                     'Vérifiez le grade prescrit pour chaque compartiment. L’huile TO-4 pour engins lourds ne remplace pas le liquide de transmission automatique (ATF) d’une voiture.'),
}


def family_name(lang, key):
    return SERIES[key][3 if lang == 'fr' else 2]


def series_title(key):
    return SERIES[key][1]


def packs(item):
    return ['pail', 'drum', 'cartridge'] if item['family'] == 'grease' else ['pail', 'drum', 'tote', 'bulk']


def number(lang, text):
    return text.replace('.', ',') if lang == 'fr' else text


def short_name(item):
    return item['name'].removeprefix('SINOPEC ')


def metrics(item, lang):
    for (en, fr, method, unit), value in zip(PROPERTIES[item['family']], item['values'], strict=True):
        suffix = '' if unit == '-' else (' × ' if method == 'D217' else ' ') + unit
        yield (fr if lang == 'fr' else en, 'ASTM ' + method, number(lang, value + suffix))


def comparison(lang, key, items):
    """Same-series grades share methods and units. Keep all columns accessible without JS."""
    fr = lang == 'fr'
    caption = 'Comparer tous les grades' if fr else 'Compare all grades'
    props = PROPERTIES[key]
    heads = ''.join(f'<th scope="col"><a data-model href="{path(lang, p)}">{esc(p["grade"])}</a></th>' for p in items)
    rows = []
    for i, (english, french, method, unit) in enumerate(props):
        label = french if fr else english
        if unit != '-':
            label += ' · ' + number(lang, unit)
        cells = ''.join(f'<td>{number(lang, item["values"][i])}</td>' for item in items)
        rows.append(f'<tr><th scope="row">{esc(label)}<small>ASTM {method}</small></th>{cells}</tr>')
    pdf = ''.join(f'<td><a href="{sheet(lang, p)}" download aria-label="PDF · {esc(p["name"])}">PDF ↓</a></td>' for p in items)
    picks = ''.join(f'<td><button type="button" class="pick-grade" data-compare-pick="{p["slug"]}"><span aria-hidden="true">+</span></button></td>' for p in items)
    basket = 'Votre sélection' if fr else 'Your selection'
    note = 'Les valeurs typiques proviennent des fiches techniques citées. Demandez la version en vigueur.' if fr else 'Typical values from the cited sheets. Request the current edition.'
    dates = ', '.join(dict.fromkeys(item['issued'] for item in items))
    return f"""<details class="grade-compare" id="compare-{key}">
<summary>{caption} · {esc(SERIES[key][0])}</summary>
<table aria-label="{esc(family_name(lang, key))}"><thead><tr><th scope="col">Grade</th>{heads}</tr></thead>
<tbody>{''.join(rows)}<tr><th scope="row">{'Résumé' if fr else 'Summary'} DUNE</th>{pdf}</tr></tbody>
<tfoot hidden><tr><th scope="row"><a href="#selection" data-jump hidden>{basket} (<span></span>) ↓</a>
<span data-prompt>{"Devis" if fr else "Quote"}</span></th>{picks}</tr></tfoot></table>
<p class="catalogue-note">PDS {dates} · {note}</p></details>"""


def series_links(lang, key, current=None):
    links = []
    for item in FAMILIES[key]:
        attr = 'aria-current="page"' if item == current else 'data-peer'
        label = item['grade'] if current else short_name(item).replace(' E11/CK-4 ', ' ')
        links.append(f'<a {attr} href="{path(lang, item)}">{esc(label)}</a>')
    return '<div class="series-grades">' + ''.join(links) + '</div>'


def category_entry(lang, key):
    return (
        '<section class="content-section series-entry">'
        f'<h2>SINOPEC {series_title(key)}</h2>'
        f'<p>{esc(SERIES[key][5 if lang == "fr" else 4])}</p>'
        f'{series_links(lang, key)}<a href="{path(lang)}#compare-{key}">'
        f'{"Comparer les grades" if lang == "fr" else "Compare grades"} · {esc(SERIES[key][0])}</a></section>'
    )


def highlights(lang):
    """Surface a few exact grades, with the same links and IDs as the full catalogue."""
    fr = lang == 'fr'
    heading = 'Lubrifiants SINOPEC.' if fr else 'SINOPEC Lubricants.'
    kicker = 'Sélection de produits' if fr else 'Featured products'
    intro = ('Comparez les grades et demandez un seul devis pour plusieurs produits.'
             if fr else 'Compare grades and request a single quote for several products.')
    browse = f'Voir les {len(ITEMS)} produits' if fr else f'View all {len(ITEMS)} products'
    compare = 'Comparer les grades' if fr else 'Compare grades'
    add = 'Ajouter au devis' if fr else 'Add to quote'
    remove = 'Retirer du devis' if fr else 'Remove from quote'
    review = 'Voir ma liste' if fr else 'View quote list'
    summary = 'Résumé DUNE' if fr else 'DUNE summary'
    products = {item['slug']: item for item in ITEMS}
    cards = []
    for slug in ('tulux-t700-15w-40', 'aw-46', 'ep-lithium-2'):
        item = products[slug]
        key = item['family']
        name = esc(item['name'])
        visual = featured.photograph(item, lang)
        cards.append(f'''<article class="featured-grade">
<h3><a href="{path(lang, item)}" aria-label="{name}">
<span class="featured-label"><span class="eyebrow">{esc(family_name(lang, key))}</span>
<strong>{esc(series_title(key) if key == "hydraulic" else SERIES[key][0])}</strong><span>{esc(item['grade'])} {featured.ARROW}</span></span>
{visual}</a></h3>
<p>{esc(item[lang])}</p>
<div class="featured-links">
<a href="{path(lang)}#compare-{key}" aria-label="{compare} · {esc(SERIES[key][0])}">{compare}</a>
<a href="{sheet(lang, item)}" download aria-label="{summary} PDF · {name}">PDF <span aria-hidden="true">↓</span></a>
</div>
<button type="button" data-feature-pick="{slug}" aria-pressed="false" aria-label="{add} · {name}" hidden>
<span aria-hidden="true">+</span><span>{add}</span></button>
</article>''')
    return f'''<section class="featured" id="sinopec" aria-labelledby="featured-heading">
<div class="section-shell section-space">
<div class="featured-intro">
<div><p class="eyebrow">{kicker}</p><h2 class="section-title" id="featured-heading">{heading}</h2>
<p>{intro}</p></div>
<a class="button button-dark" href="{path(lang)}">{browse} {featured.ARROW}</a>
</div>
<div class="featured-grades" data-add="{add}" data-remove="{remove}">{''.join(cards)}</div>
<a class="featured-review text-link" href="{path(lang)}" data-quote-link data-feature-review hidden>
{review} (<span data-quote-count>0</span>) <span aria-hidden="true">→</span></a>
</div></section>'''


def index(lang, mail):
    fr = lang == 'fr'
    heading = 'Lubrifiants SINOPEC' if fr else 'SINOPEC Lubricants'
    title = 'Lubrifiants SINOPEC | Huiles et graisses par grade' if fr else 'SINOPEC Lubricants | Compare oil and grease grades'
    intro = ('Comparez les huiles et les graisses SINOPEC par grade. Consultez les fiches techniques en français et demandez un devis pour un ou plusieurs produits.'
             if fr else 'Compare diesel, hydraulic, gear and transmission oils and lithium greases by grade. Download technical summaries and request a quote for one or more products.')
    search = 'Rechercher un produit ou un grade' if fr else 'Search by product or grade'
    all_label = 'Toutes les séries' if fr else 'All series'
    clear = 'Réinitialiser' if fr else 'Reset'
    add = 'Ajouter au devis' if fr else 'Add to quote'
    hint = ('Sélectionnez un grade dans le catalogue pour lire le résumé technique en français. Utilisez le bouton + pour ajouter plusieurs grades à votre liste et demander un seul devis.' if fr else
            'Open a catalogue entry for its technical summary. Use the + buttons to request one quote for multiple grades.')
    filters = [('', all_label)] + [(key, SERIES[key][0]) for key in FAMILIES]
    buttons = ''.join(f'<button type="button" data-series="{key}" aria-pressed="{str(not key).lower()}">{title_text}</button>'
                      for key, title_text in filters)
    parts = [
        '<div class="finder" data-finder hidden>',
        f'<label>{search}<input type="search" maxlength="80" placeholder="AW 46, L-CKD 220, NLGI 2…" autocomplete="off"></label>',
        f'<div role="group" aria-label="{all_label}">{buttons}</div></div>',
        f'<p class="matches" role="status" hidden><span></span><button type="button" data-clear>{clear}</button></p>',
        f'<p class="pick-hint" data-pick-hint>{hint} <a href="#selection" data-jump hidden>{"Votre sélection" if fr else "Your selection"} (<span></span>) ↓</a></p>',
        '<div class="catalogue-grid">'
    ]
    for key, items in FAMILIES.items():
        if key == 'diesel':
            primary, second = '100 °C · cSt', 'HTHS · 150 °C · cP'
        elif key == 'grease':
            primary = '60 coups' if fr else '60 strokes'
            second = '100 000 coups' if fr else '100,000 strokes'
        else:
            primary, second = '40 °C · cSt', '100 °C · cSt'
        guide = SERIES[key][5 if fr else 4]
        if key == 'grease':
            guide = ('Pénétration en dixièmes de mm. ' if fr else 'Penetration in tenths of a mm. ') + guide
        parts += [
            f'<section class="family" data-family="{key}"><p class="eyebrow">{family_name(lang, key)}</p>',
            f'<h2>{series_title(key)}</h2><p>{esc(items[0]["standard"])}</p>',
            f'<div class="grade-columns" aria-hidden="true"><span>Grade</span><span>{primary}</span><span>{second}</span></div>'
        ]
        for item in items:
            m = list(metrics(item, lang))
            keywords = ' '.join([item['name'], item['grade'], item['standard'], series_title(key), family_name('en', key), family_name('fr', key)])
            info = [item['name'], item['grade'], *(f'{name} {value}' for name, _, value in m[:2])]
            parts.append(
                '<div class="catalogue-choice">'
                f'<a class="catalogue-row" data-keywords="{esc(keywords)}" href="{path(lang, item)}" aria-label="{esc(", ".join(info))}">'
                f'<strong>{featured.photograph(item, lang)}{esc(item["grade"])}</strong><span>{number(lang, item["values"][0])}</span>'
                f'<span>{number(lang, item["values"][1])}</span><span aria-hidden="true">→</span></a>'
            )
            grade_label = esc(short_name(item))
            parts.append(
                f'<button type="button" class="pick-grade" data-pick="{item["slug"]}" data-grade="{grade_label}" '
                f'aria-label="{add} · {grade_label}" aria-pressed="false" hidden><span aria-hidden="true">+</span></button></div>'
            )
        parts.append(f'<p class="catalogue-note">{esc(guide)}</p>{comparison(lang, key, items)}</section>')
    parts.append('</div>')
    basket = 'Votre sélection' if fr else 'Your selection'
    review = 'Préparer la demande' if fr else 'Review your quote request'
    remove = 'Tout retirer' if fr else 'Clear selection'
    parts.append(f'''<div class="quote-bar" id="selection" tabindex="-1" hidden>
<div class="quote-selected"><strong>{basket}</strong><span role="status" data-picked></span></div>
<button type="button" data-empty>{remove}</button>
<a class="button button-dark" href="{mail}" data-review>{review} <span aria-hidden="true">→</span></a>
</div>''')
    more = 'Vous cherchez une autre référence ?' if fr else 'Looking for a different product?'
    ask = 'Indiquez-nous le code qui figure sur l’étiquette' if fr else 'Enquire with the product code on your label'
    note = ('Le devis précisera le produit retenu, le format et la disponibilité.' if fr else
            'We confirm the exact product, packaging and availability by quotation.')
    parts.append(f'<div class="catalogue-more"><strong>{more}</strong> <a href="{mail}?brand=SINOPEC">{ask}</a>. {note}</div>')
    return title, heading, intro, ''.join(parts)


ENQUIRY_TIPS = {
    'tulux-t700-15w-40': {
        'en': 'Select IBC tote or Bulk and check Product data sheet (PDS). On the next page, add the volume, delivery city and postal or ZIP code.',
        'fr': 'Choisissez « Conteneur (GRV) » ou « Vrac » et cochez « Fiche technique (PDS) ». À l’étape suivante, indiquez le volume, la ville et le code postal de livraison.',
    },
    'l-hv-32': {
        'en': 'For a cold start, include the pump model, lowest expected start-up temperature and maximum starting viscosity from the pump manual. Ask for the data sheet to check these limits.',
        'fr': 'Indiquez le modèle de la pompe, la température minimale prévue au démarrage et la viscosité maximale permise à froid. Demandez la fiche technique pour vérifier si l’huile convient.',
    },
    'aw-46': {
        'en': 'Select Drum and check Safety data sheet (SDS). On the next page, add the delivery city and specify the language and country of use under “Your requirements”.',
        'fr': 'Choisissez « Fût » et cochez « Fiche de données de sécurité (FDS) ». À l’étape suivante, indiquez la ville de livraison. Dans « Vos besoins », précisez la langue de la FDS et le pays d’utilisation.',
    },
    'aw-68': {
        'en': 'If you select Bulk, enter the volume per delivery and destination on the next page. Ask whether a minimum order applies to that location.',
        'fr': 'Si vous choisissez « Vrac », indiquez le volume par livraison et la destination à l’étape suivante. Demandez si une quantité minimale s’applique.',
    },
    'ep-lithium-2': {
        'en': 'For machine bearings, check which cartridges fit your grease gun. Select Cartridge, then specify the size and quantity on the next page.',
        'fr': 'Pour graisser les roulements de vos machines, vérifiez le format de cartouche qui convient à votre pistolet à graisse. Choisissez « Cartouche », puis indiquez le format et la quantité à l’étape suivante.',
    },
}


def grade_check(lang, item):
    """Compare the same test and units, using the values printed on the two sheets."""
    check = CHECKS[item['slug']]
    peer = BY_SLUG[check['peer']]
    pair = {item['family'], peer['family']}
    same_iso_grade = pair == {'hydraulic', 'hvi'} and item['grade'] == peer['grade']
    if item == peer or (len(pair) != 1 and not same_iso_grade):
        raise ValueError(f'Incompatible comparison for {item["slug"]}')
    tests = {'KV40': KV40, 'KV100': KV100, 'VI': VI, 'HTHS': HTHS, 'PEN60': PEN60}
    test = tests[check['metric']]

    def reading(product):
        i = PROPERTIES[product['family']].index(test)
        return esc(list(metrics(product, lang))[i][2])

    heading, explanation = check[lang]
    link = f'<a data-model href="{path(lang, peer)}">{esc(short_name(peer))}</a>'
    text = esc(explanation).format(value=reading(item), peer=link, other=reading(peer))
    return f'<section class="content-section" id="grade-check"><h2>{esc(heading)}</h2><p>{text}</p></section>'


def detail(lang, item, category_path, category_name, reference_links=''):
    fr = lang == 'fr'
    key = item['family']
    grade = item['grade']
    name = item['name']
    title = name + ' | ' + family_name(lang, key)
    question = CHECKS[item['slug']][lang][0]
    grade_note = f', {grade}' if grade.startswith('ISO VG') else ''
    description = f'{name} · {family_name(lang, key)}{grade_note}. {question}'
    if search := CHECKS[item['slug']].get('search'):
        title, description = search[lang]['title'], search[lang]['description']
    heading = 'Données techniques' if fr else 'Technical data'
    source_date = item['issued'].split('-')
    month = (('janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre') if fr else
             ('January','February','March','April','May','June','July','August','September','October','November','December'))[int(source_date[1])-1]
    source = f'{esc(item["source"])}, {month} {source_date[0]}, p. 2'
    if key == 'industrial-gear':
        source += '–3'
    performance = 'Normes citées dans la fiche' if fr else 'Standards listed in the data sheet'
    caution = ('Ces valeurs typiques proviennent de l’édition citée. Avant de commander, consultez la fiche à jour et vérifiez les exigences du constructeur.' if fr else
               'These are typical values from this edition. Check the current data sheet and equipment requirements before ordering.')
    if key == 'industrial-gear':
        caution = ('Ces données datent de 2017. Avant de commander, vérifiez l’indice de viscosité et les normes dans la fiche à jour.' if fr else
                   'Historical values from 2017. Verify the viscosity index and standards against the current data sheet before ordering.')
    download = 'Télécharger le résumé DUNE (PDF)' if fr else 'Download DUNE summary (PDF)'
    more = 'Comparer les grades' if fr else 'Compare grades'
    rows = ''.join(f'<div><dt>{esc(metric)} <small>{method}</small></dt><dd>{esc(value)}</dd></div>'
                   for metric, method, value in metrics(item, lang))
    jump = 'Demander un devis' if fr else 'Request a quote'
    add = 'Ajouter au devis' if fr else 'Add to quote'
    delivery = ''
    if item['slug'] in ENQUIRY_TIPS:
        hub = '/fr/lubrifiants/' if fr else '/lubricants/'
        label = 'Renseignements à fournir pour la livraison' if fr else 'Delivery details to include'
        delivery = f'<a href="{hub}#delivery-details">{label}</a>'
    ordering = ''
    if guidance := CHECKS[item['slug']].get('ordering'):
        prompt, answer, action = guidance[lang]
        ordering = (f'<section class="content-section" id="ordering"><h2>{esc(prompt)}</h2>'
                    f'<p>{esc(answer)}</p><p><a href="#request">{esc(action)}</a></p></section>')
    evidence = ''
    if item['slug'] == 'aw-46':
        evidence = hydraulic_evidence(lang, item)
        label = 'Comparer l’AW 46 et la L-HV 46' if fr else 'Compare AW 46 and L-HV 46'
        reference_links += f'<a href="{category_path}#iso-vg-46">{label}</a>'
    body = f'''<div class="quick-quote">
<button type="button" class="button quote-add" data-quote-add="{item['slug']}" aria-pressed="false" hidden>{add}</button>
<a class="button button-dark" href="#request">{jump} ↓</a></div>
<section class="content-section product-data">
<h2>{heading}</h2>{series_links(lang, key, item)}
<dl><div><dt>{performance}</dt><dd>{esc(item["standard"])}</dd></div>{rows}</dl>
<p class="catalogue-note">Sinopec PDS · <cite>{source}</cite>. {caution}</p>{evidence}
<a class="sheet-download" href="{sheet(lang, item)}" download>{download} <span aria-hidden="true">↓</span></a>
</section>
{grade_check(lang, item)}{ordering}
<div class="resource-links"><a href="{path(lang)}#compare-{key}">{more} · {esc(SERIES[key][0])}</a><a href="{category_path}">{esc(category_name)}</a>{delivery}{reference_links}</div>'''
    return title, description, body


def quote_panel(lang, item, mail, copy):
    fr = lang == 'fr'
    title = 'Demander un devis' if fr else 'Request a quote'
    intro = ('Choisissez le format et les documents souhaités. À l’étape suivante, indiquez la quantité et le lieu de livraison.' if fr else
             'Choose your preferences, then add the quantity and destination on the enquiry form.')
    if item['slug'] in ENQUIRY_TIPS:
        intro = ENQUIRY_TIPS[item['slug']][lang]
    documents = 'Documents à demander' if fr else 'Documents to request'
    pds = 'Fiche technique (PDS)' if fr else 'Product data sheet (PDS)'
    sds = 'Fiche de données de sécurité (FDS)' if fr else 'Safety data sheet (SDS)'
    submit = 'Continuer' if fr else 'Continue to enquiry'
    note = 'Nous confirmerons le format et la disponibilité dans le devis.' if fr else 'Packaging and availability are confirmed by quotation.'
    multi = 'Demander un devis pour plusieurs produits' if fr else 'Enquire about multiple products'
    packages = [('', 'packNone')] + [(code, 'pack' + code.title()) for code in packs(item)]
    options = ''.join(f'<option value="{code}">{esc(copy[key])}</option>' for code, key in packages)
    return f'''<aside class="content-aside quote-panel" id="request" tabindex="-1"><h2>{title}</h2>
<p>{esc(intro)}</p>
<form data-quote method="get" action="{mail}">
<input type="hidden" name="item" value="{item["slug"]}">
<label>{esc(copy["packLabel"])}<select name="pack">{options}</select></label>
<fieldset><legend>{documents}</legend>
<label><input type="checkbox" name="pds" value="1">{pds}</label>
<label><input type="checkbox" name="sds" value="1">{sds}</label>
</fieldset>
<button type="submit" class="button button-dark">{submit} <span aria-hidden="true">→</span></button>
</form><a class="quote-more" data-many href="{mail}#items={item['slug']}">{multi}</a>
<p class="catalogue-note">{note}</p></aside>'''
