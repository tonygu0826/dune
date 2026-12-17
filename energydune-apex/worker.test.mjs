import assert from 'node:assert/strict';
import { after, mock, test } from 'node:test';
import { readFileSync } from 'node:fs';
import apex from './worker.mjs';

const site = 'https://energydune.com';
const staging = 'https://energydune-apex.tonygu0826.workers.dev';
const outbound = mock.method(globalThis, 'fetch', async () => { throw Error('Public network disabled'); });
after(() => {
  const count = outbound.mock.callCount();
  outbound.mock.restore();
  assert.equal(count, 0);
});

function request(path, { origin = site, method = 'POST', headers = {}, body } = {}) {
  const r = new Request(origin + path, {
    method, headers: { Origin: site, ...headers }, body, duplex: 'half',
  });
  return r;
}

function fixture(respond = () => new Response(null, { status: 204 })) {
  const calls = [];
  const service = name => ({ fetch(req) {
    calls.push({ name, req });
    return respond(req);
  } });
  const env = { ENQUIRIES: service('ENQUIRIES'), INSIGHTS: service('INSIGHTS') };
  return { calls, send: (path, opts) => apex.fetch(request(path, opts), env), env };
}

test('only the production HTTPS API route and two bindings are enabled, with no keys or persistence', () => {
  const text = readFileSync(new URL('./wrangler.toml', import.meta.url), 'utf8');
  assert.match(text, /workers_dev = false/);
  const route = 'routes = [{ pattern = "https://energydune.com/api/*", zone_name = "energydune.com" }]';
  assert.ok(text.split('\n').includes(route));
  assert.match(text, /preview_urls = false/);
  assert.match(text, /\[observability\]\s+enabled = false/);
  assert.match(text, /binding = "ENQUIRIES"\s+service = "energydune-enquiries"/);
  assert.match(text, /binding = "INSIGHTS"\s+service = "energydune-insights"/);
  assert.doesNotMatch(text.replace(route, ''), /\broutes?\b|d1_databases|\[vars\]|RESEND_API_KEY/);
});

test('only the four exact HTTPS paths and allowed methods invoke a service', async () => {
  const { calls, send } = fixture();
  for (const path of ['/api', '/api/', '/api/analytics/', '/api/Enquiries', '/api/enquiries/health/',
    '/api/analytics?x=1', '/api/enquiries?', '/api/enquiries#frag', '/api/enquiries%2Fhealth',
    '/api//analytics', '/api/enquiries/other', '/events', '/health', '/api/__proto__']) {
    assert.equal((await send(path)).status, 404, path);
  }
  for (const origin of ['https://www.energydune.com', 'https://energydune.com:8443', 'http://energydune.com',
    'https://invalid.example', 'https://energydune-apex.other.workers.dev']) {
    assert.equal((await send('/api/enquiries', { origin })).status, 404, origin);
  }
  for (const [path, method] of [['/api/enquiries', 'GET'], ['/api/analytics', 'PUT'],
    ['/api/enquiries/health', 'POST'], ['/api/analytics/health', 'HEAD']]) {
    const res = await send(path, { method });
    assert.equal(res.status, 405);
    assert.ok(res.headers.get('Allow'));
    assert.equal(res.headers.get('Cache-Control'), 'no-store');
  }
  assert.equal(calls.length, 0);
});

test('health uses each binding on both hosts and preserves downstream errors', async () => {
  for (const origin of [site, staging]) {
    for (const [path, method, service] of [
      ['enquiries', 'GET', 'ENQUIRIES'], ['enquiries', 'HEAD', 'ENQUIRIES'], ['analytics', 'GET', 'INSIGHTS'],
    ]) {
      const { calls, send } = fixture(() => new Response(method === 'HEAD' ? null : 'unavailable', { status: 503 }));
      const res = await send('/api/' + path + '/health', { method, origin });
      assert.equal(res.status, 503);
      assert.equal(await res.text(), method === 'HEAD' ? '' : 'unavailable');
      assert.equal(calls.length, 1);
      assert.equal(calls[0].name, service);
      assert.equal(calls[0].req.url, site + '/health');
      assert.equal(calls[0].req.method, method);
    }
  }
});

test('the production body remains a stream with unchanged bytes, headers and reply', async () => {
  let close;
  const bytes = new TextEncoder().encode('{"message":"Énergie 🌍","requestId":"mock"}');
  const stream = new ReadableStream({ start(controller) {
    controller.enqueue(bytes.slice(0, 8));
    close = () => { controller.enqueue(bytes.slice(8)); controller.close(); };
  } });
  const { calls, send } = fixture(() => Response.json({ status: 'accepted', requestId: 'mock' }, {
    status: 202, headers: { 'Cache-Control': 'public, max-age=600' },
  }));
  const res = await send('/api/enquiries', { body: stream, headers: {
    'Content-Type': 'application/json', 'Content-Length': String(bytes.length),
    'CF-Connecting-IP': '192.0.2.37', 'X-Real-IP': '192.0.2.99', 'X-Forwarded-For': '192.0.2.98',
    Cookie: 'private=example', Authorization: 'private', 'Proxy-Authorization': 'secret',
    Referer: site + '/mail/?private=example', 'X-Private': 'example',
  } });
  assert.equal(calls.length, 1);
  const [{ req, name }] = calls;
  assert.equal(name, 'ENQUIRIES');
  assert.equal(req.url, site + '/enquiries');
  assert.equal(req.redirect, 'manual');
  assert.equal(req.bodyUsed, false);
  close();
  assert.deepEqual(new Uint8Array(await req.arrayBuffer()), bytes);
  for (const header of ['CF-Connecting-IP', 'X-Real-IP']) assert.equal(req.headers.get(header), '192.0.2.37');
  for (const header of ['Cookie', 'Authorization', 'Proxy-Authorization', 'Referer', 'X-Private', 'X-Forwarded-For']) {
    assert.ok(!req.headers.has(header), header);
  }
  assert.equal(req.headers.get('Content-Type'), 'application/json');
  assert.equal(req.headers.get('Content-Length'), String(bytes.length));
  assert.equal(req.headers.get('Origin'), site);
  assert.equal(res.status, 202);
  assert.equal(res.headers.get('Cache-Control'), 'no-store');
  assert.deepEqual(await res.json(), { status: 'accepted', requestId: 'mock' });
});

