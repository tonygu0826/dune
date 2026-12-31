'use strict';
const translations = __UI_TRANSLATIONS__;
const enquiryGrades = __ENQUIRY_GRADES__;
const enquiryTopics = __ENQUIRY_TOPICS__;
const productChoices = __PRODUCT_CHOICES__;

let language = document.documentElement.lang === 'fr' ? 'fr' : 'en';
const pageParameters = window.duneQuote?.query || new URLSearchParams(window.location.search);
const requestedLanguage = pageParameters.get('lang');

const form = document.querySelector('#inquiry-form');
const result = document.querySelector('#inquiry-result');
const preview = document.querySelector('#inquiry-preview');
const status = document.querySelector('#copy-status');
let inquiryText = '';
let writeQuoteList = null;
const sendInquiryButton = document.querySelector('#send-inquiry');
const inquiryResultTitle = document.querySelector('#inquiry-result-title');
const inquiryResultBody = document.querySelector('#inquiry-result-body');
const formSubmitButton = form?.querySelector('[type="submit"]');
let inquiryPhase = 'idle';
let inquiryGeneration = 0;
let inquiryError = '';
let requestInFlight = false;
let activeRequest = null;
let activeRequestSignature = '';

function updateInquiryState() {
  if (!form) return;
  const t = translations[language];
  const pending = inquiryPhase === 'sending';
  const accepted = inquiryPhase === 'accepted';
  const errorKeys = { rate_limited: 'inquiryRateLimited', service_unavailable: 'inquiryUnavailable', request_conflict: 'inquiryConflict', validation_error: 'inquiryInvalid' };
  inquiryResultTitle.textContent = t[pending ? 'inquirySending' : accepted ? 'inquiryReady' : 'inquiryUnconfirmed'];
  inquiryResultBody.textContent = t[pending ? 'inquirySendingBody' : accepted ? 'inquiryReadyBody' : errorKeys[inquiryError] || 'inquirySendError'];
  result.dataset.state = inquiryPhase;
  result.dataset.attempt = String(inquiryGeneration);
  document.querySelector('#inquiry-email-help').hidden = inquiryPhase !== 'error';
  result.setAttribute('aria-busy', String(pending));
  formSubmitButton.disabled = requestInFlight;
  sendInquiryButton.hidden = accepted || inquiryError === 'validation_error' || inquiryError === 'request_conflict';
  sendInquiryButton.disabled = requestInFlight;
  sendInquiryButton.textContent = t[pending ? 'inquirySending' : 'retryInquiry'];
  for (const button of result.querySelectorAll('button:not(#send-inquiry)')) button.disabled = requestInFlight;
  document.querySelector('#edit-inquiry').textContent = t[accepted ? 'startAnotherInquiry' : 'editInquiry'];
}

function createInquiryRequestId() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = [...bytes].map(value => value.toString(16).padStart(2, '0')).join('');
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

function enquiryData() {
  const data = new FormData(form);
  // The mail service and text export share one quantity / packaging field.
  const quantity = String(data.get('quantity') || '').trim();
  data.set('quantity', [quantity, data.get('packaging')].filter(Boolean).join(' · '));
  if (writeQuoteList) writeQuoteList(data);
  return data;
}

function prepareInquiryRequest() {
  const data = enquiryData();
  const fields = ['name', 'company', 'email', 'interest', 'preferredBrand', 'productReference', 'message', 'viscosity', 'specification', 'quantity', 'destination', 'website'];
  const payload = Object.fromEntries(fields.map(name => [name, String(data.get(name) || '').trim()]));
  payload.language = language;
  payload.documents = data.getAll('documents');
  const signature = JSON.stringify(payload);
  if (!activeRequest || signature !== activeRequestSignature) {
    activeRequest = { ...payload, requestId: createInquiryRequestId() };
    inquiryGeneration++;
    activeRequestSignature = signature;
  }
}

function getInquiryEndpoint() {
  const configured = document.querySelector('meta[name="dune-enquiry-endpoint"]')?.content;
  // Only the exact public API route may receive the form, even on a mirrored page.
  return configured === 'https://energydune.com/api/enquiries' ? configured : null;
}

