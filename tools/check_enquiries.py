"""Offline browser test of the generated SINOPEC quotation journeys.

Run with python3 -B tools/check_enquiries.py.
Only synthetic enquiries are used. No network outside the temporary loopback server.
"""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import threading
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CHROMIUM = shutil.which('chromium') or shutil.which('chromium-browser')
DOCS = ['TDS / PDS', 'SDS']
MOCK = r"""
(() => {
  Object.defineProperty(navigator, 'doNotTrack', {value: '1'});
  const calls = [];
  const faults = [];
  Object.defineProperty(window, '__localMail', {value: {calls, faults}});
  // The original fetch function is never invoked. Constructing a Response does no I/O.
  Object.defineProperty(window, 'fetch', {configurable:false, writable:false, value:async (url, options={}) => {
    const target = document.querySelector('meta[name="dune-enquiry-endpoint"]')?.content;
    if (target !== 'https://energydune.com/api/enquiries' || String(url) !== target ||
        options.mode !== 'same-origin' || options.cache !== 'no-store' ||
        options.method !== 'POST' || options.credentials !== 'omit' || options.redirect !== 'error' ||
        new Headers(options.headers).get('content-type') !== 'application/json') {
      faults.push('Unexpected fetch target, method, credentials, redirect or headers.');
      throw new Error('Fetch disabled.');
    }
    const payload = JSON.parse(options.body);
    calls.push(options.body);
    if (calls.length===1) {
      return Response.json({status:'error',code:'provider_unavailable'}, {status:502});
    }
    return Response.json({status:'accepted',requestId:payload.requestId}, {status:202});
  }});
  // Permit only the catalogue's GET navigation. JS still handles synthetic enquiry submits.
  document.addEventListener('submit',event=>{
    const f=event.target;
    if(f.matches('form[data-quote]') && f.method==='get' && new URL(f.action).origin===location.origin) return;
    event.preventDefault();
    if(!f.matches('#inquiry-form')) faults.push('Unexpected form submission');
  },true);
})();
"""


def check(ok, *why):
    if not ok:
        raise AssertionError(why)


class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def list_directory(self, path):
        self.send_error(404)