test('analytics keeps privacy preferences, content encoding and origin without deriving an IP from callers', async () => {
  const { calls, send } = fixture();
  const res = await send('/api/analytics', { headers: {
    DNT: '1', 'Sec-GPC': '1', 'Content-Encoding': 'gzip', 'Content-Type': 'text/plain;charset=UTF-8',
    Origin: 'https://other.invalid', 'X-Real-IP': '192.0.2.45', 'X-Forwarded-For': '192.0.2.77',
  }, body: '{}' });
  assert.equal(res.status, 204);
  const [{ req, name }] = calls;
  assert.equal(name, 'INSIGHTS');
  assert.equal(req.url, site + '/events');
  assert.equal(req.headers.get('DNT'), '1');
  assert.equal(req.headers.get('Sec-GPC'), '1');
  assert.equal(req.headers.get('Content-Encoding'), 'gzip');
  assert.equal(req.headers.get('Origin'), 'https://other.invalid');
  assert.equal(req.headers.get('CF-Connecting-IP'), null);
  assert.equal(req.headers.get('X-Real-IP'), null);
  assert.equal(await req.text(), '{}');
  for (const header of ['Cookie', 'Authorization']) {
    assert.equal((await send('/api/analytics', { headers: { [header]: 'example' } })).status, 403);
  }
  assert.equal(calls.length, 1);
});

test('the temporary host only forwards rejected MIME probes with empty bodies', async () => {
  for (const endpoint of ['/api/enquiries', '/api/analytics']) {
    const { calls, send } = fixture(() => new Response(null, { status: 415 }));
    for (const type of ['application/json', 'text/plain', 'text/plain;charset=UTF-8', 'application/octet-stream;ext=x']) {
      const res = await send(endpoint, { origin: staging, headers: { 'Content-Type': type }, body: '{"dummy":true}' });
      assert.equal(res.status, 403);
    }
    assert.equal(calls.length, 0);
    const probe = await send(endpoint, { origin: staging, headers: {
      'Content-Type': 'application/octet-stream', 'Content-Encoding': 'gzip', 'Content-Length': '10',
    }, body: 'discard me' });
    assert.equal(probe.status, 415);
    assert.equal(calls.length, 1);
    const [{ req }] = calls;
    assert.equal(req.body, null);
    assert.equal(req.headers.get('Content-Type'), 'application/octet-stream');
    assert.equal(req.headers.get('Content-Length'), null);
    assert.equal(req.headers.get('Content-Encoding'), null);
  }
});

test('preflight and rate-limit responses retain downstream CORS, Retry-After and status', async () => {
  for (const origin of [site, staging]) {
    for (const endpoint of ['/api/analytics', '/api/enquiries']) {
      const { calls, send } = fixture(req => new Response(null, {
        status: req.method === 'OPTIONS' ? 204 : 429,
        headers: { 'Access-Control-Allow-Origin': site, 'Vary': 'Origin', 'Retry-After': '60' },
      }));
      const response = await send(endpoint, { origin, method: 'OPTIONS', headers: {
        'Access-Control-Request-Method': 'POST', 'Access-Control-Request-Headers': 'Content-Type',
      } });
      assert.equal(response.status, 204);
      assert.equal(response.headers.get('Access-Control-Allow-Origin'), site);
      assert.equal(response.headers.get('Vary'), 'Origin');
      assert.equal(calls[0].req.headers.get('Access-Control-Request-Method'), 'POST');
      assert.equal(calls[0].req.headers.get('Access-Control-Request-Headers'), 'Content-Type');
      const limited = await send(endpoint, { origin, headers: { 'Content-Type': 'application/octet-stream' } });
      assert.equal(limited.status, 429);
      assert.equal(limited.headers.get('Retry-After'), '60');
      assert.equal(calls.length, 2);
    }
  }
});

test('no exception, redirect or missing binding can retry or fall back to a public request', async () => {
  for (const target of ['/api/enquiries', '/api/analytics']) {
    for (const [status, fn] of [
      [503, () => { throw Error('private failure detail'); }],
      [502, () => Response.redirect('https://other.invalid', 307)],
    ]) {
      const { calls, send } = fixture(fn);
      const response = await send(target);
      assert.equal(calls.length, 1);
      assert.equal(response.status, status);
      assert.equal(await response.text(), '');
      assert.equal(response.headers.has('Location'), false);
      assert.equal(response.headers.get('Cache-Control'), 'no-store');
    }
    assert.equal((await apex.fetch(request(target), {})).status, 503);
  }
});

test('the DNS transition probe never calls a binding or returns a body', async () => {
  const { send, calls } = fixture();
  const result = await send('/api/enquiries', { method: 'HEAD' });
  assert.equal(result.status, 204);
  assert.equal(result.headers.get('Cache-Control'), 'no-store');
  assert.equal(result.body, null);
  assert.equal((await send('/api/enquiries?extra', { method: 'HEAD' })).status, 404);
  assert.equal((await send('/api/analytics', { method: 'HEAD' })).status, 405);
  assert.equal(calls.length, 0);
});
