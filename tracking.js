// DUNE aggregate counts. No contact fields, free text, request IDs or URLs leave this script.
(() => {
  'use strict';
  const site = 'https://energydune.com';
  const endpoint = 'https://energydune-insights.tonygu0826.workers.dev/events';
  if (location.origin !== site) return;
  const opt = 'dune.stats.off';
  const stamp = 'dune.stats.day';
  const channel = 'dune.stats.source';
  const products = new Set([
    'tulux-t700-10w-30', 'tulux-t700-15w-40', 'aw-32', 'aw-46', 'aw-68',
    'l-hv-32', 'l-hv-46', 'l-ckd-150', 'l-ckd-220', 'l-ckd-320',
    'ep-lithium-0', 'ep-lithium-1', 'ep-lithium-2', 'to-4-10w', 'to-4-30', 'to-4-50', 'to-4-60'
  ]);
  const routes = new Map([
    ['/', 'home'], ['/mail/', 'mail'], ['/lubricants/', 'lubricants'], ['/lubrifiants/', 'lubricants'],
    ['/products/', 'products'], ['/products/sinopec/', 'catalogue'], ['/about/', 'about'],
    ['/guides/lubricant-selection/', 'guide'], ['/products/passenger-car-engine-oils/', 'passenger'],
    ['/products/huiles-moteur-vehicules-legers/', 'passenger'], ['/products/heavy-duty-diesel-engine-oils/', 'diesel'],
    ['/products/huiles-moteur-diesel-poids-lourds/', 'diesel'], ['/products/industrial-lubricants/', 'industrial'],
    ['/products/lubrifiants-industriels/', 'industrial'], ['/products/transmission-and-gear-oils/', 'transmission'],
    ['/products/huiles-transmission-engrenages/', 'transmission'], ['/products/lubricating-greases/', 'grease'],
    ['/products/graisses-lubrifiantes/', 'grease'], ['/products/energy-products/', 'energy'],
    ['/products/produits-energetiques/', 'energy']
  ]);
  const lang = () => document.documentElement.lang === 'fr' ? 'fr' : 'en';
  const guard = fn => (...args) => { try { fn(...args); } catch { /* Optional, never block the page. */ } };
  function blocked() {
    return navigator.globalPrivacyControl === true || navigator.doNotTrack === '1' ||
      window.doNotTrack === '1' || navigator.msDoNotTrack === '1';
  }
  function privacy(box) {
    const status = document.querySelector('[data-stats-status]');
    const fr = lang() === 'fr';
    function show() {
      let message;
      try {
        const off = blocked() || localStorage.getItem(opt) === '1';
        box.checked = off;
        box.disabled = blocked();
        if (off) {
          localStorage.removeItem(stamp);
          try { sessionStorage.removeItem(channel); } catch { /* Storage restricted. */ }
        }
        message = blocked() ? (fr ? 'Désactivées par votre navigateur.' : 'Disabled by your browser.')
          : off ? (fr ? 'Statistiques désactivées.' : 'Analytics disabled.')
            : (fr ? 'Statistiques activées.' : 'Analytics enabled.');
      } catch {
        box.disabled = box.checked = true;
        message = fr ? 'Stockage indisponible. Statistiques désactivées.' : 'Storage unavailable. Analytics disabled.';
      }
      if (status) status.textContent = message;
    }
    box.addEventListener('change', () => {
      try {
        if (box.checked) localStorage.setItem(opt, '1');
        else localStorage.removeItem(opt);
      } catch { /* Read back the actual preference. */ }
      show();
    });
    window.addEventListener('storage', show);
    window.addEventListener('pageshow', show);
    show();
  }

  function referral() {
    if (!document.referrer) return 'direct';
    let url;
    try { url = new URL(document.referrer); } catch { return 'direct'; }
    if (url.origin === site) return 'internal';
    const host = url.hostname;
    if (/(^|\.)(chatgpt\.com|chat\.openai\.com|claude\.ai|perplexity\.ai|gemini\.google\.com|copilot\.microsoft\.com)$/.test(host)) return 'ai';
    if (/(^|\.)google\.(com|ca|fr|co\.uk)$/.test(host)) return 'google';
    if (/(^|\.)bing\.com$/.test(host)) return 'bing';
    if (/(^|\.)(linkedin\.com|facebook\.com|instagram\.com|youtube\.com|x\.com|t\.co|twitter\.com)$/.test(host)) return 'social';
    return 'referral';
  }

  function main() {
    const box = document.querySelector('[data-stats-opt-out]');
    if (box) { privacy(box); return; }
    const path = location.pathname.replace(/^\/fr\//, '/');
    const id = path.match(/^\/products\/sinopec\/([a-z0-9-]+)\/$/)?.[1];
    const page = products.has(id) ? 'product' : routes.get(path);
    if (!page || blocked() || localStorage.getItem(opt) === '1') return;

    const clock = new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Toronto' });
    const initialDay = clock.format(new Date());
    let source = referral();
    try {
      const [day, prior] = (sessionStorage.getItem(channel) || '').split('/');
      if (day === initialDay && ['direct', 'internal'].includes(source) &&
          ['direct', 'internal', 'google', 'bing', 'social', 'ai', 'referral'].includes(prior)) source = prior;
      sessionStorage.setItem(channel, initialDay + '/' + source);
    } catch { /* A source is optional. */ }

    // For mail, use only the public grade controls, never a URL parameter or a form entry.
    function selection() {
      if (page === 'product') return id;
      if (page !== 'mail') return 'none';
      const rows = document.querySelectorAll('[data-lines] [data-line]');
      if (rows.length > 1) return 'multi';
      const item = rows[0]?.dataset.line ||
        document.querySelector('.mail-description a.text-link')?.pathname.match(/\/products\/sinopec\/([a-z0-9-]+)\/$/)?.[1];
      return products.has(item) ? item : 'none';
    }

    const count = guard((event, product = selection()) => {
      if (blocked() || localStorage.getItem(opt) === '1') return;
      const day = clock.format(new Date());
      const first = event === 'view' && localStorage.getItem(stamp) !== day;
      if (first) localStorage.setItem(stamp, day);
      const body = JSON.stringify({ event, source: day === initialDay ? source : 'direct', lang: lang(), page, product, first });
      // Fire once. No retries, queue, cookies, referrer or change to the enquiry transport.
      void fetch(endpoint, { method: 'POST', mode: 'cors', credentials: 'omit', cache: 'no-store',
        redirect: 'error', keepalive: true, referrerPolicy: 'no-referrer',
        headers: { 'Content-Type': 'text/plain;charset=UTF-8' }, body }).catch(() => {});
    });
    count('view');
    document.addEventListener('click', guard(event => {
      const button = event.target.closest('[data-feature-pick],[data-pick],[data-compare-pick],[data-quote-add]');
      if (button) {
        const slug = button.dataset.featurePick || button.dataset.pick || button.dataset.comparePick || id;
        if (products.has(slug) && button.getAttribute('aria-pressed') === 'true') count('add', slug);
        return;
      }
      const link = event.target.closest('a');
      if (link?.origin !== site) return;
      const slug = link.pathname.match(/^\/documents\/sinopec\/([a-z0-9-]+)-(?:en|fr)\.pdf$/)?.[1];
      if (products.has(slug)) count('document', slug);
    }), { passive: true });

    const form = document.querySelector('#inquiry-form');
    const result = document.querySelector('#inquiry-result');
    if (page !== 'mail' || !form || !result) return;
    form.addEventListener('change', guard(event => {
      if (!event.target.matches('[data-add-product]')) return;
      const rows = document.querySelectorAll('[data-lines] [data-line]');
      const added = rows[rows.length - 1]?.dataset.line;
      if (products.has(added)) count('add', added);
    }), { passive: true });
    let started = false;
    function start() {
      if (started) return;
      started = true;
      count('start');
    }
    form.addEventListener('input', guard(start), { passive: true });
    form.addEventListener('reset', () => { started = false; });
    let attempt = '';
    const sent = new Set();
    new MutationObserver(guard(() => {
      const { state, attempt: sequence } = result.dataset;
      if (state === 'idle') {
        if (!sequence) sent.clear();
        return;
      }
      const event = { sending: 'submit', accepted: 'accepted', error: 'failed' }[state];
      if (!event) return;
      if (attempt !== sequence) {
        attempt = sequence;
        sent.clear();
      }
      start();
      // In case a synchronous error skipped an observable "sending" state.
      if (!sent.has('submit')) {
        sent.add('submit');
        count('submit');
      }
      if (!sent.has(event)) {
        sent.add(event);
        count(event);
      }
    })).observe(result, { attributes: true, attributeFilter: ['data-state'] });
  }
  if (document.prerendering) document.addEventListener('prerenderingchange', guard(main), { once: true });
  else guard(main)();
})();