async function submitInquiry() {
  if (requestInFlight || !activeRequest) return;
  requestInFlight = true;
  inquiryPhase = 'sending';
  inquiryError = '';
  updateInquiryState();
  const endpoint = getInquiryEndpoint();
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15000);
  try {
    if (!endpoint) {
      inquiryError = 'service_unavailable';
      throw new Error('Enquiry endpoint is not configured');
    }
    const response = await fetch(endpoint, {
      method: 'POST',
      mode: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(activeRequest),
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
      signal: controller.signal,
    });
    const payload = await response.json();
    if (response.status !== 202 || payload.status !== 'accepted' || payload.requestId !== activeRequest.requestId) {
      inquiryError = response.status === 429 ? 'rate_limited' : response.status === 503 ? 'service_unavailable' : typeof payload.code === 'string' ? payload.code : '';
      if (payload.code === 'validation_error' && Array.isArray(payload.fieldErrors)) {
        for (const error of payload.fieldErrors) {
          const input = form.elements.namedItem(error.field);
          if (input && typeof input.setCustomValidity === 'function') {
            input.setCustomValidity(translations[language][error.code === 'required' ? 'requiredField' : error.field === 'email' ? 'invalidEmail' : 'invalidField']);
          }
        }
      }
      throw new Error('Enquiry submission was not confirmed');
    }
    inquiryPhase = 'accepted';
    if (writeQuoteList) {
      // Clear only an accepted multi-product request. A failed attempt or
      // an independent single-product enquiry leaves the list intact.
      duneQuote.save([]);
      history.replaceState(null, '', language === 'fr' ? '/fr/mail/' : '/mail/');
      document.querySelector('[data-language-link]').href = language === 'fr' ? '/mail/' : '/fr/mail/';
    }
  } catch {
    inquiryPhase = 'error';
  } finally {
    clearTimeout(timer);
    requestInFlight = false;
    updateInquiryState();
    inquiryResultTitle.focus();
  }
}

