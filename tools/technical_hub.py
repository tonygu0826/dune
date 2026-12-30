"""The guide, its selector and the public FAQ share the same EN/FR sources."""
from html import escape as esc
from pathlib import Path
import json

import catalogue
import featured

TOPICS = json.loads((Path(__file__).resolve().parents[1] / 'site/technical-reference.json').read_text())
TOPIC_FOR = {family: topic for topic in TOPICS[1:] for family in topic['families']}

# The illustrations are original equipment silhouettes, not product endorsements.
MACHINES = {
    'fleet': ('Trucks & fleets', 'Transport routier', 'engine bearings',
              'For mixed fleets, check each engine family and emissions system separately.',
              'Dans un parc mixte, vérifiez chaque famille de moteurs et son système antipollution.',
              'M3 32V10h37v22H17m-11 0H3m37 0h7m12 0h5v-9l-6-12H44v19m5-15v7h11M8 15h26M8 19h15',
              [(12,33,5), (33,33,5), (54,33,5)]),
    'earthmoving': ('Construction', 'Chantier', 'hydraulics drivetrain engine bearings',
                    'Check each reservoir separately. An excavator can use several fluids with different requirements.',
                    'Consultez les exigences de chaque réservoir de la pelle ou de la chargeuse.',
                    'M9 28h26a5 5 0 1 1 0 10H9a5 5 0 1 1 0-10ZM6 25v-8h13l3-10h10l5 18H6m14-7h13M34 11l14-8 8 4 6 21-4 1-7-19-15 9M61 26l-11 5-3-1 3 6h9l5-4Z',
                    [(11,33,2), (22,33,2), (33,33,2)]),
    'plant': ('Factory equipment', 'Usine', 'hydraulics gearbox bearings',
              'For a press or moulding machine, identify the pump model and record the operating oil temperature.',
              'Pour une presse ou une machine de moulage, relevez le modèle de pompe et la température de service de l’huile.',
              'M4 38V19L22 9v10L40 9v10h8l1-15h8l1 15h5v19H4ZM11 26h7v5h-7zm14 0h7v5h-7zm16 12V25h14v13M41 30h14M49 9h8', []),
    'conveyor': ('Conveyors', 'Convoyeurs', 'gearbox bearings',
                 'Distinguish the enclosed reducer from the bearings on the rollers. Check the load and gear type.',
                 'Distinguez le réducteur fermé des roulements des rouleaux. Vérifiez la charge et le type d’engrenage.',
                 'M9 22h50a5 5 0 0 1 0 10H9a5 5 0 0 1 0-10Zm2-3V6h16v13M19 7v4m15 8V9h19v10M43 9v4M13 32v6m40-6v6M7 38h52',
                 [(11,27,2),(26,27,2),(41,27,2),(56,27,2)]),
    'mine': ('Mining', 'Mines', 'gearbox drivetrain hydraulics engine bearings',
             'Separate fixed crushers from mobile haul trucks. Note dust, water exposure and shock loads.',
             'Distinguez les concasseurs fixes des camions hors route. Notez la poussière, l’eau et les chocs.',
             'M4 7h40l5-4h12v4H51L39 24H15L4 7ZM15 12l5 7m6-7 3 7m7-7-1 7m9 4h6V11h7l6 13v7h-3M8 26h34M24 31h23M52 19h8',
             [(17,32,6),(53,32,6)]),
    'farm': ('Farm equipment', 'Agriculture', 'engine hydraulics bearings',
             'Check for a shared sump. If the manual requires UTTO, request a specification review before selecting any fluid.',
             'Vérifiez si le réservoir est commun. Si le manuel exige une huile UTTO, faites confirmer la spécification avant de choisir.',
             'M5 22Q15 10 28 22l4 8h13m-21-14V5h14l5 12 15 3v6M20 5h21m-10 1v10h11m7 1V8h3m-9 14h8m-8 4h5M4 39h58',
             [(17,29,10),(53,32,6)]),
}
PARTS = {
    'engine': ('Heavy-duty diesel engine', 'Moteur diesel lourd', 'diesel'),
    'hydraulics': ('Hydraulic system', 'Circuit hydraulique', 'hydraulic hvi'),
    'gearbox': ('Enclosed industrial gearbox', 'Réducteur industriel fermé', 'industrial-gear'),
    'drivetrain': ('Off-highway drivetrain', 'Transmission hors route', 'transmission'),
    'bearings': ('Grease points & bearings', 'Graissage et roulements', 'grease'),
}
SPEC = {
    'hydraulic': 'L-HM · DIN 51524-2', 'hvi': 'L-HV · DIN 51524-3',
    'diesel': 'API CK-4 · ACEA E11', 'industrial-gear': 'CKD · DIN 51517-3',
    'transmission': 'Caterpillar TO-4', 'grease': 'EP Lithium',
}


