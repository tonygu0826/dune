'use strict';

// The complete catalogue and quote forms are usable without these enhancements.
const finder = document.querySelector('[data-finder]');
if (finder) {
  const search = finder.querySelector('input[type="search"]');
  const filters = [...finder.querySelectorAll('[data-series]')];
  const families = [...document.querySelectorAll('[data-family]')];
  const matches = document.querySelector('.matches');
  const fr = document.documentElement.lang === 'fr';
  const normalize = value => value.normalize('NFD').toLowerCase().replace(/[^a-z0-9]/g, '');
  let series = '';
  function refresh() {
    const terms = search.value.split(/\s+/).map(normalize).filter(Boolean);
    let count = 0;
    for (const section of families) {
      let n = 0;
      for (const row of section.querySelectorAll('[data-keywords]')) {
        const text = normalize(row.dataset.keywords);
        // A grade such as NLGI 0 must not match the year in a standard on every row.
        const numbers = row.dataset.keywords.match(/\d+/g) || [];
        row.hidden = (series && series !== section.dataset.family) || !terms.every(term =>
          /^\d+$/.test(term) ? numbers.includes(term) : text.includes(term));
        row.closest('.catalogue-choice').hidden = row.hidden;
        if (!row.hidden) n++;
      }
      section.hidden = n === 0;
      count += n;
    }
    for (const button of filters) button.setAttribute('aria-pressed', String(button.dataset.series === series));
    matches.hidden = !series && !search.value;
    matches.querySelector('span').textContent = count
      ? count + (fr ? ' produit' : ' product') + (count > 1 ? 's' : '')
      : (fr ? 'Aucun résultat. Essayez un autre grade.' : 'No results. Try another grade.');
  }
  search.addEventListener('input', refresh);
  for (const button of filters) button.addEventListener('click', () => {
    series = button.dataset.series;
    refresh();
  });
  document.querySelector('[data-clear]').addEventListener('click', () => {
    search.value = series = '';
    refresh();
    search.focus();
  });
  // Store only public product identifiers, so shared links can restore the selection.
  const picks = [...document.querySelectorAll('[data-pick]')];
  const bar = document.querySelector('.quote-bar');
  const review = bar.querySelector('[data-review]');
  const jumps = document.querySelectorAll('[data-jump]');
  const comparePicks = [...document.querySelectorAll('[data-compare-pick]')];
  const controls = [...picks, ...comparePicks];
  const codeFor = el => el.dataset.pick || el.dataset.comparePick;
  const comparison = [...document.querySelectorAll('.grade-compare')].find(el => '#' + el.id === duneQuote.section());
  if (comparison) comparison.open = true;
  const allowed = new Map(picks.map(btn => [btn.dataset.pick, btn.dataset.grade]));
  let selected = new Set(duneQuote.current.ids);
  function syncSelection() {
    for (const button of controls) {
      const code = codeFor(button);
      const picked = selected.has(code);
      button.hidden = false;
      button.setAttribute('aria-pressed', String(picked));
      button.firstElementChild.textContent = picked ? '✓' : '+';
      const verb = picked ? (fr ? 'Retirer du devis' : 'Remove from quote')
                          : (fr ? 'Ajouter au devis' : 'Add to quote');
      button.setAttribute('aria-label', verb + ' · ' + allowed.get(code));
    }
    const ids = [...selected];
    bar.hidden = !ids.length;
    for (const jump of jumps) {
      jump.hidden = !ids.length;
      jump.querySelector('span').textContent = ids.length;
    }
    for (const prompt of document.querySelectorAll('[data-prompt]')) prompt.hidden = !!ids.length;
    bar.querySelector('[data-picked]').textContent = ids.map(id => allowed.get(id)).join(' · ');
    review.href = (fr ? '/fr/mail/#' : '/mail/#') + new URLSearchParams({ items: ids.join(',') });
    const link = document.querySelector('[data-language-link]');
    link.href = duneQuote.carry(link.pathname + (comparison ? '#' + comparison.id : ''));
    if (!duneQuote.canSave) history.replaceState(history.state, '', duneQuote.carry(location.href));
  }
  for (const footer of document.querySelectorAll('.grade-compare tfoot')) footer.hidden = false;
  for (const button of controls) button.addEventListener('click', () => {
    const slug = codeFor(button);
    if (!selected.delete(slug)) selected.add(slug);
    duneQuote.save([...selected]);
    syncSelection();
  });
  bar.querySelector('[data-empty]').addEventListener('click', () => {
    selected.clear();
    duneQuote.save([]);
    syncSelection();
    search.focus();
  });
  document.querySelector('[data-pick-hint]').hidden = false;
  duneQuote.onRestore(() => {
    selected = new Set(duneQuote.current.ids);
    syncSelection();
  });
  syncSelection();
  finder.hidden = false;
  refresh();
  window.addEventListener('pageshow', refresh);
}