function formatInquiry() {
  const data = enquiryData();
  const t = translations[language];
  const fields = [['name', 'nameLabel'], ['company', 'companyLabel'], ['email', 'emailLabel'], ['interest', 'interestLabel'], ['preferredBrand', 'brandLabel'], ['productReference', 'referenceLabel'], ['viscosity', 'viscosityLabel'], ['specification', 'specificationLabel'], ['quantity', 'quantityLabel'], ['destination', 'destinationLabel'], ['documents', 'documentsLabel']];
  const lines = fields.map(([name, label]) => {
    let value = name === 'interest' ? form.elements.interest.selectedOptions[0].textContent : name === 'documents' ? data.getAll(name).join(', ') : String(data.get(name) || '').trim();
    return `${t[label]}: ${value || t.notSpecified}`;
  });
  return `DUNE ENERGY GLOBAL\n${t.inquiryDocumentTitle}\n\n${lines.join('\n')}\n\n${t.messageLabel}:\n${String(data.get('message') || '').trim()}`;
}
let activeFilter = 'all';
const productList = document.querySelector('#product-list');
const productScrollControls = document.querySelector('.product-scroll-controls');
const productScrollButtons = [...document.querySelectorAll('[data-scroll-products]')];
function updateProductScrollControls() {
  if (!productList) return;
  const maxScroll = productList.scrollWidth - productList.clientWidth;
  productScrollControls.hidden = maxScroll <= 2;
  productScrollButtons[0].disabled = productList.scrollLeft <= 1;
  productScrollButtons[1].disabled = productList.scrollLeft >= maxScroll - 2;
}
productScrollButtons.forEach(button => button.addEventListener('click', () => {
  const card = productList.querySelector('[data-product]:not([hidden])');
  if (!card) return;
  productList.scrollBy({
    left: Number(button.dataset.scrollProducts) * card.getBoundingClientRect().width,
    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
  });
}));
productList?.addEventListener('scroll', updateProductScrollControls, { passive: true });
productList?.addEventListener('focusin', event => {
  const card = event.target.closest('[data-product]');
  if (card && event.target.matches(':focus-visible')) {
    card.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'auto' });
  }
});
window.addEventListener('resize', updateProductScrollControls);
function updateProductFilter(nextFilter = activeFilter) {
  if (!productList) return;
  activeFilter = nextFilter;
  let count = 0;
  document.querySelectorAll('[data-product]').forEach(card => {
    card.hidden = nextFilter !== 'all' && !card.dataset.groups.split(' ').includes(nextFilter);
    if (!card.hidden) count++;
  });
  document.querySelectorAll('[data-filter]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.filter === nextFilter)));
  document.querySelector('.product-count').textContent = translations[language].productCount.replace('{n}', count);
  productList.scrollLeft = 0;
  updateProductScrollControls();
}
function setLanguage(nextLanguage) {
  language = nextLanguage === 'fr' ? 'fr' : 'en';
  const t = translations[language];
  document.documentElement.lang = language;
  document.title = t[form ? 'enquiryPageTitle' : 'pageTitle'];
  document.querySelector('meta[name="description"]').content = t[form ? 'enquiryPageDescription' : 'metaDescription'];
  document.querySelector('meta[property="og:title"]').content = document.title;
  document.querySelector('meta[property="og:description"]').content = t[form ? 'enquiryPageDescription' : 'metaDescription'];
  document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t[el.dataset.i18n]; });
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => el.placeholder = t[el.dataset.i18nPlaceholder]);
  document.querySelector('.filter-group')?.setAttribute('aria-label', t.filterLabel);
  productList?.setAttribute('aria-label', t.productListLabel);
  productScrollButtons[0]?.setAttribute('aria-label', t.productScrollPrevious);
  productScrollButtons[1]?.setAttribute('aria-label', t.productScrollNext);
  document.querySelectorAll('[data-brand]').forEach(el => el.setAttribute('aria-label', t.brandAsk.replace('{brand}', el.dataset.brand)));
  document.querySelectorAll('[data-legal-page]').forEach(link => link.setAttribute('href', `/${link.dataset.legalPage}${language === 'fr' ? '-fr' : ''}.html`));
  updateProductFilter();
  document.querySelector('.language-current').textContent = language === 'fr' ? 'FR' : 'EN';
  document.querySelector('.language-next').textContent = language === 'fr' ? 'EN' : 'FR';
  document.querySelector('.language-switch').setAttribute('aria-label', t.switchLanguage);
  document.querySelectorAll('.brand').forEach(el => el.setAttribute('aria-label', t.home));
  document.querySelector('.desktop-nav')?.setAttribute('aria-label', t.navLabel);
  const heroImage = document.querySelector('.hero-image');
  if (heroImage) heroImage.alt = t.heroAlt;
  document.querySelector('.hero-scroll')?.setAttribute('aria-label', t.explore);
  document.querySelectorAll('[data-inquiry]').forEach(link => {
    const target = new URL(language === 'fr' ? '/fr/mail/' : '/mail/', window.location.origin);
    if (link.dataset.category) target.searchParams.set('category', link.dataset.category);
    if (link.dataset.brand) target.searchParams.set('brand', link.dataset.brand);
    link.href = target.pathname + target.search;
  });
  document.querySelectorAll('[data-home-link]').forEach(link => { link.href = language === 'fr' ? '/fr/' : '/'; });
  if (form) {
    status.textContent = '';
    form.querySelectorAll('input, textarea, select').forEach(input => input.setCustomValidity(''));
    if (!result.hidden) { inquiryText = formatInquiry(); preview.textContent = inquiryText; }
  }
  updateInquiryState();
}
document.querySelectorAll('[data-filter]').forEach(button => button.addEventListener('click', () => updateProductFilter(button.dataset.filter)));
function redirectLegacyRoute() {
  const nextLanguage = requestedLanguage === 'en' || requestedLanguage === 'fr' ? requestedLanguage : language;
  const mailRoute = Boolean(form) || window.location.hash === '#mail';
  if (window.location.hash !== '#mail' && nextLanguage === language && !pageParameters.has('lang')) return;
  const target = new URL(mailRoute ? (nextLanguage === 'fr' ? '/fr/mail/' : '/mail/') : (nextLanguage === 'fr' ? '/fr/' : '/'), window.location.origin);
  target.search = window.location.search;
  target.searchParams.delete('lang');
  if (window.location.hash !== '#mail') target.hash = window.location.hash;
  if (target.href !== window.location.href) window.location.replace(target.href);
}
window.addEventListener('hashchange', redirectLegacyRoute);

