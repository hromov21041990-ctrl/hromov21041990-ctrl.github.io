"""Validate the generated production sitemap and search-facing markup."""
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

from lxml import etree, html

ROOT = Path(__file__).resolve().parent
DIST = ROOT/'dist'
ORIGIN = 'https://pelletsgrupp.ru'
urls = etree.parse(str(DIST/'sitemap.xml')).xpath('//*[local-name()="loc"]/text()')
assert len(urls)==len(set(urls)), 'Duplicate sitemap URLs'
titles, descriptions = [], []
product_count = breadcrumb_count = image_count = 0
for url in urls:
    assert url.startswith(ORIGIN+'/'), url
    path = urlparse(url).path
    file = DIST/path.strip('/')/'index.html'
    assert file.is_file(), url
    doc = html.fromstring(file.read_text())
    assert doc.xpath('//link[@rel="canonical"]/@href') == [url], url
    assert not doc.xpath('//meta[@http-equiv="refresh"]'), url
    assert not any('noindex' in x.lower() for x in doc.xpath('//meta[@name="robots"]/@content')), url
    title = doc.xpath('string(//title)')
    description = doc.xpath('//meta[@name="description"]/@content')
    assert title and 'Пустой шаблон' not in title, url
    assert len(description)==1 and description[0].strip(), url
    titles.append(title); descriptions.extend(description)
    assert len(doc.xpath('//h1'))==1, url
    assert 'Sed feugiat' not in doc.text_content(), url
    assert doc.xpath('//meta[@property="og:url"]/@content')==[url], url
    nodes=[]
    for raw in doc.xpath('//script[@type="application/ld+json"]/text()'):
        value=json.loads(raw)
        nodes.extend(value.get('@graph',[value]))
    for node in nodes:
        if node.get('@type')=='Product':
            product_count+=1
            assert node.get('sku') and node.get('name'), url
            if node.get('offers'):
                assert node['offers']['price']>0, url
        if node.get('@type')=='BreadcrumbList':
            breadcrumb_count+=1
            items=node['itemListElement']
            assert [i['position'] for i in items]==list(range(1,len(items)+1)), url
            assert items[-1]['item']==url, url
            for item in items:
                assert item['name'] and item['item'].startswith(ORIGIN+'/'), url
                assert (DIST/urlparse(item['item']).path.strip('/')/'index.html').is_file(), item
    for image in doc.xpath('//img[starts-with(@src,"/assets/")]'):
        if urlparse(image.get('src')).path.endswith('.svg'):continue
        image_count+=1
        assert int(image.get('width','0'))>0 and int(image.get('height','0'))>0, url
assert not [t for t,n in Counter(titles).items() if n>1], 'Duplicate indexable titles'
assert not [d for d,n in Counter(descriptions).items() if n>1], 'Duplicate indexable descriptions'
assert product_count==562, product_count  # catalog plus S-TANK and pellet ignition product

# Commercial boiler cards must lead customers to installation, maintenance and fuel.
for route in ('/katalog/item/faci-15/', '/katalog/item/vulkan-boss-22/', '/katalog/item/avtomaticheskiy_pelletnyy_kotel_biotep_18/'):
    doc = html.fromstring((DIST/route.strip('/')/'index.html').read_text())
    for service_route in ('/otoplenie/', '/tekhnicheskoe-obsluzhivanie-kotla/', '/pellety/'):
        assert doc.xpath(f'//a[@href="{service_route}"]'), (route, service_route)

for path in ('/', '/kontakty/'):
    doc=html.fromstring((DIST/path.strip('/')/'index.html').read_text())
    nodes=json.loads(doc.xpath('//script[@type="application/ld+json"]/text()')[0])['@graph']
    business=next(n for n in nodes if n['@type']=='LocalBusiness')
    assert business['telephone']=='+73433455225'
    assert business['address']['addressLocality']=='Екатеринбург'
    assert business['openingHoursSpecification']['opens']=='09:00'
