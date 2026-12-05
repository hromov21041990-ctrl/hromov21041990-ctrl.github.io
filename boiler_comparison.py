"""Comparison data is built from the same catalogue and configuration views as product pages."""
from html import escape
import re
from faci import configuration_views as faci_views
from start import configuration_views as start_views

PATH = '/sravnenie-kotlov/'
BRANDS = {'BIOTEP', 'FACI', 'СТАРТ', 'Вулкан'}
SPARES = {'biotep_spare', 'vulkan_spare', 'start_spare'}


def eligible(product):
    return product['brand'] in BRANDS and product.get('product_type') not in SPARES


def button(product):
    if not eligible(product):
        return ''
    return ('<button type="button" class="compare-button" data-compare-id="' + escape(product['id'], quote=True)
            + '" aria-pressed="false">Добавить в сравнение</button>')


# Preserve the manufacturer's wording and units; group only equivalent fields.
FIELDS = [
    ('Площадь отопления', ['Площадь отопления', 'Площадь отопления по данным производителя', 'Отапливаемая площадь, кв. м'], 'м²'),
    ('КПД', ['КПД', 'КПД, %'], '%'),
    ('Бункер', ['Выбранный бункер', 'Емкость бункера', 'Ёмкость бункера, л', 'Встроенный бункер', 'Объем бункера пеллет, литров'], 'л'),
    ('Основное топливо', ['Топливо', 'Вид топлива', 'Основное топливо'], ''),
    ('Диаметр дымохода', ['Диаметр дымохода', 'Диаметр дымохода, мм', 'Диаметр дымовой трубы, мм'], 'мм'),
    ('Объём теплоносителя', ['Объём воды в котле', 'Объем теплоносителя, л'], 'л'),
    ('Масса', ['Масса', 'Вес', 'Вес, кг', 'Масса нетто, кг'], 'кг'),
    ('Электропотребление', ['Энергопотребление', 'Потребляемая мощность', 'Потребляемая электрическая мощность, Вт'], 'Вт'),
    ('Электропитание', ['Электропитание', 'Напряжение, В'], 'В'),
]


def normalize_specs(specs, product):
    result = {'Мощность': product.get('power_label') or specs.get('Мощность, кВт') or specs.get('Номинальная тепловая мощность, кВт') or specs.get('Мощность')}
    if result['Мощность'] and 'квт' not in str(result['Мощность']).lower():
        result['Мощность'] = str(result['Мощность']) + ' кВт'
    used = {'Мощность', 'Мощность, кВт', 'Диапазон мощности', 'Номинальная тепловая мощность, кВт', 'Комплектация', 'Артикул', 'Внутренний артикул'}
    for label, aliases, unit in FIELDS:
        matches = [key for key in aliases if specs.get(key) is not None]
        if matches:
            value = str(specs[matches[0]])
            has_unit = re.search(r'\b(?:кг|квт|вт|л|мм|гц|в)\b|%|м²', value, re.I)
            if unit and not has_unit:
                value += ' ' + unit
            result[label] = value
            used.update(matches)
    for key, value in specs.items():
        if key in used:
            continue
        # Order differs across brands: never present D×W×H as H×W×D.
        if key.lower().startswith(('габарит', 'габаритные')):
            result['Габариты (порядок производителя)'] = key + ': ' + str(value)
        else:
            result[key] = str(value)
    return {k: str(v) for k, v in result.items() if v is not None}


def catalogue(products):
    rows = []
    for product in products:
        if not eligible(product):
            continue
        views = faci_views(product) if product['brand'] == 'FACI' else start_views(product) if product['brand'] == 'СТАРТ' else {}
        variants = {v['option_id']: v for v in product.get('variants') or []}
        bunkers = {b['option_id']: b for b in product.get('bunkers') or []}
        options = []
        for offer in product.get('offers') or [{'sku': product['sku']}]:
            view = views.get(offer['sku'], {})
            variant = variants.get(offer.get('variant_id'))
            bunker = bunkers.get(offer.get('bunker_id'))
            price = variant['price'] + (bunker.get('extra', 0) if bunker else 0) if variant else product['price']
            options.append({
                'sku': offer['sku'], 'label': view.get('summary', 'Стандартное исполнение'), 'price': price,
                'description': view.get('description', product.get('description', '')),
                'specs': normalize_specs(view.get('specs', product.get('specs', {})), product),
                'features': variant.get('includes', []) if variant else product.get('advantages', []),
                'warnings': product.get('facts_to_confirm', []) + ([bunker['source_status']] if bunker and bunker.get('source_status') else []),
            })
        rows.append({
            'id': product['id'], 'name': product['name'], 'brand': product.get('display_brand', product['brand']),
            'path': product['path'], 'image': next(iter(product['images']), ''), 'options': options,
            'source': product['source'], 'checkedAt': product.get('checked_at', ''),
        })
    return rows


def page():
    return '''<div class="wrap crumbs"><a href="/">Главная</a> / <a href="/kotly/">Котлы</a> / Сравнение</div>
<section class="section comparison-page"><div class="wrap"><div class="page-head"><span class="eyebrow">Помощь в выборе</span><h1>Сравнение котлов</h1><p class="lead">Мощность, оснащение и описание — рядом, чтобы выбрать подходящую модель.</p></div>
<div id="comparison-app"><div class="comparison-toolbar"><label><input type="checkbox" id="compare-differences"> Только отличия</label><div class="actions"><a class="btn light" href="/kotly/">Добавить модели</a><button class="compare-button" type="button" data-compare-clear>Очистить сравнение</button></div></div>
<p class="fine">До 4 моделей. Комплектацию и бункер можно менять в таблице. «Не указано» означает отсутствие данных, а не отсутствие функции. Для размеров сохранён порядок производителя; сравнивайте его вместе со значениями.</p>
<div id="comparison-empty" class="empty" hidden><h2>Выберите котлы для сравнения</h2><p>Нажмите «Добавить в сравнение» в каталоге или на странице модели.</p><a class="btn" href="/kotly/">Выбрать котлы →</a></div>
<div id="comparison-loading" role="status">Загружаем характеристики…</div>
<div id="comparison-error" class="empty" hidden><p>Не удалось загрузить характеристики. Выбранные модели сохранены. Проверьте соединение и повторите попытку.</p><button type="button" class="btn" id="compare-retry">Повторить загрузку</button></div>
<p class="fine" id="comparison-single" hidden>Выбрана одна модель. Добавьте ещё одну, чтобы увидеть отличия.</p>
<div id="comparison-result" hidden></div><p class="fine">Цены и характеристики соответствуют карточкам сайта, наличие уточняется. Сравнение не заменяет расчёт теплопотерь и подбор комплектации специалистом.</p></div>
<noscript><p>Для сравнения включите JavaScript. Все характеристики также доступны в <a href="/kotly/">каталоге котлов</a>.</p></noscript></div></section>'''
