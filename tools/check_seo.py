#!/usr/bin/env python3
"""Check publishing invariants across the generated bilingual static site."""
from pathlib import Path
import base64
import hashlib
import json
import re
from urllib.robotparser import RobotFileParser
from urllib.parse import parse_qs, urlsplit, unquote
import xml.etree.ElementTree as ET
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://energydune.com'
ENQUIRIES = ORIGIN + '/api/enquiries'
ANALYTICS = ORIGIN + '/api/analytics'
routes = json.loads((ROOT / 'site/routes.json').read_text())
by_path = {item['path']: item for item in routes}
assert len(by_path) == len(routes), 'Duplicate canonical route'
titles = set()
descriptions = set()
grade_links = {'en': {}, 'fr': {}}
category_links = {'en': {}, 'fr': {}}
topic_links = {'en': set(), 'fr': set()}
topics = json.loads((ROOT / 'site/enquiry-topics.json').read_text())
products = json.loads((ROOT / 'site/sinopec.json').read_text())
hydraulic = {item['slug']: item for item in products if item['slug'] in ('aw-46', 'l-hv-46')}
hydraulic_sources = {}


# The loopback browser regression disables analytics. Check both published
# clients here, independently of their generated script integrity hashes.
for name, endpoint in (('app.js', ENQUIRIES), ('tracking.js', ANALYTICS)):
    script = (ROOT / name).read_text()
    assert endpoint in script and '.workers.dev' not in script, (name, 'unexpected API target')
    assert "mode: 'same-origin'" in script and "redirect: 'error'" in script, (name, 'transport policy')
assert html.parse(str(ROOT / 'site/mail.html')).xpath('//meta[@name="dune-enquiry-endpoint"]/@content') == [ENQUIRIES]


def target(path):
    return ROOT / (path.lstrip('/') + 'index.html' if path.endswith('/') else path.lstrip('/'))


def check_security(doc, path):
    # Check published bytes independently of the generator, including the custom 404.
    mail = path in ('/mail/', '/fr/mail/')
    connect = (ENQUIRIES + ' ' + ANALYTICS if mail else ANALYTICS) if path.endswith('/') or path == '/404.html' else "'none'"
    expected = ("default-src 'none'; base-uri 'none'; object-src 'none'; script-src 'self'; "
                "style-src 'self'; img-src 'self'; worker-src 'none'; form-action 'self'; "
                f"connect-src {connect}")
    head = doc.find('head')
    assert head[0].tag == 'meta' and head[0].get('charset') == 'UTF-8', path
    assert doc.xpath('//meta[@http-equiv]') == [head[1]], path
    assert head[1].get('http-equiv') == 'Content-Security-Policy' and head[1].get('content') == expected, path
    assert doc.xpath('//meta[@name="referrer"]') == [head[2]] and head[2].get('content') == 'no-referrer', path
    assert doc.xpath('//meta[@name="dune-enquiry-endpoint"]/@content') == ([ENQUIRIES] if mail else []), path
    assert not doc.xpath('//base | //object | //embed | //iframe | //style | //*[@style or @formaction]'), path
    assert not any(k.startswith('on') for el in doc.iter() for k in el.attrib), path
    assert all(action in ('/mail/', '/fr/mail/') for action in doc.xpath('//form/@action')), path
    if path.endswith('/') or path == '/404.html':
        sheets = ['styles.css', 'mail.css' if mail else 'seo.css', 'quote-list.css']
        if path in ('/', '/fr/') or '/products/sinopec/' in path:
            sheets.append('featured.css')
        if path.endswith('/guides/lubricant-selection/'):
            sheets.append('technical.css')
    else:
        sheets = ['legal.css']
    expected_links = [f'/{name}?v={hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:12]}' for name in sheets]
    assert doc.xpath('//link[@rel="stylesheet"]/@href') == expected_links, (path, 'stylesheets')
    for script in doc.xpath('//script[not(@src)]'):
        assert script.get('type') == 'application/ld+json', path
        json.loads(script.text)
    scripts = doc.xpath('//script[@src]')
    names = ['quote-state.js'] if path.endswith('/') or path == '/404.html' else []
    if mail or path in ('/', '/fr/'):
        names.append('app.js')
    if '/products/sinopec/' in path:
        names.append('catalogue.js')
    if path.endswith('/guides/lubricant-selection/'):
        names.append('equipment.js')
    if names or path in ('/privacy.html', '/privacy-fr.html'):
        names.append('tracking.js')
    assert len(scripts) == len(names), path
    for script, name in zip(scripts, names, strict=True):
        raw = (ROOT / name).read_bytes()
        version = hashlib.sha256(raw).hexdigest()[:12]
        integrity = 'sha384-' + base64.b64encode(hashlib.sha384(raw).digest()).decode('ascii')
        assert script.get('src') == f'/{name}?v={version}' and script.get('integrity') == integrity, (path, name)
        assert 'defer' in script.attrib and 'async' not in script.attrib, (path, name)


