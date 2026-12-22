const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const C = require('./engine.js');
const root = path.resolve(__dirname, '..');
const page = fs.readFileSync(path.join(root, 'dist/kalkulyator-pellet/index.html'), 'utf8');

class Element {
  constructor() { this.handlers = {}; this.attrs = {}; this.style = {}; this.dataset = {}; this.children = []; this.hidden = false; this.value = ''; }
  get valueAsNumber() { return this.value === '' ? NaN : Number(this.value); }
  addEventListener(name, callback) { this.handlers[name] = callback; }
  setAttribute(name, value) { this.attrs[name] = value; }
  getAttribute(name) { return this.attrs[name] ?? null; }
  removeAttribute(name) { delete this.attrs[name]; }
  replaceChildren(...children) { this.children = children; }
  append(...children) { this.children.push(...children); }
  scrollIntoView() { this.scrolled = true; }
  focus() {}
  select() {}
  click() { this.handlers.click?.(); }
}

function calculator() {
  const elements = Object.fromEntries([...page.matchAll(/\bid="([^"]+)"/g)].map(m => [m[1], new Element()]));
  for (const [key, value] of Object.entries(C.defaults)) if (elements[key]) elements[key].value = String(value);
  elements.knownLoss.checked = false;
  elements.city.selectedOptions = [{ textContent: 'Екатеринбург' }];
  elements.calculator.querySelector = selector => selector.includes('insulation') ? { value: 'standard' } : null;
  elements.calculator.querySelectorAll = () => [];
  const frame = new Element();
  frame.attrs.src = page.match(/class="lead-frame[^>]*\bsrc="([^"]+)"/s)[1].replaceAll('&amp;', '&');
  const fallback = new Element(); fallback.attrs.href = frame.attrs.src;
  let reloads = 0;
  const setFrame = frame.setAttribute.bind(frame);
  frame.setAttribute = (name, value) => { if (name === 'src') reloads++; setFrame(name, value); };
  const events = [];
  let confirmation = true;
  const win = { PelletCalculator: C, PelletsAnalytics: { trackGoal: name => events.push(name) }, confirm: () => confirmation };
  const context = vm.createContext({ window: win, document: {
    getElementById: id => elements[id],
    querySelector: selector => selector === '.lead-frame' ? frame : selector === '.lead-fallback a' ? fallback : null,
    createElement: () => new Element(), dispatchEvent() {},
  }, location: { href: 'https://pelletsgrupp.ru/kalkulyator-pellet/' },
  Intl, URL, Event, Blob, navigator: { clipboard: { writeText: async () => {} } },
  setTimeout: () => 1, clearTimeout() {} });
  const modelFile = fs.readdirSync(path.join(root, 'dist/calculator')).find(n => /^models-.*\.js$/.test(n));
  vm.runInContext(fs.readFileSync(path.join(root, 'dist/calculator', modelFile), 'utf8'), context);
  vm.runInContext(fs.readFileSync(path.join(__dirname, 'calculator.js'), 'utf8'), context);
  const submit = () => elements.calculator.handlers.submit({ preventDefault() {} });
  return { elements, frame, fallback, events, submit, get reloads() { return reloads; }, confirm: value => { confirmation = value; } };
}

test('a default calculation does not count as user engagement', () => {
  const c = calculator();
  assert.deepEqual(c.events, []);
  assert.equal(c.reloads, 0);
  assert.notEqual(c.elements.tonnes.textContent, '—');
});

test('quote carries the current calculation and catalogue models to both form routes', () => {
  const c = calculator();
  c.elements.area.value = '220';
  c.elements.electricity.value = '9';
  c.elements['request-quote'].click();
  const frame = new URL(c.frame.attrs.src);
  const comment = frame.searchParams.get('answer_long_text_9008994231405088');
  assert.match(comment, /220/);
  assert.match(comment, /среднее/);
  assert.match(comment, /9 ₽\/кВт·ч/);
  assert.match(comment, /BIOTEP/);
  assert.match(comment, /FACI/);
  assert.equal(frame.searchParams.get('lead_source'), 'https://pelletsgrupp.ru/kalkulyator-pellet/');
  assert.equal(frame.searchParams.get('answer_dropdown_9008994231354092'), '9008994231354102');
  assert.equal(new URL(c.fallback.attrs.href).searchParams.get('answer_long_text_9008994231405088'), comment);
  assert.ok(c.frame.attrs.src.length < 8000, 'encoded form URL must stay below 8 KB');
  assert.equal(c.elements['calculator-request'].hidden, false);
  assert.equal(c.elements.zayavka.scrolled, true);
  assert.deepEqual(c.events, ['calculator_start', 'calculator_result', 'calculator_quote_click']);
});

test('edits preserve a filled form; replacing its context requires confirmation', () => {
  const c = calculator();
  c.elements['request-quote'].click();
  const firstUrl = c.frame.attrs.src;
  c.elements.area.value = '280'; c.submit();
  assert.equal(c.frame.attrs.src, firstUrl);
  assert.equal(c.reloads, 1);
  assert.match(c.elements['calculator-request-status'].textContent, /предыдущий расчёт/);
  c.confirm(false); c.elements['request-quote'].click();
  assert.equal(c.frame.attrs.src, firstUrl);
  c.confirm(true); c.elements['request-quote'].click();
  assert.match(new URL(c.frame.attrs.src).searchParams.get('answer_long_text_9008994231405088'), /280/);
  assert.equal(c.reloads, 2);
  c.elements['request-quote'].click();
  assert.equal(c.reloads, 2, 'opening the same quote must not erase form fields');
  assert.equal(c.events.filter(e => e === 'calculator_start').length, 1);
  assert.equal(c.events.filter(e => e === 'calculator_result').length, 1);
});

test('invalid inputs never prepare a quote or report a valid result', () => {
  const c = calculator();
  c.elements.area.value = '-1';
  c.elements['request-quote'].click();
  assert.equal(c.reloads, 0);
  assert.equal(c.elements.results.hidden, true);
  assert.deepEqual(c.events, ['calculator_start']);
});

test('copy and download are separate from accepted applications', async () => {
  const c = calculator();
  await c.elements.copy.handlers.click();
  c.elements.save.click();
  assert.deepEqual(c.events, ['calculator_start', 'calculator_result', 'calculator_copy', 'calculator_download']);
  assert.equal(c.events.includes('lead_form_submit'), false);
});

test('production trackers run only on the two live hostnames, including VK', () => {
  const scripts = [...page.matchAll(/<script(?: [^>]*)?>([\s\S]*?)<\/script>/g)]
    .map(m => m[1]).filter(code => code.includes('mc.yandex.ru/metrika/tag.js') || code.includes('top-fwz1.mail.ru/js/code.js'));
  assert.equal(scripts.length, 2);
  for (const hostname of ['pelletsgrupp.ru', 'www.pelletsgrupp.ru', 'localhost', '127.0.0.1', 'preview.example']) {
    const inserted = [];
    const context = { location: { hostname }, document: {
      scripts: [], createElement: () => ({}), getElementById: () => null,
      getElementsByTagName: () => [{ parentNode: { insertBefore: value => inserted.push(value.src) } }],
    } };
    context.window = context;
    vm.createContext(context);
    for (const script of scripts) vm.runInContext(script, context);
    if (['pelletsgrupp.ru', 'www.pelletsgrupp.ru'].includes(hostname)) {
      assert.equal(inserted.length, 2);
      assert.equal(context.ym.a[0][0], 91165337);
      assert.equal(context._tmr.length, 2);
    } else {
      assert.deepEqual(inserted, []);
      assert.equal(context.ym, undefined);
      assert.equal(context._tmr, undefined);
    }
  }
});
