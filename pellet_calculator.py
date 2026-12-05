"""Publish the approved PelletsGrupp calculator using current catalogue identities."""
import hashlib
import json
import re
from pathlib import Path

PATH = '/kalkulyator-pellet/'
ROOT = Path(__file__).resolve().parent
TITLE = 'Калькулятор расхода пеллет и подбора котла | PelletsGrupp'
DESCRIPTION = 'Рассчитайте теплопотери дома, мощность котла, средний и максимальный расход пеллет, затраты на отопление. Подбор и сравнение моделей PelletsGrupp.'


def models(products):
    result = []
    for product in products:
        if product['brand'] not in ('BIOTEP', 'FACI') or product.get('product_type') == 'biotep_spare':
            continue
        label = product.get('power_label') or str(product['power']) + ' кВт'
        powers = [float(value.replace(',', '.')) for value in re.findall(r'\d+(?:[.,]\d+)?', label)]
        if not powers:
            raise ValueError('Missing calculator power range: ' + product['name'])
        name = re.sub(r'^(?:Автоматический\s+)?[Пп]еллетный\s+кот[её]л\s+', '', product['name'])
        result.append({'id': product['id'], 'name': name, 'brand': product['brand'],
                       'min': min(powers) if len(powers) > 1 else None, 'max': max(powers),
                       'powerLabel': label, 'url': product['path'], 'image': product['images'][0]})
    return result


def assets(products, destination):
    directory = destination/'calculator'
    directory.mkdir(exist_ok=True)
    payload = 'window.PelletModels = ' + json.dumps(models(products), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';\n'
    model_file = 'models-' + hashlib.sha256(payload.encode()).hexdigest()[:12] + '.js'
    (directory/model_file).write_text(payload)
    versions = {}
    for name in ('engine.js', 'calculator.js', 'calculator.css'):
        data = (ROOT/'calculator'/name).read_bytes()
        (directory/name).write_bytes(data)
        versions[name] = hashlib.sha256(data).hexdigest()[:12]
    return (f'<link rel="stylesheet" href="/calculator/calculator.css?v={versions["calculator.css"]}">'
            f'<script src="/calculator/engine.js?v={versions["engine.js"]}" defer></script>'
            f'<script src="/calculator/{model_file}" defer></script>'
            f'<script src="/calculator/calculator.js?v={versions["calculator.js"]}" defer></script>')


def page():
    return ((ROOT/'calculator/component.html').read_text()
            + '<noscript><div class="wrap"><p>Для расчёта включите JavaScript или <a href="tel:+73433455225">позвоните специалисту: +7 (343) 345-52-25</a>.</p></div></noscript>')
