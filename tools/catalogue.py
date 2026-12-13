"""Bilingual, fully linked SINOPEC catalogue. Product identity comes from site/sinopec.json."""
from collections import defaultdict
from html import escape as esc
import json
from pathlib import Path

ITEMS = json.loads((Path(__file__).resolve().parents[1] / 'site/sinopec.json').read_text())
FAMILIES = defaultdict(list)
for product in ITEMS:
    FAMILIES[product['family']].append(product)


def path(lang, item=None):
    root = ('/fr' if lang == 'fr' else '') + '/products/sinopec/'
    return root + (item['slug'] + '/' if item else '')


def sheet(lang, item):
    return '/documents/sinopec/' + item['slug'] + '-' + lang + '.pdf'


def label(lang):
    return 'Catalogue SINOPEC' if lang == 'fr' else 'SINOPEC catalogue'


def family_name(lang, key):
    if key == 'diesel':
        return 'Huile moteur diesel' if lang == 'fr' else 'Diesel engine oil'
    return 'Huile hydraulique antiusure' if lang == 'fr' else 'Anti-wear hydraulic oil'


def number(lang, text):
    return text.replace('.', ',') if lang == 'fr' else text


def short_name(item):
    return item['name'].removeprefix('SINOPEC ')


def series_title(key):
    return 'TULUX T700 E11/CK-4' if key == 'diesel' else 'AW · L-HM'


def metrics(item, lang):
    fr = lang == 'fr'
    viscosity = 'Viscosité cinématique à ' if fr else 'Kinematic viscosity at '
    oil = ('ASTM D445', 'cSt')
    hundred = (viscosity + '100 °C', *oil)
    if item['family'] == 'diesel':
        rows = [hundred, ('Viscosité HTHS à 150 °C' if fr else 'HTHS viscosity at 150 °C', 'ASTM D4683', 'cP'),
                ('Indice de base total' if fr else 'Total base number', 'ASTM D2896', 'mg KOH/g')]
    else:
        rows = [(viscosity + '40 °C', *oil), hundred,
                ('Indice de viscosité' if fr else 'Viscosity index', 'ASTM D2270', '')]
    rows.append(('Point d’éclair (COC)' if fr else 'Flash point (COC)', 'ASTM D92', '°C'))
    return [(name, method, (number(lang, value) + ' ' + unit).strip())
            for (name, method, unit), value in zip(rows, item['values'], strict=True)]


def series_links(lang, key, current=None):
    links = []
    for item in FAMILIES[key]:
        attr = 'aria-current="page"' if item == current else 'data-peer'
        links.append(f'<a {attr} href="{path(lang, item)}">{esc(item["grade"])}</a>')
    return '<div class="series-grades">' + ''.join(links) + '</div>'


def category_entry(lang, key):
    return (
        '<section class="content-section series-entry">'
        f'<h2>SINOPEC {series_title(key)}</h2>'
        f'<p>{"Fiches techniques par grade" if lang == "fr" else "Product data by grade"}</p>'
        f'{series_links(lang, key)}<a href="{path(lang)}">{label(lang)}</a></section>'
    )


