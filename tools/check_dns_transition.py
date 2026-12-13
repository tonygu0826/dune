"""Offline-only test of the temporary enquiry route. All browser requests are intercepted."""
from pathlib import Path
from urllib.parse import urlsplit
import json
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://energydune.com'
PRIMARY = SITE + '/api/enquiries'
ORIGINAL = 'https://energydune-enquiries.tonygu0826.workers.dev/enquiries'
CUTOFF = '2026-12-16T05:00:00Z'
CASES = ('primary', 'github', 'proxy', 'plain404', 'server_error', 'network_error',
         'redirect', 'timeout', 'expired', 'invalid_meta', 'wrong_page', 'www',
         'post_error', 'github_post_error', 'expiry_during_probe', 'expiry_on_retry')


def exercise(browser, lang, case):
    origin = 'https://www.energydune.com' if case == 'www' else SITE
    path = '/fr/mail/' if lang == 'fr' else '/mail/'
    headers = {'Access-Control-Allow-Origin': SITE, 'Access-Control-Allow-Methods': 'POST',
               'Access-Control-Allow-Headers': 'Content-Type'}
    probes, writes, errors, pending = [], [], [], []
    ctx = browser.new_context(service_workers='block', reduced_motion='reduce')
    ctx.add_cookies([{'name': 'private', 'value': 'must-not-send', 'url': url}
                     for url in (SITE, ORIGINAL)])
    ctx.add_init_script(f"""
      Object.defineProperty(navigator,'doNotTrack',{{value:'1'}});
      window.cutoff = Date.parse('{CUTOFF}');
      window.qaTime = window.cutoff - {0 if case == 'expired' else 10000};
      Date.now = () => window.qaTime;
    """)
    page = ctx.new_page()
    page.set_default_timeout(5000)
    page.on('pageerror', lambda e: errors.append(str(e)))

    def intercept(route):
        r = route.request
        if r.method == 'GET' and r.url.startswith(origin + '/'):
            relative = urlsplit(r.url).path.lstrip('/')
            target = (ROOT / relative).resolve()
            if target.is_dir():
                target /= 'index.html'
            if target.is_file() and ROOT in target.parents:
                return route.fulfill(path=target)
        h = r.all_headers()
        assert not any(k in h for k in ('referer', 'cookie', 'authorization'))
        if r.method == 'HEAD' and r.url == PRIMARY:
            assert not r.post_data and 'content-type' not in h
            probes.append(r.url)
            if case == 'network_error':
                return route.abort()
            if case == 'timeout':
                pending.append(route)
                return
            if case == 'redirect':
                return route.fulfill(status=307, headers={'Location': SITE + '/wrong'})
            if case == 'expiry_during_probe':
                page.evaluate('window.qaTime=window.cutoff')
            status = {'primary': 204, 'post_error': 204, 'server_error': 503}.get(case, 404)
            probe = {} if case == 'plain404' else {'X-GitHub-Request-Id': 'fake-id'}
            if case == 'proxy':
                probe['CF-Ray'] = 'fake-ray'
            return route.fulfill(status=status, headers=probe)
        if r.method == 'OPTIONS' and r.url == ORIGINAL:
            return route.fulfill(status=204, headers=headers)
        if r.method == 'POST' and r.url in (PRIMARY, ORIGINAL):
            assert h['origin'] == SITE and h['content-type'] == 'application/json'
            writes.append((r.url, r.post_data))
            data = json.loads(r.post_data)
            assert data['email'] == 'fixture@example.invalid' and data['language'] == lang
            if case in ('github_post_error', 'post_error', 'expiry_on_retry') and len(writes) == 1:
                return route.fulfill(status=404, json={'code': 'not_found'}, headers={**headers, 'X-GitHub-Request-Id': 'fake-id'})
            return route.fulfill(status=202, json={'status': 'accepted', 'requestId': data['requestId']}, headers=headers)
        errors.append((r.method, r.url))
        route.abort()

    ctx.route('**/*', intercept)
    try:
        page.goto(origin + path)
        if case == 'invalid_meta':
            page.locator('meta[name="dune-enquiry-endpoint"]').evaluate('el => el.content += "?unexpected"')
        if case == 'wrong_page':
            page.evaluate('history.replaceState(null,"","/elsewhere/")')
        for name, value in dict(name='Local', company='Example', email='fixture@example.invalid', message='Offline').items():
            page.locator(f'#inquiry-form [name="{name}"]').fill(value)
        assert not probes and not writes
        page.locator('#inquiry-form button[type=submit]').click()
        retry = case in ('github_post_error', 'post_error', 'expiry_on_retry')
        failed = case in ('www', 'invalid_meta')
        state = 'error' if retry or failed else 'accepted'
        page.locator(f'#inquiry-result[data-state="{state}"]').wait_for()
        for delayed in pending:
            delayed.abort()
        assert len(writes) == (0 if failed else 1), (case, writes)
        if not failed:
            legacy = case in ('github', 'github_post_error', 'expiry_on_retry')
            assert writes[0][0] == (ORIGINAL if legacy else PRIMARY), (case, writes[0][0])
        if retry:
            if case == 'expiry_on_retry':
                page.evaluate('window.qaTime=window.cutoff')
            page.locator('#send-inquiry').click()
            page.locator('#inquiry-result[data-state="accepted"]').wait_for()
            assert len(writes) == 2 and writes[0][1] == writes[1][1]
            assert writes[1][0] == (PRIMARY if case == 'expiry_on_retry' else writes[0][0])
        assert len(probes) == (0 if failed or case in ('expired', 'wrong_page') else 1)
        assert not errors, errors
        print('PASS', lang, case, 'HEAD', len(probes), 'POST', len(writes), flush=True)
    finally:
        ctx.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),
            args=['--disable-background-networking', '--disable-component-update', '--disable-quic',
                  '--dns-prefetch-disable', '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND'])
        try:
            for lang in ('en', 'fr'):
                for case in CASES:
                    exercise(browser, lang, case)
        finally:
            browser.close()
    print('Passed', len(CASES) * 2, 'offline routing checks.')
