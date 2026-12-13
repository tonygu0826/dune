import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import worker from './worker.mjs';

const origin = 'https://energydune.com';
const host = 'https://energydune-insights.tonygu0826.workers.dev';
const view = { event: 'view', lang: 'en', page: 'home', product: 'none', first: false, source: 'direct' };
function request(record, { path = '/events', method = 'POST', headers, country = 'CA' } = {}) {
  const r = new Request(host + path, {
    method, headers: { Origin: origin, 'CF-Connecting-IP': '192.0.2.1', ...headers },
    body: method === 'POST' ? typeof record === 'string' ? record : JSON.stringify(record) : undefined
  });
  r.cf = { country };
  return r;
}

function fixture() {
  const db = new DatabaseSync(':memory:');
  db.exec(readFileSync(new URL('./schema.sql', import.meta.url), 'utf8'));
  const env = {
    STATS_LIMITER: { async limit({ key }) {
      assert.match(key, /^[a-zA-Z0-9+/]{43}=$/);
      return { success: true };
    } },
    STATS: {
      prepare(query) {
        const stmt = db.prepare(query);
        return { first: () => stmt.get(), bind: (...args) => ({ run: () => stmt.run(...args) }) };
      },
      batch: stmts => stmts.map(stmt => stmt.run())
    }
  };
  return { db, env, send: (row, args) => worker.fetch(request(row, args), env) };
}

test('health is minimal and write endpoint never returns aggregate rows', async () => {
  const { send, env } = fixture();
  const args = { path: '/health', method: 'GET' };
  const res = await send(null, args);
  assert.deepEqual(await res.json(), { ok: true, status: 'ok', service: 'energydune-insights' });
  assert.equal((await send(null, { method: 'GET' })).status, 405);
  assert.equal((await send(null, { method: 'GET', path: '/reports' })).status, 404);
  env.STATS = null;
  assert.equal((await send(null, args)).status, 503);
  assert.equal((await send(view)).status, 503);
});

test('CORS and privacy preferences', async () => {
  const { db, send } = fixture();
  const res = await send(null, { method: 'OPTIONS', headers: { 'Access-Control-Request-Method': 'POST' } });
  assert.equal(res.status, 204);
  assert.equal(res.headers.get('Access-Control-Allow-Origin'), origin);
  assert.equal(res.headers.has('Access-Control-Allow-Credentials'), false);
  for (const headers of [{ DNT: '1' }, { 'Sec-GPC': '1' }]) assert.equal((await send(view, { headers })).status, 204);
  for (const headers of [{ Origin: 'https://other.invalid' }, { Cookie: 'x=y' }, { Authorization: 'none' }]) {
    const res = await send(view, { headers });
    assert.equal(res.status, 403);
    assert.equal(res.headers.has('Access-Control-Allow-Origin'), false);
  }
  assert.equal(db.prepare('SELECT count(*) n FROM daily_counts').get().n, 0);
});

test('only closed dimensions and valid event combinations are accepted', async () => {
  const { send, db } = fixture();
  for (const row of [
    null, [], 'non-JSON', 'x'.repeat(400), { ...view, email: 'dummy@example.invalid' },
    { ...view, source: 'not-a-source' }, { ...view, lang: 'other' }, { ...view, event: 'visitor' },
    { ...view, event: 'accepted' }, { ...view, event: 'add' }, { ...view, page: 'product' },
    { ...view, event: 'start', first: true, page: 'mail' }, { ...view, page: 'mail', product: ['aw-32'] },
    { ...view, event: 'document', product: 'unlisted' }, { ...view, product: 'aw-32' },
    { ...view, first: 1 }, { ...view, page: '/mail/?anything=1' }
  ]) assert.equal((await send(row)).status, 400);
  assert.equal((await send(view, { path: '/events?x=1' })).status, 404);
  assert.equal((await send(view, { headers: { 'Content-Type': 'application/json' } })).status, 415);
  assert.equal((await send(view, { headers: { 'Content-Length': '1000' } })).status, 413);
  assert.equal(db.prepare('SELECT count(*) n FROM daily_counts').get().n, 0);
});

test('real SQLite counters aggregate by allowed dimensions only', async () => {
  const { db, send } = fixture();
  for (const first of [true, false, false]) assert.equal((await send({ ...view, first })).status, 204);
  assert.equal(db.prepare("SELECT count FROM daily_counts WHERE event='view'").get().count, 3);
  assert.equal(db.prepare("SELECT count FROM daily_counts WHERE event='visitor'").get().count, 1);
  const events = ['start', 'submit', 'failed', 'accepted'];
  for (const event of events) {
    assert.equal((await send({ ...view, event, source: 'ai', lang: 'fr', page: 'mail', product: 'multi' }, { country: 'FR' })).status, 204);
  }
  assert.equal(db.prepare("SELECT sum(count) n FROM daily_counts WHERE market='other' AND source='ai' AND lang='fr'").get().n, 4);
  for (const event of ['add', 'document', 'view']) {
    assert.equal((await send({ ...view, event, page: 'product', product: 'l-ckd-220' }, { country: 'US' })).status, 204);
  }
  assert.equal(db.prepare("SELECT sum(count) n FROM daily_counts WHERE market='US' AND product='l-ckd-220'").get().n, 3);
  const row = db.prepare('SELECT * FROM daily_counts LIMIT 1').get();
  assert.deepEqual(Object.keys(row), ['day','market','lang','source','page','product','event','count']);
  assert.match(row.day, /^\d{4}-\d\d-\d\d$/);
  assert.equal(row.day, new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Toronto' }).format(new Date()));
});

test('limiter and D1 failure are isolated and never echo error details', async () => {
  const { db, send, env } = fixture();
  env.STATS_LIMITER.limit = async () => ({ success: false });
  assert.equal((await send(view)).status, 429);
  env.STATS_LIMITER.limit = async () => ({ success: true });
  env.STATS.batch = () => { throw new Error('private'); };
  const response = await send(view);
  assert.equal(response.status, 503);
  assert.equal(await response.text(), '');
  assert.equal(db.prepare('SELECT count(*) n FROM daily_counts').get().n, 0);
});

test('retention includes exactly 90 Toronto calendar dates by cron and insert', async () => {
  const { db, env } = fixture();
  const insert = db.prepare("INSERT INTO daily_counts VALUES(?, 'CA', 'en', 'direct', 'home', 'none', 'view', 1)");
  const days = () => db.prepare('SELECT day FROM daily_counts ORDER BY day').all().map(r => r.day);
  insert.run('2026-01-01');
  insert.run('2026-03-31');
  assert.equal(days().length, 2);
  insert.run('2026-04-01');
  assert.deepEqual(days(), ['2026-03-31','2026-04-01']);
  // During DST, 03:59 UTC is 23:59 in Toronto.
  await worker.scheduled({ scheduledTime: Date.parse('2026-06-29T03:59:00Z') }, env);
  assert.equal(days().length, 2);
  await worker.scheduled({ scheduledTime: Date.parse('2026-06-29T04:00:00Z') }, env);
  assert.deepEqual(days(), ['2026-04-01']);
});
