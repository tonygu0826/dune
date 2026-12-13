"""Run with python3 -B tools/check_readability.py. All browser responses use local files."""
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://energydune.com'
# Minimum rendered CSS pixels at normal zoom. Check the text, not the root font.
CASES = {
    '/': {'.hero-description': 16, '.product-description': 15, '.hero-actions .button': 14},
    '/guides/lubricant-selection/': {'.content-section > p:not([class])': 16, '.comparison-table td': 14},
    '/products/sinopec/': {'.finder input': 16, '#compare-hydraulic[open] tbody td': 14},
    '/products/sinopec/aw-46/': {'.product-data dd': 16, '.quote-add': 14},
    '/mail/': {'.form-row label': 14, 'input[name=email]': 16, 'textarea[name=message]': 16, '.form-submit': 14},
    '/privacy.html': {'.legal-copy p': 16},
    '/terms.html': {'.legal-copy p': 16},
}


def local_only(route):
    request = route.request
    path = urlsplit(request.url).path
    relative = path.lstrip('/')
    if path.endswith('/'):
        relative += 'index.html'
    file = (ROOT / relative).resolve()
    if (request.method == 'GET' and request.url.startswith(ORIGIN + '/') and not path.startswith('/api/')
            and file.is_relative_to(ROOT) and file.is_file()):
        route.fulfill(path=file)
    else:
        route.abort()


MEASURE = """async minimums => {
  // Let responsive rules settle after a resize before reading the computed sizes.
  await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  await document.fonts.ready;
  const errors = [];
  const visible = selector => [...document.querySelectorAll(selector)].filter(e => e.getClientRects().length);
  if (document.documentElement.scrollWidth > innerWidth + 1) errors.push('page scrolls sideways');
  for (const [selector, size] of Object.entries(minimums)) {
    const elements = visible(selector);
    if (!elements.length) errors.push('missing ' + selector);
    for (const element of elements) {
      const actual = parseFloat(getComputedStyle(element).fontSize);
      if (actual < size) errors.push(selector + ' at ' + actual + 'px');
    }
  }
  // Check neighbouring controls, not scrollable data grids or product carousels.
  for (const row of ['.header-inner', '.header-actions', '.mail-header-inner', '.hero-actions']) {
    const boxes = visible(row + ' > *').map(e => e.getBoundingClientRect());
    boxes.forEach((b, i) => {
      if (b.left < -1 || b.right > innerWidth + 1) errors.push(row + ' outside screen');
      if (boxes.slice(0, i).some(a => Math.min(a.right,b.right) - Math.max(a.left,b.left) > 1
                                 && Math.min(a.bottom,b.bottom) - Math.max(a.top,b.top) > 1))
        errors.push(row + ' overlapping controls');
    });
  }
  return [...new Set(errors)];
}"""


def main():
    failures = []
    widths = (320, 390, 1080, 1440)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),
                                     args=['--disable-background-networking', '--host-resolver-rules=MAP * ~NOTFOUND'])
        context = browser.new_context(service_workers='block', reduced_motion='reduce', extra_http_headers={'DNT': '1'})
        context.route('**/*', local_only)
        if hasattr(context, 'route_web_socket'):
            context.route_web_socket('**/*', lambda socket: socket.close())
        context.add_init_script("Object.defineProperty(navigator, 'doNotTrack', {get: () => '1'})")
        page = context.new_page()
        page.set_default_timeout(6000)
        for lang in ('en', 'fr'):
            for path, sizes in CASES.items():
                url = path
                if lang == 'fr':
                    url = '/fr' + path if path.endswith('/') else path.replace('.html', '-fr.html')
                page.goto(ORIGIN + url)
                if page.locator('html').get_attribute('lang') != lang:
                    raise SystemExit(f'Unexpected language on {url}')
                if path == '/products/sinopec/':
                    page.locator('#compare-hydraulic summary').click()
                for width in widths:
                    page.set_viewport_size({'width': width, 'height': 844})
                    limits = sizes.copy()
                    if path.endswith('/') and path != '/mail/':
                        limits['.header-contact'] = 13
                        if width >= 1080:
                            limits['.desktop-nav a'] = 13
                    errors = page.evaluate(MEASURE, limits)
                    # inner_text includes CSS text transformations from navigation and hero styles.
                    for word in re.findall(r'\blubricants\b', page.locator('body').inner_text(), re.I):
                        if word != 'Lubricants':
                            errors.append(f'unexpected display case: {word}')
                            break
                    if errors:
                        failures.append(f'{url} at {width}px: {", ".join(errors)}')
        browser.close()
    if failures:
        raise SystemExit('\n'.join(failures))
    print(f'Passed {2 * len(CASES) * len(widths)} EN/FR readability checks with local files.')


if __name__ == '__main__':
    main()