def run_one(page, origin, lang, record, ui):
    prefix = '/fr/' if lang == 'fr' else '/'
    slug = record['slug']
    route = prefix + 'products/sinopec/' + slug + '/'
    mail_path = prefix + 'mail/'
    category = json.loads((ROOT / 'site/enquiry-grades.json').read_text())[record['family']]['category']
    pack = 'Fût' if lang == 'fr' else 'Drum'
    product = record['name'].removeprefix('SINOPEC ')
    index = prefix + 'products/sinopec/'
    page.goto(origin + index)
    search = page.locator('[data-finder] input')
    page.locator('[data-series="' + record['family'] + '"]').click()
    search.fill(record['grade'])
    matches = page.locator('a[data-keywords]:visible')
    check(matches.count() == 1 and matches.first.get_attribute('href') == route, route, 'grade search')
    with page.expect_navigation(wait_until='load') as nav:
        matches.first.click()
    response = nav.value
    check(response and response.ok, route, 'detail page not served')
    quote = page.locator('form[data-quote]')
    check(quote.count() == 1 and quote.is_visible(), route, 'quote form')
    check(quote.evaluate('(f)=>[f.method,f.action.split("?")[0]]') == ['get', origin + mail_path], route, 'form method or path')
    if lang == 'fr':
        page.locator('.quick-quote a').click()
        check(page.url.endswith('#request'), route, 'mobile quote shortcut')
    pack_field = quote.locator('[name="pack"]')
    if quote.locator('select[name="pack"]').count():
        pack_field.select_option(value='drum')
    else:
        quote.locator('[name="pack"][value="drum"]').check()
    for name in ('pds', 'sds'):
        box = quote.locator(f'input[type=checkbox][name="{name}"]')
        if not box.count():
            box = quote.locator(f'input[type=checkbox][value="{name}"]')
        check(box.count() == 1, route, 'missing document checkbox', name)
        box.check()
    with page.expect_navigation(wait_until='load') as ticket:
        quote.locator('button[type=submit],input[type=submit],button:not([type])').first.click()
    nav = ticket.value
    check(nav and nav.ok and nav.request.method == 'GET' and urlsplit(nav.url).path == mail_path, route, 'mail navigation')
    params = parse_qs(urlsplit(nav.url).query)
    check(all(params.get(k) == [v] for k,v in {'item':slug, 'pack':'drum', 'pds':'1', 'sds':'1'}.items()), route, 'wrong quote query')
    form = page.locator('#inquiry-form')
    result = page.locator('#inquiry-result')
    preview = page.locator('#inquiry-preview')
    submit = form.locator('button[type=submit]:enabled')
    submit.wait_for(state='visible')
    check(page.locator('html').get_attribute('lang') == lang, route, 'mail page language')
    field = lambda name: form.locator(f'[name="{name}"]')
    checked = lambda: form.locator('input[name=documents]:checked').evaluate_all('(els)=>els.map(e=>e.value)')
    value = lambda key: field(key).input_value()
    expect = dict(interest=category, preferredBrand='SINOPEC', viscosity=record['grade'],
                  specification=record['standard'], packaging=pack)
    for k, expected in expect.items():
        check(value(k) == expected, route, k, value(k), expected)
    check(product in value('productReference'), route, 'incorrect product', value('productReference'), product)
    check(checked() == DOCS, route, 'documents', checked())
    check(form.locator('details.inquiry-specs[open]').count() == 1, route, 'specs not expanded')
    reference = value('productReference')
    category_label = field('interest').locator('option:checked').text_content().strip()
    buyer = dict(name='Local Fixture', company='Mock Buyer', email='buyer@example.invalid',
                 message=f'OFFLINE ONLY {lang} {slug}\nConfirm packaging and documents.',
                 destination='Montréal QC Canada', quantity='3 × 200 L')
    for k, v in buyer.items():
        field(k).fill(v)
    expected = {**buyer, **expect, 'language':lang, 'productReference':reference, 'website':'',
                'documents':DOCS, 'quantity':buyer['quantity'] + ' · ' + pack}
    del expected['packaging']

    def capture(n):
        calls = page.evaluate('window.__localMail')
        check(not calls['faults'] and len(calls['calls']) == n, route, 'unexpected mock state', calls['faults'], n, len(calls['calls']))
        return calls['calls']

    def receipt(state, title):
        page.locator(f'#inquiry-result[data-state="{state}"][aria-busy=false]').wait_for(state='visible')
        check(page.locator('#inquiry-result-title').inner_text().strip() == ui[title], route, 'receipt title', state)
        check(form.is_hidden(), route, 'form stays visible', state)
        fallback = page.locator('#inquiry-email-help a')
        check(fallback.get_attribute('href') == 'mailto:info@energydune.com', route, 'unsafe email URL')
        check(fallback.is_visible() == (state == 'error'), route, 'fallback email visibility')
        if state == 'error':
            for button in ('send', 'copy', 'download'):
                check(page.locator('#' + button + '-inquiry:enabled').is_visible(), route, button, 'not available')
        if state == 'accepted':
            check(page.locator('#inquiry-result-body').inner_text().strip() == ui['inquiryReadyBody'], route, 'receipt body')
            check(page.locator('#send-inquiry').is_hidden(), route, 'retry visible after acceptance')
            edit = page.locator('#edit-inquiry')
            check(edit.text_content().strip() == ui['startAnotherInquiry'], route, 'new enquiry copy')
            check(edit.inner_text().strip() == ui['startAnotherInquiry'].upper(), route, 'new enquiry button')

    def validate_payload(raw, expected_fields):
        payload = json.loads(raw)
        request_id = payload.get('requestId')
        check(request_id and UUID(request_id).version == 4, route, 'missing request UUID')
        check(payload == {**expected_fields, 'requestId':request_id}, route, 'worker body mismatch',
              [k for k in set(payload) | set(expected_fields) if k!='requestId' and payload.get(k)!=expected_fields.get(k)],
              'unexpected fields', sorted(set(payload)-set(expected_fields)-{'requestId'}))
        return payload

    capture(0)
    submit.click()
    receipt('error', 'inquiryUnconfirmed')
    original = capture(1)[0]
    payload = validate_payload(original, expected)
    original_preview = preview.text_content()
    page.locator('#send-inquiry:enabled').click()
    receipt('accepted', 'inquiryReady')
    check(capture(2) == [original,original], route, 'retry did not preserve JSON bytes or requestId')
    text = preview.text_content()
    check(text == original_preview, route, 'preview altered after retry')
    for key in ('name','company','email','preferredBrand','productReference','viscosity','specification','quantity','destination'):
        check(any(line.endswith(': '+expected[key]) for line in text.splitlines()), route, 'preview mismatch', key)
    check(category_label in text and ', '.join(DOCS) in text and text.endswith(buyer['message']), route, 'preview category/docs/message')
    with page.expect_download() as download:
        page.locator('#download-inquiry').click()
    exported = download.value
    check(exported.suggested_filename.endswith('.txt') and not exported.failure(), route, 'failed txt download')
    check(exported.path().read_bytes().decode('utf-8-sig') == text, route, 'export differs from preview')
    exported.delete()

    # Complete a distinct fresh request to prove the prior product, documents and UUID cannot leak.
    page.locator('#edit-inquiry').click()
    submit.wait_for(state='visible')
    check(result.is_hidden(), route, 'accepted result not hidden on new enquiry')
    for k in ('name','company','email','preferredBrand','productReference','viscosity','specification',
              'destination','quantity','packaging','message','website'):
        check(value(k) == '', route, 'not reset', k)
    check(not checked(), route, 'old documents not reset')
    check(value('interest') != category, route, 'old category retained')
    fresh = dict(name='Another Fixture', company='Second Buyer', email='second@example.invalid',
                 message='Second synthetic request only.')
    for k,v in fresh.items():
        field(k).fill(v)
    field('interest').select_option('energy')
    capture(2)
    submit.click()
    receipt('accepted', 'inquiryReady')
    expected_new = {key:'' for key in expected}
    expected_new.update(fresh, interest='energy', language=lang, documents=[])
    new = validate_payload(capture(3)[2], expected_new)
    check(new['requestId'] != payload['requestId'], route, 'request UUID reused')
    fresh_preview = preview.text_content()
    check(fresh['message'] in fresh_preview and not any(expected[k] in fresh_preview for k in
          ('productReference','viscosity','specification','quantity','email','message')), route, 'stale preview')
    print(f'PASS {route}  GET → prefill → mock 502 → same-ID retry 202 → preview/TXT → clean new 202', flush=True)
    return payload