for item in routes:
    path, language = item['path'], item['language']
    doc = html.parse(str(ROOT / item['file']))
    check_security(doc, path)
    assert doc.getroot().get('lang') == language, path
    assert len(doc.xpath('//h1')) == 1, path
    assert doc.xpath('//link[@rel="canonical"]/@href') == [ORIGIN + path], path
    pairs = {node.get('hreflang'): node.get('href') for node in doc.xpath('//link[@rel="alternate"][@hreflang]')}
    assert pairs[language] == ORIGIN + path, path
    opposite = 'fr' if language == 'en' else 'en'
    assert pairs[opposite] == ORIGIN + item['alternate'], path
    assert by_path[item['alternate']]['alternate'] == path, path
    assert pairs['x-default'] == ORIGIN + (path if language == 'en' else item['alternate']), path
    title = doc.findtext('.//title')
    description = doc.xpath('//meta[@name="description"]/@content')[0]
    assert title and title not in titles, path
    assert description and description not in descriptions, path
    titles.add(title)
    descriptions.add(description)
    assert doc.xpath('//meta[@property="og:url"]/@content') == [ORIGIN + path], path
    assert not doc.xpath('//meta[@name="robots"][contains(@content,"noindex")]'), path
    graphs = [json.loads(text) for text in doc.xpath('//script[@type="application/ld+json"]/text()')]
    assert len(graphs) == 1, path
    graph = graphs[0]['@graph']
    ids = {node['@id'] for node in graph}
    assert {ORIGIN + '/#organization', ORIGIN + '/#website', ORIGIN + path + '#webpage'} <= ids, path
    page = next(node for node in graph if node.get('@id') == ORIGIN + path + '#webpage')
    assert title == item['title'] == page['name'], path
    assert description == item['description'] == page['description'], path
    for field, expected in [('title', title), ('description', description)]:
        assert doc.xpath(f'//meta[@property="og:{field}"]/@content') == [expected], path
        assert doc.xpath(f'//meta[@name="twitter:{field}"]/@content') == [expected], path
    if 'dateModified' in page:
        assert page['dateModified'] == item['lastmod'], path
    headings = [' '.join(h.text_content().split()) for h in doc.xpath('//article/section/h2')]
    assert len(headings) == len(set(headings)), (path, 'duplicate section')
    prefix = '/fr' if language == 'fr' else ''
    if path.endswith('/'):
        assert doc.xpath('//header//a[@data-quote-link]/span[@data-quote-count]'), path
        assert doc.xpath('//head/script[@data-quote-ids and @defer and starts-with(@src,"/quote-state.js?v=")]'), path
        assert bool(doc.xpath('//a[@data-quote-float]')) == (path != prefix + '/mail/'), path
    pillar = '/fr/lubrifiants/' if prefix else '/lubricants/'
    industrial = prefix + ('/products/lubrifiants-industriels/' if prefix else '/products/industrial-lubricants/')
    guide = prefix + '/guides/lubricant-selection/'
    for text in doc.xpath('//body//text()[contains(., "info@energydune.com")]'):
        assert text.getparent().get('href') == 'mailto:info@energydune.com', path
    if path.endswith('/') and path != prefix + '/mail/':
        main_links = [prefix + '/products/', pillar, guide, prefix + '/about/']
        for menu in ['desktop-nav', 'mobile-nav']:
            assert doc.xpath('//nav[@class=$menu]/a/@href', menu=menu)[:4] == main_links, path
        assert doc.xpath('//header//a[@class="header-contact"]/@href') == [prefix + '/mail/'], path
        assert doc.xpath('//header//button[@aria-controls="mobile-nav" and @data-close]'), path
    if path == prefix + '/':
        assert doc.xpath('//*[@class="hero-actions"]/a[@data-quote-link]'), path
        assert doc.xpath('//*[@id="mobile-nav"]/a[@data-quote-link]'), path
        assert doc.xpath('//a[@href=$href]', href=prefix + '/products/#by-grade'), path
    if doc.xpath('//*[@id="by-grade"]'):
        hub = path == prefix + '/products/'
        index = grade_links[language] if hub else category_links[language]
        for link in doc.xpath('//*[@class="grade-links"]/a'):
            target_url = urlsplit(link.get('href'))
            query = parse_qs(target_url.query)
            assert target_url.path == prefix + '/mail/' and not target_url.netloc, path
            assert set(query) == {'category', 'preset'}, path
            category, preset = query['category'][0], query['preset'][0]
            assert preset not in index and link.text in link.get('aria-label', ''), (path, preset)
            index[preset] = (category, link.text)
            if not hub:
                assert page['mainEntity']['url'] == ORIGIN + prefix + '/mail/?category=' + category, path
                assert doc.xpath('//*[@id="by-grade"]//a[@href=$url]', url=target_url.path + '?category=' + category + '&brand=SINOPEC'), path
    brand_root = prefix + '/products/sinopec/'
    if path == prefix + '/products/':
        expected_grades = {p for p in by_path if p.startswith(brand_root) and p != brand_root}
        targets = doc.xpath('//*[@id="technical-summaries"]//a/@href')
        assert len(targets) == len(expected_grades) and set(targets) == expected_grades, path
    if path == industrial:
        targets = doc.xpath('//*[@id="iso-vg-46"]//a/@href')
        assert {brand_root + 'aw-46/', brand_root + 'l-hv-46/', prefix + '/mail/#items=aw-46%2Cl-hv-46'} <= set(targets), path
        block, = doc.xpath('//*[@id="iso-vg-46"]')
        sources = block.xpath('.//a[@hreflang="en"]')
        assert len(sources) == 2 and page['citation'] == [a.get('href') for a in sources], path
        rows = block.xpath('.//table[@aria-labelledby="hydraulic-grades"]/tbody/tr')
        assert len(rows) == 4 and len(set(page['citation'])) == 2, path
        for column, slug in enumerate(('aw-46', 'l-hv-46')):
            oil = hydraulic[slug]
            source = sources[column]
            href = urlsplit(source.get('href'))
            assert (href.scheme, href.hostname, href.fragment) == ('https', 'buysinopec.ca', 'page=2'), path
            assert href.path.endswith('.pdf') and oil['issued'] in source.text, path
            assert hydraulic_sources.setdefault(slug, source.get('href')) == source.get('href'), path
            values = [v.replace('.', ',') if language == 'fr' else v for v in oil['values'][:3]]
            expected = [oil['standard'], values[0] + ' cSt', values[1] + ' cSt', values[2]]
            assert [row.findall('td')[column].xpath('text()') for row in rows] == [[v] for v in expected], path
    if path == brand_root + 'aw-46/':
        source, = doc.xpath('//section[contains(@class,"product-data")]//a[@hreflang="en"]/@href')
        assert source == page['citation']['url'] == page['mainEntity']['isBasedOn'], path
        assert hydraulic_sources.setdefault('aw-46', source) == source, path
        assert doc.xpath('//section[contains(@class,"product-data")]//a[@href="#request"]'), path
        assert doc.xpath('//*[@id="request"]//input[@name="pds" and @type="checkbox"]'), path
    if path == pillar:
        for anchor in ('procurement', 'delivery-details'):
            assert prefix + '/mail/' in doc.xpath('//*[@id=$anchor]//a/@href', anchor=anchor), path
    if path in (guide, industrial):
        assert pillar + '#delivery-details' in doc.xpath('//article//a/@href'), path
    if path == guide:
        assert industrial + '#hydraulic-enquiry' in doc.xpath('//article//a/@href'), path
        assert {pillar + '#equipment', industrial + '#iso-vg-46'} <= set(doc.xpath('//article/section[1]//a/@href')), path
    for link in doc.xpath('//article//a[contains(@href, "topic=")]'):
        url = urlsplit(link.get('href'))
        query = parse_qs(url.query, strict_parsing=True)
        key, = query['topic']
        assert not url.netloc and url.path == prefix + '/mail/', path
        assert query == {'category': [topics[key]['category']], 'topic': [key]}, path
        assert link.text == topics[key][language]['label'] and key not in topic_links[language], path
        topic_links[language].add(key)
    if path in (pillar, industrial):
        section = 'delivery-details' if path == pillar else 'iso-vg-46'
        ids = 'aw-46,ep-lithium-2' if path == pillar else 'aw-46,l-hv-46'
        pairs = doc.xpath('//*[@id=$anchor]//a[@data-quote-link and @data-quote-include=$ids]', anchor=section, ids=ids)
        assert len(pairs) == 1 and unquote(pairs[0].get('href')) == prefix + '/mail/#items=' + ids, path
    if path in (brand_root, pillar):
        assert industrial + '#iso-vg-46' in doc.xpath('//article//a/@href'), path
    if path in (guide, pillar, industrial):
        links = set(doc.xpath('//article/section[@class="content-section"]//a/@href'))
        assert {guide: {pillar, industrial}, pillar: {industrial, guide}, industrial: {pillar}}[path] <= links, path
    if path in (guide, pillar):
        author = page['mainEntity'] if path == guide else page
        assert author['citation'] == doc.xpath('//ul[@class="source-list"]/li/a/@href'), path
        if path == guide:
            assert author['datePublished'] <= author['dateModified'] == item['lastmod'], path
            assert len(doc.xpath('//article/section[1]//table/tbody/tr')) == 5, path
            assert len(doc.xpath('//table/tbody/tr/td/span[@class="grade-label"]')) == 10, path
    organization = next(node for node in graph if node.get('@type') == 'Organization')
    assert organization['email'] == 'info@energydune.com', path
    assert organization['address']['postalCode'] == 'L3R 1S2' and 'telephone' not in organization
    assert {x['name'] for x in organization['areaServed']} == {'Canada', 'United States'}
    assert not {'telephone', 'aggregateRating', 'review', 'sameAs'} & organization.keys(), path
    def walk(value):
        if isinstance(value, dict):
            assert not {'aggregateRating', 'review', 'price', 'priceCurrency', 'offers'} & value.keys(), path
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(graph)
    for url in doc.xpath('//*[@href]/@href | //*[@src]/@src'):
        parts = urlsplit(url)
        if parts.scheme or parts.netloc or not parts.path.startswith('/'):
            continue
        # Quote state must not produce an indexable query permutation.
        assert not {'items', 'quote'} & parse_qs(parts.query, keep_blank_values=True).keys(), (path, url)
        dest = target(unquote(parts.path))
        assert dest.exists(), (path, url)
        if parts.fragment and dest.suffix == '.html':
            if parts.fragment.startswith('items='):
                assert parts.path == prefix + '/mail/'
                ids = parse_qs(parts.fragment, strict_parsing=True)['items']
                assert len(ids) == 1 and ids[0] and set(ids[0].split(',')) <= set(doc.xpath('//script/@data-quote-ids')[0].split(',')), url
                continue
            linked = html.parse(str(dest))
            assert linked.xpath('//*[@id=$identifier]', identifier=unquote(parts.fragment)), (path, url)

