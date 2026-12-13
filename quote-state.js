'use strict';

// This tab remembers public catalogue selections only. No contact fields, notes or quantities.
window.duneQuote = (() => {
  const key = 'dune.quote.v1';
  const allowed = new Set(document.querySelector('script[data-quote-ids]').dataset.quoteIds.split(','));
  const packages = new Set(['pail', 'drum', 'tote', 'cartridge', 'bulk']);
  const links = document.querySelectorAll('[data-quote-link]');
  const browse = document.querySelector('[data-browse]');
  const restores = [];
  let storage = true;

  function clean(data = {}) {
    const ids = [...new Set(Array.isArray(data?.ids) ? data.ids.filter(id => allowed.has(id)) : [])];
    const packs = {};
    for (const id of ids) {
      const code = data.packs?.[id];
      if (packages.has(code)) packs[id] = code;
    }
    return { ids, packs, pds: !!ids.length && data?.pds === true, sds: !!ids.length && data?.sds === true };
  }

  function read() {
    let data;
    try { data = sessionStorage.getItem(key); }
    catch { storage = false; }
    try { return clean(JSON.parse(data)); }
    catch { return clean(); }
  }

  let state = read();

  function paint() {
    const base = document.documentElement.lang === 'fr' ? '/fr' : '';
    const params = new URLSearchParams({ items: state.ids.join(',') });
    const onList = document.querySelector('#inquiry-form.list-active:not([hidden])');
    for (const el of links) {
      el.href = onList ? '#list-heading' : base + '/mail/?' + params;
      const count = el.querySelector('[data-quote-count]');
      if (count) count.textContent = state.ids.length;
      if (el.hasAttribute('data-quote-float')) el.hidden = !state.ids.length;
    }
    if (browse) browse.href = base + '/products/sinopec/' + (state.ids.length ? '?' + params : '');
    // If storage is unavailable, carry validated IDs on internal navigation only.
    // Never convert an ordinary enquiry to a multi-product enquiry.
    if (!storage) {
      for (const link of document.querySelectorAll('a[href^="/"]:not([download], [data-quote-link], [data-browse])')) {
        const url = new URL(link.href);
        if (url.origin !== location.origin || !url.pathname.endsWith('/') || url.searchParams.has('items')) continue;
        if (state.ids.length) url.searchParams.set('quote', state.ids.join(','));
        else url.searchParams.delete('quote');
        link.href = url.pathname + url.search + url.hash;
      }
    }
  }

  function save(ids, options = state) {
    state = clean({ ...options, ids });
    try {
      if (state.ids.length) sessionStorage.setItem(key, JSON.stringify(state));
      else sessionStorage.removeItem(key);
    } catch { storage = false; }
    paint();
  }

  // A newly opened shared link defines its own list. History traversal must
  // instead use the last saved list, even when the historic URL held more items.
  const query = new URLSearchParams(location.search);
  const historyVisit = performance.getEntriesByType('navigation')[0]?.type === 'back_forward';
  const acceptsList = document.querySelector('[data-quote], [data-finder], [data-quote-list]');
  if (acceptsList && query.has('items') && !(storage && historyVisit)) {
    const ids = query.getAll('items').flatMap(s => s.split(',')).filter(id => allowed.has(id));
    if (ids.length) {
      const intersects = ids.some(id => state.ids.includes(id));
      save(ids, intersects ? state : {});
    } else {
      // A bare list shortcut or an invalid shared link must not erase a saved quote.
      paint();
    }
  } else if (!storage && query.has('quote')) {
    save(query.get('quote').split(','));
  } else {
    paint();
  }

  window.addEventListener('pageshow', event => {
    if (!event.persisted || !storage) return;
    state = read();
    paint();
    restores.forEach(refresh => refresh());
  });

  return {
    get current() { return state; },
    get canSave() { return storage; },
    save,
    paint,
    onRestore(refresh) { restores.push(refresh); }
  };
})();