def run_controls(page, origin, lang):
    root = origin + ('/fr' if lang == 'fr' else '')
    original = page.viewport_size
    for width in (320, 390, 768, 1080, 1440):
        page.set_viewport_size({'width':width, 'height':844})
        for path in ('/', '/products/', '/products/sinopec/aw-46/'):
            page.goto(root + path)
            header = page.locator('header.site-header')
            contact = header.locator('.header-contact')
            check(contact.is_visible() and contact.get_attribute('href') == root[len(origin):] + '/mail/', path, width)
            check(header.locator('.quote-header').is_visible(), path, width)
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), path, width, 'page overflow')
            if width < 1080:
                header.locator('.menu-toggle').click()
                check(header.locator('#mobile-nav').is_visible(), path, width)
                page.keyboard.press('Escape')
                check(header.locator('#mobile-nav').is_hidden(), path, width)
            else:
                check(header.locator('.desktop-nav').is_visible(), path, width)
    page.set_viewport_size(original)
    page.goto(root + '/mail/')
    email = page.locator('#inquiry-form input[type=email]')
    for sample in ('a@gmailcom', 'a@example.1', 'a@-shop.example', '.a@example.ca', 'a..b@example.ca'):
        email.fill(sample)
        check(not email.evaluate('e=>e.checkValidity()'), lang, 'invalid address accepted', sample)
    for sample in ('buyer+fleet@orders.example.ca', 'john.doe@sub.example.co.uk', 'qa@site.xn--p1ai'):
        email.fill(sample)
        check(email.evaluate('e=>e.checkValidity()'), lang, 'valid address rejected', sample)
    check(not page.evaluate('window.__localMail.calls.length'), lang, 'validation submitted an enquiry')
    print('PASS', lang, 'responsive header, menu and email validation')