choices = json.loads((ROOT / 'site/enquiry-grades.json').read_text())
assert topic_links['en'] == topic_links['fr'] == set(topics), topic_links
assert len(grade_links['en']) == sum(len(g['grades']) for g in choices.values())
assert grade_links['en'] == grade_links['fr'] and category_links == grade_links
# A usable catalogue needs one canonical pair, linked files, a matching reference,
# and a native GET using only public choices before the customer fills in the form.
assert products and len({p['slug'] for p in products}) == len(products)
for lang in ('en', 'fr'):
    prefix = '/fr' if lang == 'fr' else ''
    base = prefix + '/products/sinopec/'
    catalogue = html.parse(str(target(base)))
    assert catalogue.xpath('//script/@data-quote-ids') == [','.join(p['slug'] for p in products)]
    links = catalogue.xpath('//a[@data-keywords]/@href')
    assert links == [base + p['slug'] + '/' for p in products]
    guide = html.parse(str(target(prefix + '/guides/lubricant-selection/')))
    guide_path = prefix + '/guides/lubricant-selection/'
    assert len(guide.xpath('//*[@data-machine]')) == 6
    assert len(guide.xpath('//*[@id="technical-library"]//details')) == 6
    library_links = set(guide.xpath('//*[@id="technical-library"]//a[starts-with(@href, "/")]/@href'))
    comparison_page = '/fr/products/lubrifiants-industriels/' if prefix else '/products/industrial-lubricants/'
    assert library_links == set(links) | {base + '#compare-' + p['family'] for p in products} | {comparison_page + '#iso-vg-46'}
    specs = set(guide.xpath('//select[@id="specification"]/option/@value')) - {'', 'other'}
    assert specs == {p['family'] for p in products}
    components = {el.get('value'): el.get('data-specs').split()
                  for el in guide.xpath('//select[@id="component"]/option[@data-specs]')}
    assert {key for choices in components.values() for key in choices} == specs
    assert {key for row in guide.xpath('//*[@data-machine]/@data-parts') for key in row.split()} == components.keys()
    for href in guide.xpath('//main//a[starts-with(@href, "#")]/@href'):
        assert len(guide.xpath('//*[@id=$id]', id=href[1:])) == 1, (lang, href)
    for entry in (prefix + '/', base, prefix + ('/lubrifiants/' if prefix else '/lubricants/'), *links):
        assert html.parse(str(target(entry))).xpath('//a[@href=$href]', href=guide_path + '#equipment'), entry
    cards = guide.xpath('//template[@id="hub-products"]/article')
    for row, product, url in zip(cards, products, links, strict=True):
        slug = product['slug']
        assert row.get('data-result') == slug and row.get('data-grade') == product['grade']
        assert row.get('data-family') == product['family'] and product['standard'] in row.text_content()
        assert row.xpath('.//a[@data-detail]/@href') == [url]
        assert row.xpath('.//a[@download]/@href') == [f'/documents/sinopec/{slug}-{lang}.pdf']
        assert row.xpath('.//a[@data-compare]/@href') == [base + '#compare-' + product['family']]
        assert row.xpath('.//button[@data-pick=$slug and @data-add=$slug]', slug=slug)
    shortcuts = guide.xpath('//*[@id="quote-by-grade"]//li[@data-grade-route]')
    assert [row.get('data-grade-route') for row in shortcuts] == ['aw-46', 'tulux-t700-15w-40', 'ep-lithium-2', 'to-4-30']
    for row in shortcuts:
        slug = row.get('data-grade-route')
        assert row.xpath('.//h3/a/@href') == [base + slug + '/']
        assert row.xpath('.//a[@download]/@href') == [f'/documents/sinopec/{slug}-{lang}.pdf']
        assert row.xpath('.//a[@data-quote-link and @data-quote-include=$slug]/@href', slug=slug) == [prefix + '/mail/#items=' + slug]
    examples = guide.xpath('//*[@id="grade-examples"]//a/@href')
    comparisons = {base + '#compare-' + product['family'] for product in products}
    assert sorted(examples) == sorted([*links, *comparisons]), lang
    fleet, = guide.xpath('//section[@id="fleet-oil"]')
    grades = 'tulux-t700-15w-40,tulux-t700-10w-30'
    assert fleet.xpath('.//a[@href=$href]', href=base + 'tulux-t700-15w-40/'), lang
    assert fleet.xpath('.//a[@href=$href]', href=base + '#compare-diesel'), lang
    bundle, = fleet.xpath('.//a[@data-quote-link and @data-quote-include=$grades]', grades=grades)
    assert unquote(bundle.get('href')) == prefix + '/mail/#items=' + grades, lang
    questions = set()
    assert catalogue.xpath('//button/@data-pick') == [p['slug'] for p in products]
    assert catalogue.xpath('//a[@data-review]/@href') == [prefix + '/mail/']
    mail_doc = html.parse(str(target(prefix + '/mail/')))
    assert mail_doc.xpath('//form[@id="inquiry-form"]//*[@data-quote-list]//select[@data-add-product]')
    assert mail_doc.xpath('//template[@id="quote-line"]//input[@data-amount and @required]')
    assert all(p in by_path for p in [base, *links])
    for entry in ('/', '/products/', '/fr/lubrifiants/' if prefix else '/lubricants/'):
        start = entry if entry.startswith('/fr/') else prefix + entry
        assert html.parse(str(target(start))).xpath('//a[@href=$url]', url=base), start
    for product, path in zip(products, links, strict=True):
        detail = html.parse(str(target(path)))
        assert detail.findtext('.//h1') == product['name']
        if product['slug'] == 'tulux-t700-15w-40':
            assert detail.xpath('//a[@href=$href]', href=prefix + '/guides/lubricant-selection/#fleet-oil'), path
            assert 'TULUX T700 15W-40' in detail.findtext('.//title')
            assert 'ACEA E11' in detail.xpath('//meta[@name="description"]/@content')[0]
        question, = detail.xpath('//*[@id="grade-check"]/h2/text()')
        assert question.strip() and question not in questions, path
        questions.add(question)
        peer, = detail.xpath('//*[@id="grade-check"]/p/a[@data-model]/@href')
        assert peer in links and peer != path, path
        assert detail.xpath('//button/@data-quote-add') == [product['slug']], path
        assert detail.xpath('//*[@aria-current="page" and @href=$url]/text()', url=path) == [product['grade']]
        assert product['grade'] in choices[product['family']]['grades']
        assert detail.xpath('//*[@id="request"]') and detail.xpath('//a[@href="#request"]')
        sheet = '/documents/sinopec/' + product['slug'] + '-' + lang + '.pdf'
        assert detail.xpath('//a[@download]/@href') == [sheet] and target(sheet).read_bytes().startswith(b'%PDF-')
        fields = detail.xpath('//form[@data-quote and @method="get" and @action=$mail]', mail=prefix + '/mail/')
        assert len(fields) == 1
        assert fields[0].xpath('.//*[@name="item"]/@value') == [product['slug']]
        assert detail.xpath('//a[@data-many]/@href') == [prefix + '/mail/#items=' + product['slug']]
        assert set(fields[0].xpath('.//input/@name | .//select/@name')) == {'item', 'pack', 'pds', 'sds'}
        packs = ['cartridge'] if product['family'] == 'grease' else ['tote', 'bulk']
        assert fields[0].xpath('.//select[@name="pack"]/option/@value') == ['', 'pail', 'drum', *packs]
        comparison = catalogue.xpath('//details[@id=$id]', id='compare-' + product['family'])[0]
        column = comparison.xpath('.//thead//a/@href').index(path)
        assert comparison.xpath('.//tbody//a[@download]/@href')[column] == sheet
        compared = [row.xpath('td/text()')[column].replace(',', '.') for row in comparison.xpath('.//tbody/tr')[:-1]]
        assert compared == product['values'], path
        assert detail.xpath('//dl/div/dd/text()')[0] == product['standard']
        values = detail.xpath('//dl/div/dd/text()')[1:]
        assert [v.split()[0].replace(',', '.') for v in values] == product['values'], path
        assert ORIGIN + path in (ROOT / 'llms.txt').read_text()