redirects=json.loads((ROOT/'data/seo-redirects.json').read_text())
for old,target in redirects.items():
    doc=html.fromstring((DIST/old.strip('/')/'index.html').read_text())
    assert doc.xpath('//link[@rel="canonical"]/@href')==[ORIGIN+target], old
    assert doc.xpath('//meta[@http-equiv="refresh"]/@content')==['0; url='+target], old
    assert doc.xpath('//meta[@name="robots"]/@content')==['noindex,follow'], old
    assert ORIGIN+old not in urls, old
for file in DIST.rglob('index.html'):
    doc=html.fromstring(file.read_text())
    refresh=doc.xpath('//meta[@http-equiv="refresh"]/@content')
    if not refresh:continue
    relative=file.relative_to(DIST).parent.as_posix()
    path='/' if relative=='.' else '/'+relative+'/'
    assert doc.xpath('//meta[@name="robots"]/@content')==['noindex,follow'], path
    canonical=doc.xpath('//link[@rel="canonical"]/@href')
    assert len(canonical)==1 and canonical[0]!=ORIGIN+path, path
    assert ORIGIN+path not in urls, path
for path in ('404.html','404/index.html'):
    doc=html.fromstring((DIST/path).read_text())
    assert any('noindex' in x for x in doc.xpath('//meta[@name="robots"]/@content')),path
verification=DIST/'yandex_9803454670de457e.html'
assert verification.is_file()
assert 'Verification: 9803454670de457e' in verification.read_text()
home=html.fromstring((DIST/'index.html').read_text())
assert 'Екатеринбурге' in home.xpath('string(//h1)')
assert home.xpath('//main//img[@fetchpriority="high"]')
assert 'mc.yandex.ru/metrika/tag.js' in (DIST/'index.html').read_text()
assert "['pelletsgrupp.ru','www.pelletsgrupp.ru'].includes(location.hostname)" in (DIST/'index.html').read_text()
assert not home.xpath('//noscript//img[contains(@src,"mc.yandex.ru/watch/")]')
catalog=html.fromstring((DIST/'katalog'/'index.html').read_text())
assert catalog.xpath('//*[@id="empty-clear"]')
valdai=html.fromstring((DIST/'valdai'/'index.html').read_text())
assert valdai.xpath('//link[@rel="canonical"]/@href')==[ORIGIN+'/valdai/']
assert not valdai.xpath('//meta[@http-equiv="refresh"]')
assert 'Валдай 15' in valdai.text_content() and 'Валдай 22' in valdai.text_content()
assert 'не представлены в активном каталоге' in valdai.text_content()

installation=html.fromstring((DIST/'otoplenie'/'index.html').read_text())
assert installation.xpath('string(//h1)') == 'Монтаж пеллетных котловв Екатеринбурге'
assert installation.xpath('//link[@rel="canonical"]/@href') == [ORIGIN+'/otoplenie/']
assert 'Монтаж пеллетных котлов в Екатеринбурге' in installation.xpath('string(//title)')
assert installation.xpath('//a[@href="/kotly/"]')
assert 'Екатеринбург и Свердловская область' in installation.text_content()

service=html.fromstring((DIST/'servisiremont'/'index.html').read_text())

assert 'Сервис и ремонтпеллетных котлов в Екатеринбурге' == service.xpath('string(//h1)')
assert 'в Екатеринбурге' in service.xpath('string(//title)')
assert service.xpath('//a[@href="/kotly/"]')

