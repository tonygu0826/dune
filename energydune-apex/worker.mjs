const SITE = 'https://energydune.com';
const STAGING = 'https://energydune-apex.tonygu0826.workers.dev';
const routes = new Map([
  ['/api/enquiries', ['ENQUIRIES', '/enquiries', ['POST', 'OPTIONS', 'HEAD']]],
  ['/api/analytics', ['INSIGHTS', '/events', ['POST', 'OPTIONS']]],
  ['/api/enquiries/health', ['ENQUIRIES', '/health', ['GET', 'HEAD']]],
  ['/api/analytics/health', ['INSIGHTS', '/health', ['GET']]],
]);
const allowedHeaders = [
  'Origin', 'Access-Control-Request-Method', 'Access-Control-Request-Headers',
  'Content-Type', 'Content-Encoding', 'Content-Length', 'DNT', 'Sec-GPC',
];

function reject(status, allow) {
  const headers = { 'Cache-Control': 'no-store', 'Vary': 'Origin', 'X-Content-Type-Options': 'nosniff' };
  if (allow) headers.Allow = allow.join(', ');
  return new Response(null, { status, headers });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const staging = url.origin === STAGING;
    const route = routes.get(url.pathname);
    if ((!staging && url.origin !== SITE) || !route || request.url !== url.origin + url.pathname) return reject(404);
    const [service, path, methods] = route;
    if (!methods.includes(request.method)) return reject(405, methods);
    // Confirm only that this hostname reaches the gateway. No downstream call or body.
    if (path === '/enquiries' && request.method === 'HEAD') {
      return new Response(null, { status: 204, headers: { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' } });
    }
    const source = request.headers;
    // Match the analytics service's existing rejection before removing credentials.
    if (path === '/events' && (source.has('Cookie') || source.has('Authorization'))) return reject(403);
    // The temporary host can exercise 415 handling but cannot submit a real body.
    if (staging && request.method === 'POST' && source.get('Content-Type') !== 'application/octet-stream') {
      return reject(403);
    }

    const headers = new Headers();
    for (const name of allowedHeaders) {
      if (source.has(name)) headers.set(name, source.get(name));
    }
    if (staging) {
      headers.delete('Content-Length');
      headers.delete('Content-Encoding');
    }
    // Trust only the edge identity. Never promote a supplied X-Real-IP or
    // X-Forwarded-For. Keep the same value if the runtime derives one from the other.
    const ip = source.get('CF-Connecting-IP');
    if (ip) {
      headers.set('CF-Connecting-IP', ip);
      headers.set('X-Real-IP', ip);
    }
    try {
      const forwarded = new Request(SITE + path, {
        method: request.method, headers, redirect: 'manual', signal: request.signal,
        body: staging ? null : request.body, duplex: 'half',
        cf: { country: request.cf?.country },
      });
      const response = await env[service].fetch(forwarded);
      // A binding failure or redirect never triggers a second submission.
      if (response.status >= 300 && response.status < 400) return reject(502);
      const result = new Response(response.body, response);
      result.headers.set('Cache-Control', 'no-store');
      return result;
    } catch { return reject(503); }
  },
};