namespace = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
entries = ET.parse(ROOT / 'sitemap.xml').findall('s:url', namespace)
listed = [node.findtext('s:loc', namespaces=namespace) for node in entries]
for url, entry in zip(listed, entries):
    assert entry.findtext('s:lastmod', namespaces=namespace) == by_path[urlsplit(url).path]['lastmod'], url
assert set(listed) == {ORIGIN + path for path in by_path} and len(listed) == len(routes)
missing = html.parse(str(ROOT / '404.html'))
check_security(missing, '/404.html')
assert missing.xpath('//meta[@name="robots"][contains(@content,"noindex")]')
assert ORIGIN + '/sitemap.xml' in (ROOT / 'robots.txt').read_text()
assert 'OAI-SearchBot' in (ROOT / 'robots.txt').read_text()
assert '/fr/' in (ROOT / 'llms.txt').read_text()
print(f'Passed: {len(routes)} static documents, reciprocal languages, schemas, sitemap and internal targets.')

# Packaging art must match the linked grade, including previews shared outside the site.
photos = json.loads((ROOT / 'docs/product-images.json').read_text())
assert set(photos) == {item['slug'] for item in json.loads((ROOT / 'site/sinopec.json').read_text())}
for slug, photo in photos.items():
    filename = 'assets/sinopec/' + slug + '.jpg'
    assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == photo['sha256']
    for language in ('', '/fr'):
        item = html.parse(str(target(language + '/products/sinopec/' + slug + '/')))
        assert item.xpath('//img[@src=$image and @width and @height and @alt]', image='/' + filename)
        assert item.xpath('//meta[@property="og:image"]/@content') == [ORIGIN + '/' + filename]
