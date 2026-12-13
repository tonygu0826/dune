#!/usr/bin/env python3
"""Check publishing invariants across the generated bilingual static site."""
from pathlib import Path
import json
from urllib.parse import parse_qs, urlsplit, unquote
import xml.etree.ElementTree as ET
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://energydune.com'
routes = json.loads((ROOT / 'site/routes.json').read_text())
by_path = {item['path']: item for item in routes}
assert len(by_path) == len(routes), 'Duplicate canonical route'
titles = set()
descriptions = set()
grade_links = {'en': {}, 'fr': {}}
category_links = {'en': {}, 'fr': {}}


def target(path):
    return ROOT / (path.lstrip('/') + 'index.html' if path.endswith('/') else path.lstrip('/'))


for item in routes:
    path, language = item['path'], item['language']
    doc = html.parse(str(ROOT / item['file']))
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
    pillar = '/fr/lubrifiants/' if prefix else '/lubricants/'
    industrial = prefix + ('/products/lubrifiants-industriels/' if prefix else '/products/industrial-lubricants/')
    guide = prefix + '/guides/lubricant-selection/'
    if path == prefix + '/':
        assert doc.xpath('//a[@href=$href]', href=prefix + '/products/#by-grade'), path
        for menu in ['desktop-nav', 'mobile-nav']:
            assert doc.xpath('//nav[@class=$menu]/a[@href=$dest]', menu=menu, dest=pillar), path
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
    assert not {'address', 'telephone', 'aggregateRating', 'review', 'sameAs'} & organization.keys(), path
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
        dest = target(unquote(parts.path))
        assert dest.exists(), (path, url)
        if parts.fragment and dest.suffix == '.html':
            linked = html.parse(str(dest))
            assert linked.xpath('//*[@id=$identifier]', identifier=unquote(parts.fragment)), (path, url)

choices = json.loads((ROOT / 'site/enquiry-grades.json').read_text())
assert len(grade_links['en']) == sum(len(g['grades']) for g in choices.values())
assert grade_links['en'] == grade_links['fr'] and category_links == grade_links
namespace = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
entries = ET.parse(ROOT / 'sitemap.xml').findall('s:url', namespace)
listed = [node.findtext('s:loc', namespaces=namespace) for node in entries]
for url, entry in zip(listed, entries):
    assert entry.findtext('s:lastmod', namespaces=namespace) == by_path[urlsplit(url).path]['lastmod'], url
assert set(listed) == {ORIGIN + path for path in by_path} and len(listed) == len(routes)
missing = html.parse(str(ROOT / '404.html'))
assert missing.xpath('//meta[@name="robots"][contains(@content,"noindex")]')
assert ORIGIN + '/sitemap.xml' in (ROOT / 'robots.txt').read_text()
assert 'OAI-SearchBot' in (ROOT / 'robots.txt').read_text()
assert '/fr/' in (ROOT / 'llms.txt').read_text()
print(f'Passed: {len(routes)} static documents, reciprocal languages, schemas, sitemap and internal targets.')
