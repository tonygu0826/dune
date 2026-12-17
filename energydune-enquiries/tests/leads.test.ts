import { checkDelivery } from '../src/delivery.ts';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { after, afterEach, beforeEach, mock, test } from 'node:test';
import worker, { handleRequest, type Env, type ProviderFetch } from '../src/index.ts';
import { purgeExpiredLeads, type LeadStore } from '../src/leads.ts';
import { isEmail } from '../src/validation.ts';

const migration = readFileSync(new URL('../migrations/0001_leads.sql', import.meta.url), 'utf8');
const buyer = {
  requestId: '8b3c1f56-a9d4-42bd-9a28-72eb799e6c3d', language: 'en',
  email: 'buyer+tag@orders.example.co.uk', name: 'Synthetic Buyer', company: 'Sample Company',
  message: "Test buyer's needs\r\n第二行", interest: 'energy', documents: ['SDS'], website: '',
};
const forbiddenNetwork = mock.method(globalThis, 'fetch', async () => { throw new Error('Network disabled'); });
const warnings = mock.method(console, 'warn', () => {});
let sql: DatabaseSync;
let env: Env;
const store: LeadStore = {
  prepare(query) {
    const stmt = sql.prepare(query);
    return {
      bind(...args) {
        return {
          async first<T>() { return (stmt.get(...args) as T | undefined) ?? null; },
          async run() { return { meta: { changes: Number(stmt.run(...args).changes) } }; },
        };
      },
    };
  },
};
const sent = mock.fn(async () => Response.json({ id: 'mock-message-id' }));
beforeEach(() => {
  sql = new DatabaseSync(':memory:');
  sql.exec(migration);
  sql.exec(readFileSync(new URL('../migrations/0002_delivery_checks.sql', import.meta.url), 'utf8'));
  sent.mock.resetCalls();
  warnings.mock.resetCalls();
  env = {
    LEADS: store, RESEND_API_KEY: 'synthetic-key', MAIL_FROM: 'Example <noreply@example.org>',
    ENQUIRY_RATE_LIMITER: { limit: async () => ({ success: true }) },
  };
});
afterEach(() => { sql.close(); });
after(() => {
  warnings.mock.restore();
  assert.equal(forbiddenNetwork.mock.callCount(), 0);
  forbiddenNetwork.mock.restore();
});
function post(body = buyer, fetch: ProviderFetch = sent) {
  return handleRequest(new Request('https://example.test/enquiries', {
    method: 'POST', headers: { Origin: 'https://energydune.com', 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }), env, { fetch });
}
function lead() {
  const row = sql.prepare('SELECT * FROM leads WHERE request_id = ?').get(buyer.requestId);
  assert.ok(row);
  return row;
}

test('email requires a dotted public-style domain and allows subdomains, aliases and punycode', () => {
  for (const email of ['who+sales@ca.example.org', 'a.b@example.co.uk', 'x@xn--fsq.xn--fiqs8s', 'a@EXAMPLE.CA']) {
    assert.equal(isEmail(email), true, email);
  }
  for (const email of ['a@b', 'a@b.c', 'a@b.123', 'a@.org', 'a@bad-.org', 'a@-bad.org', 'a@b..org',
    '.a@b.org', 'a.@b.org', 'a..b@b.org', 'x'.repeat(65) + '@b.org', 'a@' + 'b'.repeat(64) + '.org']) {
    assert.equal(isEmail(email), false, email);
  }
});

test('invalid, honeypot and rate-limited submissions never reach storage or mail', async () => {
  assert.equal((await post({ ...buyer, email: 'a@b' })).status, 400);
  assert.equal((await post({ ...buyer, website: 'filled' })).status, 400);
  env.ENQUIRY_RATE_LIMITER = { limit: async () => ({ success: false }) };
  assert.equal((await post()).status, 429);
  assert.equal(sql.prepare('SELECT count(*) AS n FROM leads').get()?.n, 0);
  assert.equal(sent.mock.callCount(), 0);
});

test('first write precedes mail, retains only validated data and accepted replay never sends again', async () => {
  const first = await post(buyer, async () => {
    assert.equal(lead().notification_status, 'sending');
    return sent();
  });
  assert.equal(first.status, 202);
  assert.deepEqual(await first.json(), { status: 'accepted', requestId: buyer.requestId });
  const row = lead();
  assert.equal(row.attempts, 1);
  assert.equal(row.provider_message_id, 'mock-message-id');
  assert.equal(row.notification_status, 'accepted');
  assert.equal(row.delivery_status, 'unknown');
  const payload = JSON.parse(String(row.enquiry_json));
  assert.equal(payload.message, buyer.message.replace('\r\n', '\n'));
  assert.equal(payload.email, buyer.email);
  assert.equal('website' in payload, false);
  assert.deepEqual(payload.documents, ['SDS']);
  sql.exec('UPDATE leads SET created_at = unixepoch() - 3 * 86400');
  assert.equal((await post()).status, 202);
  assert.equal((await post({ ...buyer, company: 'Different' })).status, 409);
  assert.equal(lead().enquiry_json, row.enquiry_json);
  assert.equal(sent.mock.callCount(), 1);
  for (const url of ['/leads', '/enquiries', '/leads/' + buyer.requestId, '/health']) {
    const response = await handleRequest(new Request('https://example.test' + url), env, { fetch: sent });
    if (url !== '/health') assert.ok([404, 405].includes(response.status));
    const body = await response.text();
    for (const privateField of [buyer.email, buyer.requestId, buyer.name, 'mock-message-id']) {
      assert.equal(body.includes(privateField), false);
    }
  }
});

test('a second concurrent request waits for the first outcome without a second provider request', async () => {
  let entered!: () => void;
  let release!: () => void;
  const started = new Promise<void>(resolve => { entered = resolve; });
  const pending = new Promise<void>(resolve => { release = resolve; });
  const first = post(buyer, async () => { entered(); await pending; return sent(); });
  await started;
  const second = await post();
  release();
  assert.equal(second.status, 503);
  assert.equal((await first).status, 202);
  assert.equal((await post()).status, 202);
  assert.equal(sent.mock.callCount(), 1);
  assert.equal(lead().attempts, 1);
});

test('missing mail settings retain a valid enquiry without treating storage as acceptance', async () => {
  env.RESEND_API_KEY = undefined;
  assert.equal((await post()).status, 503);
  assert.equal(lead().last_error, 'mail_unconfigured');
  assert.equal(lead().attempts, 0);
  assert.equal(sent.mock.callCount(), 0);
  env.RESEND_API_KEY = 'synthetic-key';
  assert.equal((await post()).status, 202);
  assert.equal(lead().attempts, 1);
  assert.equal(lead().last_error, null);
});

test('a failed notification remains retrievable by staff and a manual retry reuses the original key', async () => {
  const keys: (string | null)[] = [];
  const fetch: ProviderFetch = async (_input, init) => {
    keys.push(new Headers(init?.headers).get('Idempotency-Key'));
    return keys.length === 1 ? Response.json({ error: buyer.email }, { status: 503 }) : sent();
  };
  assert.equal((await post(buyer, fetch)).status, 502);
  assert.equal(lead().notification_status, 'failed');
  assert.equal(lead().last_error, 'http_error');
  assert.equal(lead().attempts, 1);
  assert.equal(lead().delivery_status, 'unknown');
  assert.equal((await post(buyer, fetch)).status, 202);
  assert.deepEqual(keys, Array(2).fill('dune-enquiry/' + buyer.requestId));
  assert.equal(lead().attempts, 2);
  assert.equal(lead().notification_status, 'accepted');
  assert.equal(lead().last_error, null);
  assert.equal(sql.prepare('SELECT count(*) AS n FROM leads').get()?.n, 1);
});

test('unknown acceptance, stale leases and the retry time limit preserve idempotency', async () => {
  assert.equal((await post(buyer, async () => { throw new Error('connection lost'); })).status, 502);
  assert.equal(lead().notification_status, 'uncertain');
  assert.equal(lead().last_error, 'network_error');
  sql.exec("UPDATE leads SET notification_status = 'sending', updated_at = unixepoch() - 61");
  assert.equal((await post(buyer, async () => Response.json({}))).status, 502);
  assert.equal(lead().notification_status, 'uncertain');
  assert.equal(lead().attempts, 2);
  sql.exec('UPDATE leads SET created_at = unixepoch() - 86400');
  assert.equal((await post()).status, 409);
  assert.equal(sent.mock.callCount(), 0);
});

test('D1 failure preserves the email path and warnings never include private details', async () => {
  env.LEADS = { prepare: () => { throw new Error(buyer.email + buyer.requestId); } };
  const response = await post();
  assert.equal(response.status, 202);
  assert.equal(sent.mock.callCount(), 1);
  assert.deepEqual(warnings.mock.calls.map(call => call.arguments), [
    ['enquiry_storage_failure', { stage: 'claim' }], ['enquiry_storage_failure', { stage: 'result' }],
  ]);
  assert.equal((await response.text()).includes(buyer.email), false);
});

test('a transient storage outage gets a second chance to record confirmed acceptance', async () => {
  let unavailable = true;
  env.LEADS = { prepare: query => {
    if (unavailable) { unavailable = false; throw new Error('temporary'); }
    return store.prepare(query);
  } };
  assert.equal((await post()).status, 202);
  assert.equal((await post()).status, 202);
  assert.equal(lead().notification_status, 'accepted');
  assert.equal(sent.mock.callCount(), 1);
});

test('daily cleanup expires from original creation, preserves fresh leads and never sends', async () => {
  await post();
  sql.exec('UPDATE leads SET created_at = unixepoch() - 90 * 86400');
  const otherId = crypto.randomUUID();
  await post({ ...buyer, requestId: otherId });
  await worker.scheduled({ scheduledTime: Date.now(), cron: '17 4 * * *', noRetry() {} }, env);
  assert.equal(sql.prepare('SELECT count(*) AS n FROM leads').get()?.n, 1);
  assert.equal(sql.prepare('SELECT request_id FROM leads').get()?.request_id, otherId);
  assert.equal(sent.mock.callCount(), 2);
  await assert.rejects(purgeExpiredLeads(undefined), /retention cleanup failed/);
});

const providerId = 'fc2f6240-bd5a-4d11-a5b8-11d5ad319d62';
async function accepted() {
  const response = await post(buyer, async () => Response.json({ id: providerId }));
  assert.equal(response.status, 202);
}

test('only a matching provider UUID and explicit delivery event can confirm delivery', async () => {
  await accepted();
  let calls = 0;
  const fetcher: ProviderFetch = async (url, init) => {
    calls++;
    assert.equal(String(url), 'https://api.resend.com/emails/' + providerId);
    assert.equal(init?.method, 'GET');
    assert.equal(init?.redirect, 'manual');
    assert.equal(init?.body, undefined);
    assert.equal(new Headers(init?.headers).get('Authorization'), 'Bearer synthetic-key');
    return Response.json({ id: providerId, last_event: 'delivered', text: 'UNTRUSTED_PRIVATE_EMAIL_BODY' });
  };
  await checkDelivery(store, env.RESEND_API_KEY, fetcher);
  assert.equal(lead().delivery_status, 'delivered');
  assert.equal(lead().notification_status, 'accepted');
  sql.exec('UPDATE delivery_monitor SET next_run_at = 0; UPDATE delivery_checks SET next_check_at = 0');
  await checkDelivery(store, env.RESEND_API_KEY, fetcher);
  assert.equal(calls, 1);
  for (const table of ['leads', 'delivery_checks', 'delivery_monitor']) {
    assert.ok(!JSON.stringify(sql.prepare('SELECT * FROM ' + table).all()).includes('UNTRUSTED_PRIVATE'));
  }
  assert.equal(warnings.mock.callCount(), 0);
  sql.exec('UPDATE leads SET created_at = unixepoch() - 91 * 86400');
  await purgeExpiredLeads(store);
  assert.equal(sql.prepare('SELECT count(*) AS n FROM delivery_checks').get()?.n, 0);
});

for (const [status, reason] of [[401, 'unauthorized'], [403, 'access_denied'], [429, 'rate_limited'], [302, 'http_error']] as const) {
  test('receipt HTTP ' + status + ' stays unconfirmed, stops batch and enforces cooldown', async () => {
    await accepted();
    const other = { ...buyer, requestId: crypto.randomUUID() };
    await post(other, async () => Response.json({ id: crypto.randomUUID() }));
    const fetcher = mock.fn(async () => new Response(buyer.email, {
      status, headers: { Location: 'https://example.invalid/' },
    }));
    await checkDelivery(store, env.RESEND_API_KEY, fetcher);
    await checkDelivery(store, env.RESEND_API_KEY, fetcher);
    assert.equal(fetcher.mock.callCount(), 1);
    assert.equal(lead().delivery_status, 'unknown');
    assert.equal(sql.prepare('SELECT last_error FROM delivery_checks').get()?.last_error, reason);
    const monitor = sql.prepare('SELECT last_error, next_run_at - checked_at AS delay FROM delivery_monitor').get();
    assert.equal(monitor?.last_error, reason);
    assert.ok(Number(monitor?.delay) >= (status === 401 || status === 403 ? 86400 : 3600));
    assert.deepEqual(warnings.mock.calls.map(call => call.arguments),
      [['enquiry_delivery_check_paused', { reason }]]);
  });
}

test('invalid stored IDs, expired and unaccepted leads cannot trigger lookups', async () => {
  await post(buyer, async () => Response.json({ id: '../untrusted' }));
  await post({ ...buyer, requestId: crypto.randomUUID() }, async () => Response.json({}, { status: 500 }));
  await post({ ...buyer, requestId: crypto.randomUUID() }, async () => Response.json({ id: providerId }));
  sql.prepare('UPDATE leads SET updated_at = unixepoch() - 4 * 86400 WHERE provider_message_id = ?').run(providerId);
  const fetcher = mock.fn(async () => Response.json({}));
  await checkDelivery(store, env.RESEND_API_KEY, fetcher);
  assert.equal(fetcher.mock.callCount(), 0);
  assert.equal(sql.prepare('SELECT last_error FROM delivery_checks').get()?.last_error, 'invalid_id');
});

test('only matching receipt data is applied and uncertainty never upgrades acceptance to delivery', async () => {
  await accepted();
  const reset = () => sql.exec('UPDATE delivery_monitor SET next_run_at = 0; UPDATE delivery_checks SET next_check_at = 0');
  const event = (last_event: string, id = providerId) =>
    checkDelivery(store, env.RESEND_API_KEY, async () => Response.json({ id, last_event }));
  await event('delivered', crypto.randomUUID());
  assert.equal(lead().delivery_status, 'unknown');
  reset();
  await event('sent');
  assert.equal(lead().delivery_status, 'unknown');
  reset();
  await event('delivery_delayed');
  assert.equal(lead().delivery_status, 'delayed');
  reset();
  await event('bounced');
  assert.equal(lead().delivery_status, 'bounced');
  assert.equal(lead().notification_status, 'accepted');
  assert.equal((await post()).status, 202);
  assert.equal(sent.mock.callCount(), 0);
});
