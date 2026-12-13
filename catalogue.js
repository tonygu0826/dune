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
  const comparison = [...document.querySelectorAll('.grade-compare')].find(el => '#' + el.id === location.hash);
  if (comparison) comparison.open = true;
  const allowed = new Map(picks.map(btn => [btn.dataset.pick, btn.dataset.grade]));
  const given = new URLSearchParams(location.search).get('items') || '';
  const selected = new Set(given.split(',').filter(code => allowed.has(code)));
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
    const query = ids.length ? '?' + new URLSearchParams({ items: ids.join(',') }) : '';
    review.href = (fr ? '/fr/mail/' : '/mail/') + query;
    const link = document.querySelector('[data-language-link]');
    link.href = new URL(link.href).pathname + query + (comparison ? '#' + comparison.id : '');
    const current = new URL(location.href);
    if (ids.length) current.searchParams.set('items', ids.join(','));
    else current.searchParams.delete('items');
    if (current.href !== location.href) history.replaceState(null, '', current);
    // Browsing a technical sheet must not lose any previously selected grades.
    for (const row of document.querySelectorAll('[data-keywords], [data-model]')) {
      row.href = new URL(row.href).pathname + query;
    }
  }
  for (const footer of document.querySelectorAll('.grade-compare tfoot')) footer.hidden = false;
  for (const button of controls) button.addEventListener('click', () => {
    const slug = codeFor(button);
    if (!selected.delete(slug)) selected.add(slug);
    syncSelection();
  });
  bar.querySelector('[data-empty]').addEventListener('click', () => {
    selected.clear();
    syncSelection();
    search.focus();
  });
  document.querySelector('[data-pick-hint]').hidden = false;
  syncSelection();
  finder.hidden = false;
  refresh();
  window.addEventListener('pageshow', refresh);
}

const quote = document.querySelector('[data-quote]');
if (quote) {
  const choices = new URLSearchParams(location.search);
  const { pack, pds, sds } = quote.elements;
  const item = quote.elements.namedItem('item');
  const multi = document.querySelector('[data-many]');
  const allowed = new Set(multi.dataset.validItems.split(','));
  const selected = [...new Set((choices.get('items') || '').split(',').filter(id => allowed.has(id)))];
  const currentId = item.value;
  const combined = [currentId, ...selected.filter(id => id !== currentId)];
  const compare = document.querySelector('.resource-links a');
  if (selected.length) {
    const back = new URL(compare.href);
    back.searchParams.set('items', selected.join(','));
    compare.href = back.href;
    if (combined.length > 1) {
      const fr = document.documentElement.lang === 'fr';
      item.name = 'items';
      item.value = combined.join(',');
      quote.querySelector('button[type="submit"]').textContent = fr
        ? 'Devis pour les ' + combined.length + ' produits →'
        : 'Request all ' + combined.length + ' products →';
      multi.textContent = fr ? 'Ce grade seulement' : 'Enquire about this grade only';
    }
  }
  if ([...pack.options].some(option => option.value === choices.get('pack'))) pack.value = choices.get('pack');
  pds.checked = choices.get('pds') === '1';
  sds.checked = choices.get('sds') === '1';
  // Carry only known, non-personal selections when switching grades or languages.
  function keepChoices() {
    const params = new URLSearchParams();
    if (pack.value) params.set('pack', pack.value);
    if (pds.checked) params.set('pds', '1');
    if (sds.checked) params.set('sds', '1');
    const alternative = new URL(quote.action);
    alternative.search = params.toString();
    alternative.searchParams.set(combined.length > 1 ? 'item' : 'items', currentId);
    multi.href = alternative.href;
    if (selected.length) params.set('items', selected.join(','));
    for (const link of document.querySelectorAll('.series-grades a, [data-model], [data-language-link]')) {
      const next = new URL(link.href);
      next.search = params.toString();
      link.href = next.pathname + next.search;
    }
  }
  quote.addEventListener('change', keepChoices);
  window.addEventListener('pageshow', keepChoices);
  keepChoices();
}