def run_generic_drafts(page, origin, lang, translations):
    """Preserve ordinary and grade-based enquiries in memory across EN/FR switches."""
    mail = {'en': '/mail/', 'fr': '/fr/mail/'}
    other = 'fr' if lang == 'en' else 'en'
    grade = json.loads((ROOT / 'site/enquiry-grades.json').read_text())['passenger']
    loc = page.locator
    fields = {
        'name': 'draft-qa buyer', 'company': 'draft-qa shop', 'email': 'draft-qa@example.invalid',
        'preferredBrand': 'draft-qa brand', 'message': 'draft-qa huile\nsecond line',
        'quantity': 'draft-qa 3 × 20 L', 'destination': 'draft-qa Montréal',
        'specification': 'draft-qa OEM',
    }
    for query in ('', '?category=industrial', '?category=driveline',
                  '?category=passenger&preset=passenger-5w-30'):
        page.goto(origin + mail[lang] + query)
        params = parse_qs(query.lstrip('?'))
        category = params.get('category', [loc('[name=interest]').input_value()])[0]
        preset = 'preset' in params
        if not loc('.inquiry-specs').evaluate('el => el.open'):
            loc('.inquiry-specs summary').click()
        expected = fields.copy()
        if not preset:
            expected.update(productReference='draft-qa reference', viscosity='draft-qa grade')
        for name, value in expected.items():
            loc(f'[name="{name}"]').fill(value)
        loc('[name=packaging]').select_option(label=translations[lang]['packDrum'])
        loc('input[value=SDS]').check()
        for code in (other, lang):
            loc('[data-language-link]').click()
            check(urlsplit(page.url).path == mail[code] and loc('html').get_attribute('lang') == code,
                  query, 'wrong language after switch')
            check(loc('[name=interest]').input_value() == category, query, 'category changed')
            check(loc('[name=packaging] option:checked').get_attribute('data-pack') == 'drum'
                  and loc('input[value=SDS]').is_checked(), query, 'lost packaging or documents')
            if preset and code == other:
                expected.update(productReference=grade[code]['name'], viscosity='SAE 5W-30')
            for name, value in expected.items():
                check(loc(f'[name="{name}"]').input_value() == value, query, 'draft lost', name)
            if preset and code == other:
                category = 'grease'
                loc('[name=interest]').select_option(category)
                expected.update(productReference='', viscosity='')
            if preset:
                link = loc('[data-language-link]').get_attribute('href')
                check('preset' not in parse_qs(urlsplit(link).query), 'discarded preset in language link')
                if code == lang:
                    check('preset' not in parse_qs(urlsplit(page.url).query), 'discarded preset restored')
            exposed = page.evaluate("""JSON.stringify([location.href, sessionStorage, localStorage,
                ...Array.from(document.links, link => link.href)])""")
            check('draft-qa' not in exposed, query, 'draft leaked into a URL or storage')
            check(not page.evaluate('window.__localMail.calls.length'), query, 'unexpected submission')
    print(f'PASS {lang} ordinary and preset drafts, language, category changes and privacy')


def run_topic_drafts(page, origin, lang):
    """Follow every published non-catalogue shortcut without submitting a request."""
    routes = json.loads((ROOT / 'site/content.json').read_text())['pages']
    topics = json.loads((ROOT / 'site/enquiry-topics.json').read_text())
    sources = {'maintenance': ''}
    for category in routes:
        for topic in category[lang].get('buyer_request', {}).get('topics', []):
            sources[topic] = category['slugs'][lang] + '/'
    check(topics.keys() == sources.keys(), 'missing enquiry link')
    prefix = '/fr/' if lang == 'fr' else '/'
    loc = page.locator
    for key, info in topics.items():
        page.goto(origin + prefix + 'products/' + sources[key])
        with page.expect_navigation(wait_until='load'):
            loc(f'article a[href$="&topic={key}"]').click()
        check(urlsplit(page.url).path == prefix + 'mail/', 'wrong form for', key)
        check(loc('[name=interest]').input_value() == info['category'], 'category', key)
        check(loc('[name=productReference]').input_value() == info[lang]['reference'], 'reference', key)
        check(loc('[name=packaging] option:checked').get_attribute('data-pack') == info.get('pack'), 'pack', key)
        loc('[name=message]').fill('draft-qa first line\ndraft-qa second line')
        loc('[data-language-link]').click()
        other = 'en' if lang == 'fr' else 'fr'
        check(loc('[name=productReference]').input_value() == info[other]['reference'], 'translation', key)
        check(loc('.mail-description').inner_text() == info[other]['hint'], 'prompt', key)
        check(loc('[name=message]').input_value() == 'draft-qa first line\ndraft-qa second line', 'draft', key)
        loc('[name=productReference]').fill('draft-qa reference')
        loc('[data-language-link]').click()
        check(loc('[name=productReference]').input_value() == 'draft-qa reference', 'overwrote edit', key)
        loc('[name=interest]').select_option('energy')
        check(loc('[name=productReference]').input_value() == 'draft-qa reference', 'lost buyer reference', key)
        check(not loc('[name=packaging]').input_value(), 'stale suggested pack', key)
        check('topic=' not in page.url and 'topic=' not in loc('[data-language-link]').get_attribute('href'), key)
        check(not page.evaluate("JSON.stringify([location.href,localStorage,sessionStorage]).includes('draft-qa')"),
              'draft leak', key)
    for query in ('category=industrial&topic=cvt', 'category=industrial&topic=compressor&topic=cvt',
                  'category=industrial&topic=compressor&preset=hydraulic-46'):
        page.goto(origin + prefix + 'mail/?' + query)
        check(not loc('[name=productReference]').input_value(), 'conflicting suggestions', query)
    print(f'PASS {lang} {len(topics)} enquiry shortcuts, custom text and conflicting categories')