def index(lang, mail):
    fr = lang == 'fr'
    heading = 'Lubrifiants SINOPEC' if fr else 'SINOPEC lubricants'
    title = 'Huiles diesel TULUX T700 et hydrauliques AW | SINOPEC' if fr else 'SINOPEC TULUX T700 diesel oil and AW hydraulic oil'
    intro = ('Comparez les grades d’une même série. Ouvrez la fiche du grade indiqué dans votre manuel pour consulter les données techniques et demander un devis.'
             if fr else 'Compare grades within each series. Choose the grade specified in your manual to see its technical data and request a quote.')
    search = 'Rechercher un produit ou un grade' if fr else 'Search by product or grade'
    all_label = 'Toutes les séries' if fr else 'All series'
    clear = 'Réinitialiser' if fr else 'Reset'
    add = 'Ajouter au devis' if fr else 'Add to quote'
    hint = ('Sélectionnez un ou plusieurs grades avec le bouton + pour demander un seul devis.' if fr else
            'Use the + buttons to request one quote for multiple grades.')
    filters = [('', all_label), ('diesel', 'TULUX T700'), ('hydraulic', 'AW / L-HM')]
    buttons = ''.join(f'<button type="button" data-series="{key}" aria-pressed="{str(not key).lower()}">{title_text}</button>'
                      for key, title_text in filters)
    parts = [
        '<div class="finder" data-finder hidden>',
        f'<label>{search}<input type="search" maxlength="80" placeholder="T700, 15W-40, AW 46…" autocomplete="off"></label>',
        f'<div role="group" aria-label="{all_label}">{buttons}</div></div>',
        f'<p class="matches" role="status" hidden><span></span><button type="button" data-clear>{clear}</button></p>',
        f'<p class="pick-hint" data-pick-hint hidden>{hint}</p>',
        '<div class="catalogue-grid">'
    ]
    for key, items in FAMILIES.items():
        grade = 'Grade'
        primary = '100 °C' if key == 'diesel' else '40 °C'
        second = 'HTHS · 150 °C' if key == 'diesel' else '100 °C'
        units = 'cP' if key == 'diesel' else 'cSt'
        parts += [
            f'<section class="family" data-family="{key}"><p class="eyebrow">{family_name(lang, key)}</p>',
            f'<h2>{series_title(key)}</h2><p>{esc(items[0]["standard"])}</p>',
            f'<div class="grade-columns" aria-hidden="true"><span>{grade}</span><span>{primary} · cSt</span><span>{second} · {units}</span></div>'
        ]
        for item in items:
            m = metrics(item, lang)
            keywords = ' '.join([item['name'], item['grade'], item['standard'], family_name('en', key), family_name('fr', key)])
            info = [item['grade'], *(f'{name} {value}' for name, _, value in m[:2])]
            parts.append(
                '<div class="catalogue-choice">'
                f'<a class="catalogue-row" data-keywords="{esc(keywords)}" href="{path(lang, item)}" aria-label="{esc(", ".join(info))}">'
                f'<strong>{esc(item["grade"])}</strong><span>{number(lang, item["values"][0])}</span>'
                f'<span>{number(lang, item["values"][1])}</span><span aria-hidden="true">→</span></a>'
            )
            grade_label = esc(item['grade'])
            parts.append(
                f'<button type="button" class="pick-grade" data-pick="{item["slug"]}" data-grade="{grade_label}" '
                f'aria-label="{add} · {grade_label}" aria-pressed="false" hidden><span aria-hidden="true">+</span></button></div>'
            )
        caption = ('Viscosités typiques. Sélectionnez un grade pour consulter la fiche.' if fr else
                   'Typical viscosity values. Select a grade for the full data summary.')
        parts.append(f'<p class="catalogue-note">{caption}</p></section>')
    parts.append('</div>')
    basket = 'Votre sélection' if fr else 'Your selection'
    review = 'Préparer la demande' if fr else 'Review your quote request'
    remove = 'Tout retirer' if fr else 'Clear selection'
    parts.append(f'''<div class="quote-bar" hidden>
<div class="quote-selected"><strong>{basket}</strong><span role="status" data-picked></span></div>
<button type="button" data-empty>{remove}</button>
<a class="button button-dark" href="{mail}" data-review>{review} <span aria-hidden="true">→</span></a>
</div>''')
    more = 'Vous cherchez une autre référence ?' if fr else 'Looking for a different product?'
    ask = 'Précisez la référence sur l’étiquette' if fr else 'Enquire with the product code on your label'
    note = ('Le devis confirme le produit, le format et la disponibilité.' if fr else
            'We confirm the exact product, packaging and availability by quotation.')
    parts.append(f'<div class="catalogue-more"><strong>{more}</strong> <a href="{mail}?brand=SINOPEC">{ask}</a>. {note}</div>')
    return title, heading, intro, ''.join(parts)


