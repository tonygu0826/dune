// Independent, write-only DUNE aggregate counters. No enquiry or outbound mail bindings.
const SITE = 'https://energydune.com';
const PRODUCTS = new Set([
  'tulux-t700-10w-30', 'tulux-t700-15w-40', 'aw-32', 'aw-46', 'aw-68',
  'l-hv-32', 'l-hv-46', 'l-ckd-150', 'l-ckd-220', 'l-ckd-320',
  'ep-lithium-0', 'ep-lithium-1', 'ep-lithium-2', 'to-4-10w', 'to-4-30', 'to-4-50', 'to-4-60'
]);
const PAGES = new Set(['home', 'mail', 'lubricants', 'products', 'catalogue', 'product',
  'passenger', 'diesel', 'industrial', 'transmission', 'grease', 'energy', 'guide', 'about']);
const SOURCES = new Set(['direct', 'google', 'bing', 'ai', 'social', 'referral', 'internal']);
const MAIL = new Set(['start', 'submit', 'accepted', 'failed']);
const MAX_BYTES = 384;
const ADD = 'INSERT INTO daily_counts(day,market,lang,source,page,product,event) VALUES(?,?,?,?,?,?,?) ' +
  'ON CONFLICT(day,market,lang,source,page,product,event) DO UPDATE SET count=count+1';
const dayFormat = new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Toronto' });

function valid(record) {
  if (!record || typeof record !== 'object' || Array.isArray(record) || Object.keys(record).length !== 6) return false;
  const { event, source, lang, page, product, first } = record;
  if (!SOURCES.has(source) || !PAGES.has(page) || !['en', 'fr'].includes(lang) ||
      typeof first !== 'boolean' || (first && event !== 'view')) return false;
  if (event === 'add') return ['home', 'product', 'catalogue', 'mail'].includes(page) && PRODUCTS.has(product);
  if (event === 'document') return PRODUCTS.has(product);
  if (event !== 'view' && !(MAIL.has(event) && page === 'mail')) return false;
  if (page === 'mail') return product === 'none' || product === 'multi' || PRODUCTS.has(product);
  return page === 'product' ? PRODUCTS.has(product) : product === 'none';
}

async function parse(request) {
  const reader = request.body?.getReader();
  if (!reader) return null;
  const buffer = new Uint8Array(MAX_BYTES);
  let n = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      if (value.length > MAX_BYTES - n) {
        await reader.cancel();
        return null;
      }
      buffer.set(value, n);
      n += value.length;
    }
    return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(buffer.subarray(0, n)));
  } catch { return null; }
}

function reply(status, cors = false, health = false) {
  const headers = {
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
    'Content-Security-Policy': "default-src 'none'; frame-ancestors 'none'",
    'Referrer-Policy': 'no-referrer',
    'Vary': 'Origin'
  };
  if (cors) {
    headers['Access-Control-Allow-Origin'] = SITE;
    headers['Access-Control-Allow-Methods'] = 'POST';
    headers['Access-Control-Allow-Headers'] = 'Content-Type';
  }
  if (health) headers['Content-Type'] = 'application/json';
  return new Response(health ? JSON.stringify({ ok: status === 200, status: status === 200 ? 'ok' : 'unavailable', service: 'energydune-insights' }) : null, { status, headers });
}

async function ingest(request, env) {
  const url = new URL(request.url);
  if (url.protocol !== 'https:' || url.search) return reply(404);
  const ready = !!(env.STATS?.prepare && env.STATS?.batch && env.STATS_LIMITER?.limit);
  if (url.pathname === '/health' && request.method === 'GET') {
    if (!ready) return reply(503, false, true);
    try {
      await env.STATS.prepare('SELECT 1 FROM daily_counts LIMIT 1').first();
      return reply(200, false, true);
    } catch { return reply(503, false, true); }
  }
  if (url.pathname !== '/events') return reply(404);
  const h = request.headers;
  if (h.get('Origin') !== SITE || h.has('Cookie') || h.has('Authorization')) return reply(403);
  if (request.method === 'OPTIONS') {
    return h.get('Access-Control-Request-Method') === 'POST' ? reply(204, true) : reply(403);
  }
  if (request.method !== 'POST') return reply(405, true);
  if (h.get('DNT') === '1' || h.get('Sec-GPC') === '1') return reply(204, true);
  if (!ready) return reply(503, true);
  if (!/^text\/plain(?:;\s*charset=utf-8)?$/i.test(h.get('Content-Type') || '') || h.has('Content-Encoding')) {
    return reply(415, true);
  }
  if (Number(h.get('Content-Length')) > MAX_BYTES) return reply(413, true);

  // A transient per-minute rate bucket only. Never pass address, bucket or headers to D1.
  const bucket = Math.floor(Date.now() / 60000) + '/' + (h.get('CF-Connecting-IP') || 'shared');
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(bucket));
  const key = btoa(String.fromCharCode(...new Uint8Array(bytes)));
  if (!(await env.STATS_LIMITER.limit({ key })).success) return reply(429, true);
  const record = await parse(request);
  if (!valid(record)) return reply(400, true);
  const day = dayFormat.format(new Date());
  const region = request.cf?.country;
  const market = region === 'CA' || region === 'US' ? region : 'other';
  const { event, source, lang, page, product, first } = record;
  const statements = (first ? [event, 'visitor'] : [event]).map(name =>
    env.STATS.prepare(ADD).bind(day, market, lang, source, page, product, name));
  await env.STATS.batch(statements);
  return reply(204, true);
}

export default {
  async fetch(request, env) {
    try { return await ingest(request, env); }
    catch { return reply(503, request.headers.get('Origin') === SITE); }
  },
  async scheduled(controller, env) {
    const day = dayFormat.format(new Date(controller.scheduledTime));
    await env.STATS.prepare("DELETE FROM daily_counts WHERE day < date(?, '-89 days')").bind(day).run();
  }
};
