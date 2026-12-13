#!/usr/bin/env python3
"""Rebuild the bilingual DUNE reference sheets with ReportLab 4.4.9.

Run separately from the HTML build. The PNG is the site's existing
assets/dune-logo.svg rendered on white at 1040 x 360 in Chromium.
"""
import argparse
from io import BytesIO
import json
from pathlib import Path
import re

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase.pdfmetrics import registerFont, stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from properties import PROPERTIES

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'documents/sinopec'
WIDTH, HEIGHT = letter
LEFT, RIGHT = 42, WIDTH - 42
INK, PETROL, GOLD = '#092C34', '#123F46', '#D5AE69'
PAPER, MUTED, LINE, AMBER = '#F5F6F4', '#536166', '#CCD5D5', '#885017'
WHITE = '#FFFFFF'
# Embed the font pair shipped with ReportLab for consistent rendering.
REGULAR, BOLD = 'Vera', 'VeraBold'
registerFont(TTFont(REGULAR, 'Vera.ttf'))
registerFont(TTFont(BOLD, 'VeraBd.ttf'))

CATEGORIES = {
    'diesel': ('Heavy-duty diesel engine oil', 'Huile moteur diesel pour poids lourds'),
    'hydraulic': ('Anti-wear hydraulic oil', 'Huile hydraulique antiusure'),
    'hvi': ('High viscosity index hydraulic oil', 'Huile hydraulique à indice de viscosité élevé'),
    'transmission': ('Heavy-duty transmission fluid', 'Fluide pour transmissions à service intensif'),
    'industrial-gear': ('Industrial gear oil', 'Huile pour engrenages industriels'),
    'grease': ('Extreme pressure lithium grease', 'Graisse au lithium extrême pression'),
}


