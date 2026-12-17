'use strict';

// This tab remembers public catalogue selections only. No contact fields, notes or quantities.
window.duneQuote = (() => {
  const key = 'dune.quote.v1';
  const allowed = new Set(document.querySelector('script[data-quote-ids]').dataset.quoteIds.split(','));
  const packages = new Set(['pail', 'drum', 'tote', 'cartridge', 'bulk']);
  const links = document.querySelectorAll('[data-quote-link]');
  const browse = document.querySelector('[data-browse]');
  const featurePicks = document.querySelectorAll('[data-feature-pick]');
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
      // Example links add grades without dropping earlier choices. An explicit
      // shared URL still opens exactly the list the sender shared.
      const extra = el.dataset.quoteInclude?.split(',').filter(id => allowed.has(id));
      const target = extra?.length
        ? new URLSearchParams({ items: [...new Set([...state.ids, ...extra])].join(',') })
        : params;
      el.href = onList ? '#list-heading' : base + '/mail/?' + target;
      const count = el.querySelector('[data-quote-count]');
      if (count) count.textContent = state.ids.length;
      if (el.matches('[data-quote-float], [data-feature-review]')) el.hidden = !state.ids.length;
    }
    for (const button of featurePicks) {
      const selected = state.ids.includes(button.dataset.featurePick);
      const labels = button.closest('.featured-grades').dataset;
      const name = button.closest('article').querySelector('h3 a').getAttribute('aria-label');
      const verb = selected ? labels.remove : labels.add;
      button.hidden = false;
      button.setAttribute('aria-pressed', String(selected));
      button.setAttribute('aria-label', verb + ' · ' + name);
      button.firstElementChild.textContent = selected ? '−' : '+';
      button.lastElementChild.textContent = verb;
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

  for (const button of featurePicks) {
    button.addEventListener('click', () => {
      const ids = new Set(state.ids);
      const id = button.dataset.featurePick;
      if (!ids.delete(id)) ids.add(id);
      save([...ids]);
    });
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

// The homepage, catalogue and editorial pages all load this script. Keep the
// navigation independent of quote preferences and of the enquiry application.
{
  const toggle = document.querySelector('.menu-toggle');
  const menu = document.getElementById('mobile-nav');
  if (toggle && menu) {
    const label = toggle.getAttribute('aria-label');
    const setOpen = open => {
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? toggle.dataset.close : label);
      menu.hidden = !open;
    };
    toggle.addEventListener('click', () => setOpen(menu.hidden));
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && !menu.hidden) {
        setOpen(false);
        toggle.focus();
      }
    });
    document.addEventListener('click', event => {
      if (!menu.hidden && !toggle.contains(event.target)) setOpen(false);
    });
    document.addEventListener('focusin', event => {
      if (!menu.hidden && !menu.contains(event.target) && !toggle.contains(event.target)) setOpen(false);
    });
    window.matchMedia('(min-width: 1080px)').addEventListener('change', event => {
      if (event.matches) setOpen(false);
    });
    window.addEventListener('pageshow', () => setOpen(false));
  }
}
