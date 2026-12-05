(function (root) {
  'use strict';
  const KEY = 'pg-boiler-comparison-v1';
  const LIMIT = 4;
  function clean(items, products) {
    if (!Array.isArray(items)) return [];
    const seen = new Set();
    return items.flatMap(item => {
      if (!item || typeof item.id !== 'string' || !/^[a-zA-Z0-9_-]{1,80}$/.test(item.id) || seen.has(item.id)) return [];
      const product = products?.find(p => p.id === item.id);
      if (products && !product) return [];
      seen.add(item.id);
      const sku = typeof item.sku === 'string' && /^[a-zA-Z0-9_-]{1,80}$/.test(item.sku) ? item.sku : '';
      return [{ id: item.id, sku: product ? (product.options.find(o => o.sku === sku) || product.options[0]).sku : sku }];
    }).slice(0, LIMIT);
  }
  function rows(selected, products) {
    const views = selected.map(item => {
      const product = products.find(p => p.id === item.id);
      return { product, option: product.options.find(o => o.sku === item.sku) || product.options[0] };
    });
    const keys = [...new Set(views.flatMap(v => Object.keys(v.option.specs)))];
    const result = [
      { label: 'Бренд', values: views.map(v => v.product.brand) },
      { label: 'Артикул', values: views.map(v => v.option.sku) },
      { label: 'Комплектация и бункер', values: views.map(v => v.option.label) },
      { label: 'Цена выбранной комплектации', values: views.map(v => v.option.price == null ? 'Цена по запросу' : new Intl.NumberFormat('ru-RU').format(v.option.price) + ' ₽') },
      ...keys.map(key => ({ label: key, values: views.map(v => v.option.specs[key] || 'Не указано') })),
      { label: 'Описание', values: views.map(v => v.option.description || 'Не указано') },
      { label: 'Оснащение и возможности', values: views.map(v => v.option.features.join('\n') || 'Не указано') },
      { label: 'Уточнения по комплектации', values: views.map(v => v.option.warnings.join('\n') || 'Нет дополнительных примечаний в карточке') },
    ];
    return result.map(row => ({ ...row, different: new Set(row.values.map(v => String(v).trim().replace(/\s+/g, ' ').toLocaleLowerCase('ru-RU'))).size > 1 }));
  }
  const api = { KEY, LIMIT, clean, rows };
  if (typeof module === 'object' && module.exports) { module.exports = api; return; }
  root.BoilerComparison = api;
  if (!root.document) return;
  const document = root.document;
  const script = document.getElementById('boiler-comparison-script');
  if (!script) return;
  const app = document.getElementById('comparison-app');
  let products = null, loading = null, storageWarning = false;
  let selected = [];
  try { selected = clean(JSON.parse(root.localStorage.getItem(KEY) || '[]')); } catch (_) { /* Session fallback. */ }
  const query = new URLSearchParams(root.location.search);
  const imported = !!app && (query.has('items') || query.has('add'));
  if (imported) {
    const incoming = (query.get(query.has('items') ? 'items' : 'add') || '').split(',').map(value => { const [id, sku] = value.split('~'); return { id, sku }; });
    selected = clean(query.has('items') ? incoming : [...incoming, ...selected]);
  }
  const el = (tag, className, text) => { const n = document.createElement(tag); if (className) n.className = className; if (text != null) n.textContent = text; return n; };
  const status = el('p', 'compare-notice'); status.id = 'compare-status'; status.setAttribute('role', 'status'); status.hidden = true; document.body.append(status);
  let noticeTimer;
  function say(text) { clearTimeout(noticeTimer); status.textContent = text; status.hidden = false; noticeTimer = setTimeout(() => { status.hidden = true; }, 8000); }
  const tray = el('aside', 'compare-tray'); tray.hidden = true; tray.setAttribute('aria-label', 'Выбранные котлы');
  const trayLabel = el('span'); const trayLink = el('a', 'btn lime', 'Сравнить');
  const trayClear = el('button', 'compare-tray-clear', 'Очистить'); trayClear.type = 'button'; trayClear.dataset.compareClear = '';
  tray.append(trayLabel, trayLink, trayClear); document.body.append(tray);
  const comparisonURL = () => (script.dataset.site || '') + '/sravnenie-kotlov/?' + (app ? 'items=' : 'add=') + encodeURIComponent(selected.map(x => x.id + '~' + x.sku).join(','));
  function persist() {
    try { root.localStorage.setItem(KEY, JSON.stringify(selected)); }
    catch (_) { if (!storageWarning) { say('Браузер не разрешает сохранение. Для переноса выбранных моделей откройте сравнение кнопкой «Сравнить».'); storageWarning = true; } }
    if (app) { try { root.history.replaceState(null, '', comparisonURL() + root.location.hash); } catch (_) { /* Sandboxed file preview. */ } }
  }
  async function load() {
    if (products) return products;
    const inline = document.getElementById('boiler-comparison-data');
    if (!loading) loading = (inline ? Promise.resolve().then(() => JSON.parse(inline.textContent)) : fetch(script.dataset.catalog, { credentials: 'same-origin' }).then(response => {
      if (!response.ok) throw new Error('catalog'); return response.json();
    })).then(data => {
      if (!Array.isArray(data) || data.some(p => !p.id || !p.options?.length)) throw new Error('catalog');
      products = data; selected = clean(selected, products); persist(); return products;
    }).catch(error => { loading = null; throw error; });
    return loading;
  }
  function renderButtons() {
    document.querySelectorAll('[data-compare-id]').forEach(button => {
      const current = selected.find(item => item.id === button.dataset.compareId);
      const sku = button.dataset.compareSku;
      const active = !!current && (!sku || current.sku === sku);
      button.setAttribute('aria-pressed', String(active));
      button.textContent = active ? 'В сравнении ✓' : current ? 'Обновить в сравнении' : 'Добавить в сравнение';
    });
    document.querySelectorAll('[data-compare-count]').forEach(n => { n.textContent = String(selected.length); });
    document.querySelectorAll('[data-comparison-link]').forEach(link => { link.href = comparisonURL(); });
    tray.hidden = !selected.length || !!app;
    document.body.classList.toggle('has-comparison-tray', !tray.hidden);
    trayLabel.textContent = `Выбрано: ${selected.length} из ${LIMIT}`; trayLink.href = comparisonURL();
  }
  function renderTable() {
    if (!app || !products) return;
    document.getElementById('comparison-loading').hidden = true;
    document.getElementById('comparison-error').hidden = true;
    document.getElementById('comparison-empty').hidden = !!selected.length;
    document.getElementById('comparison-single').hidden = selected.length !== 1;
    const output = document.getElementById('comparison-result'); output.hidden = !selected.length; output.replaceChildren();
    const differences = document.getElementById('compare-differences'); differences.disabled = selected.length < 2;
    if (!selected.length) return;
    const scroll = el('div', 'compare-scroll'); scroll.tabIndex = 0; scroll.setAttribute('role', 'region'); scroll.setAttribute('aria-label', 'Таблица сравнения котлов — прокручивается по горизонтали');
    const table = el('table', 'comparison-table');
    const caption = el('caption', 'visually-hidden', 'Характеристики и описания выбранных моделей'); table.append(caption);
    const thead = el('thead'); const headers = el('tr'); const corner = el('th', '', 'Модель'); corner.scope = 'col'; headers.append(corner);
    for (const item of selected) {
      const product = products.find(p => p.id === item.id); const option = product.options.find(o => o.sku === item.sku);
      const cell = el('th'); cell.scope = 'col';
      const image = el('img'); image.src = product.image; image.alt = product.name; image.width = 120; image.height = 130; image.loading = 'lazy';
      const title = el('a', 'compare-model-name', product.name); title.href = product.path;
      const price = el('strong', 'compare-price', option.price == null ? 'Цена по запросу' : new Intl.NumberFormat('ru-RU').format(option.price) + ' ₽');
      const label = el('label', 'compare-option-label', 'Комплектация и бункер');
      const select = el('select'); select.setAttribute('aria-label', 'Комплектация: ' + product.name); select.dataset.compareOption = product.id;
      for (const config of product.options) { const o = el('option', '', config.label); o.value = config.sku; select.append(o); }
      select.value = item.sku; select.disabled = product.options.length < 2; label.append(select);
      const remove = el('button', 'compare-remove', 'Убрать'); remove.type = 'button'; remove.dataset.compareRemove = product.id; remove.setAttribute('aria-label', 'Убрать из сравнения: ' + product.name);
      const source = el('a', 'compare-source', 'Данные производителя ↗'); source.href = product.source; source.target = '_blank'; source.rel = 'noopener';
      cell.append(image, title, price, label, remove, source); headers.append(cell);
    }
    thead.append(headers); table.append(thead);
    const tbody = el('tbody'); let displayed = 0;
    for (const row of rows(selected, products)) {
      if (differences.checked && selected.length > 1 && !row.different) continue;
      const tr = el('tr', row.different ? 'compare-different' : '');
      const heading = el('th', '', row.label); heading.scope = 'row'; tr.append(heading);
      row.values.forEach(value => { tr.append(el('td', '', value)); }); tbody.append(tr); displayed++;
    }
    table.append(tbody); scroll.append(table); output.append(scroll);
    if (!displayed) output.append(el('p', 'fine', 'По указанным характеристикам отличий нет.'));
    output.append(el('p', 'fine', 'Описание, артикул и оснащение также участвуют в режиме «Только отличия». Подсветка означает различие указанных данных, а не преимущество одной модели.'));
  }
  function render() { renderButtons(); renderTable(); }
  function changed() { selected = clean(selected, products); persist(); render(); }
  async function start() {
    renderButtons();
    if (!app && !selected.length && !document.querySelector('[data-compare-id]')) return;
    try { await load(); render(); }
    catch (_) { if (app) { document.getElementById('comparison-loading').hidden = true; document.getElementById('comparison-error').hidden = false; } }
  }
  document.addEventListener('click', async event => {
    const button = event.target.closest('[data-compare-id], [data-compare-remove], [data-compare-clear], #compare-retry');
    if (!button) return;
    if (button.hasAttribute('data-compare-clear')) { selected = []; changed(); say('Сравнение очищено'); return; }
    if (button.dataset.compareRemove) { selected = selected.filter(item => item.id !== button.dataset.compareRemove); changed(); return; }
    if (button.id === 'compare-retry') { document.getElementById('comparison-loading').hidden = false; await start(); return; }
    button.disabled = true;
    try {
      await load();
      const product = products.find(p => p.id === button.dataset.compareId); if (!product) { say('Эта модель больше не доступна для сравнения.'); return; }
      const sku = product.options.find(o => o.sku === button.dataset.compareSku)?.sku || product.options[0].sku;
      const existing = selected.find(item => item.id === product.id);
      if (existing && (!button.dataset.compareSku || existing.sku === sku)) { selected = selected.filter(item => item.id !== product.id); say('Модель убрана из сравнения'); }
      else if (existing) { existing.sku = sku; say('Комплектация обновлена в сравнении'); }
      else if (selected.length >= LIMIT) { say('Можно сравнить до 4 моделей. Уберите одну модель, чтобы добавить другую.'); return; }
      else { selected.push({ id: product.id, sku }); say('Модель добавлена. Нажмите «Сравнить», чтобы посмотреть отличия.'); }
      changed();
    } catch (_) { say('Не удалось добавить модель: характеристики не загрузились. Выбранные ранее модели сохранены. Попробуйте ещё раз.'); }
    finally { button.disabled = false; }
  });
  document.addEventListener('change', event => {
    if (event.target.dataset.compareOption) {
      const item = selected.find(x => x.id === event.target.dataset.compareOption);
      if (item) item.sku = event.target.value; changed();
      document.querySelectorAll('[data-compare-option]').forEach(select => { if (select.dataset.compareOption === item?.id) select.focus(); });
    }
    if (event.target.id === 'compare-differences') renderTable();
  });
  document.addEventListener('comparison:configuration', renderButtons);
  root.addEventListener('storage', event => {
    if (event.key === KEY || event.key === null) { try { selected = clean(JSON.parse(root.localStorage.getItem(KEY) || '[]'), products); } catch (_) { selected = []; } render(); }
  });
  root.addEventListener('pageshow', renderButtons);
  start();
})(typeof window === 'object' ? window : globalThis);