def build_sheet(item, lang, logo, origin):
    french = lang == 'fr'

    def tr(en, fr):
        return fr if french else en

    prefix = origin + ('/fr' if french else '')
    product = f"{prefix}/products/sinopec/{item['slug']}/"
    enquiry = f"{prefix}/mail/?item={item['slug']}"
    family = item['family']
    title = tr('Technical summary', 'Résumé technique')
    output = BytesIO()
    c = Canvas(output, pagesize=letter, initialFontName=REGULAR, invariant=1, pageCompression=1, lang=lang)
    c.setTitle(f"{item['name']} | {title} | DUNE ENERGY GLOBAL")
    c.setAuthor('DUNE ENERGY GLOBAL')
    c.setSubject(item[lang])

    # Coordinates below are measured from the top left, in points.
    def rect(x, y, width, height, color):
        c.setFillColor(HexColor(color))
        c.rect(x, HEIGHT-y-height, width, height, fill=1, stroke=0)

    def text(x, y, label, size=11, color=INK, font=REGULAR, *, right=False, limit=None):
        width = stringWidth(label, font, size)
        if right:
            x -= width
        if x < 0 or x + width > WIDTH or (limit is not None and width > limit):
            raise ValueError(f"Text does not fit {item['slug']} ({lang}): {label}")
        c.setFont(font, size)
        c.setFillColor(HexColor(color))
        c.drawString(x, HEIGHT-y, label)

    def paragraph(y, value, bottom, size=11, leading=15, color=INK, balance=False):
        lines = simpleSplit(value, REGULAR, size, RIGHT-LEFT)
        if balance and len(lines) == 3:
            # Avoid a lone word on the last line of longer descriptions.
            shorter = simpleSplit(value, REGULAR, size, 440)
            if len(shorter) == 3:
                lines = shorter
        for line in lines:
            if y > bottom:
                raise ValueError(f"Paragraph too long for {item['slug']} ({lang})")
            text(LEFT, y, line, size, color, limit=RIGHT-LEFT)
            y += leading

    def button(x, width, label, url, fill, ink):
        rect(x, 692, width, 43, fill)
        text(x+17, 718, label, 12, ink, BOLD, limit=width-60)
        ax = x+width-20
        c.setStrokeColor(HexColor(ink))
        c.setLineWidth(1.4)
        c.lines([(ax-9, HEIGHT-718, ax, HEIGHT-709),
                 (ax-8, HEIGHT-709, ax, HEIGHT-709), (ax, HEIGHT-709, ax, HEIGHT-717)])
        c.linkURL(url, (x, HEIGHT-735, x+width, HEIGHT-692), thickness=0)

    # Use the white-background wordmark at its native aspect ratio.
    c.drawImage(logo, LEFT-9, HEIGHT-69, width=156, height=54)
    text(RIGHT, 39, title.upper(), 11, INK, BOLD, right=True)
    text(RIGHT, 55, tr('English', 'Français') + '   ·   1 / 1', 9.5, MUTED, right=True)

    rect(0, 82, WIDTH, 127, INK)
    rect(LEFT, 82, 60, 3, GOLD)
    category = tr(*CATEGORIES[family])
    text(LEFT, 111, category.upper(), 10, GOLD, BOLD, limit=RIGHT-LEFT)
    text(LEFT, 149, item['name'], 22, WHITE, BOLD, limit=RIGHT-LEFT)
    text(LEFT, 184, item['grade'], 13, WHITE, BOLD, limit=110)
    rect(LEFT+116, 172, 1, 15, GOLD)
    text(LEFT+134, 184, item['standard'], 12, WHITE, limit=RIGHT-LEFT-134)

    # Keep the original diesel and AW layouts reproducible.
    original = family in ('diesel', 'hydraulic')
    text(LEFT, 240, tr('Application', 'Utilisation'), 15, INK, BOLD)
    paragraph(260, item[lang], 294, size=11 if original else 10.6, leading=16, balance=not original)

    year, month = item['issued'].split('-')
    heading = tr('Typical properties', 'Caractéristiques typiques')
    if not original:
        heading = tr(f'Typical values from the {year} data sheet', f'Valeurs typiques de la fiche de {year}')
    text(LEFT, 321, heading, 15, INK, BOLD, limit=RIGHT-LEFT)
    rect(LEFT, 335, RIGHT-LEFT, 29, PETROL)
    for x, label in [(LEFT+12, tr('Property', 'Propriété')), (320, tr('Test method', 'Méthode')),
                     (427, tr('Unit', 'Unité'))]:
        text(x, 354, label, 10, WHITE, BOLD)
    text(RIGHT-12, 354, tr('Value', 'Valeur'), 10, WHITE, BOLD, right=True)
    for i, (entry, value) in enumerate(zip(PROPERTIES[family], item['values'], strict=True)):
        en, fr, method, unit = entry
        y = 364 + 32*i
        if i % 2 == 0:
            rect(LEFT, y, RIGHT-LEFT, 32, PAPER)
        rect(LEFT, y+31.5, RIGHT-LEFT, 0.5, LINE)
        text(LEFT+12, y+20, tr(en, fr), 10.8, limit=255)
        text(320, y+20, 'ASTM ' + method, 10, MUTED)
        text(427, y+20, unit.replace('.', ',') if french else unit, 10.5, MUTED)
        text(RIGHT-12, y+21, value.replace('.', ',') if french else value,
             13, INK, BOLD, right=True, limit=66)

    paragraph(512, tr('Typical values may vary. They are not guaranteed specifications.',
                      'Ces valeurs typiques peuvent varier et ne sont pas garanties.'),
              512, size=10.5, color=MUTED)

    rect(LEFT, 537, RIGHT-LEFT, 0.8, LINE)
    months = tr('January February March April May June July August September October November December',
                'janvier février mars avril mai juin juillet août septembre octobre novembre décembre')
    edition = f'{months.split()[int(month)-1]} {year}'
    text(LEFT, 561, tr('SOURCE DOCUMENT', 'DOCUMENT DE RÉFÉRENCE'), 9.5, AMBER, BOLD)
    text(RIGHT, 561, f'{edition}   /   p. 2', 10, MUTED, right=True)
    text(LEFT, 582, item['source'], 11.5, INK, BOLD, limit=RIGHT-LEFT)
    text(LEFT, 599, tr('Sinopec product data sheet (PDS)', 'Fiche technique du produit (PDS) de Sinopec'),
         10.5, MUTED)
    paragraph(631, tr(
        'This DUNE summary does not replace the manufacturer’s product data sheet (PDS) or safety data sheet (SDS). When requesting a quote, confirm the current PDS and the SDS for your destination, along with product availability and specifications.',
        'Ce résumé de DUNE ne remplace ni la fiche technique (PDS) ni la fiche de données de sécurité (FDS) du fabricant. Lors de la demande de prix, faites confirmer la PDS à jour, la FDS applicable à destination, la disponibilité et les spécifications du produit.'),
        675, size=10.6, leading=14.5)

    button(LEFT, 255, tr('View product', 'Voir le produit'), product, PETROL, WHITE)
    button(LEFT+265, RIGHT-LEFT-265, tr('Request a quote', 'Demander un prix'), enquiry, GOLD, INK)
    text(LEFT, 765, 'DUNE ENERGY GLOBAL', 9.5, MUTED, BOLD)
    text(RIGHT, 765, 'energydune.com', 10, MUTED, right=True)
    c.showPage()
    c.save()
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Compare all generated bytes without writing.')
    args = parser.parse_args()
    items = json.loads((ROOT / 'site/sinopec.json').read_text(encoding='utf-8'))
    origin = json.loads((ROOT / 'site/config.json').read_text(encoding='utf-8'))['origin'].rstrip('/')
    logo = ImageReader(str(ROOT / 'site/sheet-logo.png'))
    outputs = {}
    for item in items:
        slug = item['slug']
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
            raise ValueError(f'Invalid product slug: {slug}')
        for lang in ('en', 'fr'):
            path = OUTPUT / f'{slug}-{lang}.pdf'
            if path in outputs:
                raise ValueError(f'Duplicate product slug: {slug}')
            outputs[path] = build_sheet(item, lang, logo, origin)
    if args.check:
        stale = [p.name for p, data in outputs.items() if not p.is_file() or p.read_bytes() != data]
        if stale:
            raise SystemExit('Missing or outdated sheets: ' + ', '.join(stale))
    else:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        for path, data in outputs.items():
            if not path.exists() or path.read_bytes() != data:
                path.write_bytes(data)
    print(('Verified' if args.check else 'Generated'), len(outputs), 'technical summaries.')


if __name__ == '__main__':
    main()