def detail(lang, item, category_path, category_name):
    fr = lang == 'fr'
    key = item['family']
    grade = item['grade']
    name = item['name']
    title = name + ' | ' + family_name(lang, key)
    description = (f'{name} — {family_name(lang, key).lower()}, {grade}. Comparez les viscosités, téléchargez le résumé technique et demandez un devis.'
                   if fr else f'{name} — {family_name(lang, key).lower()}, {grade}. Compare viscosities, download technical data and enquire about packaging and availability.')
    heading = 'Données techniques' if fr else 'Technical data'
    source_date = item['issued'].split('-')
    month = (('janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre') if fr else
             ('January','February','March','April','May','June','July','August','September','October','November','December'))[int(source_date[1])-1]
    source = f'{esc(item["source"])}, {month} {source_date[0]}, p. 2'
    performance = 'Normes citées dans la fiche' if fr else 'Standards listed in the data sheet'
    caution = ('Valeurs typiques de cette édition. Avant toute commande, vérifiez la fiche en vigueur et les exigences du constructeur.' if fr else
               'These are typical values from this edition. Check the current data sheet and equipment requirements before ordering.')
    download = 'Télécharger le résumé DUNE (PDF)' if fr else 'Download DUNE summary (PDF)'
    more = 'Comparer les séries' if fr else 'Compare series'
    rows = ''.join(f'<div><dt>{esc(metric)} <small>{method}</small></dt><dd>{esc(value)}</dd></div>'
                   for metric, method, value in metrics(item, lang))
    jump = 'Demander un devis' if fr else 'Request a quote'
    body = f'''<div class="quick-quote"><a class="button button-dark" href="#request">{jump} ↓</a></div>
<section class="content-section product-data">
<h2>{heading}</h2>{series_links(lang, key, item)}
<dl><div><dt>{performance}</dt><dd>{esc(item["standard"])}</dd></div>{rows}</dl>
<p class="catalogue-note">Sinopec PDS · <cite>{source}</cite>. {caution}</p>
<a class="sheet-download" href="{sheet(lang, item)}" download>{download} <span aria-hidden="true">↓</span></a>
</section>
<div class="resource-links"><a href="{path(lang)}">{more}</a><a href="{category_path}">{esc(category_name)}</a></div>'''
    return title, description, body


def quote_panel(lang, item, mail, copy):
    fr = lang == 'fr'
    title = 'Demander un devis' if fr else 'Request a quote'
    intro = ('Indiquez vos préférences. Vous pourrez ajouter la quantité et la destination à l’étape suivante.' if fr else
             'Choose your preferences, then add the quantity and destination on the enquiry form.')
    documents = 'Documents à demander' if fr else 'Documents to request'
    pds = 'Fiche technique (PDS)' if fr else 'Product data sheet (PDS)'
    sds = 'Fiche de données de sécurité (FDS)' if fr else 'Safety data sheet (SDS)'
    submit = 'Continuer' if fr else 'Continue to enquiry'
    note = 'Format et disponibilité à confirmer par devis.' if fr else 'Packaging and availability are confirmed by quotation.'
    valid_ids = ','.join(product['slug'] for product in ITEMS)
    multi = 'Demander plusieurs produits' if fr else 'Enquire about multiple products'
    packages = [('', 'packNone'), ('pail', 'packPail'), ('drum', 'packDrum'), ('tote', 'packTote'), ('bulk', 'packBulk')]
    options = ''.join(f'<option value="{code}">{esc(copy[key])}</option>' for code, key in packages)
    return f'''<aside class="content-aside quote-panel" id="request" tabindex="-1"><h2>{title}</h2>
<p>{intro}</p>
<form data-quote method="get" action="{mail}">
<input type="hidden" name="item" value="{item["slug"]}">
<label>{esc(copy["packLabel"])}<select name="pack">{options}</select></label>
<fieldset><legend>{documents}</legend>
<label><input type="checkbox" name="pds" value="1">{pds}</label>
<label><input type="checkbox" name="sds" value="1">{sds}</label>
</fieldset>
<button type="submit" class="button button-dark">{submit} <span aria-hidden="true">→</span></button>
</form><a class="quote-more" data-many data-valid-items="{valid_ids}" href="{mail}?items={item['slug']}">{multi}</a>
<p class="catalogue-note">{note}</p></aside>'''
