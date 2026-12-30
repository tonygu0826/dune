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

  // A fragment carries only public product controls. Keep real section IDs
  // (e.g. comparisons and the equipment picker) separate from the controls.
  function section(url = location) {
    const first = url.hash.split('&')[0];
    return first.includes('=') ? '' : first;
  }

  function fragment(url) {
    return new URLSearchParams(url.hash.slice(section(url).length + 1));
  }

  function combine(anchor, options) {
    return anchor + (options.size ? (anchor ? '&' : '#') + options : '');
  }

  function carry(href) {
    const url = new URL(href, location.href);
    const anchor = section(url);
    const options = fragment(url);
    // Browsing normally needs no selection in the URL. With storage blocked,
    // carry the validated list separately from the action to open that list.
    if (!storage && state.ids.length && !options.has('items')) options.set('quote', state.ids.join(','));
    else options.delete('quote');
    url.hash = combine(anchor, options);
    return url.pathname + url.search + url.hash;
  }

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
      el.href = onList ? '#list-heading' : base + '/mail/#' + target;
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
    if (browse) browse.href = carry(base + '/products/sinopec/');
    // If storage is unavailable, carry validated IDs on internal navigation only.
    // Never convert an ordinary enquiry to a multi-product enquiry.
    if (!storage) {
      for (const link of document.querySelectorAll('a[href^="/"]:not([download], [data-quote-link], [data-browse])')) {
        const url = new URL(link.href);
        if (url.origin === location.origin && url.pathname.endsWith('/')) link.href = carry(url);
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
  const input = fragment(location);
  for (const key of ['items', 'quote', 'item', 'pack', 'pds', 'sds']) {
    if (!input.has(key)) continue;
    query.delete(key);
    for (const value of input.getAll(key)) query.append(key, value);
  }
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

  // Accept old bookmarks once. Do not expose a new crawlable query or
  // propagate it through locale switches, navigation, or the back button.
  if (query.has('items') || query.has('quote')) {
    const here = new URL(location.href);
    here.searchParams.delete('items');
    here.searchParams.delete('quote');
    if (!document.querySelector('[data-quote-list]') || !query.has('items')) {
      const options = fragment(here);
      options.delete('items');
      options.delete('quote');
      const anchor = section(here);
      here.hash = combine(anchor, options);
      history.replaceState(history.state, '', carry(here));
      if (anchor && !storage) document.getElementById(anchor.slice(1))?.scrollIntoView();
    }
  }

  // Jump to the list without replacing its shareable fragment.
  for (const link of links) link.addEventListener('click', event => {
    if (link.hash !== '#list-heading') return;
    event.preventDefault();
    document.getElementById('list-heading')?.scrollIntoView();
  });

  // A fragment-only navigation within this document doesn't run the
  // deferred scripts again. Re-enter the selected mode for shared links
  // and the ordinary form's "open list" shortcut.
  window.addEventListener('hashchange', () => {
    if (acceptsList && fragment(location).has('items')) location.reload();
  });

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
    query, section, carry,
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
