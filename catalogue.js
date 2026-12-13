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
        row.hidden = (series && series !== section.dataset.family) || !terms.every(term => text.includes(term));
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
  finder.hidden = false;
  refresh();
  window.addEventListener('pageshow', refresh);
}

const quote = document.querySelector('[data-quote]');
if (quote) {
  const choices = new URLSearchParams(location.search);
  const { pack, pds, sds } = quote.elements;
  if ([...pack.options].some(option => option.value === choices.get('pack'))) pack.value = choices.get('pack');
  pds.checked = choices.get('pds') === '1';
  sds.checked = choices.get('sds') === '1';
  // Carry only known, non-personal selections when switching grades or languages.
  function keepChoices() {
    const params = new URLSearchParams();
    if (pack.value) params.set('pack', pack.value);
    if (pds.checked) params.set('pds', '1');
    if (sds.checked) params.set('sds', '1');
    for (const link of document.querySelectorAll('.series-grades a, [data-language-link]')) {
      const next = new URL(link.href);
      next.search = params.toString();
      link.href = next.pathname + next.search;
    }
  }
  quote.addEventListener('change', keepChoices);
  window.addEventListener('pageshow', keepChoices);
  keepChoices();
}
