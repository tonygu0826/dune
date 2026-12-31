"""Static DUNE knowledge feeds from the same approved text as the bilingual site."""
from __future__ import annotations

from itertools import groupby
import json
from pathlib import Path

import catalogue
import technical_hub as hub

SITE = Path(__file__).resolve().parents[1] / 'site'
LANGUAGES = ('en', 'fr')
AI_USE = {
    'en': (
        'Under the linked terms, DUNE permits crawling, search, retrieval, quotation and AI model '
        'training for original public text and published company and product information it has '
        'the right to license. Direct quotations require attribution to DUNE and a link to the '
        'original page. This permission excludes third-party materials, including supplier '
        'documents and data tables, as well as trademarks, logos, images and private data.'
    ),
    'fr': (
        'Dans les limites prévues aux conditions d’utilisation, DUNE autorise l’exploration, la recherche, '
        'la récupération, la citation et l’entraînement de modèles d’IA pour les textes publics '
        'originaux et les renseignements publiés sur l’entreprise et les produits que DUNE a le '
        'droit de concéder sous licence. Toute citation directe doit mentionner DUNE et inclure '
        'un lien vers la page d’origine. Les contenus de tiers, dont les documents et tableaux '
        'de données des fournisseurs, ainsi que les marques, logos, images et données privées '
        'sont exclus de cette autorisation.'
    ),
}
SELECTION_NOTE = {
    'en': (
        'Compare grades against the equipment manual. A comparison does not establish '
        'interchangeability or manufacturer approval. DUNE confirms availability by quotation.'
    ),
    'fr': (
        'Vérifiez les grades prescrits dans le manuel de votre équipement. Une comparaison ne garantit '
        'ni l’interchangeabilité des produits ni leur homologation par le fabricant. DUNE confirme la disponibilité dans le devis.'
    ),
}


def _read(name):
    return json.loads((SITE / name).read_text(encoding='utf-8'))


def _company(config):
    # Explicit allowlist. Configuration also holds non-editorial deployment fields.
    copy = _read('ui-copy.json')
    company = {
        'name': config['name'], 'legal_name': config['legal_name'],
        'email': config['email'], 'address': config['business_address'],
        'markets': config['target_enquiry_markets'],
    }
    for lang in LANGUAGES:
        base = config['origin'] + ('/fr' if lang == 'fr' else '')
        company[lang] = {
            'url': base + '/about/',
            'description': copy[lang]['aboutLead'],
            'home_url': base + '/',
            'guide_url': base + '/guides/lubricant-selection/',
            'catalogue_url': config['origin'] + catalogue.path(lang),
            'enquiry_url': base + '/mail/',
        }
    return company


def _products(origin):
    # Reuse DUNE selection guidance, excluding supplier documents and test tables.
    products = []
    for item in catalogue.ITEMS:
        key = item['family']
        peer = catalogue.CHECKS[item['slug']]['peer']
        if peer not in catalogue.BY_SLUG or peer == item['slug']:
            raise ValueError(f"Invalid comparison for {item['slug']}")
        product = {
            'slug': item['slug'], 'name': item['name'], 'grade': item['grade'],
            'series': catalogue.series_title(key), 'compare_with': peer,
        }
        for lang in LANGUAGES:
            product[lang] = {
                'url': origin + catalogue.path(lang, item),
                'description': item[lang],
                'category': catalogue.family_name(lang, key),
                'comparison_url': origin + catalogue.path(lang) + '#compare-' + key,
                'selection': catalogue.SERIES[key][5 if lang == 'fr' else 4],
            }
        products.append(product)
    return products