def run_equipment(page, origin, lang, products):
    """Use the existing catalogue as the oracle for a complete round trip through the selector."""
    route = '/guides/lubricant-selection/'
    prefix = '/fr' if lang == 'fr' else ''
    page.goto(origin + prefix + route)
    loc = page.locator
    loc('[data-machine="mine"]').click()
    loc('#component').select_option('other')
    check(loc('.hub-support').is_visible() and not loc('[data-result]').count(), 'unknown component')
    parts = {'diesel': 'engine', 'hydraulic': 'hydraulics', 'hvi': 'hydraulics',
             'industrial-gear': 'gearbox', 'grease': 'bearings', 'transmission': 'drivetrain'}
    for family, part in parts.items():
        loc('#component').select_option(part)
        loc('#specification').select_option(family)
        ids = [p['slug'] for p in products if p['family'] == family]
        check(loc('[data-result]').evaluate_all('els=>els.map(el=>el.dataset.result)') == ids, family)
        check(loc('[data-reading]:visible').count() == 1, family, 'wrong technical note')
        for slug in ids:
            loc('#oil-grade').select_option(slug)
            check(loc('[data-result]').count() == 1 and loc('[data-result]').get_attribute('data-result') == slug, slug)
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), slug, 'page overflow')
        loc('#oil-grade').select_option('other')
        check(loc('.hub-support').is_visible() and not loc('[data-result]').count(), family, 'unknown grade')
    for family, slug in [('hydraulic', 'aw-46'), ('grease', 'ep-lithium-2')]:
        loc('#component').select_option(parts[family])
        loc('#specification').select_option(family)
        loc('#oil-grade').select_option(slug)
        loc('#grade-results [data-add]').click()
    with page.expect_navigation(wait_until='load'):
        loc('a[data-language-link]').click()
    check(loc('#oil-grade').input_value() == 'ep-lithium-2', 'switch language', page.url)
    loc('[data-reset-equipment]').click()
    check(loc('#component').is_disabled() and not loc('[data-result]').count(), 'reset')
    with page.expect_navigation(wait_until='load'):
        loc('[data-hub-review]').click()
    check(loc('[data-line]').evaluate_all('els=>els.map(el=>el.dataset.line)') == ['aw-46', 'ep-lithium-2'], 'equipment quote')
    page.evaluate('window.duneQuote.save([])')
    print('PASS', lang, 'equipment filters, grade matches, unknowns, language and quote')


def run_navigation(page, origin, lang):
    """Start at the homepage and follow the same list through products and history."""
    root = origin + ('/fr' if lang == 'fr' else '')
    loc = page.locator
    def follow(selector):
        with page.expect_navigation(wait_until='load'):
            loc(selector).first.click()

    def count(n):
        check(loc('.site-header [data-quote-count]').first.inner_text() == str(n), 'wrong badge', page.url)
        mobile = page.viewport_size['width'] <= 740
        check(loc('[data-quote-float]').is_visible() == (mobile and n > 0 and '/mail/' not in page.url),
              'wrong floating link state', page.url)

    page.goto(root + '/')
    count(0)
    follow('.hero-actions [data-quote-link]')
    check(loc('[data-add-product]').is_visible() and not loc('[data-line]').count(), 'empty list picker')
    follow('[data-browse]')
    loc('[data-pick="aw-46"]').click()
    count(1)
    follow('.catalogue-row[href*="/ep-lithium-2/"]')
    toggle = loc('[data-quote-add]')
    for n in (2, 1, 2):
        toggle.click()
        count(n)
    loc('[name=pack]').select_option('cartridge')
    loc('[name=sds]').check()
    page.reload()
    count(2)
    check(toggle.get_attribute('aria-pressed') == 'true', 'lost detail selection')
    follow('.site-header .brand')
    count(2)
    follow('[data-quote-float]' if page.viewport_size['width'] <= 740 else '.site-header [data-quote-link]')
    check(loc('[data-packaging]').last.input_value() == 'cartridge', 'lost grease packaging')
    check(loc('input[value=SDS]').is_checked(), 'lost document preference')
    loc('[data-remove]').first.click()
    loc('[name=email]').fill('private@example.invalid')
    loc('[data-amount]').fill('private amount')
    loc('[name=message]').fill('private note')
    saved = page.evaluate('JSON.stringify([sessionStorage,localStorage,location.href])')
    check('private' not in saved and 'ep-lithium-2' in saved, 'private data in URL or storage')
    page.go_back(wait_until='load')
    count(1)
    follow('.hero-actions [data-quote-link]')
    check(loc('[data-line]').count() == 1 and loc('[data-line]').get_attribute('data-line') == 'ep-lithium-2',
          'wrong product after back')
    loc('[data-remove]').click()
    count(0)
    print(f'PASS {lang} homepage, detail toggle, header, list preferences, privacy and history')


