"""Run with python3 -B tools/check_readability.py. All browser responses use local files."""
from pathlib import Path
import shutil
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://energydune.com'
# Minimum rendered CSS pixels at normal zoom. Check the text, not the root font.
CASES = {
    '/': {'.hero-description': 16, '.product-description': 15, '.hero-actions .button': 14},
    '/lubricants/': {'.breadcrumbs a': 13},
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


MEASURE = r"""async minimums => {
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
  const actions = 'nav, .site-header a, .skip-link, .home-link, .quote-access, button, .button, summary, '
                + '.footer-link, .back-top, .resource-links a, .quote-more, .sheet-download, .hub-grade .hub-actions a';
  for (const control of visible(actions)) {
    if (control.innerText !== control.innerText.toUpperCase()) errors.push('mixed-case control: ' + control.innerText);
  }
  // Allow a second line between words, but not within a long equipment name.
  for (const label of visible('.hub-machines button span')) {
    const range = document.createRange();
    for (const match of label.firstChild.data.matchAll(/\S+/g)) {
      range.setStart(label.firstChild, match.index);
      range.setEnd(label.firstChild, match.index + match[0].length);
      if (range.getClientRects().length > 1) errors.push('split equipment name: ' + match[0]);
    }
  }
  // Navigation displays LUBRICANTS, but running copy and the English hero keep Lubricants.
  for (const el of visible('main *')) {
    if (el.closest(actions)) continue;
    for (const child of el.childNodes) {
      if (child.nodeType !== Node.TEXT_NODE) continue;
      for (const word of child.data.match(/\blubricants\b/gi) || []) {
        if (word !== 'Lubricants' || getComputedStyle(el).textTransform !== 'none')
          errors.push('unexpected Lubricants case in ' + el.tagName);
      }
    }
  }
  // Check actual hit areas across all four footer layouts.
  const targets = '.menu-toggle, .language-switch, .quote-header, .header-contact, .mail-back, '
                + '.home-link, .document-language a, footer a:not(.brand)';
  for (const link of visible(targets)) {
    const box = link.getBoundingClientRect();
    const narrow = innerWidth < 360 && link.matches('.header-actions .language-switch, .menu-toggle');
    if (box.height < 44 || box.width < (narrow ? 36 : 44)) errors.push('small target: ' + (link.className || link.innerText));
  }
  const mail = document.querySelector('.mail-header-inner');
  if (mail) {
    const quote = mail.querySelector('.quote-header').getBoundingClientRect();
    const lang = mail.querySelector('.language-switch').getBoundingClientRect();
    if (quote.right > lang.left || Math.abs(quote.top - lang.top) > 1)
      errors.push('mail quote list and language switch out of order or misaligned');
  }
  const nav = document.querySelector('.desktop-nav');
  if (nav && innerWidth >= 1280) {
    const gap = document.documentElement.lang === 'fr' ? 20 : 24;
    if (parseFloat(getComputedStyle(nav).columnGap) < gap) errors.push('tight desktop navigation');
  }
  // Check neighbouring controls, not scrollable data grids or product carousels.
  const rows = ['.header-inner', '.header-actions', '.mail-header-inner', '.desktop-nav',
                '.hero-actions', 'footer nav', '.footer-links', '.footer-bottom > div'];
  for (const row of rows) {
    const boxes = visible(row + ' > *').map(e => e.getBoundingClientRect());
    boxes.forEach((b, i) => {
      if (b.left < -1 || b.right > innerWidth + 1) errors.push(row + ' outside screen');
      if (boxes.slice(0, i).some(a => Math.min(a.right,b.right) - Math.max(a.left,b.left) > 1
                                 && Math.min(a.bottom,b.bottom) - Math.max(a.top,b.top) > 1))
        errors.push(row + ' overlapping controls');
    });
  }
  // At standard text size the longer French legal links each get their own row.
  const html = document.documentElement;
  if (document.body.matches('.content-page') && innerWidth <= 440 && parseFloat(getComputedStyle(html).fontSize) === 16) {
    const counts = new Map();
    for (const link of visible('.content-footer nav a')) {
      const top = Math.round(link.getBoundingClientRect().top);
      counts.set(top, (counts.get(top) || 0) + 1);
    }
    const layout = [...counts.values()].join('+');
    if (layout !== (html.lang === 'fr' ? '2+1+1' : '2+2')) errors.push('unexpected footer rows: ' + layout);
  }
  return [...new Set(errors)];
}"""


def main():
    failures = []
    widths = (320, 359, 360, 390, 440, 551, 600, 601, 680, 701,
              861, 1011, 1079, 1080, 1100, 1169, 1280, 1297, 1329, 1440)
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
                    if path == '/lubricants/':
                        url = '/fr/lubrifiants/'
                page.goto(ORIGIN + url)
                if page.locator('html').get_attribute('lang') != lang:
                    raise SystemExit(f'Unexpected language on {url}')
                if path == '/products/sinopec/':
                    page.locator('#compare-hydraulic summary').click()
                for width in widths:
                    page.set_viewport_size({'width': width, 'height': 844})
                    limits = sizes.copy()
                    if path.endswith('/') and path != '/mail/':
                        limits['.header-contact'] = 13 if width < 360 else 14
                        limits['.footer-bottom a' if path == '/' else '.content-footer nav a'] = 15
                        if width >= 1080:
                            compact_fr = lang == 'fr' and width <= 1168
                            limits['.desktop-nav a'] = 15 if width >= 1280 else (13 if compact_fr else 14)
                    errors = page.evaluate(MEASURE, limits)
                    toggle = page.locator('.menu-toggle')
                    if width == 390 and toggle.is_visible():
                        toggle.click()
                        menu = page.locator('#mobile-nav')
                        menu.wait_for(state='visible')
                        if not menu.locator('a').evaluate_all('''links => links.length && links.every(
                            a => parseFloat(getComputedStyle(a).fontSize) >= 17 &&
                                 a.getBoundingClientRect().height >= 44)'''):
                            errors.append('small or missing mobile menu link')
                        if menu.inner_text() != menu.inner_text().upper():
                            errors.append('mixed-case mobile menu')
                        toggle.click()
                    if errors:
                        failures.append(f'{url} at {width}px: {", ".join(errors)}')
        browser.close()
    if failures:
        raise SystemExit('\n'.join(failures))
    print(f'Passed {2 * len(CASES) * len(widths)} EN/FR readability checks with local files.')


if __name__ == '__main__':
    main()