def path(lang):
    return ('/fr' if lang == 'fr' else '') + '/guides/lubricant-selection/'


def equipment_link(lang):
    return f'<a href="{path(lang)}#equipment">' + ('Choisir par équipement' if lang == 'fr' else 'Select by equipment') + '</a>'


def icon(line, wheels):
    circles = ''.join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in wheels)
    return (f'<svg aria-hidden="true" viewBox="0 0 68 44" width="68" height="44" fill="none" '
            f'stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{line}"/>{circles}</svg>')


def option(value, label, attrs=''):
    return f'<option value="{esc(value)}"{attrs}>{esc(label)}</option>'


def result(lang, item):
    fr = lang == 'fr'
    slug, family = item['slug'], item['family']
    name = esc(catalogue.short_name(item))
    photo = featured.photograph(item, lang)
    compare = 'Comparer les grades' if fr else 'Compare grades'
    download = 'Résumé PDF' if fr else 'PDF summary'
    detail = 'Fiche technique' if fr else 'Technical data'
    target = catalogue.path(lang, item)
    label, method, value = next(catalogue.metrics(item, lang))
    label = label.replace(' °C', ' °C')
    typical = 'Résultat typique' if fr else 'Typical result'
    return f'''<article data-result="{slug}" data-family="{family}" data-grade="{esc(item['grade'])}" class="hub-grade">
      {photo}
      <div class="hub-grade-info"><h3><a href="{target}">{name}</a></h3>
        <p>{esc(item['standard'])} · PDS {item['issued']}</p>
        <p class="hub-metric">{typical} · {esc(label)} · <strong>{esc(value)}</strong> · {method}</p>
        <div class="hub-actions">
          <a href="{target}" data-detail aria-label="{detail} · {name}">{detail}</a>
          <a href="{catalogue.sheet(lang, item)}" download aria-label="{download} · {name}">{download} ↓</a>
          <a href="{catalogue.path(lang)}#compare-{family}" data-compare aria-label="{compare} · {name}">{compare} →</a>
        </div>
      </div>
      <button type="button" class="hub-pick" data-add="{slug}" data-pick="{slug}" aria-pressed="false"></button>
    </article>'''