def run_comparison(page, origin, lang):
    """Go from the selection guide to a comparison, its data sheets and a mixed quote."""
    root = origin + ('/fr' if lang == 'fr' else '')
    loc = page.locator
    page.goto(root + '/guides/lubricant-selection/')
    loc('#greasing summary').click()
    with page.expect_navigation(wait_until='load'):
        loc('#greasing a[href$="#compare-grease"]').click()
    loc('#compare-grease[open]').wait_for()
    page.goto(root + '/guides/lubricant-selection/')
    with page.expect_navigation(wait_until='load'):
        loc('#grade-examples a[href$="#compare-grease"]').click()
    table = loc('#compare-grease[open]')
    table.wait_for()
    table.locator('[data-compare-pick="ep-lithium-2"]').click()
    check(loc('[data-pick="ep-lithium-2"]').get_attribute('aria-pressed') == 'true', 'selection not synced')
    loc('[data-finder] input').fill('ISO VG 46')
    check(loc('.catalogue-row:visible').count() == 2, 'expected two hydraulic classes')
    for slug in ('aw-46', 'l-hv-46'):
        loc(f'[data-pick="{slug}"]').click()
    check(all(model in loc('[data-picked]').inner_text() for model in ('AW 46', 'L-HV 46')), 'ambiguous grade')
    for selector in ('[data-keywords][href*="/aw-46/"]', '[data-model][href*="/l-hv-46/"]',
                     '.resource-links a[href*="#compare-hvi"]'):
        with page.expect_navigation(wait_until='load'):
            loc(selector).click()
    loc('#compare-hvi[open]').wait_for()
    with page.expect_navigation(wait_until='load'):
        loc('[data-review]').click()
    ids = loc('[data-line]').evaluate_all('(els)=>els.map(row=>row.dataset.line)')
    check(ids == ['ep-lithium-2', 'aw-46', 'l-hv-46'], 'lost comparison selection', ids)
    grease = loc('[data-line="ep-lithium-2"]')
    grease.locator('[data-packaging]').select_option('cartridge')
    check(not loc('[data-line="aw-46"] option[value=cartridge]').count(), 'oil cartridge')
    check(not grease.locator('option[value=tote]').count(), 'grease tote')
    for code in (lang, 'fr' if lang == 'en' else 'en'):
        for slug in ('ep-lithium-2', 'l-hv-46', 'aw-46'):
            pdf = loc(f'[data-line="{slug}"] a[download]')
            check(pdf.get_attribute('href') == f'/documents/sinopec/{slug}-{code}.pdf', 'wrong PDF')
        check(grease.locator('[data-packaging]').input_value() == 'cartridge', 'lost packaging')
        loc('[data-language-link]').click()
    notes = loc('[name=message]')
    notes.fill('x' * 5000)
    check(notes.evaluate('el => el.validity.customError'), 'missing length guard')
    notes.fill('sample')
    check(notes.evaluate('el => el.validity.valid'), 'sticky length guard')
    for _ in range(3):
        loc('[data-remove]').first.click()
    check(not loc('[data-line]').count() and not page.evaluate("sessionStorage.getItem('dune.quote.v1')"),
          'empty selection was not cleared')
    print(f'PASS {lang} selection guide, grade comparison, hydraulic cross-links, packaging, PDF and notes')


def run_delivery_shortcuts(page, origin, lang):
    """Check real anchors, list merging, preserved preferences and explicit shared lists."""
    root = origin + ('/fr' if lang == 'fr' else '')
    loc = page.locator

    def follow(selector):
        with page.expect_navigation(wait_until='load'):
            loc(selector).click()

    def expect_ids(*slugs):
        found = loc('[data-line]').evaluate_all('rows=>rows.map(r=>r.dataset.line)')
        check(found == list(slugs), 'unexpected list after navigation', found)

    page.goto(root + '/mail/')
    follow('[data-list-start] a')
    loc('[data-add-product]').wait_for()
    check(loc('[data-list-start]').is_hidden(), 'starter still shown on active list')
    loc('[data-add-product]').select_option('aw-68')
    loc('[data-packaging]').select_option('drum')
    loc('input[value=SDS]').check()
    page.goto(root + '/guides/lubricant-selection/')
    follow('article a[href$="#hydraulic-enquiry"]')
    check(page.evaluate('location.hash') == '#hydraulic-enquiry', 'wrong example')
    follow('#hydraulic-enquiry a[href$="#delivery-details"]')
    follow('#delivery-details [data-quote-include]')
    expect_ids('aw-68', 'aw-46', 'ep-lithium-2')
    category = '/products/lubrifiants-industriels/' if lang == 'fr' else '/products/industrial-lubricants/'
    for _ in range(2):
        page.goto(root + category)
        follow('#iso-vg-46 [data-quote-include]')
        expect_ids('aw-68', 'aw-46', 'ep-lithium-2', 'l-hv-46')
        check(loc('[data-packaging]').first.input_value() == 'drum', 'packaging lost')
        check(loc('input[value=SDS]').is_checked(), 'document request lost')
    page.goto(root + '/mail/?items=aw-32')
    expect_ids('aw-32')
    loc('[data-remove]').click()
    print(f'PASS {lang} guide, delivery anchors, quote list merge and shared URL')


