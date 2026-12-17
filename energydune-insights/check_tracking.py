"""Offline Chromium regression. Run against a built checkout with --site PATH."""
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import json
import mimetypes
import shutil
from playwright.sync_api import sync_playwright

SITE = 'https://energydune.com'
POST = 'https://energydune-insights.tonygu0826.workers.dev/events'
MAIL = 'https://energydune-enquiries.tonygu0826.workers.dev/enquiries'
FIELDS = {'event', 'source', 'lang', 'page', 'product', 'first'}
CORS = {'Access-Control-Allow-Origin': SITE, 'Access-Control-Allow-Methods': 'POST',
        'Access-Control-Allow-Headers': 'Content-Type'}


def check(browser, root, mode='default'):
    events, errors, attempts = [], [], []
    ctx = browser.new_context(service_workers='block')
    ctx.set_default_timeout(5000)
    if mode == 'storage':
        ctx.add_init_script("Object.defineProperty(window, 'localStorage', {get(){throw Error('unavailable')}});")
    if mode == 'dnt':
        ctx.add_init_script("Object.defineProperty(navigator, 'doNotTrack', {value: '1'});")
    if mode == 'gpc':
        ctx.add_init_script("Object.defineProperty(navigator, 'globalPrivacyControl', {value: true});")

    def intercept(route):
        req = route.request
        if req.url in (POST, MAIL) and req.method == 'OPTIONS':
            return route.fulfill(status=204, headers=CORS)
        if req.url == POST:
            assert req.method == 'POST'
            headers = req.all_headers()
            assert headers.get('origin') == SITE and 'referer' not in headers and 'cookie' not in headers
            assert headers['content-type'].lower() == 'text/plain;charset=utf-8'
            if mode == 'failure':
                return route.abort()
            rec = json.loads(req.post_data)
            assert set(rec) == FIELDS
            assert 'PRIVATE' not in req.post_data and '@' not in req.post_data
            events.append(rec)
            return route.fulfill(status=204, headers=CORS)
        if req.url == MAIL:
            assert req.method == 'POST'
            key = json.loads(req.post_data)['requestId']
            attempts.append(key)
            if len(attempts) in (1, 2):
                return route.fulfill(status=503, json={'code': 'service_unavailable'}, headers=CORS)
            return route.fulfill(status=202, json={'status': 'accepted', 'requestId': key}, headers=CORS)
        if req.method == 'GET' and req.url.startswith(SITE + '/'):
            file = root / urlsplit(req.url).path.lstrip('/')
            if file.is_dir():
                file /= 'index.html'
            if file.is_file() and file.resolve().is_relative_to(root):
                return route.fulfill(status=200, body=file.read_bytes(), content_type=mimetypes.guess_type(str(file))[0])
        return route.abort()

    ctx.route('**/*', intercept)
    p = ctx.new_page()
    p.on('pageerror', lambda error: errors.append(str(error)))
    p.add_init_script("""window.policyErrors = [];
        document.addEventListener('securitypolicyviolation', e => window.policyErrors.push(e.violatedDirective))""")

    def settle():
        p.wait_for_timeout(75)
        assert not errors, errors
        assert not p.evaluate('window.policyErrors'), p.evaluate('window.policyErrors')

    if mode == 'default':
        p.goto(SITE + '/?ignored=PRIVATE', referer='https://www.google.ca/search?q=PRIVATE')
        settle()
        assert events == [dict(event='view', lang='en', source='google', page='home', product='none', first=True)], events
        btn = p.locator('[data-feature-pick="aw-46"]')
        btn.click()
        btn.click()
        settle()
        assert [e['event'] for e in events] == ['view', 'add'], events
        p.goto(SITE + '/products/sinopec/')
        p.locator('[data-pick="aw-32"]').click()
        p.locator('[data-pick="aw-32"]').click()
        p.goto(SITE + '/fr/products/sinopec/aw-46/')
        p.locator('[data-quote-add]').click()
        with p.expect_download():
            p.locator('a.sheet-download').click()
        settle()
        assert [e['event'] for e in events] == ['view', 'add', 'view', 'add', 'view', 'add', 'document'], events
        assert events[-1]['lang'] == 'fr' and events[-1]['product'] == 'aw-46'
        assert sum(e['first'] for e in events) == 1
        assert all(e['source'] == 'google' for e in events)
        p.goto(SITE + '/mail/?item=aw-32&ref=PRIVATE')
        settle()
        assert events[-1]['product'] == 'aw-32', events[-1]

    p.goto(SITE + '/fr/mail/?items=aw-46,aw-32&notes=PRIVATE')
    p.locator('[data-add-product]').select_option('l-hv-46')
    for field, value in [('name', 'PRIVATE'), ('company', 'PRIVATE'), ('email', 'PRIVATE@example.invalid'),
                         ('message', 'PRIVATE text')]:
        p.locator(f'[name="{field}"]').fill(value)
    for amount in p.locator('[data-amount]').all():
        amount.fill('PRIVATE units')
    p.locator('#inquiry-form [type=submit]').click()
    for state in ('error', 'accepted'):
        p.wait_for_selector('#inquiry-result[data-state=error]')
        p.locator('#send-inquiry').click()
        p.wait_for_selector(f'#inquiry-result[data-state={state}]')
    settle()
    assert len(attempts) == 3 and len(set(attempts)) == 1
    if mode == 'default':
        assert [e['event'] for e in events[-6:]] == ['view', 'start', 'add', 'submit', 'failed', 'accepted'], events
        assert all(e['product'] == 'multi' for e in events[-3:])
        p.goto(SITE + '/privacy-fr.html')
        box = p.locator('[data-stats-opt-out]')
        box.check()
        before = len(events)
        p.goto(SITE + '/fr/')
        settle()
        assert len(events) == before
        assert not p.evaluate("localStorage.getItem('dune.stats.day')")
        assert not p.evaluate("sessionStorage.getItem('dune.stats.source')")
        p.goto(SITE + '/privacy.html')
        box.uncheck()
        p.goto(SITE + '/')
        settle()
        assert len(events) == before + 1
    else:
        assert not events
        if mode in ('dnt','gpc','storage'):
            p.goto(SITE + '/privacy.html')
            box = p.locator('[data-stats-opt-out]')
            assert box.is_checked() and box.is_disabled()
    print(mode, 'OK', len(events), 'events,', len(attempts), 'offline mail attempts')
    ctx.close()


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--site', type=Path, required=True)
    root = args.parse_args().site.resolve()
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=shutil.which('chromium'), args=['--disable-background-networking'])
        for mode in ('default', 'failure', 'storage', 'dnt', 'gpc'):
            check(browser, root, mode)
        browser.close()