def selector(lang):
    fr = lang == 'fr'
    def t(en, french):
        return french if fr else en
    cards, static = [], []
    for key, (en, french, parts, note, conseil, line, wheels) in MACHINES.items():
        label = t(en, french)
        cards.append(f'<button type="button" data-machine="{key}" data-parts="{parts}" data-note="{esc(t(note, conseil))}" '
                     f'aria-pressed="false">{icon(line, wheels)}<span>{esc(label)}</span></button>')
        links = ' · '.join(f'<a href="#{TOPIC_FOR[PARTS[part][2].split()[0]]["id"]}">{esc(PARTS[part][int(fr)])}</a>'
                           for part in parts.split())
        static.append(f'<li><strong>{esc(label)}</strong> — {links}</li>')
    components = ''.join(option(k, v[int(fr)], f' data-specs="{v[2]}"') for k, v in PARTS.items())
    references = ''.join(
        f'<a hidden href="#{topic["id"]}" data-reading="{" ".join(topic["families"])}">{esc(topic[lang]["title"])} ↓</a>'
        for topic in TOPICS[1:])
    specifications = ''.join(option(k, 'Lithium EP' if fr and k == 'grease' else label,
                                   f' data-tip="{esc(catalogue.SERIES[k][5 if fr else 4])}"')
                             for k, label in SPEC.items())
    grades = ''.join(result(lang, i) for i in catalogue.ITEMS)
    other = t('Other / unsure', 'Autre ou inconnu')
    link = catalogue.path(lang)
    ask = ('/fr' if fr else '') + '/mail/'
    return f'''<section id="equipment" class="hub-picker" aria-labelledby="picker-title">
      <div class="picker-heading"><h2 id="picker-title">{t('Select by equipment','Choisir par équipement')}</h2>
      <button hidden type="button" data-reset-equipment>{t('Reset filters','Réinitialiser')}</button></div>
      <p class="hub-intro">{t('Choose your equipment, then match the component, specification and grade in the manual. Confirm manufacturer requirements before use.',
      'Choisissez votre équipement, puis vérifiez dans le manuel l’organe, la spécification et le grade. Confirmez les exigences du fabricant avant utilisation.')}</p>
      <div data-static-machines><ul>{''.join(static)}</ul><a href="#grade-examples">{t('Browse all grades', 'Tous les grades')}</a></div>
      <div data-picker hidden>
        <div class="hub-machines" role="group" aria-labelledby="picker-title">{''.join(cards)}</div>
        <div class="hub-fields">
          <label>{t('Component','Organe')}<select id="component" disabled>{option('',t('Select component','Choisir un organe'))}{components}{option('other',other)}</select></label>
          <label>{t('Manual specification','Spécification du manuel')}<select id="specification" disabled>{option('',t('Select specification','Choisir la spécification'))}{specifications}{option('other',other)}</select></label>
          <label>{t('Grade','Grade')}<select id="oil-grade" disabled>{option('',t('All listed grades','Tous les grades'))}{option('other',t('Grade not listed','Grade absent'))}</select></label>
        </div>
        <p class="hub-hint" data-machine-note hidden></p>
        <div class="hub-outcome" role="status" aria-atomic="true"><p></p></div>
        <div class="hub-support" hidden>
          <p>{t('Send the equipment model, component and wording from the manual. For a shared sump, wet brakes or a fluid outside this catalogue, ask for a compatibility check.',
          'Précisez le modèle, l’organe et le texte du manuel. Pour un réservoir commun, des freins immergés ou un fluide hors catalogue, demandez une vérification de compatibilité.')}</p>
          <a href="{ask}">{t('Request a technical review', 'Demander une vérification technique')} →</a>
        </div>
        <div class="hub-reading">{references}</div>
        <div id="grade-results"></div>
        <p class="hub-caution" hidden>{t('Check the latest product data sheet (PDS) for your machine and destination. Request the applicable safety data sheet (SDS) with your quote.',
        'Vérifiez la fiche technique (PDS) en vigueur pour la machine et la destination. Demandez la fiche de données de sécurité (FDS) applicable avec le devis.')}</p>
        <template id="hub-products">{grades}</template>
      </div>
      <div class="hub-tray"><a href="{link}">{t('All 17 grades','Les 17 grades')} →</a>
        <a href="{ask}" data-hub-review data-quote-link hidden>{t('Review quote list','Voir la liste de devis')} (<span data-quote-count>0</span>) →</a>
      </div>
    </section>'''