def run_clean_routes(page, origin, lang):
    """Restore shared links, including with blocked storage, without crawlable selections."""
    root = origin + ('/fr' if lang == 'fr' else '')
    loc = page.locator

    def clean(*ids):
        check(page.evaluate("""() => [location, ...document.links].every(link => {
            const u = new URL(link.href);
            return !u.searchParams.has('items') && !u.searchParams.has('quote');
        })"""), 'selection leaked into a query', page.url)
        check(page.evaluate('duneQuote.current.ids') == list(ids), 'unexpected selection', page.url)

    page.goto(root + '/products/sinopec/?items=aw-46%2Cinvalid%2Caw-46#compare-hydraulic')
    clean('aw-46')
    check(loc('#compare-hydraulic').evaluate('el=>el.open'), 'comparison anchor lost')
    with page.expect_navigation(wait_until='load'):
        loc('[data-keywords][href*="/ep-lithium-2/"]').click()
    clean('aw-46')
    check(loc('form[data-quote] [name=item]').input_value() == 'ep-lithium-2'
          and not loc('form[data-quote] [name=items]').count(), 'GET fallback changed')
    loc('[name=pack]').select_option('cartridge')
    loc('[name=sds]').check()
    with page.expect_navigation(wait_until='load') as ticket:
        loc('form[data-quote] button[type=submit]').click()
    check(not urlsplit(ticket.value.url).query, 'selection sent in GET')
    clean('ep-lithium-2', 'aw-46')
    check(loc('[data-packaging]').first.input_value() == 'cartridge' and loc('input[value=SDS]').is_checked(),
          'initial pack or document preference lost')
    loc('.quote-header').click()
    check(urlsplit(page.url).fragment.startswith('items='), 'lost shareable link')
    page.reload()
    clean('ep-lithium-2', 'aw-46')
    page.goto(root + '/products/sinopec/aw-32/#items=l-hv-32%2Caw-46')
    clean('l-hv-32', 'aw-46')
    loc('[data-quote-add]').click()
    loc('[data-quote-add]').click()
    page.reload()
    clean('l-hv-32', 'aw-46')
    with page.expect_navigation(wait_until='load') as single:
        loc('form[data-quote] button[type=submit]').click()
    check(parse_qs(urlsplit(single.value.url).query).get('item') == ['aw-32']
          and loc('[data-quote-list]').is_hidden(), 'removed product re-added to list')
    page.evaluate('duneQuote.save([])')
    print('PASS', lang, 'clean links, fragment and legacy sharing, groups, preferences and removal')


def run_list(page, origin, lang):
    """Exercise the real list controls, with the same fetch mock as a single enquiry."""
    prefix = '/fr/' if lang == 'fr' else '/'
    page.goto(origin + prefix + 'products/sinopec/')
    loc = page.locator
    selected = [('aw-46', '3 × 200 L', 'drum'), ('tulux-t700-15w-40', '7 × 20 L', 'pail')]
    for slug, _, _ in selected:
        loc(f'[data-pick="{slug}"]').click()
    with page.expect_navigation(wait_until='load'):
        loc('[data-review]').click()
    check(loc('[data-line]').count() == 2, lang, 'quote selection')
    for slug, amount, pack in selected:
        row = loc(f'[data-line="{slug}"]')
        row.locator('[data-amount]').fill(amount)
        row.locator('[data-packaging]').select_option(value=pack)
    for field, value in [('name', 'Test'), ('email', 'buyer@example.invalid'), ('company', 'Offline QA')]:
        loc(f'[name="{field}"]').fill(value)
    loc('[name=documents]').first.check()
    for _ in range(2):
        loc('[data-language-link]').click()
        route = urlsplit(page.url)
        check(not route.query and parse_qs(route.fragment, keep_blank_values=True) == {
            'items': [','.join(slug for slug, _, _ in selected)]}, 'unexpected draft parameters')
        check(loc('[name=email]').input_value() == 'buyer@example.invalid', 'draft lost')
    loc('[data-add-product]').select_option('aw-68')
    loc('[data-line="aw-68"] button').click()
    loc('#inquiry-form button[type=submit]').click()
    loc('#inquiry-result[data-state=error]').wait_for()
    check(loc('[data-quote-count]').first.inner_text() == '2', 'failed request lost list')
    loc('#send-inquiry').click()
    loc('#inquiry-result[data-state=accepted]').wait_for()
    check(loc('[data-quote-count]').first.inner_text() == '0', 'accepted list not cleared')
    calls = page.evaluate('window.__localMail.calls')
    check(len(calls) == 2 and calls[0] == calls[1], lang, 'multi-item retry')
    data = json.loads(calls[0])
    check(data['interest'] == 'industrial' and data['documents'] == ['TDS / PDS'], lang, 'routing')
    packs = ('Fût', 'Seau') if lang == 'fr' else ('Drum', 'Pail')
    check(data['message'].count('SINOPEC') == 2 and 'AW 68' not in data['message'], 'stale line')
    for i, (_, amount, _) in enumerate(selected):
        check(amount + ' · ' + packs[i] in data['message'], lang, 'missing quantity or packaging')
    check(data['message'] in loc('#inquiry-preview').text_content(), 'list preview')
    loc('#edit-inquiry').click()
    check(loc('[data-quote-list]').is_hidden() and not loc('[data-line]').count(), 'list reset')
    check(loc('[name=message]').evaluate('el=>el.required && el.maxLength===5000'), 'single form restored')
    print(f'PASS {lang} multi-product list, language switch, retry, preview and reset')