function enableDraftSwitch(link, refresh, isFinished) {
  // Switch the draft in memory. Never put buyer-entered text in a URL or browser storage.
  link.addEventListener('click', event => {
    if (isFinished() || !result.hidden || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const next = language === 'fr' ? 'en' : 'fr';
    const selections = [...form.querySelectorAll('select')].map(el => [el, el.selectedIndex]);
    history.replaceState(null, '', link.href);
    setLanguage(next);
    for (const [el, index] of selections) el.selectedIndex = index;
    refresh();
    window.duneQuote?.paint();
    const canonical = document.querySelector('link[rel="alternate"][hreflang="' + next + '"]').href;
    document.querySelector('link[rel="canonical"]').href = canonical;
    document.querySelector('meta[property="og:url"]').content = canonical;
    document.querySelector('meta[name="twitter:title"]').content = document.title;
    document.querySelector('meta[name="twitter:description"]').content = translations[next].enquiryPageDescription;
    document.querySelector('meta[property="og:locale"]').content = next === 'fr' ? 'fr_FR' : 'en_US';
    document.querySelector('meta[property="og:locale:alternate"]').content = next === 'fr' ? 'en_US' : 'fr_FR';
    const schema = document.querySelector('script[type="application/ld+json"]');
    const data = JSON.parse(schema.textContent);
    const contact = data['@graph'].find(node => node['@type'] === 'ContactPage');
    Object.assign(contact, { '@id': canonical + '#webpage', url: canonical, inLanguage: next,
      name: document.title, description: translations[next].enquiryPageDescription });
    schema.textContent = JSON.stringify(data);
  });
}

// Product slugs are public. Amounts, notes and contact details stay in the form.
function initQuoteList() {
  const section = form.querySelector('[data-quote-list]');
  const lines = section.querySelector('[data-lines]');
  const add = section.querySelector('[data-add-product]');
  const { interest, message, packaging } = form.elements;
  const link = document.querySelector('[data-language-link]');
  const docs = [...form.querySelectorAll('[name=documents]')];
  const choices = new Map(productChoices.map(p => [p.slug, p]));
  const requested = pageParameters.getAll('items').flatMap(value => value.split(',')).filter(Boolean);
  const url = lang => lang === 'fr' ? '/fr/mail/' : '/mail/';
  const fields = [
    ['.mail-heading h1', 'listTitle'], ['.mail-description', 'listIntro'],
    ['[data-i18n="messageLabel"]', 'listNote'], ['.inquiry-specs summary', 'listShared']
  ].map(([selector, key]) => {
    const el = document.querySelector(selector);
    return { el, key, original: el.dataset.i18n };
  });
  const current = () => [...lines.children];
  const limit = document.querySelector('#message-limit');
  const details = form.querySelector('.inquiry-specs');

  function layout(active) {
    section.hidden = !active;
    form.classList.toggle('list-active', active);
    form.querySelectorAll('[data-single]').forEach(el => { el.hidden = active; });
    for (const { el, key, original } of fields) {
      el.dataset.i18n = active ? key : original;
      el.textContent = translations[language][el.dataset.i18n];
    }
    interest.required = !active;
    message.required = !active;
    limit.hidden = !active;
    message.setCustomValidity('');
    message.dataset.i18nPlaceholder = active ? 'listHint' : 'messagePlaceholder';
    message.placeholder = translations[language][message.dataset.i18nPlaceholder];
    details.open = active;
  }

  function storeSelection() {
    const rows = current();
    const packs = Object.fromEntries(rows.map(row => [row.dataset.line, row.querySelector('[data-packaging]').value]));
    const checked = code => docs.some(box => box.value === code && box.checked);
    duneQuote.save(rows.map(row => row.dataset.line), { packs, pds: checked('TDS / PDS'), sds: checked('SDS') });
  }

  function update() {
    const t = translations[language];
    const rows = current();
    const picked = rows.map(row => row.dataset.line);
    const first = choices.get(picked[0]);
    // The category belongs to the first row. A hidden, empty required select
    // must not block validation of the visible product picker.
    section.querySelector('[data-selection-note]').hidden = !first || !duneQuote.canSave;
    interest.required = !!first;
    interest.value = first?.category || '';
    const intro = document.querySelector('.mail-description');
    intro.dataset.i18n = first ? 'listIntro' : 'listIntroEmpty';
    intro.textContent = t[intro.dataset.i18n];
    const prompt = add.closest('label').querySelector('span');
    prompt.dataset.i18n = first ? 'listAdd' : 'listFirst';
    prompt.textContent = t[prompt.dataset.i18n];
    for (const row of rows) {
      const p = choices.get(row.dataset.line);
      const sheet = row.querySelector('[data-line-sheet]');
      sheet.href = '/documents/sinopec/' + p.slug + '-' + language + '.pdf';
      sheet.setAttribute('aria-label', 'PDF · ' + p.reference + ' · ' + language.toUpperCase());
      const remove = row.querySelector('[data-remove]');
      remove.textContent = t.listRemove;
      remove.setAttribute('aria-label', t.listRemove + ' ' + p.reference);
      row.querySelector('[data-amount]').placeholder = t.quantityPlaceholder;
    }
    add.replaceChildren(new Option(t.listSelect, ''));
    for (const p of productChoices) {
      if (!picked.includes(p.slug)) add.add(new Option(p.reference, p.slug));
    }
    add.closest('label').hidden = picked.length === choices.size;
    add.required = !rows.length;
    add.setCustomValidity(rows.length ? '' : t.listEmpty);
    const params = new URLSearchParams({ items: picked.join(',') });
    const other = language === 'fr' ? 'en' : 'fr';
    link.lang = link.hreflang = other;
    link.href = url(other) + '#' + params;
    history.replaceState(null, '', url(language) + '#' + params);
    storeSelection();
    checkLength();
  }

  function append(id, initialPack = '') {
    if (!choices.has(id) || current().some(row => row.dataset.line === id)) return;
    const p = choices.get(id);
    const row = document.querySelector('#quote-line').content.firstElementChild.cloneNode(true);
    row.dataset.line = id;
    row.querySelector('legend').textContent = 'SINOPEC ' + p.reference;
    row.querySelector('.line-spec span').textContent = p.grade + ' · ' + p.standard;
    for (const el of row.querySelectorAll('[data-i18n]')) el.textContent = translations[language][el.dataset.i18n];
    const pack = row.querySelector('[data-packaging]');
    for (const opt of packaging.options) {
      if (opt.value && !p.packs.includes(opt.dataset.pack)) continue;
      const option = opt.cloneNode(true);
      option.value = opt.dataset.pack || '';
      pack.add(option);
    }
    if ([...pack.options].some(o => o.value === initialPack)) pack.value = initialPack;
    const amount = row.querySelector('[data-amount]');
    amount.addEventListener('input', () => { amount.setCustomValidity(''); });
    row.querySelector('[data-remove]').addEventListener('click', () => {
      const next = row.nextElementSibling || row.previousElementSibling;
      row.remove();
      update();
      (next?.querySelector('[data-amount]') || add).focus();
    });
    lines.append(row);
    return amount;
  }

  // The Worker has one set of top-level product fields. Keep them specific to
  // the first row, and include the full itemised request in the shared message.
  function serialize(data) {
    const t = translations[language];
    const rows = current();
    const text = rows.map((row, index) => {
      const p = choices.get(row.dataset.line);
      const amount = row.querySelector('[data-amount]').value.trim();
      const pack = row.querySelector('[data-packaging]').selectedOptions[0];
      const qty = [amount, pack.value ? pack.textContent : ''].filter(Boolean).join(' · ');
      if (data && index === 0) {
        data.set('interest', p.category);
        data.set('preferredBrand', 'SINOPEC');
        data.set('productReference', p.reference + (rows.length > 1 ? ' (1/' + rows.length + ')' : ''));
        data.set('viscosity', p.grade);
        data.set('specification', p.standard);
        data.set('quantity', qty);
      }
      return (index + 1) + '. SINOPEC ' + p.reference + ' | ' + p.grade + ' | ' + p.standard + '\n   ' + qty;
    });
    const notes = message.value.trim();
    const summary = t.listHeading + ' (' + rows.length + ')\n' + text.join('\n');
    const withNotes = summary + '\n\n' + t.listComment + '\n' + notes;
    if (data) data.set('message', notes ? withNotes : summary);
    return message.maxLength - withNotes.length;
  }

  // Count the actual translated rows, packaging and notes against the Worker's limit.
  // Editing a quantity or changing language must never truncate an existing draft.
  function checkLength() {
    if (section.hidden) return;
    const remaining = serialize();
    const t = translations[language];
    const label = remaining < 0 ? t.listShorten : t.listRemaining;
    limit.textContent = label + ' · ' + Math.abs(remaining);
    message.setCustomValidity(remaining < 0 ? limit.textContent : '');
  }
  // Also validate restored or autofilled values before the main submit handler.
  form.addEventListener('submit', event => {
    checkLength();
    if (!message.reportValidity()) {
      event.preventDefault();
      event.stopImmediatePropagation();
    }
  }, true);
  form.addEventListener('input', checkLength);
  form.addEventListener('change', checkLength);
  layout(true);
  section.querySelector('[data-invalid-list]').hidden = requested.every(id => choices.has(id));
  function restoreList(initial) {
    const saved = duneQuote.current;
    const old = new Map(current().map(row => [row.dataset.line, row]));
    for (const [id, row] of old) if (!saved.ids.includes(id)) row.remove();
    saved.ids.forEach((id, index) => {
      if (old.has(id)) lines.append(old.get(id));
      else append(id);
      const select = lines.lastElementChild.querySelector('[data-packaging]');
      const code = (initial && !index && pageParameters.get('pack')) || saved.packs[id] || '';
      select.value = [...select.options].some(opt => opt.value === code) ? code : '';
    });
    for (const box of docs) {
      const key = box.value === 'SDS' ? 'sds' : 'pds';
      box.checked = saved[key] || (initial && pageParameters.get(key) === '1');
    }
    update();
  }
  for (const box of docs) box.addEventListener('change', () => { if (writeQuoteList) storeSelection(); });
  lines.addEventListener('change', event => {
    if (event.target.matches('[data-packaging]')) storeSelection();
  });
  duneQuote.onRestore(() => {
    if (writeQuoteList && result.hidden) restoreList(false);
  });
  add.addEventListener('change', () => {
    const input = append(add.value);
    update();
    input?.focus();
  });
  restoreList(true);
  writeQuoteList = serialize;
  enableDraftSwitch(link, update, () => !writeQuoteList);
  form.addEventListener('reset', () => {
    writeQuoteList = null;
    lines.replaceChildren();
    add.required = false;
    add.setCustomValidity('');
    layout(false);
    window.duneQuote?.paint();
    history.replaceState(null, '', url(language));
    link.href = url(language === 'fr' ? 'en' : 'fr');
  }, { once: true });
}

function initProductEnquiry() {
  const { interest, productReference, preferredBrand, viscosity, packaging } = form.elements;
  const item = productChoices.find(p => p.slug === pageParameters.get('item'));
  const link = document.querySelector('[data-language-link]');
  const intro = document.querySelector('.mail-description');
  const base = lang => lang === 'fr' ? '/fr/mail/' : '/mail/';
  const other = () => language === 'fr' ? 'en' : 'fr';
  const documents = [...form.querySelectorAll('input[name="documents"]')];
  function filterPackaging(active) {
    for (const opt of packaging.options) {
      const unavailable = active && opt.dataset.pack && !item.packs.includes(opt.dataset.pack);
      opt.hidden = opt.disabled = Boolean(unavailable);
    }
  }
  const cleanLink = () => {
    filterPackaging(false);
    link.href = base(other());
    history.replaceState(null, '', base(language));
    intro.textContent = translations[language].inquiryDescription;
  };
  form.addEventListener('reset', cleanLink);
  // Product pages send a single, immutable item identifier. Do not merge conflicting presets.
  if (!item || pageParameters.getAll('item').length !== 1 || pageParameters.has('preset')
      || (pageParameters.has('category') && pageParameters.get('category') !== item.category)
      || (pageParameters.has('brand') && pageParameters.get('brand') !== 'SINOPEC')) {
    interest.selectedIndex = -1;
    intro.textContent = translations[language].unknownProduct;
    return;
  }
  const defaults = { productReference: item.reference, preferredBrand: 'SINOPEC',
                     viscosity: item.grade, specification: item.standard };
  interest.value = item.category;
  for (const [key, value] of Object.entries(defaults)) form.elements[key].value = value;
  filterPackaging(true);
  const pack = [...packaging.options].find(option => !option.disabled && option.dataset.pack === pageParameters.get('pack'));
  if (pack) pack.selected = true;
  for (const box of documents) box.checked = pageParameters.get(box.value === 'SDS' ? 'sds' : 'pds') === '1';
  form.querySelector('.inquiry-specs').open = true;

  let selected = true;
  let finished = false;
  function syncProductLinks() {
    if (finished) return;
    link.lang = link.hreflang = other();
    if (!selected) {
      link.href = base(other()) + '?category=' + interest.value;
      return;
    }
    const choices = new URLSearchParams();
    const code = packaging.selectedOptions[0]?.dataset.pack;
    if (code) choices.set('pack', code);
    for (const box of documents) {
      if (box.checked) choices.set(box.value === 'SDS' ? 'sds' : 'pds', '1');
    }
    const back = document.createElement('a');
    back.href = (language === 'fr' ? '/fr' : '') + '/products/sinopec/' + item.slug + '/'
      + (choices.size ? '#' + choices : '');
    back.textContent = 'SINOPEC ' + item.reference;
    back.className = 'text-link';
    intro.replaceChildren(back, ' · ', translations[language].selectedProductHelp);
    choices.set('item', item.slug);
    link.href = duneQuote.carry(base(other()) + '#' + choices);
  }
  syncProductLinks();
  packaging.addEventListener('change', syncProductLinks);
  for (const box of documents) box.addEventListener('change', syncProductLinks);

  enableDraftSwitch(link, syncProductLinks, () => finished);

  // Remove only untouched defaults when an edit makes the selected reference obsolete.
  function detachProduct(keys) {
    if (finished) return;
    for (const key of keys) {
      if (form.elements[key].value === defaults[key]) form.elements[key].value = '';
    }
    selected = false;
    cleanLink();
    syncProductLinks();
  }
  interest.addEventListener('change', () => detachProduct(Object.keys(defaults)));
  preferredBrand.addEventListener('change', () => detachProduct(['productReference', 'specification']));
  viscosity.addEventListener('change', () => detachProduct(['productReference']));
  productReference.addEventListener('change', () => detachProduct([]));
  form.addEventListener('reset', () => { finished = true; });
}

function initOrdinaryEnquiry(params) {
  const { interest, preferredBrand, productReference, viscosity, packaging } = form.elements;
  const link = document.querySelector('[data-language-link]');
  const intro = document.querySelector('.mail-description');
  const base = lang => lang === 'fr' ? '/fr/mail/' : '/mail/';
  const single = key => params.getAll(key).length === 1 ? params.get(key) : '';
  let category = single('category');
  if (![...interest.options].some(opt => opt.value === category)) category = '';
  if (category) interest.value = category;
  const preset = single('preset');
  const topicId = single('topic');
  let group = !params.has('topic') && enquiryGrades.find(item =>
    item.category === category && Object.hasOwn(item.grades, preset));
  const candidate = Object.hasOwn(enquiryTopics, topicId) && enquiryTopics[topicId];
  let topic = !params.has('preset') && candidate && candidate.category === category && candidate;
  let brand = single('brand');
  if (brand) {
    preferredBrand.value = brand.slice(0, 254);
    if (!category) interest.selectedIndex = -1;
  }

  // Only fixed public presets can travel in a link. All buyer edits stay in the form.
  function syncLink() {
    const other = language === 'fr' ? 'en' : 'fr';
    const query = new URLSearchParams();
    if (category) query.set('category', category);
    if (group) query.set('preset', preset);
    if (topic) query.set('topic', topicId);
    if (brand && [...preferredBrand.list.options].some(opt => opt.value === brand)) query.set('brand', brand);
    link.lang = link.hreflang = other;
    link.href = base(other) + (query.size ? '?' + query : '');
  }

  let autoReference = Boolean(group || topic);
  let autoGrade = Boolean(group);
  let autoPack = Boolean(topic?.pack);
  if (autoGrade) viscosity.value = group.grades[preset];
  if (autoPack) {
    const choice = [...packaging.options].find(opt => opt.dataset.pack === topic.pack);
    if (choice) choice.selected = true;
  }
  if (group || topic || (brand && category)) form.querySelector('.inquiry-specs').open = true;
  function refresh() {
    if (autoReference) productReference.value = group ? group.names[language] : topic[language].reference;
    intro.textContent = topic ? topic[language].hint : translations[language].inquiryDescription;
    syncLink();
  }
  productReference.addEventListener('input', () => { autoReference = false; });
  viscosity.addEventListener('input', () => { autoGrade = false; });
  packaging.addEventListener('change', () => { autoPack = false; });
  preferredBrand.addEventListener('input', () => { brand = ''; syncLink(); });
  function clearSuggestions() {
    if (autoReference) productReference.value = '';
    if (autoGrade) viscosity.value = '';
    if (autoPack) packaging.selectedIndex = 0;
    autoReference = autoGrade = autoPack = false;
    group = topic = null;
    refresh();
  }
  interest.addEventListener('change', () => {
    category = interest.value;
    clearSuggestions();
    history.replaceState(null, '', base(language) + link.search);
  });
  form.addEventListener('reset', () => {
    category = brand = '';
    clearSuggestions();
    history.replaceState(null, '', base(language));
  });
  refresh();
  enableDraftSwitch(link, refresh, () => false);
}

if (form) {
  // Keep the list shortcut on the blank form, away from prefilled requests.
  const startList = form.querySelector('[data-list-start]');
  startList.hidden = ['item', 'preset', 'brand', 'category'].some(key => pageParameters.has(key));
  form.addEventListener('reset', () => { startList.hidden = false; });
  form.addEventListener('invalid', event => {
    const input = event.target;
    if (!input.value.trim()) input.setCustomValidity(translations[language].requiredField);
    else if (input.type === 'email' && (input.validity.typeMismatch || input.validity.patternMismatch)) input.setCustomValidity(translations[language].invalidEmail);
  }, true);
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (requestInFlight) return;
    for (const input of form.querySelectorAll('input[required], textarea[required]')) {
      if (!input.value.trim()) { input.setCustomValidity(translations[language].requiredField); input.reportValidity(); return; }
    }
    inquiryText = formatInquiry();
    preview.textContent = inquiryText;
    form.hidden = true;
    result.hidden = false;
    window.duneQuote?.paint();
    status.textContent = '';
    result.scrollIntoView({ block: 'start' });
    try {
      prepareInquiryRequest();
      void submitInquiry();
    } catch {
      inquiryPhase = 'error';
      inquiryError = 'service_unavailable';
      updateInquiryState();
    }
  });
  form.querySelectorAll('input, textarea, select').forEach(input => input.addEventListener('input', () => input.setCustomValidity('')));
  sendInquiryButton.addEventListener('click', () => { void submitInquiry(); });
  document.querySelector('#edit-inquiry').addEventListener('click', () => {
    if (requestInFlight) return;
    if (inquiryPhase === 'accepted') {
      form.reset();
      activeRequest = null;
      activeRequestSignature = '';
    }
    inquiryPhase = 'idle';
    inquiryError = '';
    result.hidden = true;
    form.hidden = false;
    window.duneQuote?.paint();
    form.elements.name.focus();
  });
  document.querySelector('#copy-inquiry').addEventListener('click', async () => {
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(inquiryText);
      status.textContent = translations[language].copySuccess;
    } catch { status.textContent = translations[language].copyFailure; }
  });
  document.querySelector('#download-inquiry').addEventListener('click', () => {
    const url = URL.createObjectURL(new Blob(['\uFEFF' + inquiryText], { type: 'text/plain;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'DUNE-business-inquiry.txt';
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
}
const year = document.querySelector('#year');
if (year) year.textContent = String(new Date().getFullYear());
setLanguage(language);
if (form) {
  if (pageParameters.has('items') || pageParameters.has('item')) {
    if (pageParameters.has('items')) initQuoteList();
    else initProductEnquiry();
    // A new enquiry after a successful submission starts from a blank form.
    form.addEventListener('reset', () => initOrdinaryEnquiry(new URLSearchParams()), { once: true });
  } else {
    initOrdinaryEnquiry(pageParameters);
  }
}
window.duneQuote?.paint();
redirectLegacyRoute();
