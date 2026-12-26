import unittest
from audit import _page
from optimizations import verify


class OptimizationTests(unittest.TestCase):
    def test_current_html_confirms_copy_not_a_ranking_gain(self):
        url = 'https://energydune.com/about/'
        records = [{'id': 'about-snippets', 'title': 'Company search descriptions', 'targets': [{'url': url, 'language': 'en', 'description': 'Factual company description.'}]}]
        page = {'url': url, 'status': 200, 'lang': 'en', 'canonical': url, 'description': 'Factual company description.',
                'description_variants': {channel: ['Factual company description.'] for channel in ('meta', 'og', 'twitter', 'schema')}}
        results = verify({'pages': [page]}, records)
        self.assertEqual(results[0]['status'], 'passed')
        self.assertEqual(results[0]['ranking_effect'], 'not_measured')
        self.assertEqual(results[0]['ai_citation_effect'], 'not_measured')
        page['description_variants']['og'] = ['Outdated social description.']
        self.assertEqual(verify({'pages': [page]}, records)[0]['status'], 'failed')
        page['description_variants']['og'] = ['Factual company description.']
        page['description'] = 'Unexpected revision.'
        self.assertEqual(verify({'pages': [page]}, records)[0]['status'], 'failed')
        page['status'] = 503
        self.assertEqual(verify({'pages': [page]}, records)[0]['status'], 'unknown')

    def test_revised_snippet_keeps_historical_links_and_language(self):
        url = 'https://energydune.com/lubricants/'
        link = 'https://energydune.com/mail/'
        old = dict(url=url, language='en', title='Old', description='Old', required_links=[link])
        new = dict(url=url, language='en', title='New', description='New')
        records = [{'id': 'old', 'title': 'One', 'targets': [old]},
                   {'id': 'new', 'title': 'Two', 'targets': [new], 'revises_snippets': True}]
        page = dict(url=url, lang='en', status=200, title='New', description='New', canonical=url,
                    description_variants={k: ['New'] for k in ('meta', 'og', 'twitter', 'schema')})
        self.assertEqual(verify({'pages': [page]}, records)[0]['status'], 'failed')
        page['links'] = [link]
        self.assertTrue(all(r['status'] == 'passed' for r in verify({'pages': [page]}, records)))
        self.assertEqual(old['description'], 'Old')
        page['lang'] = 'fr'
        self.assertEqual(verify({'pages': [page]}, records)[0]['status'], 'failed')

    def test_missing_coverage_never_passes(self):
        records = [{'id': 'test', 'title': 'Test', 'targets': []}]
        self.assertEqual(verify({'pages': []}, records)[0]['status'], 'unknown')

    def test_optional_checks_use_parsed_html_and_canonical_link_targets(self):
        url = 'https://energydune.com/fr/lubrifiants/'
        guide = 'https://energydune.com/fr/guides/lubricant-selection/'
        products = 'https://energydune.com/fr/products/'
        target = {'url': url, 'language': 'fr', 'description': 'Présentation',
                  'title': 'Lubrifiants | DUNE', 'h1': 'Lubrifiants', 'required_links': [guide, products]}
        records = [{'id': 'fr', 'title': 'French page', 'targets': [target]}]
        body = f'''<html lang="fr"><head><title>Lubrifiants | DUNE</title>
            <link rel="canonical" href="{url}"><meta name="description" content="Présentation">
            <meta property="og:description" content="Présentation">
            <meta name="twitter:description" content="Présentation">
            <script type="application/ld+json">{{"@id":"{url}#webpage","@type":"WebPage","description":"Présentation"}}</script>
            </head><body><h1>Lubrifiants</h1><a href="../guides/lubricant-selection/#grades">Guide</a>
            <a href="/fr/products/">Produits</a></body></html>'''
        page = _page({'url': url, 'status': 200, 'headers': {'content-type': 'text/html'}, 'body': body})

        def check(**changes):
            return verify({'pages': [{**page, **changes}]}, records)[0]['checks'][0]

        self.assertEqual(check()['status'], 'passed')
        self.assertEqual(check(links=[guide, products])['status'], 'passed')
        for changes in ({'title': 'Old'}, {'h1': []}, {'h1': ['Other']}, {'h1': ['Lubrifiants'] * 2},
                        {'links': []}, {'links': [products, 'https://example.org/fr/guides/lubricant-selection/']}):
            with self.subTest(changes=changes):
                self.assertEqual(check(**changes)['status'], 'failed')
        self.assertIn(guide, check(links=[products])['reason'])
        self.assertEqual(check(issues=[{'code': 'html-parse'}], links=[])['status'], 'unknown')


if __name__ == '__main__':
    unittest.main()