for language in ('', '/fr'):
    homepage = html.parse(str(target(language + '/')))
    assert homepage.xpath('//*[@class="contact-address" and contains(.,"7130 Warden Ave")]')
    assert len(homepage.xpath('//*[@data-feature-pick]')) == 3
    assert len(html.parse(str(target(language + '/products/sinopec/'))).xpath('//img[starts-with(@src,"/assets/sinopec/")]')) == len(photos)
    assert html.parse(str(target('/privacy-fr.html' if language else '/privacy.html'))).xpath('//*[@data-stats-opt-out]')
print(f'Verified packaging and previews for {len(photos)} grades in each language.')


# Check what is actually published, independently of the feed builder.
training = {'GPTBot', 'ClaudeBot', 'CCBot', 'meta-externalagent', 'Applebot-Extended', 'Google-Extended'}
discovery = {'Googlebot', 'Bingbot', 'OAI-SearchBot', 'ChatGPT-User', 'Claude-SearchBot', 'Claude-User',
             'PerplexityBot', 'Perplexity-User', 'Meta-WebIndexer', 'Applebot', 'facebookexternalhit'}
robots = (ROOT / 'robots.txt').read_text()
policy = RobotFileParser()
policy.parse(robots.splitlines())
feeds = {'/llms.txt', '/llms-full.txt', '/products.json', '/faq.json', '/company.json'}
for agent in training | discovery | {'*'}:
    assert 'User-agent: ' + agent in robots.splitlines(), agent
    for path in set(by_path) | feeds | {'/sitemap.xml'}:
        assert policy.can_fetch(agent, ORIGIN + path), (agent, path)
    for url in (ENQUIRIES, ANALYTICS):
        assert not policy.can_fetch(agent, url), (agent, url)
    for media in ('/assets/sinopec/aw-46.jpg', '/documents/sinopec/aw-46-en.pdf', '/assets/dune-logo.svg'):
        assert policy.can_fetch(agent, ORIGIN + media) == (agent not in training), (agent, media)

