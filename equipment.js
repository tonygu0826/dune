'use strict';

// Resolve the manual's specification and grade locally. No equipment or customer data is sent.
(() => {
  const root = document.querySelector('#equipment');
  const quote = window.duneQuote;
  if (!root || !quote) return;
  const find = selector => root.querySelector(selector);
  const fr = document.documentElement.lang === 'fr';
  const t = (en, french) => fr ? french : en;
  const machines = [...root.querySelectorAll('[data-machine]')];
  const part = find('#component');
  const spec = find('#specification');
  const grade = find('#oil-grade');
  const fields = [part, spec, grade];
  const options = fields.map(field => [...field.options]);
  const products = [...find('template').content.querySelectorAll('[data-result]')];
  const results = find('#grade-results');
  const note = find('[data-machine-note]');
  const status = find('.hub-outcome p');
  const reset = find('[data-reset-equipment]');
  const language = document.querySelector('[data-language-link]');
  let machine;

  // Never reuse arbitrary URL input. Each value must be offered by the previous selection.
  function fill(index, choices, value) {
    const field = fields[index];
    const source = options[index];
    field.replaceChildren(source[0], ...choices, source[source.length - 1]);
    field.disabled = choices.length === 0;
    field.value = !field.disabled && [...field.options].some(o => o.value === value) ? value : '';
  }

  function sync() {
    const ids = quote.current.ids;
    for (const button of results.querySelectorAll('[data-add]')) {
      const selected = ids.includes(button.dataset.add);
      const label = selected ? t('Remove from quote', 'Retirer du devis') : t('Add to quote', 'Ajouter au devis');
      button.setAttribute('aria-pressed', String(selected));
      button.setAttribute('aria-label', label + ' · ' + button.closest('article').querySelector('h3').textContent);
      button.textContent = (selected ? '− ' : '+ ') + label;
    }
    find('[data-hub-review]').hidden = !ids.length;
  }

  function preserve(update) {
    const path = ['equipment', machine?.dataset.machine, part.value, spec.value, grade.value].filter(Boolean).join('/');
    if (language) {
      const url = new URL(language.href);
      url.hash = path;
      language.setAttribute('href', url.pathname + url.search + url.hash);
    }
    if (!update) return;
    const here = new URL(location.href);
    here.hash = path;
    if (!quote.canSave) {
      const ids = quote.current.ids;
      if (ids.length) here.searchParams.set('quote', ids.join(','));
      else here.searchParams.delete('quote');
    }
    try { history.replaceState(history.state, '', here); } catch { /* Browsers can throttle history updates. */ }
  }

  function render(update = true) {
    const unknown = fields.some(el => el.value === 'other');
    const matches = products.filter(p => !unknown && p.dataset.family === spec.value &&
      (!grade.value || grade.value === p.dataset.result));
    results.replaceChildren(...matches.map(p => p.cloneNode(true)));
    note.hidden = !machine;
    note.textContent = machine?.dataset.note || '';
    find('.hub-support').hidden = !unknown;
    find('.hub-caution').hidden = !matches.length;
    reset.hidden = !machine;
    for (const link of root.querySelectorAll('[data-reading]')) {
      const families = link.dataset.reading.split(' ');
      const available = part.selectedOptions[0]?.dataset.specs?.split(' ') || [];
      link.hidden = !available.some(id => families.includes(id));
    }
    if (unknown) {
      status.textContent = t('No selection. Confirm the manual requirements first.',
        'Aucune sélection. Vérifiez d’abord les exigences du manuel.');
    } else if (matches.length) {
      const count = matches.length === 1 ? t('1 grade to check', '1 grade à vérifier') :
        matches.length + t(' grades to compare', ' grades à comparer');
      status.textContent = count + ' · ' + spec.selectedOptions[0].dataset.tip;
    } else {
      status.textContent = part.value ? t('Check the specification in the manual before choosing a grade.',
        'Vérifiez la spécification du manuel avant de choisir le grade.') : '';
    }
    status.hidden = !status.textContent;
    quote.paint();
    sync();
    preserve(update);
  }

  function setGrades(value) {
    const candidates = products.filter(p => p.dataset.family === spec.value);
    fill(2, candidates.map(p => new Option(p.dataset.grade, p.dataset.result)), value);
  }
  function setSpecs(value) {
    const specs = part.selectedOptions[0]?.dataset.specs?.split(' ') || [];
    fill(1, options[1].filter(o => specs.includes(o.value)), value);
  }
  function choose([key, component, family, slug], update = true) {
    machine = machines.find(m => m.dataset.machine === key);
    for (const m of machines) m.setAttribute('aria-pressed', String(m === machine));
    const parts = machine?.dataset.parts.split(' ') || [];
    fill(0, options[0].filter(o => parts.includes(o.value)), component);
    setSpecs(family);
    setGrades(slug);
    render(update);
  }

  for (const m of machines) m.addEventListener('click', () => choose([m.dataset.machine]));
  part.addEventListener('change', () => { setSpecs(); setGrades(); render(); });
  spec.addEventListener('change', () => { setGrades(); render(); });
  grade.addEventListener('change', () => render());
  reset.addEventListener('click', () => {
    const first = machine || machines[0];
    choose([]);
    first.focus();
  });
  results.addEventListener('click', event => {
    const button = event.target.closest('[data-add]');
    if (!button) return;
    const ids = new Set(quote.current.ids);
    if (!ids.delete(button.dataset.add)) ids.add(button.dataset.add);
    quote.save([...ids]);
    sync();
    preserve(true);
  });
  quote.onRestore(sync);

  function followHash(initial) {
    const [section, ...keys] = location.hash.slice(1).split('/');
    if (section === 'equipment' && keys.length) {
      choose(keys, false);
      root.scrollIntoView({behavior: 'instant'});
    } else {
      if (initial) choose([], false);
      const topic = document.getElementById(location.hash.slice(1));
      if (topic?.matches('details.hub-topic')) {
        topic.open = true;
        topic.scrollIntoView({behavior: 'instant'});
      }
    }
    if (!machine && language) {
      const sectionEl = document.getElementById(location.hash.slice(1));
      const url = new URL(language.href);
      url.hash = sectionEl?.matches('.hub-topic, .hub-library, .hub-picker, .content-section') ? sectionEl.id : '';
      language.setAttribute('href', url.pathname + url.search + url.hash);
    }
  }
  find('[data-picker]').hidden = false;
  followHash(true);
  find('[data-static-machines]').hidden = true;
  window.addEventListener('hashchange', () => followHash(false));
})();