const quote = document.querySelector('[data-quote]');
if (quote) {
  const { pack, pds, sds } = quote.elements;
  const multi = document.querySelector('[data-many]');
  const add = document.querySelector('[data-quote-add]');
  const submit = quote.querySelector('button[type="submit"]');
  const compare = document.querySelector('.resource-links a');
  const currentId = quote.elements.namedItem('item').value;
  let groupIds = [];
  const fr = document.documentElement.lang === 'fr';
  const singleLabel = submit.textContent.trim();
  const manyLabel = multi.textContent;
  // Preserve the existing one-step quote for a grade opened with other
  // selections. Removing a grade explicitly must never silently add it again.
  let includeCurrent = duneQuote.current.ids.length > 0 && !history.state?.excluded;

  function restorePreferences() {
    const saved = duneQuote.current;
    const options = duneQuote.query;
    const initial = saved.packs[currentId] || options.get('pack') || '';
    pack.value = [...pack.options].some(option => option.value === initial) ? initial : '';
    pds.checked = options.get('pds') === '1' || saved.pds;
    sds.checked = options.get('sds') === '1' || saved.sds;
  }

  function preferences() {
    const params = new URLSearchParams();
    if (pack.value) params.set('pack', pack.value);
    if (pds.checked) params.set('pds', '1');
    if (sds.checked) params.set('sds', '1');
    return params;
  }

  function syncDetail() {
    const selected = duneQuote.current.ids;
    const picked = selected.includes(currentId);
    const combined = [currentId, ...selected.filter(id => id !== currentId)];
    const group = combined.length > 1 && (includeCurrent || picked);
    add.hidden = false;
    add.setAttribute('aria-pressed', String(picked));
    add.textContent = picked ? (fr ? '− Retirer du devis' : '− Remove from quote')
                             : (fr ? '+ Ajouter au devis' : '+ Add to quote');
    groupIds = group ? combined : [];
    if (group && !picked) {
      submit.textContent = fr ? 'Inclure ce grade dans ma demande →' : 'Quote this grade and my selection →';
    } else if (group) {
      submit.textContent = fr ? 'Demander un devis pour ' + combined.length + ' produits →'
                              : 'Request all ' + combined.length + ' products →';
    } else {
      submit.textContent = singleLabel;
    }
    multi.textContent = group ? (fr ? 'Demander ce grade seulement' : 'Enquire about this grade only')
      : selected.length ? (fr ? 'Voir ma liste' : 'View quote list') : manyLabel;

    const params = preferences();
    const alternative = new URLSearchParams();
    if (selected.length && !group) {
      alternative.set('items', selected.join(','));
    } else {
      alternative.set(group ? 'item' : 'items', currentId);
      for (const [key, value] of params) alternative.set(key, value);
    }
    multi.href = duneQuote.carry(quote.action + '#' + alternative);
    compare.href = duneQuote.carry(compare.href);
    for (const link of document.querySelectorAll('.series-grades a, [data-model], [data-language-link]')) {
      const prefs = new URLSearchParams(params);
      // A peer already in the list has its own packaging preference.
      if (!link.hasAttribute('data-language-link') && selected.some(id => link.pathname.endsWith('/' + id + '/'))) {
        prefs.delete('pack');
      }
      link.href = duneQuote.carry(link.pathname + (prefs.size ? '#' + prefs : ''));
    }
    // Saved per-product preferences outrank stale options on reload.
    const here = new URL(location.href);
    if (picked) {
      for (const field of ['pack', 'pds', 'sds']) here.searchParams.delete(field);
      here.hash = duneQuote.section(here);
    }
    const route = duneQuote.carry(here);
    if (route !== location.pathname + location.search + location.hash) history.replaceState(history.state, '', route);
  }

  function remember(ids) {
    const packs = { ...duneQuote.current.packs, [currentId]: pack.value };
    duneQuote.save(ids, { packs, pds: pds.checked, sds: sds.checked });
    syncDetail();
  }
  // Keep the untouched single-grade GET fallback. A list travels entirely
  // in the fragment, even when continuing directly from a product form.
  quote.addEventListener('submit', event => {
    if (!groupIds.length) return;
    event.preventDefault();
    const values = new URLSearchParams({ items: groupIds.join(',') });
    for (const [key, value] of preferences()) values.set(key, value);
    location.assign(quote.action + '#' + values);
  });
  add.addEventListener('click', () => {
    includeCurrent = false;
    const ids = duneQuote.current.ids;
    history.replaceState({ ...history.state, excluded: ids.includes(currentId) }, '');
    if (ids.includes(currentId)) {
      duneQuote.save(ids.filter(id => id !== currentId));
      syncDetail();
    } else {
      remember([...ids, currentId]);
    }
  });
  quote.addEventListener('change', () => {
    const ids = duneQuote.current.ids;
    if (ids.includes(currentId)) remember(ids);
    else syncDetail();
  });
  duneQuote.onRestore(() => {
    includeCurrent = false;
    restorePreferences();
    syncDetail();
  });
  restorePreferences();
  syncDetail();
}