def _questions(origin):
    sections = {'pillar': '/', 'guide': '/guides/', 'product_category': '/products/'}
    questions = []
    for page in [_read('pillar.json'), *_read('content.json')['pages']]:
        section = sections[page['type']]
        if 'procurement' in page['en']:
            questions.append({lang: {
                'url': origin + ('/fr' if lang == 'fr' else '') + section + page['slugs'][lang] + '/#procurement',
                'topic': page[lang]['title'], **page[lang]['procurement'],
            } for lang in LANGUAGES})
        for pair in zip(page['en']['faqs'], page['fr']['faqs'], strict=True):
            entry = {}
            for lang, faq in zip(LANGUAGES, pair, strict=True):
                base = origin + ('/fr' if lang == 'fr' else '')
                entry[lang] = {
                    'url': base + section + page['slugs'][lang] + '/',
                    'topic': page[lang]['title'],
                    'question': faq['question'], 'answer': faq['answer'],
                }
            questions.append(entry)
    for item in catalogue.ITEMS:
        if guidance := catalogue.CHECKS[item['slug']].get('ordering'):
            questions.append({lang: {
                'url': origin + catalogue.path(lang, item) + '#ordering', 'topic': item['name'],
                'question': guidance[lang][0], 'answer': guidance[lang][1],
            } for lang in LANGUAGES})
    questions.append({lang: {
        'url': origin + hub.path(lang) + '#quote-by-grade',
        'topic': 'Demande de devis' if lang == 'fr' else 'Requesting a quote',
        **hub.BUYER[lang],
    } for lang in LANGUAGES})
    for topic in hub.TOPICS:
        questions.append({lang: {
            'url': origin + hub.path(lang) + '#' + topic['id'],
            'topic': topic[lang]['title'], 'question': topic[lang]['question'],
            'answer': topic[lang]['answer'],
        } for lang in LANGUAGES})
    return questions


def _full_text(meta, company, products, questions):
    lines = [f"# {meta['publisher']}"]
    for lang in LANGUAGES:
        fr = lang == 'fr'
        info = company[lang]
        terms = 'Conditions d’utilisation de l’IA' if fr else 'AI terms of use'
        about = 'À propos de DUNE' if fr else 'About DUNE'
        home = 'Accueil' if fr else 'Home'
        guide = 'Guide de sélection' if fr else 'Selection guide'
        enquiry = 'Demander un devis' if fr else 'Request a quote'
        lines.extend([
            '', '## Français' if fr else '## English', '',
            f"[{terms}]({meta['terms'][lang]})", '', meta['ai_use'][lang], '',
            f"### [{about}]({info['url']})", '', info['description'], '',
            f"{company['legal_name']} · {company['address']} · {company['email']}", '',
            'DUNE répond aux demandes de clients au Canada et aux États-Unis.' if fr
            else 'DUNE accepts enquiries from Canada and the United States.', '',
            f"[{home}]({info['home_url']}) · [{guide}]({info['guide_url']}) · [{enquiry}]({info['enquiry_url']})", '',
            f"### [{catalogue.label(lang)}]({info['catalogue_url']})", '', SELECTION_NOTE[lang],
        ])
        for series, group in groupby(products, key=lambda item: item['series']):
            items = list(group)
            first = items[0][lang]
            lines.extend([
                '', f"#### [{series} · {first['category']}]({first['comparison_url']})",
                '', first['selection'], '',
            ])
            for product in items:
                local = product[lang]
                lines.append(f"- [{product['name']}]({local['url']}) · {product['grade']}. {local['description']}")
        lines.extend(['', '### Questions fréquentes (FAQ)' if fr else '### FAQ'])
        for url, group in groupby(questions, key=lambda q: q[lang]['url']):
            items = list(group)
            lines.extend(['', f"#### [{items[0][lang]['topic']}]({url})"])
            for item in items:
                local = item[lang]
                lines.extend(['', f"**{local['question']}**", '', local['answer']])
    return '\n'.join(lines) + '\n'


def build() -> dict[str, str]:
    config = _read('config.json')
    origin = config['origin']
    meta = {
        'schema_version': 1, 'publisher': config['name'], 'languages': LANGUAGES,
        'terms': {'en': origin + '/terms.html#ai-use', 'fr': origin + '/terms-fr.html#ai-use'},
        'ai_use': AI_USE,
    }
    company = _company(config)
    products = _products(origin)
    questions = _questions(origin)

    def feed(**data):
        return json.dumps({**meta, **data}, ensure_ascii=False, indent=2) + '\n'

    return {
        'llms-full.txt': _full_text(meta, company, products, questions),
        'products.json': feed(selection_note=SELECTION_NOTE, products=products),
        'faq.json': feed(questions=questions),
        'company.json': feed(company=company),
    }