index = (ROOT / 'llms.txt').read_text()
full = (ROOT / 'llms-full.txt').read_text()
terms = {'en': '/terms.html', 'fr': '/terms-fr.html'}
for lang, path in terms.items():
    doc = html.parse(str(target(path)))
    assert len(doc.xpath('//h2[@id="ai-use"]')) == 1
    assert feeds <= set(doc.xpath('//article//a/@href'))
    assert by_path[path]['lastmod'] and ORIGIN + path + '#ai-use' in index
    assert ORIGIN + path + '#ai-use' in full
for path in feeds - {'/llms.txt'}:
    assert ORIGIN + path in index
    text = target(path).read_text()
    assert not re.search(r'[$€£¥]|\b(?:price|prix|priceCurrency|offers|USD|CAD)\b|/api/|/assets/|/documents/', text, re.I), path
    assert '@' not in text.replace('info@energydune.com', ''), path
    if path.endswith('.json'):
        data = json.loads(text)
        assert data['languages'] == ['en', 'fr']
        assert data['terms'] == {k: ORIGIN + v + '#ai-use' for k, v in terms.items()}
        assert all(data['ai_use'][lang] in full for lang in terms)
    for link in re.findall(r'https?://[^\s")]+', text):
        parsed = urlsplit(link)
        assert link.startswith(ORIGIN + '/') and parsed.path in by_path and not parsed.query, link
        if parsed.fragment:
            assert html.parse(str(target(parsed.path))).xpath('//*[@id=$value]', value=parsed.fragment), link