assert service.xpath('//a[@href="/valdai/"]')
assert '2–3 часов' not in service.text_content()
repair=html.fromstring((DIST/'remont-kotla'/'index.html').read_text())
assert repair.xpath('string(//h1)')=='Ремонт пеллетных котлов в Екатеринбурге'
assert repair.xpath('//link[@rel="canonical"]/@href')==[ORIGIN+'/remont-kotla/']
assert ORIGIN+'/remont-kotla/' in urls
assert 'от 7 500 ₽' in repair.text_content()
assert len(repair.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," repair-symptom ")]'))==6
assert len(repair.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," repair-steps ")]/*'))==4
for path in ('/servisiremont/','/tekhnicheskoe-obsluzhivanie-kotla/','/servis-pro/','/biotep/zapchasti/','/vulkan/zapchasti/'):
    assert repair.xpath(f'//a[@href="{path}"]'), path
repair_nodes=[]
for raw in repair.xpath('//script[@type="application/ld+json"]/text()'):
    value=json.loads(raw);repair_nodes.extend(value.get('@graph',[value]))
assert any(node.get('@type')=='Service' and node.get('url')==ORIGIN+'/remont-kotla/' for node in repair_nodes)
assert any(node.get('@type')=='FAQPage' and len(node.get('mainEntity',[]))==4 for node in repair_nodes)
guide_path='/chto-takoe-pellety-sostav-proizvodstvo-i-vidy/'
guide=html.fromstring((DIST/guide_path.strip('/')/'index.html').read_text())
assert guide.xpath('string(//h1)')=='Что такое пеллеты: состав, виды и применение'
assert guide.xpath('//a[@href="/pellety/"]') and guide.xpath('//a[@href="/dostavka/"]')
assert guide.xpath('//a[@href="/kotly/"]') and guide.xpath('//a[@href="/servisiremont/"]')
assert not guide.xpath('//a[starts-with(@href,"page:#landing")]')
guide_nodes=[]
for raw in guide.xpath('//script[@type="application/ld+json"]/text()'):
    value=json.loads(raw);guide_nodes.extend(value.get('@graph',[value]))
assert any(node.get('@type')=='Article' and node.get('mainEntityOfPage')==ORIGIN+guide_path for node in guide_nodes)
pellets=html.fromstring((DIST/'pellety'/'index.html').read_text())
assert 'Какие топливные пеллеты можно купить в PelletsGrupp?' in pellets.text_content()
assert 'Какие топливные пеллеты производит PelletsGrupp?' not in pellets.text_content()
assert 'PelletsGrupp контролирует сырье, фасовку и отгрузку партии.' not in pellets.text_content()

assert pellets.xpath(f'//a[@href="{guide_path}"]')
assert pellets.xpath('//a[@href="/katalog/"]')
boilers=html.fromstring((DIST/'kotly'/'index.html').read_text())
assert boilers.xpath('string(//h1)')=='Пеллетные котлы в Екатеринбурге'

for kw in (15, 20, 22):
    path = f'/kotly-{kw}-kvt/'
    landing = html.fromstring((DIST/path.strip('/')/'index.html').read_text())
    assert landing.xpath('string(//h1)') == f'Пеллетные котлы {kw} кВт в Екатеринбурге', path
    assert landing.xpath('//link[@rel="canonical"]/@href') == [ORIGIN+path], path
    assert ORIGIN+path in urls, path
    assert landing.xpath('//article[@data-product]'), path
    assert landing.xpath('//iframe[contains(@class,"lead-frame")]'), path
    assert landing.xpath('//a[@href="/kotly/"]'), path
    assert landing.xpath('//a[@href="/otoplenie/"]'), path
    assert landing.xpath('//a[@href="/servisiremont/"]'), path
    assert 'является производителем пеллетов' not in landing.text_content().lower(), path
assert boilers.xpath('//a[@href="/kotly-15-kvt/"]')
assert boilers.xpath('//a[@href="/kotly-20-kvt/"]')
assert boilers.xpath('//a[@href="/kotly-22-kvt/"]')

assert not boilers.xpath('//meta[@http-equiv="refresh"]')
assert not boilers.xpath('//meta[@name="robots" and contains(@content,"noindex")]')
assert boilers.xpath('//link[@rel="canonical"]/@href')==[ORIGIN+'/kotly/']
assert ORIGIN+'/kotly/' in urls
assert len(boilers.xpath('//article[@data-product]'))==8
assert len(boilers.xpath('//a[contains(@class,"boiler-brand")]'))==4
assert boilers.xpath('//a[@href="/otoplenie/"]') and boilers.xpath('//a[@href="/pellety/"]') and boilers.xpath('//a[@href="/servisiremont/"]')
boiler_nodes=[]
for raw in boilers.xpath('//script[@type="application/ld+json"]/text()'):
    value=json.loads(raw);boiler_nodes.extend(value.get('@graph',[value]))
assert any(node.get('@type')=='CollectionPage' and node.get('url')==ORIGIN+'/kotly/' for node in boiler_nodes)
assert any(node.get('@type')=='ItemList' and node.get('numberOfItems')==95 for node in boiler_nodes)
assert any(node.get('@type')=='BreadcrumbList' for node in boiler_nodes)
burners=html.fromstring((DIST/'zota'/'gorelki'/'index.html').read_text())
assert burners.xpath('string(//h1)')=='Пеллетные горелки ZOTA'
assert len(burners.xpath('//article[@data-product]'))==3
assert len(burners.xpath('//table[contains(@class,"burner-comparison")]//tbody/tr'))==3
for path in ('/zota/bunkery/','/zota/mehanizm-podachi/','/zota/adaptery/','/otoplenie/','/pellety/'):
    assert burners.xpath(f'//a[@href="{path}"]'), path
assert burners.xpath('//link[@rel="canonical"]/@href')==[ORIGIN+'/zota/gorelki/']
assert ORIGIN+'/zota/gorelki/' in urls
burner_nodes=[]
for raw in burners.xpath('//script[@type="application/ld+json"]/text()'):
    value=json.loads(raw);burner_nodes.extend(value.get('@graph',[value]))
assert any(node.get('@type')=='CollectionPage' and node.get('url')==ORIGIN+'/zota/gorelki/' for node in burner_nodes)
assert any(node.get('@type')=='ItemList' and node.get('numberOfItems')==3 for node in burner_nodes)
catalog_menu=home.xpath('//header//nav/details[summary[normalize-space(.)="Каталог товаров"]]')
assert len(catalog_menu)==1
assert [(link.text_content(),link.get('href')) for link in catalog_menu[0].xpath('.//a')]==[
    ('Пеллеты','/pellety/'), ('Котлы','/kotly/'), ('Калькулятор отопления','/kalkulyator-pellet/'), ('Сравнение котлов (0)','/sravnenie-kotlov/'), ('Горелки','/zota/gorelki/'), ('Сантехника','/santehnika/'),
]
comparison = html.fromstring((DIST/'sravnenie-kotlov'/'index.html').read_text())
assert comparison.xpath('//meta[@name="robots"]/@content') == ['noindex,follow']
assert ORIGIN+'/sravnenie-kotlov/' not in urls
assert comparison.xpath('//*[@id="comparison-app"]')
full_catalog = html.fromstring((DIST/'katalog'/'index.html').read_text())
assert len(full_catalog.xpath('//button[@data-compare-id]')) == 95
assert len(boilers.xpath('//button[@data-compare-id]')) == len(boilers.xpath('//article[@data-product]'))
assert not burners.xpath('//button[@data-compare-id]')
assert home.xpath('//header//nav/a[@href="/otzyvy/" and normalize-space(.)="Отзывы"]')
assert ORIGIN+'/otzyvy/' in urls
assert home.xpath('//footer//a[@href="/katalog/" and normalize-space(.)="Котлы и горелки"]')
assert not home.xpath('//header//nav/a[@href="/kotly/" or @href="/zota/gorelki/"]')
for path in ('/dostavka/','/o-nas/'):
    assert home.xpath(f'//footer//a[@href="{path}"]'), path
blog=html.fromstring((DIST/'blog'/'index.html').read_text())
assert blog.xpath('//a[@href="/preimushhestva-pelletnykh-otopitelnykh-kotlov/"]')
source_js=(ROOT/'site.js').read_text()
for token in ('normalizeSearch','replaceAll(\'ё\',\'е\')','window.addEventListener(\'pageshow\'','requestAnimationFrame(filter)','phone_click','email_click','contact_cta_click','quote_copy'):
    assert token in source_js, token
for old_path, new_path in (
    ('/pustayastranitsa/', '/nashi-raboty/montazh-kotlov/'),
    ('/pustayastranitsa_qspm/', '/nashi-raboty/servis-kotlov/'),
):
    assert ORIGIN+new_path in urls, new_path
    assert ORIGIN+old_path not in urls, old_path
    new_page = html.fromstring((DIST/new_path.strip('/')/'index.html').read_text())
    old_page = html.fromstring((DIST/old_path.strip('/')/'index.html').read_text())
    assert new_page.xpath('//link[@rel="canonical"]/@href') == [ORIGIN+new_path], new_path
    assert new_page.xpath('//iframe[contains(@class,"lead-frame")]'), new_path
    assert old_page.xpath('//meta[@http-equiv="refresh"]/@content') == ['0; url='+new_path], old_path
    assert old_page.xpath('//link[@rel="canonical"]/@href') == [ORIGIN+new_path], old_path
    assert old_page.xpath('//meta[@name="robots"]/@content') == ['noindex,follow'], old_path
for project_path, required_heading, required_image in (
    ('/nashi-raboty/montazh-kotlov/', 'Примеры монтажа пеллетных котлов и систем отопления', '/assets/archive-44187.webp'),
    ('/nashi-raboty/servis-kotlov/', 'Обслуживание пеллетных котлов: фотографии и этапы ТО', '/assets/archive-44285.webp'),
):
    project = html.fromstring((DIST/project_path.strip('/')/'index.html').read_text())
    assert project.xpath('string(//h1)') == required_heading, project_path
    assert project.xpath('//img[@src="' + required_image + '"]'), project_path
    assert project.xpath('//a[@href="#zayavka"]'), project_path
    assert project.xpath('//iframe[contains(@class,"lead-frame")]'), project_path
    assert 'CoPilot пишет' not in project.text_content(), project_path
    assert 'Отмена' not in project.text_content(), project_path
for brand_path, heading, cta_label in (
    ('/biotep/', 'Выбор котла BIOTEP под ваш объект', 'Получить подбор BIOTEP'),
    ('/faci/', 'Как выбрать котёл FACI в Екатеринбурге', 'Запросить подбор FACI'),
):
    brand_page = html.fromstring((DIST/brand_path.strip('/')/'index.html').read_text())
    assert brand_page.xpath('//h2[normalize-space(.)="' + heading + '"]'), brand_path
    assert brand_page.xpath('//a[@href="#zayavka" and contains(normalize-space(.),"' + cta_label + '")]'), brand_path
    assert brand_page.xpath('//iframe[contains(@class,"lead-frame")]'), brand_path
    assert brand_page.xpath('//a[@href="/otoplenie/"]'), brand_path
    assert brand_page.xpath('//a[@href="/servisiremont/"]'), brand_path
assert html.fromstring((DIST/'otoplenie'/'index.html').read_text()).xpath('//a[@href="/nashi-raboty/montazh-kotlov/"]')
assert html.fromstring((DIST/'servisiremont'/'index.html').read_text()).xpath('//a[@href="/nashi-raboty/servis-kotlov/"]')
print(f'SEO verification passed: {len(urls)} canonical sitemap URLs, unique metadata, {product_count} Product nodes, {breadcrumb_count} BreadcrumbList nodes, {image_count} raster images with dimensions, {len(redirects)} legacy URL fallbacks, noindex 404.')

calculator = html.fromstring((DIST/'kalkulyator-pellet'/'index.html').read_text())
assert ORIGIN+'/kalkulyator-pellet/' in urls
assert calculator.xpath('//form[@id="calculator"]')
assert calculator.xpath('//iframe[contains(@class,"lead-frame")]')
assert not calculator.xpath('//meta[@name="robots" and contains(@content,"noindex")]')
method = calculator.xpath('//*[@id="method"]')[0]
assert 'FACI' not in method.text_content() and 'Прототип' not in calculator.text_content()
assert not calculator.xpath('//a[contains(@href,"kalkulyator-otopleniya-pelletami")]')
assert calculator.xpath('//script[starts-with(@src,"/calculator/models-")]')