def library(lang, industrial):
    fr = lang == 'fr'
    items = []
    for i, topic in enumerate(TOPICS, 1):
        text = topic[lang]
        steps = ''.join(f'<li>{esc(step)}</li>' for step in text['checks'])
        families = topic['families']
        related = ''
        if i == 1:
            links = f'<a href="#grade-table">{"Tableau des grades" if fr else "Grade definitions"} ↓</a>'
        else:
            links = ''.join(f'<a href="{catalogue.path(lang, p)}">{esc(catalogue.short_name(p))}</a>'
                            for family in families for p in catalogue.FAMILIES[family])
            action = 'Comparer' if fr else 'Compare'
            comparisons = [
                (catalogue.path(lang) + '#compare-' + key, catalogue.SERIES[key][0]) for key in families]
            if topic['id'] == 'hydraulic-systems':
                comparisons.append((industrial + '#iso-vg-46', 'AW 46 et L-HV 46' if fr else 'AW 46 and L-HV 46'))
            shortcuts = ''.join(f'<a href="{href}">{action} {esc(name)} →</a>' for href, name in comparisons)
            related = f'<div class="hub-actions hub-comparisons">{shortcuts}</div>'
        items.append(f'''<details class="hub-topic" id="{topic['id']}">
          <summary><span aria-hidden="true">{i:02d}</span>{esc(text['title'])}</summary>
          <div class="topic-copy"><p>{esc(text['lead'])}</p><ul>{steps}</ul>
          <h3>{esc(text['question'])}</h3><p>{esc(text['answer'])}</p>
          <div class="hub-actions">{links}</div>{related}</div>
        </details>''')
    return f'''<section class="hub-library" id="technical-library" aria-labelledby="library-title">
      <h2 id="library-title">{'Bibliothèque technique' if fr else 'Technical library'}</h2>
      <p class="hub-intro">{'Points à vérifier pour le Canada et les États-Unis. Choisissez un sujet pour consulter les critères de sélection et les fiches associées.' if fr else 'Selection checks for Canada and the United States. Open a topic for practical guidance and the related technical sheets.'}</p>
      <div class="hub-topics">{''.join(items)}</div>
    </section>'''


# One public answer powers the guide and both knowledge feeds.
BUYER = {
    'en': {
        'question': 'How do I request a quote by grade?',
        'answer': 'For delivery in Canada or the United States, send DUNE the exact grade, quantity and packaging for each product, plus the delivery city and postal or ZIP code. Request the current product data sheet (PDS) and safety data sheet (SDS) for your destination. DUNE confirms availability by quotation.',
    },
    'fr': {
        'question': 'Comment demander un devis par grade ?',
        'answer': 'Pour une livraison au Canada ou aux États-Unis, indiquez à DUNE le grade exact, la quantité et le conditionnement de chaque produit, puis la ville et le code postal de livraison. Demandez la fiche technique et la fiche de données de sécurité (FDS) en vigueur pour votre destination. DUNE confirme la disponibilité par devis.',
    },
}

# A short list of examples, never automatic equivalents based solely on viscosity.
QUICK_GRADES = {
    'aw-46': ('Hydraulic pump', 'Pompe hydraulique',
              'Check for ISO VG 46 and class L-HM in the pump manual.',
              'Vérifiez le grade ISO VG 46 et la classe L-HM dans le manuel de la pompe.'),
    'tulux-t700-15w-40': ('Diesel engine', 'Moteur diesel',
              'Check SAE 15W-40, API CK-4 and the engine maker’s requirements.',
              'Vérifiez le grade SAE 15W-40, la catégorie API CK-4 et les exigences du motoriste.'),
    'ep-lithium-2': ('Bearing', 'Roulement',
              'Confirm NLGI 2, lithium thickener and compatibility with the grease in service.',
              'Confirmez le grade NLGI 2, l’épaississant au lithium et la compatibilité avec la graisse en place.'),
    'to-4-30': ('Power shift transmission', 'Transmission sous charge',
              'Check the TO-4 specification and SAE 30 grade for this compartment.',
              'Vérifiez que ce compartiment exige la norme TO-4 et le grade SAE 30.'),
}


def jump_links(lang):
    links = [('equipment', 'Equipment selector', 'Par équipement'),
             ('quote-by-grade', 'Quote by grade', 'Devis par grade'),
             ('technical-library', 'Technical library', 'Bibliothèque'),
             ('grade-table', 'Grade systems', 'Grades'),
             ('grade-examples', 'Compare products', 'Comparatifs')]
    return '<nav class="hub-jumps" aria-label="' + ('Dans ce guide' if lang == 'fr' else 'On this page') + '">' + ''.join(
        f'<a href="#{key}">{fr if lang == "fr" else en} ↓</a>' for key, en, fr in links) + '</nav>'