products = json.loads(target('/products.json').read_text())['products']
assert len(products) == len(photos) and {p['slug'] for p in products} == set(photos)
for product in products:
    assert product['compare_with'] in photos and product['compare_with'] != product['slug']
    for lang, prefix in [('en', ''), ('fr', '/fr')]:
        url = ORIGIN + prefix + '/products/sinopec/' + product['slug'] + '/'
        assert product[lang]['url'] == url and url in full
questions = json.loads(target('/faq.json').read_text())['questions']
assert questions
for pair in questions:
    for lang in terms:
        row = pair[lang]
        path = urlsplit(row['url']).path
        assert by_path[path]['language'] == lang
        content = html.parse(str(target(path))).getroot().text_content()
        for key in ('question', 'answer'):
            assert row[key] in content and row[key] in full, (path, key)
print(f'Verified crawler policy, bilingual terms, {len(feeds)} discovery resources and {len(questions)} FAQ pairs.')

# Buyer prompts stay visible and citable on the actual landing pages, even without JS.
for lang, prefix in [('en', ''), ('fr', '/fr')]:
    pillar = '/fr/lubrifiants/' if prefix else '/lubricants/'
    industrial = '/fr/products/lubrifiants-industriels/' if prefix else '/products/industrial-lubricants/'
    aw = prefix + '/products/sinopec/aw-46/'
    t700 = prefix + '/products/sinopec/tulux-t700-15w-40/'
    for path, fragment, links in [
        (pillar, 'procurement', {industrial + '#procurement', t700 + '#ordering', '#delivery-details'}),
        (industrial, 'procurement', {'#iso-vg-46', '#hydraulic-enquiry', aw + '#ordering'}),
        (aw, 'ordering', {'#request'}), (t700, 'ordering', {'#request'}),
    ]:
        doc = html.parse(str(target(path)))
        section, = doc.xpath('//main//article/section[@id=$anchor]', anchor=fragment)
        assert links <= set(section.xpath('.//a/@href')), path
        item, = [row[lang] for row in questions if row[lang]['url'] == ORIGIN + path + '#' + fragment]
        assert item['question'] == section.findtext('h2') and item['answer'] == section.findtext('p'), path
print('Verified bilingual buyer answers, source anchors and next steps on 8 landing pages.')