def main():
    products = json.loads((ROOT / 'site/sinopec.json').read_text())
    trans = json.loads((ROOT / 'site/ui-copy.json').read_text())
    check(products and len(products) == len({p['slug'] for p in products}), 'expected unique SINOPEC records')
    check(CHROMIUM, 'system Chromium required')
    captured, errors, blocked_writes, external = [], [], [], []
    with ThreadingHTTPServer(('127.0.0.1',0), partial(QuietServer,directory=str(ROOT))) as srv:
        origin = f'http://127.0.0.1:{srv.server_port}'
        thread = threading.Thread(target=srv.serve_forever,daemon=True)
        thread.start()

        def only_local(route):
            req=route.request
            if req.method!='GET':
                blocked_writes.append(req.method)
            elif req.url.startswith(origin + '/'):
                route.continue_()
                return
            else:
                external.append(req.resource_type)
            route.abort()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=CHROMIUM,headless=True,
                    args=['--disable-background-networking','--disable-component-update',
                          '--disable-quic','--dns-prefetch-disable','--no-proxy-server',
                          '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'])
                try:
                    ctx = browser.new_context(accept_downloads=True, service_workers='block', reduced_motion='reduce',
                                              extra_http_headers={'DNT': '1'})
                    ctx.route('**/*', only_local)
                    if hasattr(ctx,'route_web_socket'):
                        ctx.route_web_socket('**/*',lambda socket:socket.close())
                    ctx.add_init_script(MOCK)
                    page = ctx.new_page()
                    page.set_default_timeout(6500)
                    page.on('pageerror', lambda exc: errors.append(str(exc)))
                    for lang in ('en','fr'):
                        page.set_viewport_size({'width':1366 if lang=='en' else 390,'height':920})
                        run_controls(page, origin, lang)
                        run_generic_drafts(page, origin, lang, trans)
                        run_topic_drafts(page, origin, lang)
                        run_equipment(page, origin, lang, products)
                        run_navigation(page, origin, lang)
                        run_comparison(page, origin, lang)
                        run_delivery_shortcuts(page, origin, lang)
                        run_clean_routes(page, origin, lang)
                        blocked = ctx.new_page()
                        blocked.on('pageerror', lambda exc: errors.append(str(exc)))
                        blocked.add_init_script("""Object.defineProperty(window, 'sessionStorage', {
                            get() { throw new DOMException('Unavailable', 'SecurityError') }
                        })""")
                        run_clean_routes(blocked, origin, lang)
                        run_equipment(blocked, origin, lang, products)
                        blocked.close()
                        run_list(page, origin, lang)
                        for record in products:
                            captured.append(run_one(page,origin,lang,record,trans[lang]))
                            check(not errors and not blocked_writes, 'browser error or unexpected network writes',errors,blocked_writes)
                    ctx.close()
                finally:
                    browser.close()
        finally:
            srv.shutdown()
            thread.join()
    check(len(captured) == len({c['requestId'] for c in captured}) == 2 * len(products), 'UUID collision across forms')
    print(f'Passed {len(captured)} journeys. Retry, export and form reset verified with no live submissions.')


if __name__ == '__main__':
    main()
