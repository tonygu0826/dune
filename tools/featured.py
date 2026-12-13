"""Approved grade-specific packaging examples for the online catalogue."""
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# List only cleared local images in site/product-images.json. Each entry uses
# the exact product slug as key, plus filename, width and height as fields.
PHOTOS = json.loads((ROOT / 'site/product-images.json').read_text(encoding='utf-8'))
ARROW = ('<svg class="grade-arrow" width="14" height="14" viewBox="0 0 16 16" aria-hidden="true" '
         'fill="none" stroke="currentColor" stroke-width="1.5"><path d="M2 14L13 3M4 3h9v9"/></svg>')


def image_info(item, lang):
    """Use a grade's own packaging for the page and its link previews."""
    slug = item['slug']
    photo = PHOTOS.get(slug)
    if not photo:
        return None
    name = photo['filename']
    width, height = int(photo['width']), int(photo['height'])
    if (name not in {slug + ext for ext in ('.jpg', '.png', '.webp')}
            or min(width, height) < 1 or not (ROOT / 'assets/sinopec' / name).is_file()):
        raise ValueError(f'Check the approved photo for {slug}')
    alt = ('Exemple d’emballage · ' if lang == 'fr' else 'Packaging example · ') + item['name']
    return {'url': '/assets/sinopec/' + name, 'caption': alt, 'width': width, 'height': height}


def photograph(item, lang, *, lazy=True):
    info = image_info(item, lang)
    if not info:
        return ''
    loading = ' loading="lazy"' if lazy else ''
    return (f'<img class="grade-photo" src="{info["url"]}" alt="{escape(info["caption"])}" '
            f'width="{info["width"]}" height="{info["height"]}" decoding="async"{loading}>')


def detail_visual(item, lang):
    photo = photograph(item, lang, lazy=False)
    if not photo:
        return ''
    caption = 'Exemple d’emballage' if lang == 'fr' else 'Packaging example'
    expand = 'Agrandir' if lang == 'fr' else 'Enlarge'
    src = '/assets/sinopec/' + PHOTOS[item['slug']]['filename']
    return (f'<figure class="item-visual"><a href="{src}" target="_blank" rel="noopener">'
            f'{photo}<span>{expand} {ARROW}</span></a>'
            f'<figcaption>{caption}</figcaption></figure>')
