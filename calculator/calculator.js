(function () {
  'use strict';
  const C = window.PelletCalculator;
  const $ = id => document.getElementById(id);
  const form = $('calculator');
  const num = (n, digits = 0) => !Number.isFinite(n) ? '—' : new Intl.NumberFormat('ru-RU', { maximumFractionDigits: digits, minimumFractionDigits: digits }).format(n);
  const money = n => `${num(n)} ₽`;
  let current = null;
  let input = null;
  let timer;
  let started = false;
  let resultRecorded = false;
  let attachedCalculation = '';
  const track = name => window.PelletsAnalytics?.trackGoal(name);
  function startCalculation() {
    if (!started) { started = true; track('calculator_start'); }
  }
  function read() {
    const data = { city: $('city').value, insulation: form.querySelector('[name=insulation]:checked')?.value, knownLoss: $('knownLoss').checked };
    for (const key of Object.keys(C.limits)) data[key] = $(key).valueAsNumber;
    return data;
  }
  function renderErrors(errors) {
    form.querySelectorAll('[aria-invalid]').forEach(e => e.removeAttribute('aria-invalid'));
    const keys = Object.keys(errors);
    $('errors').replaceChildren();
    if (keys.length) {
      const ul = document.createElement('ul');
      for (const key of keys) {
        const li = document.createElement('li'); li.textContent = errors[key]; ul.append(li);
        if ($(key)) $(key).setAttribute('aria-invalid', 'true');
      }
      $('errors').append(ul);
    }
    $('errors').hidden = !keys.length;
    $('results').hidden = !!keys.length;
    $('invalid-result').hidden = !keys.length;
    $('model-section').hidden = !!keys.length;
    $('copy').disabled = !!keys.length;
    $('save').disabled = !!keys.length;
  }
  function updateModels(result) {
    const container = $('models'); container.replaceChildren();
    for (const brand of ['BIOTEP', 'FACI']) {
      const model = C.recommend(result.capacity, window.PelletModels.filter(x => x.brand === brand));
      const card = document.createElement('article'); card.className = 'model-card';
      if (model) {
        const image = document.createElement('img'); image.src = model.image; image.alt = model.name; image.width = 120; image.height = 150; card.append(image);
      }
      const info = document.createElement('div');
      const tag = document.createElement('p'); tag.className = 'eyebrow'; tag.textContent = brand; info.append(tag);
      const title = document.createElement('h3'); title.textContent = model ? model.name : 'Индивидуальный проект'; info.append(title);
      const text = document.createElement('p');
      if (model) {
        text.textContent = `Мощность: ${model.powerLabel}. ` + (model.min && model.min > result.peak ? 'Минимальная мощность выше потерь объекта: потребуется отдельная проверка схемы и буферной ёмкости.' : 'Проверить минимальную мощность, работу в межсезонье и запас для ГВС.');
      } else text.textContent = 'Расчётная нагрузка выше мощности моделей этой линейки. Нужен отдельный подбор оборудования или каскада.';
      info.append(text);
      if (model) {
        const link = document.createElement('a'); link.href = model.url; link.target = '_blank'; link.rel = 'noopener'; link.textContent = 'Посмотреть в каталоге'; info.append(link);
        const compare = document.createElement('button'); compare.type = 'button'; compare.className = 'compare-button'; compare.dataset.compareId = model.id; compare.setAttribute('aria-pressed', 'false'); compare.textContent = 'Добавить в сравнение'; info.append(compare);
      }
      card.append(info); container.append(card);
    }
  }
  function summary() {
    if (!current?.ok) return '';
    const city = $('city').selectedOptions[0].textContent;
    const lines = ['PelletsGrupp — предварительная оценка отопления', city,
      input.knownLoss ? `Основа: известные теплопотери ${num(input.loss, 1)} кВт` : `Площадь ${num(input.area, 1)} м²; высота ${num(input.height, 1)} м; q = ${C.insulation[input.insulation]} Вт/(м³·°C)`,
      `Температура внутри ${num(input.indoor, 1)} °C; зимняя ${num(input.design, 1)} °C; средняя за сезон ${num(input.average, 1)} °C`,
      `Сезон ${input.days} дней; норма PelletsGrupp 2 кг/(кВт·сут) — максимум при −30 °C снаружи и +22 °C внутри, без запаса мощности`,
      `Приведённые теплопотери при −30/+22 °C: ${num(current.referencePeak, 2)} кВт; расход в этих условиях ${num(current.referenceDayKg, 2)} кг/сут`,
      `Средняя нагрузка сезона: (${num(input.indoor, 1)} − (${num(input.average, 1)})) / (${num(input.indoor, 1)} − (${num(input.design, 1)})) = ${num(current.seasonLoadFactor * 100, 1)}% от зимней`,
      `Теплопотери: ${num(current.peak, 1)} кВт`, `Мощность с запасом ${input.reserve}%: не менее ${num(current.capacity, 1)} кВт`,
      `Эквивалент полезного тепла по принятому расходу: ${num(current.energy)} кВт·ч`, `Пеллеты: ${num(current.tonnes, 2)} т за сезон`,
      `Расход: в среднем ${num(current.averageDayKg, 2)} кг/сут; максимум при расчётном морозе ${num(input.design, 1)} °C — ${num(current.coldDayKg, 2)} кг/сут`,
      `Сезонная масса = максимальный расход × средняя нагрузка × ${input.days} дней`,
      `Цена пеллет: ${money(input.pelletPrice)}/т; теплотворность ${num(input.calorific, 1)} кВт·ч/кг; сезонный КПД ${input.efficiency}%`,
      `Пеллеты за сезон: ${money(current.cost)}; ${num(current.pricePerHeat.pellets, 2)} ₽/полезный кВт·ч`,
      `Для сравнения: электричество ${money(current.costs.electricity)}, газ ${money(current.costs.gas)}, дизель ${money(current.costs.diesel)}`,
      `Тарифы: электричество ${input.electricity} ₽/кВт·ч; газ ${input.gasPrice} ₽/м³ (КПД ${input.gasEfficiency}%); дизель ${input.dieselPrice} ₽/л (КПД ${input.dieselEfficiency}%)`,
      'Только отопление. Без ГВС, бассейна, покупки оборудования, подключения, обслуживания и вспомогательной электроэнергии.',
      'Укрупнённая оценка. Окончательный выбор требует теплотехнического расчёта и проверки модуляции котла.'];
    return lines.join('\n');
  }
  function quoteSummary() {
    const insulation = { good: 'хорошее', standard: 'среднее', weak: 'слабое' };
    const recommended = ['BIOTEP', 'FACI'].map(brand => {
      const model = C.recommend(current.capacity, window.PelletModels.filter(x => x.brand === brand));
      return model ? `${model.name} (${model.powerLabel})` : `${brand}: индивидуальный подбор`;
    });
    return ['Запрос КП по расчёту PelletsGrupp',
      `Город: ${$('city').selectedOptions[0].textContent}`,
      input.knownLoss ? `Известные теплопотери: ${num(input.loss, 1)} кВт` : `Объект: ${num(input.area, 1)} м²; высота ${num(input.height, 1)} м; утепление ${insulation[input.insulation] || input.insulation}`,
      `Температуры: внутри ${num(input.indoor, 1)} °C; мороз ${num(input.design, 1)} °C; средняя ${num(input.average, 1)} °C; сезон ${input.days} дней`,
      `Теплопотери ${num(current.peak, 1)} кВт; мощность с запасом ${input.reserve}%: ${num(current.capacity, 1)} кВт`,
      `Пеллеты: ${num(current.tonnes, 2)} т/сезон; средний расход ${num(current.averageDayKg, 1)} кг/сут; максимальный ${num(current.coldDayKg, 1)} кг/сут`,
      `Пеллеты ${money(input.pelletPrice)}/т; ${num(input.calorific, 1)} кВт·ч/кг; КПД ${input.efficiency}%`,
      `Топливо за сезон: пеллеты ${money(current.cost)}, электричество ${money(current.costs.electricity)} при ${input.electricity} ₽/кВт·ч`,
      `Предварительный подбор: ${recommended.join('; ')}`,
      'Предварительная оценка отопления. Без ГВС, покупки оборудования, монтажа и обслуживания. Прошу уточнить комплектацию и стоимость.'].join('\n');
  }
  function update(userAction = false) {
    if (userAction) startCalculation();
    clearTimeout(timer);
    input = read(); current = C.calculate(input);
    renderErrors(current.ok ? {} : current.errors);
    $('copy-status').textContent = ''; $('copy-fallback').hidden = true;
    const climateName = C.climates[input.city]?.name || 'Свой климат';
    $('climate-hint').textContent = `${climateName}: мороз ${num(input.design, 1)} °C · сезон ${num(input.days)} дней · средняя ${num(input.average, 1)} °C`;
    if (!current.ok) {
      if (attachedCalculation) $('calculator-request-status').textContent = 'В заявке сохранён предыдущий расчёт. Исправьте параметры, чтобы подготовить новый.';
      return;
    }
    if (userAction && !resultRecorded) { resultRecorded = true; track('calculator_result'); }
    $('tonnes').textContent = num(current.tonnes, 1);
    $('result-city').textContent = climateName;
    $('season-caption').textContent = `${input.days} дней отопления · ${num(current.energy / 1000, 1)} МВт·ч тепла по норме`;
    $('consumption-formula').textContent = `За сезон: ${num(current.averageDayKg, 2)} кг/сут × ${input.days} дней. Средняя нагрузка — ${num(current.seasonLoadFactor * 100, 1)}% от зимней. Мощность без запаса.`;
    $('heat-loss').textContent = `${num(current.peak, 1)} кВт`;
    $('capacity').textContent = `${num(current.capacity, 1)} кВт`;
    $('capacity-hint').textContent = `При ${num(input.design)} °C снаружи и ${num(input.indoor)} °C внутри. Запас для подбора: ${input.reserve}%.`;
    $('cost').textContent = money(current.cost);
    $('heat-price').textContent = `${num(current.pricePerHeat.pellets, 2)} ₽`;
    $('average-day').textContent = `${num(current.averageDayKg, 1)} кг`;
    $('cold-day').textContent = `${num(current.coldDayKg, 1)} кг`;
    $('consumption-hint').textContent = `Максимум указан для ${num(input.design, 1)} °C снаружи и ${num(input.indoor, 1)} °C внутри. Средний расход = максимум × (${num(input.indoor, 1)} − (${num(input.average, 1)})) / (${num(input.indoor, 1)} − (${num(input.design, 1)})). Основа: норма PelletsGrupp 2 кг/(кВт·сут) при −30/+22 °C; другие температуры пересчитываются пропорционально их разнице.`;
    const names = { pellets: 'Пеллеты', electricity: 'Электричество', diesel: 'Дизель', gas: 'Магистральный газ' };
    const max = Math.max(...Object.values(current.costs));
    $('comparison-bars').replaceChildren();
    for (const key of ['pellets', 'electricity', 'diesel', 'gas']) {
      const row = document.createElement('div'); row.className = `bar-item ${key}`;
      const label = document.createElement('div'); label.className = 'bar-label';
      const name = document.createElement('span'); name.textContent = names[key];
      const cost = document.createElement('b'); cost.textContent = money(current.costs[key]); label.append(name, cost);
      const track = document.createElement('div'); track.className = 'bar-track'; track.setAttribute('aria-hidden', 'true');
      const fill = document.createElement('div'); fill.className = 'bar-fill'; fill.style.width = `${current.costs[key] / max * 100}%`; track.append(fill); row.append(label, track); $('comparison-bars').append(row);
    }
    const difference = current.costs.electricity - current.cost;
    $('saving').textContent = Math.abs(difference) < 1 ? 'Затраты на пеллеты и электричество примерно одинаковы.' : `При ваших тарифах пеллеты ${difference > 0 ? 'дешевле' : 'дороже'} электричества на ${money(Math.abs(difference))} за сезон.`;
    updateModels(current);
    document.dispatchEvent(new Event('comparison:configuration'));
    if (attachedCalculation) {
      $('calculator-request-status').textContent = attachedCalculation === quoteSummary()
        ? 'Расчёт добавлен в заявку. Заполните контакты в форме.'
        : 'Параметры изменились. В заявке сохранён предыдущий расчёт; чтобы заменить его, нажмите «Получить КП по этому расчёту».';
    }
  }
  function setClimate(userAction = false) {
    const climate = C.climates[$('city').value];
    if (climate) for (const key of ['design', 'average', 'days']) $(key).value = climate[key];
    else $('technical').open = true;
    update(userAction);
  }
  $('city').addEventListener('change', () => setClimate(true));
  $('knownLoss').addEventListener('change', () => {
    $('building-fields').hidden = $('knownLoss').checked;
    $('known-fields').hidden = !$('knownLoss').checked;
    update(true);
  });
  $('area-range').addEventListener('input', () => { $('area').value = $('area-range').value; update(true); });
  form.addEventListener('input', event => {
    startCalculation();
    if (event.target.id === 'area-range' || event.target.id === 'city' || event.target.id === 'knownLoss') return;
    if (event.target.id === 'area' && Number.isFinite($('area').valueAsNumber)) $('area-range').value = $('area').value;
    if (['design', 'average', 'days'].includes(event.target.id)) $('city').value = 'custom';
    clearTimeout(timer); timer = setTimeout(() => update(true), 180);
  });
  form.addEventListener('submit', event => {
    event.preventDefault(); update(true);
    if (!current.ok) {
      const first = form.querySelector('[aria-invalid=true]');
      for (let p = first?.parentElement; p && p !== form; p = p.parentElement) if (p.tagName === 'DETAILS') p.open = true;
      first?.focus();
    } else $('output-column').scrollIntoView({ behavior: 'auto', block: 'start' });
  });
  $('reset-calculator').addEventListener('click', () => {
    form.reset(); $('building-fields').hidden = false; $('known-fields').hidden = true; $('city').value = 'ekaterinburg'; setClimate();
  });
  $('copy').addEventListener('click', async () => {
    update(true);
    if (!current?.ok) return;
    track('calculator_copy');
    try { await navigator.clipboard.writeText(summary()); $('copy-status').textContent = 'Расчёт скопирован'; }
    catch (_) { $('copy-fallback').hidden = false; $('summary-text').value = summary(); $('summary-text').focus(); $('summary-text').select(); $('copy-status').textContent = 'Скопируйте выделенный текст'; }
  });
  $('save').addEventListener('click', () => {
    update(true);
    if (!current?.ok) return;
    track('calculator_download');
    const url = URL.createObjectURL(new Blob(['\uFEFF' + summary()], { type: 'text/plain;charset=utf-8' }));
    const link = document.createElement('a'); link.href = url; link.download = 'PelletsGrupp-raschet.txt'; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  $('request-quote').addEventListener('click', () => {
    update(true);
    if (!current?.ok) return;
    const frame = document.querySelector('.lead-frame');
    const fallback = document.querySelector('.lead-fallback a');
    if (!frame || !fallback) return;
    const calculation = quoteSummary();
    if (attachedCalculation && attachedCalculation !== calculation &&
        !window.confirm('Заменить расчёт в заявке? Введённые в форму контакты потребуется заполнить заново.')) return;
    if (attachedCalculation !== calculation) {
      for (const [element, attribute] of [[frame, 'src'], [fallback, 'href']]) {
        const url = new URL(element.getAttribute(attribute), location.href);
        url.searchParams.set('answer_long_text_9008994231405088', calculation);
        element.setAttribute(attribute, url.href);
      }
      attachedCalculation = calculation;
      $('calculator-request-summary').textContent = calculation;
      $('calculator-request').hidden = false;
    }
    $('calculator-request-status').textContent = 'Расчёт добавлен в заявку. Заполните контакты в форме.';
    track('calculator_quote_click');
    document.getElementById('zayavka').scrollIntoView({ behavior: 'auto', block: 'start' });
  });
  update();
})();
