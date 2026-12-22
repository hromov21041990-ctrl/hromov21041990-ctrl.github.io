# -*- coding: utf-8 -*-
import json,os,re,shutil,hashlib,html as esc
from pathlib import Path
from urllib.parse import urlparse
from lxml import html,etree
from seo import metadata as seo_metadata, prepare_body, structured_data
from lead_form import LEAD_TOPICS, LEGAL_PAGES, PRIVACY_PATH, lead_section, legal_page
from vulkan import SERIES as VULKAN_SERIES, catalog_body as vulkan_catalog, breadcrumbs as vulkan_crumbs, product_facts as vulkan_facts, documents as vulkan_documents
from catalog_identity import prepare_catalog, export_rows
from vk_pixel import HEAD as VK_PIXEL_HEAD, FALLBACK as VK_PIXEL_FALLBACK
from favicon import assets as favicon_assets
from seasonal_theme import assets as seasonal_assets, greeting as seasonal_greeting, decorate_home, footer_greeting
from social_links import footer_block as social_footer, contact_section as social_contacts
from pellet_calculator import PATH as CALCULATOR_PATH, TITLE as CALCULATOR_TITLE, DESCRIPTION as CALCULATOR_DESCRIPTION, assets as calculator_assets, page as calculator_page
from boiler_comparison import PATH as COMPARE_PATH, catalogue as comparison_catalogue, button as comparison_button, page as comparison_page
from faci import breadcrumbs as faci_crumbs, facts as faci_facts, documents as faci_documents, intro as faci_intro, configuration_views as faci_views, specifications as faci_specs
from start import breadcrumbs as start_crumbs, facts as start_facts, documents as start_documents, intro as start_intro, configuration_views as start_views, specifications as start_specs
from zota import CATEGORIES as ZOTA_CATEGORIES, catalog_body as zota_catalog, breadcrumbs as zota_crumbs, facts as zota_facts, documents as zota_documents
from biotep import breadcrumbs as biotep_crumbs, facts as biotep_facts, documents as biotep_documents, intro as biotep_intro
from biotep_spares import CATEGORIES as BIOTEP_SPARE_CATEGORIES, catalog_body as biotep_spares_catalog, breadcrumbs as biotep_spares_crumbs, facts as biotep_spares_facts
from vulkan_spares import CATEGORIES as VULKAN_SPARE_CATEGORIES, catalog_body as vulkan_spares_catalog, breadcrumbs as vulkan_spares_crumbs, facts as vulkan_spares_facts
from start_spares import CATEGORIES as START_SPARE_CATEGORIES, catalog_body as start_spares_catalog, breadcrumbs as start_spares_crumbs, facts as start_spares_facts
from stank import CATEGORIES as STANK_CATEGORIES, PRODUCTS as STANK_PRODUCTS, category_tiles as stank_category_tiles, catalog_body as stank_catalog, product_body as stank_product
ROOT=Path(__file__).resolve().parent;DIST=ROOT/'dist'
if DIST.exists():shutil.rmtree(DIST)
DIST.mkdir(exist_ok=True)
FAVICON_HEAD=favicon_assets(ROOT,DIST)
PAGES=json.loads((ROOT/'data/pages.json').read_text());PRODUCTS,PELLET_TYPES=prepare_catalog();SITE=json.loads((ROOT/'data/site.json').read_text())
SEO_REDIRECTS=json.loads((ROOT/'data/seo-redirects.json').read_text())
ORIGIN=os.environ.get('SITE_ORIGIN','https://pelletsgrupp-migration.hromov-aa.chatgpt.site').rstrip('/');PREVIEW=os.environ.get('PRODUCTION','0')!='1'
METRIKA_ID=91165337
PELLETS_GUIDE_PATH='/chto-takoe-pellety-sostav-proizvodstvo-i-vidy/'
next(p for p in PAGES if p['path']==PELLETS_GUIDE_PATH)['TITLE']='Что такое пеллеты: состав, виды и применение'
JS_VERSION=hashlib.sha256((ROOT/'site.js').read_bytes()).hexdigest()[:12]
CSS_VERSION=hashlib.sha256((ROOT/'site.css').read_bytes()).hexdigest()[:12]
SEASONAL_HEAD=seasonal_assets(ROOT,DIST)
CALCULATOR_HEAD=calculator_assets(PRODUCTS,DIST)
COMPARE_DATA=json.dumps(comparison_catalogue(PRODUCTS),ensure_ascii=False,separators=(',',':'))
COMPARE_DATA_NAME='comparison-data-'+hashlib.sha256(COMPARE_DATA.encode()).hexdigest()[:12]+'.json'
(DIST/COMPARE_DATA_NAME).write_text(COMPARE_DATA)
COMPARE_JS_VERSION=hashlib.sha256((ROOT/'comparison.js').read_bytes()).hexdigest()[:12]
COMPARE_CSS_VERSION=hashlib.sha256((ROOT/'comparison.css').read_bytes()).hexdigest()[:12]
COMPARE_HEAD=f'<link rel="stylesheet" href="/comparison.css?v={COMPARE_CSS_VERSION}"><script id="boiler-comparison-script" src="/comparison.js?v={COMPARE_JS_VERSION}" data-catalog="/{COMPARE_DATA_NAME}" defer></script>'

def e(s):return esc.escape(str(s),quote=True)
def normalize_business_claims(s):
 s=re.sub(r'<p>Sed feugiat porttitor nunc, non dignissim ipsum vestibulum in\..*?vel odio\.</p>','',s,flags=re.S)
 replacements={
  'производство высококачественных пеллет':'поставку качественных пеллет',
  'Производство, оборудование и сервис под ключ':'Топливо, оборудование и сервис под ключ',
  'Производство и офис':'Офис и поставки',
  'является производителем пеллетов':'поставляет топливные пеллеты',
  'а также является производителем пеллетов':'а также поставляет топливные пеллеты',
  'PelletsGrupp производит цилиндрические гранулы':'PelletsGrupp поставляет цилиндрические гранулы',
  'Компания PelletsGrupp производит и продает древесные пеллеты':'Компания PelletsGrupp закупает у производителей и продаёт древесные пеллеты',
  'Мы выпускаем от 700 до 900 тонн пеллет в месяц, предлагая':'Предлагаем',
  'Пеллеты PelletsGrupp производятся из хвойного сырья':'Пеллеты в ассортименте PelletsGrupp изготовлены из хвойного сырья',
  'Какие топливные пеллеты производит PelletsGrupp?':'Какие топливные пеллеты можно купить в PelletsGrupp?',
  'PelletsGrupp контролирует сырье, фасовку и отгрузку партии.':'PelletsGrupp помогает подобрать топливо, согласовать фасовку и организовать отгрузку партии.',
  'Компания выполняет заказы в срок и дает гарантию.':'Сроки поставки и условия согласовываем при оформлении заказа.',
  'купить топливные пеллеты у производителя':'купить топливные пеллеты в PelletsGrupp',
  'купить топливные пеллеты напрямую у производителя':'купить топливные пеллеты в PelletsGrupp',
  'Мы производим пеллеты из чистой хвойной древесины':'Мы поставляем пеллеты из хвойного сырья',
  'На собственном производстве мы выпускаем 700–900 тонн топливных гранул в месяц.':'Мы закупаем топливные гранулы у производителей и поставляем их для частных домов, котельных и предприятий.',
  'Производство пеллет премиум-качества':'Поставка пеллет для дома и бизнеса',
  'собственное производство':'поставка топлива',
 }
 for old,new in replacements.items():s=s.replace(old,new)
 return s
def normalize_phone(s):
 s=re.sub(r'\+7[\s\u00a0]*\(930\)[\s\u00a0]*316[-–]18[-–]55','+7 (343) 345-52-25',s)
 return re.sub(r'\+7[\s\u00a0]*\(343\)[\s\u00a0]*226[-–]0?2?[-–]28','+7 (343) 345-52-25',s)
def plain(s):
 s=normalize_business_claims(s)
 try:return normalize_business_claims(normalize_phone(' '.join(html.fromstring('<div>'+s+'</div>').text_content().split())))
 except:return normalize_business_claims(normalize_phone(s))
page_ids={p['ID']:p['path'] for p in PAGES};paths={p['path'] for p in PAGES};paths|={p['path'] for p in PRODUCTS}
for f in SITE.get('folders',{}).values():
 if f.get('INDEX_ID') in page_ids:page_ids[f['INDEX_ID']]='/'+f['CODE'].strip('/')+'/'
def rewrite(href):
 m=re.match(r'page:#landing(\d+)',href or '')
 if m:return page_ids.get(m.group(1),'/katalog/')
 if href.startswith('tel:'):return 'tel:+73433455225'
 if href.startswith('mailto:#'):return 'mailto:office@pelletsgrupp.ru'
 if href.startswith(('https://pelletsgrupp.ru','http://pelletsgrupp.ru')):return urlparse(href).path or '/'
 return href
allowed={'p','br','strong','b','em','i','ul','ol','li','a','span','h2','h3','h4','table','tbody','thead','tr','td','th','blockquote'}
def rich(s):
 s=normalize_business_claims(normalize_phone(s))
 root=html.fromstring('<div>'+s+'</div>')
 for node in list(root.iterdescendants()):
  if node.tag in ('script','style','iframe','form'):node.drop_tree();continue
  if node.tag not in allowed:node.drop_tag();continue
  href=node.get('href');node.attrib.clear()
  if node.tag=='a' and href:
   href=rewrite(href)
   if href.startswith(('/','https://','http://','tel:','mailto:','#')):node.set('href',href)
 return (root.text or '')+''.join(html.tostring(c,encoding='unicode') for c in root)
logo='<span class="brand-logo"><img src="/assets/pelletsgrupp-logo.png" alt="PelletsGrupp"></span>'
head='''<header><div class="wrap"><div class="topline"><span>Екатеринбург · доставка по Свердловской области</span><span>Пн–Пт, 09:00–18:00</span></div><div class="nav"><a class="brand brand-image" href="/" aria-label="PelletsGrupp — главная">'''+logo+'''</a><button class="menu" aria-expanded="false" aria-controls="main-navigation">Меню</button>
  <nav id="main-navigation" aria-label="Главная навигация">
    <details class="catalog-menu">
      <summary>Каталог товаров</summary>
      <ul>
        <li><a href="/pellety/">Пеллеты</a></li>
        <li><a href="/kotly/">Котлы</a></li><li><a href="/kalkulyator-pellet/">Калькулятор отопления</a></li><li><a class="comparison-menu-link" href="/sravnenie-kotlov/" data-comparison-link>Сравнение котлов (<span data-compare-count>0</span>)</a></li>
        <li><a href="/zota/gorelki/">Горелки</a></li>
        <li><a href="/santehnika/">Сантехника</a></li>
      </ul>
    </details>
    <a href="/otoplenie/">Монтаж</a><a href="/servisiremont/">Сервис</a>
    <a href="/otzyvy/">Отзывы</a><a href="/blog/">Блог</a><a href="/kontakty/">Контакты</a>
  </nav><a class="phone" href="tel:+73433455225">+7 (343) 345-52-25</a></div></div></header>'''
foot='''<footer><div class="wrap"><div class="footgrid"><div><a class="brand brand-image footer-logo" href="/" aria-label="PelletsGrupp — главная">'''+logo+'''</a><p>Пеллетное отопление с подбором оборудования,<br>поставкой топлива и сервисным сопровождением.</p></div><nav><a href="/katalog/">Котлы и горелки</a><a href="/sravnenie-kotlov/" data-comparison-link>Сравнение котлов</a><a href="/kalkulyator-pellet/">Калькулятор отопления</a><a href="/pellety/">Пеллеты</a><a href="/dostavka/">Доставка</a><a href="/servisiremont/">Сервис и ремонт</a><a href="/blog/">Полезные статьи</a><a href="/o-nas/">О компании</a></nav><div><a class="phone" style="display:block" href="tel:+73433455225">+7 (343) 345-52-25</a><p><a href="mailto:office@pelletsgrupp.ru">office@pelletsgrupp.ru</a><br>Екатеринбург, ул. Лукиных, 1, оф. 4</p><a class="text-link" href="/kontakty/">Все контакты</a></div></div><div class="legal">© PelletsGrupp. ООО «ПЕЛЛЕТС ГРУПП», ИНН 6678134556. <a href="/soglasie-na-obrabotku-personalnyh-dannyh/">Обработка персональных данных</a></div></div></footer><a class="mobile-call" href="tel:+73433455225" aria-label="Позвонить">☎</a>'''
foot=foot.replace('/soglasie-na-obrabotku-personalnyh-dannyh/',PRIVACY_PATH).replace('>Обработка персональных данных<','>Политика обработки персональных данных<')
foot=foot.replace('<a href="/servisiremont/">Сервис и ремонт</a>','<a href="/otoplenie/">Монтаж отопления</a><a href="/servisiremont/">Сервис и ремонт</a>')
head=prepare_body('',head)
foot=foot.replace('</p></div><nav>','</p>'+social_footer()+'</div><nav>',1)
foot=prepare_body('',foot)
written={}
def write(path,title,body,desc='',schema=None,lead_model=None):
 out=DIST/path.strip('/')/'index.html' if path!='/' else DIST/'index.html';out.parent.mkdir(parents=True,exist_ok=True)
 title,desc=seo_metadata(path,title,desc)
 has_lead=path in LEAD_TOPICS or bool(lead_model)
 if has_lead:
  lead=lead_section(ORIGIN,path,lead_model)
  if '<!-- calculator-lead -->' in body:body=body.replace('<!-- calculator-lead -->',lead,1)
  else:body+=lead
 write_us_href='#zayavka' if has_lead else '/#zayavka'
 write_us=f'<a class="write-us" href="{write_us_href}"><span class="write-us__icon" aria-hidden="true"></span>Напишите нам</a>'
 body=prepare_body(path,body)
 if SEASONAL_HEAD and path=='/':body=decorate_home(body)
 seasonal_banner=seasonal_greeting() if SEASONAL_HEAD else ''
 page_foot=foot.replace('<div class="footgrid">',footer_greeting()+'<div class="footgrid">',1) if SEASONAL_HEAD else foot
 body_class=' class="new-year-theme"' if SEASONAL_HEAD else ''
 original_schema=schema
 schema=structured_data(path,body,schema,ORIGIN)
 desc=normalize_business_claims((desc or f'{title}. Пеллетное отопление, оборудование, топливо, монтаж и сервис PelletsGrupp в Екатеринбурге.').strip())
 robots='<meta name="robots" content="noindex,nofollow">' if PREVIEW else '<meta name="robots" content="noindex,follow">' if path in ('/404/',COMPARE_PATH) else ''
 note='<div class="testnote">'+('Предпросмотр новогоднего оформления · на сайте ещё не опубликовано' if SEASONAL_HEAD else 'Тестовая версия переноса · заявки по телефону')+'</div>' if PREVIEW else ''
 metrika='' if PREVIEW else f'''<!-- Yandex.Metrika counter --><script>(()=>{{if(!['pelletsgrupp.ru','www.pelletsgrupp.ru'].includes(location.hostname))return;(function(m,e,t,r,i,k,a){{m[i]=m[i]||function(){{(m[i].a=m[i].a||[]).push(arguments)}};m[i].l=1*new Date();for(var j=0;j<document.scripts.length;j++){{if(document.scripts[j].src===r){{return;}}}}k=e.createElement(t),a=e.getElementsByTagName(t)[0],k.async=1,k.src=r,a.parentNode.insertBefore(k,a)}})(window,document,'script','https://mc.yandex.ru/metrika/tag.js','ym');ym({METRIKA_ID},'init',{{clickmap:true,trackLinks:true,accurateTrackBounce:true,webvisor:false}});}})();</script><!-- /Yandex.Metrika counter -->'''
 metrika_fallback=''
 vk_pixel="" if PREVIEW else VK_PIXEL_HEAD
 vk_pixel_fallback="" if PREVIEW else VK_PIXEL_FALLBACK
 ld='<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace('</','<\\/')+'</script>' if schema else ''
 extra_style='<link rel="stylesheet" href="/vulkan.css">' if path.startswith('/vulkan/') or (original_schema and original_schema.get('category','').startswith('Vulkan ')) else ''
 out.write_text(f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title>{FAVICON_HEAD}<meta name="description" content="{e(desc)}">{robots}<link rel="canonical" href="{e(ORIGIN+path)}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{e(ORIGIN+path)}"><meta property="og:site_name" content="PelletsGrupp"><link rel="stylesheet" href="/site.css?v={CSS_VERSION}">{extra_style}{SEASONAL_HEAD}{ld}{metrika}{vk_pixel}<script src="/site.js?v={JS_VERSION}" defer></script>{COMPARE_HEAD}{CALCULATOR_HEAD if path==CALCULATOR_PATH else ""}</head><body{body_class}>{metrika_fallback}{vk_pixel_fallback}{note}{seasonal_banner}{head}<main>{body}</main>{page_foot}{write_us}</body></html>');written[path]=title
def money(n):
 if n is None:return 'Цена по запросу'
 value=float(n)
 text=f'{int(value):,}' if value.is_integer() else f'{value:,.2f}'
 return text.replace(',','\u202f').replace('.',',')+' ₽'
def card(p):
 image=p['images'][0] if p['images'] else '/assets/archive-40177.webp'
 badge=p.get('display_brand',p['brand'])+(' · '+p['series_name'] if p.get('series_name') else '')
 meta='Комплектация на выбор' if p.get('variants') else 'Подбор, доставка и сервис'
 if p.get('series'):
  facts=[]
  if p.get('power') is not None:facts.append(f'{p["power"]:g} кВт')
  bunker=p.get('specs',{}).get('Ёмкость бункера, л')
  if bunker:facts.append('Бункер '+bunker+' л')
  meta=' · '.join(facts) or 'Мощность уточняется при подборе'
 elif p['brand']=='FACI' and p.get('power_label'):
  meta=p['power_label']+' · базовый бункер '+p['specs'].get('Емкость бункера','уточняется')
 elif p.get('product_type')=='start_spare':
  meta=p['start_spare_category_label']+' · '+p.get('source_availability','наличие уточняется')
 elif p['brand']=='СТАРТ':
  meta=p['power_label']+' · '+p['specs'].get('Площадь отопления по данным производителя','площадь уточняется')
 elif p['brand']=='ZOTA':
  meta=p['zota_category_label']+(' · '+str(p['power'])+' кВт' if p.get('power') else '')+' · арт. '+p['manufacturer_article']
 elif p.get('product_type')=='biotep_spare':
  meta=p['biotep_spare_category_label']+(' · код '+p['manufacturer_article'] if p.get('manufacturer_article') else '')
 elif p.get('product_type')=='vulkan_spare':
  meta=p['vulkan_spare_category_label']
 attrs=f' data-series="{e(p.get("series",""))}" data-price="{p["price"] if p["price"] is not None else ""}" data-power="{p.get("power") if p.get("power") is not None else ""}" data-search="{e(p["name"]+" "+p["brand"]+" "+p["sku"]+" "+" ".join(o["sku"] for o in p.get("offers",[])))}"'
 return f'<article class="card" data-product="{p["id"]}" data-name="{e(p["name"])}" data-brand="{e(p["brand"])}"{attrs}><a class="image" href="{p["path"]}"><img src="{image}" alt="{e(p["name"])}" loading="lazy" decoding="async"></a><div class="card-body"><span class="badge">{e(badge)}'+(' · наш флагман' if p['brand']=='BIOTEP' and p.get('product_type')!='biotep_spare' else '')+f'</span><h3><a href="{p["path"]}">{e(p["name"])}</a></h3><div class="meta">{e(meta)}</div><p class="sku-line">Артикул: <span>{e(p["sku"])}</span></p><div class="price">{("от " if p.get("variants") else "")+money(p["price"])}</div><a class="btn light" href="{p["path"]}">Выбрать модель →</a>{comparison_button(p)}</div></article>'
def cta():return '<section class="section"><div class="wrap"><div class="cta"><div><h2>Подберём отопление для вашего дома</h2><p>Обсудим оборудование, топливо и обслуживание.</p></div><a class="btn lime" href="/kontakty/">Связаться со специалистом →</a></div></div></section>'
def crumbs(title):return f'<div class="wrap crumbs"><a href="/">Главная</a> / {e(title)}</div>'
def tiles(items):return '<div class="grid">'+''.join(f'<a class="tile" href="{p["path"]}"><span class="badge">Полезно знать</span><h3>{e(p["TITLE"])}</h3><span class="text-link">Читать статью →</span></a>' for p in items)+'</div>'
brands=['BIOTEP','FACI','Вулкан','СТАРТ','ZOTA'];brandroutes={'BIOTEP':'/biotep/','FACI':'/faci/','Вулкан':'/vulkan/','СТАРТ':'/start/','ZOTA':'/zota/'}
articles=[p for p in PAGES if p['PUBLIC']=='Y' and (len(p['TITLE'])>45 or p['path']=='/preimushhestva-pelletnykh-otopitelnykh-kotlov/') and p['ID']!='123']
home=f'''<div class="wrap"><section class="hero"><div><div class="eyebrow">PelletsGrupp · пеллетное отопление</div><h1>Пеллетное отопление<br>в Екатеринбурге</h1><p class="lead">Пеллетные котлы, поставка топлива, монтаж и сервис. Подберём систему отопления для вашего дома в Екатеринбурге и Свердловской области.</p><div class="actions"><a class="btn" href="/kotly/">Подобрать котёл →</a><a class="btn light" href="/pellety/">Заказать пеллеты</a><a class="btn light" href="/kalkulyator-pellet/">Рассчитать расход пеллет</a><a class="btn light" href="#zayavka">Оставить заявку</a></div><div class="proof"><span><b>01</b> Подбор оборудования</span><span><b>02</b> Доставка топлива</span><span><b>03</b> Сервис и ремонт</span></div></div><div class="photo home-showroom"><img src="{SITE['home']}" alt="Котёл BIOTEP Full Auto 32 и демонстрационный стенд отопления в шоуруме PelletsGrupp" width="1440" height="1092" fetchpriority="high" decoding="async"><div class="stamp"><strong>BIOTEP</strong>Наш флагман для отопления дома</div></div></section></div><section class="section white"><div class="wrap"><div class="section-head"><div><span class="eyebrow">Оборудование с поддержкой</span><h2>Пеллетные котлы BIOTEP</h2></div><a href="/biotep/">Вся линейка →</a></div><div class="grid products">{''.join(card(p) for p in PRODUCTS if p['brand']=='BIOTEP' and p.get('product_type')!='biotep_spare')}</div></div></section><section class="section"><div class="wrap"><div class="section-head"><div><span class="eyebrow">От топлива до обслуживания</span><h2>Одна компания. Полный цикл.</h2></div></div><div class="grid cycle-grid"><div class="service"><div class="num">01 / ТОПЛИВО</div><h3>Древесные пеллеты</h3><p>Светлые и серые пеллеты. Фасовка в мешки и биг-бэги, розничные и оптовые поставки.</p><a class="text-link" href="/pellety/">Выбрать топливо →</a></div><div class="service"><div class="num">02 / ОБОРУДОВАНИЕ</div><h3>Пеллетные котлы</h3><p>BIOTEP, FACI, Вулкан и СТАРТ. Подбор мощности и комплектации под ваш объект.</p><a class="text-link" href="/kotly/">Выбрать котёл →</a></div><div class="service"><div class="num">03 / МОНТАЖ</div><h3>Монтаж отопления</h3><p>Установка котла, системы отопления и дымохода. Подбор материалов, сборка и пусконаладка оборудования.</p><a class="text-link" href="/otoplenie/">Подробнее о монтаже →</a></div><div class="service"><div class="num">04 / СЕРВИС</div><h3>Обслуживание и ремонт</h3><p>Сезонная чистка, настройка автоматики и помощь в эксплуатации пеллетного котла.</p><a class="text-link" href="/servisiremont/">Узнать об услугах →</a></div></div></div></section><section class="section white"><div class="wrap"><div class="section-head"><div><span class="eyebrow">Помогаем разобраться</span><h2>Об отоплении — по делу</h2></div><a href="/blog/">Все статьи →</a></div>{tiles(articles[-3:])}</div></section>'''+cta()
from installation import home_block, page as installation_page
home_marker='<section class="section white"><div class="wrap"><div class="section-head"><div><span class="eyebrow">Помогаем разобраться</span>'
assert home_marker in home
home=home.replace(home_marker,home_block()+home_marker,1)
write('/','Пеллетные котлы и пеллеты в Екатеринбурге — PelletsGrupp',home,'Продажа пеллетных котлов BIOTEP, FACI, Вулкан, СТАРТ, горелок ZOTA. Пеллеты, монтаж, сервис и ремонт в Екатеринбурге.',{'@context':'https://schema.org','@type':'Organization','name':'PelletsGrupp','url':ORIGIN,'telephone':'+73433455225','email':'office@pelletsgrupp.ru'})
write('/otoplenie/','Монтаж отопления, котлов и дымоходов в Екатеринбурге — PelletsGrupp',installation_page(),'Монтаж пеллетных котлов, систем отопления и дымоходов в Екатеринбурге. Подбор оборудования, проектирование, пусконаладка и шеф-монтаж.',{'@context':'https://schema.org','@type':'Service','serviceType':'Монтаж пеллетных котлов, отопления и дымоходов','provider':{'@type':'Organization','name':'PelletsGrupp','telephone':'+73433455225'},'areaServed':['Екатеринбург','Свердловская область'],'url':ORIGIN+'/otoplenie/'})
from boilers_page import boiler_products, featured_products, page as boilers_page
boilers=boiler_products(PRODUCTS);featured_boilers=featured_products(PRODUCTS)
boiler_power_links = ('<section class="section white"><div class="wrap">'
 '<h2>Подбор пеллетного котла по мощности</h2>'
 '<p>Сравните модели популярных мощностей. Окончательный выбор — по теплопотерям здания.</p>'
 '<div class="actions"><a class="btn light" href="/kotly-15-kvt/">Котлы 15 кВт →</a>'
 '<a class="btn light" href="/kotly-20-kvt/">Котлы 20 кВт →</a><a class="btn light" href="/kotly-22-kvt/">Котлы 22 кВт →</a></div>'
 '</div></section>')
write('/kotly/','Пеллетные котлы в Екатеринбурге — цены | PelletsGrupp',crumbs('Пеллетные котлы')+boilers_page(PRODUCTS,card)+boiler_power_links,'Пеллетные котлы BIOTEP, FACI, СТАРТ и Vulkan для дома и бизнеса. Цены, подбор мощности, доставка, монтаж и сервис в Екатеринбурге и области.',{'@context':'https://schema.org','@graph':[{'@type':'CollectionPage','name':'Пеллетные котлы в Екатеринбурге','url':ORIGIN+'/kotly/','inLanguage':'ru'},{'@type':'ItemList','name':'Модели пеллетных котлов','numberOfItems':len(boilers),'itemListElement':[{'@type':'ListItem','position':i,'name':p['name'],'url':ORIGIN+p['path']} for i,p in enumerate(featured_boilers,1)]}]})
def power_landing(kw):
    matches = [p for p in PRODUCTS if p.get('power') == kw and p['brand'] in ('FACI', 'Вулкан', 'BIOTEP', 'СТАРТ') and p.get('product_type') not in ('biotep_spare', 'vulkan_spare', 'start_spare')]
    assert matches, f'No matching catalog models for {kw} kW'
    path = f'/kotly-{kw}-kvt/'
    label = f'Пеллетные котлы {kw} кВт'
    intro = (f'Подбор пеллетных котлов мощностью {kw} кВт для домов и других объектов в Екатеринбурге. '
             'Сравните модели и цены; окончательную мощность определяем по теплопотерям здания, а не только по площади.')
    body = (crumbs(label) + '<section class="section"><div class="wrap"><div class="page-head">'
            '<span class="eyebrow">Подбор по мощности</span>'
            f'<h1>{label} в Екатеринбурге</h1><p class="lead">{e(intro)}</p>'
            '</div><div class="section-head"><div><h2>Модели и цены</h2></div></div>'
            '<div class="grid products">' + ''.join(card(p) for p in matches) + '</div>'
            '<p class="fine">Стоимость и доступность конкретной комплектации уточняйте перед заказом.</p>'
            '</div></section><section class="section white"><div class="wrap">'
            '<h2>Как выбрать подходящую мощность</h2><p>Проверяем теплоизоляцию, окна, вентиляцию, '
            'температурный режим, расход горячей воды и необходимый запас мощности. '
            'Мощность котла не следует выбирать по площади без теплотехнического расчёта.</p>'
            '<p>Поможем подобрать оборудование, дымоход, бункер и состав монтажных работ.</p>'
            '<div class="actions"><a class="btn" href="/kotly/">Все пеллетные котлы →</a>'
            '<a class="btn light" href="/otoplenie/">Монтаж котла →</a>'
            '<a class="btn light" href="/servisiremont/">Сервис и ремонт →</a></div>'
            '</div></section>' + cta())
    schema = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', 'name': label, 'url': ORIGIN + path, 'inLanguage': 'ru'},
        {'@type': 'ItemList', 'name': label, 'numberOfItems': len(matches),
         'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': p['name'], 'url': ORIGIN + p['path']}
                             for i, p in enumerate(matches, 1)]}]}
    write(path, f'{label} в Екатеринбурге — цены | PelletsGrupp', body,
          f'{label}: модели, характеристики и цены. Подбор мощности, доставка и монтаж в Екатеринбурге и Свердловской области.', schema)
power_landing(15)
power_landing(20)
power_landing(22)

def brand_commercial_section(brand):
 if brand=='BIOTEP':
  return '''<section class="section white"><div class="wrap">
<div class="section-head"><div><span class="eyebrow">Как выбрать модель</span><h2>Выбор котла BIOTEP под ваш объект</h2></div></div>
<p class="lead">В каталоге представлены BIOTEP 18, 25, 32 и 77 кВт. Для подбора важно учитывать теплопотери здания, планируемый режим отопления, место установки оборудования и возможность обслуживания.</p>
<div class="grid">
<article class="tile"><h3>Модели и мощность</h3>
<p>Сравните <a class="text-link" href="/katalog/item/avtomaticheskiy_pelletnyy_kotel_biotep_18/">BIOTEP 18</a>,
<a class="text-link" href="/katalog/item/avtomaticheskiy_pelletnyy_kotel_biotep_25/">BIOTEP 25</a>,
<a class="text-link" href="/katalog/item/avtomaticheskiy_pelletnyy_kotel_biotep_32/">BIOTEP 32</a> и
<a class="text-link" href="/katalog/item/avtomaticheskiy_pelletnyy_kotel_biotep_77/">BIOTEP 77</a>.
Окончательную мощность выбирают после расчёта теплопотерь, а не только по площади дома.</p></article>
<article class="tile"><h3>Документы и условия установки</h3>
<p>В карточках котлов размещены характеристики и доступные технические документы. До покупки уточняем схему отопления, дымоход, подключение горячей воды и место для обслуживания котла.</p>
<a class="text-link" href="/otoplenie/">Установка и пусконаладка →</a></article>
<article class="tile"><h3>Опыт монтажа и сопровождение</h3>
<p>В архиве представлены примеры применения BIOTEP в частных домах и производственном помещении. После запуска можно заказать топливо, техническое обслуживание и комплектующие.</p>
<a class="text-link" href="/nashi-raboty/montazh-kotlov/">Посмотреть примеры монтажа →</a></article>
</div></div></section>
<section class="section"><div class="wrap">
<h2>Частые вопросы о котлах BIOTEP</h2>
<div class="grid">
<article class="tile"><h3>Какая мощность нужна дому?</h3><p>Она зависит от утепления, вентиляции, температуры внутри здания и других параметров. Для предварительного подбора подготовьте площадь и сведения об отопительной системе.</p></article>
<article class="tile"><h3>Где заказать обслуживание?</h3><p>PelletsGrupp выполняет обслуживание и ремонт пеллетных котлов. Объём и стоимость согласуем по модели и состоянию оборудования.</p><a class="text-link" href="/servisiremont/">Сервис и ремонт →</a></article>
</div><div class="actions"><a class="btn" href="#zayavka">Получить подбор BIOTEP →</a><a class="btn light" href="/biotep/zapchasti/">Запчасти BIOTEP →</a></div>
</div></section>'''
 if brand=='FACI':
  return '''<section class="section white"><div class="wrap">
<div class="section-head"><div><span class="eyebrow">Выбор комплектации</span><h2>Как выбрать котёл FACI в Екатеринбурге</h2></div></div>
<p class="lead">В каталоге представлены котлы FACI разных мощностей для домов и других объектов. В карточках моделей можно сравнить комплектации и доступные варианты бункера; цена и артикул зависят от выбранного исполнения.</p>
<div class="grid">
<article class="tile"><h3>Подбор по мощности</h3>
<p>Начните с расчёта теплопотерь. Для сравнения моделей посмотрите
<a class="text-link" href="/kotly-15-kvt/">котлы 15 кВт</a> и
<a class="text-link" href="/kotly-20-kvt/">котлы 20 кВт</a>.
Для объектов с другой нагрузкой доступны модели FACI большей мощности.</p></article>
<article class="tile"><h3>Комплектация и бункер</h3>
<p>На странице выбранного котла сравните варианты оснащения и объёма бункера. При изменении комплектации уточняются цена, артикул и технические параметры — сверяйте их перед заказом.</p>
<a class="text-link" href="/katalog/item/faci-20/">Пример выбора комплектации FACI 20 →</a></article>
<article class="tile"><h3>Монтаж и сервис</h3>
<p>При подборе учитываем помещение котельной, дымоход, систему отопления и будущий доступ для обслуживания. Монтаж и пусконаладку можно обсудить вместе с покупкой оборудования.</p>
<a class="text-link" href="/otoplenie/">Монтаж пеллетного котла →</a></article>
</div></div></section>
<section class="section"><div class="wrap">
<h2>Частые вопросы о котлах FACI</h2>
<div class="grid">
<article class="tile"><h3>Что входит в цену котла?</h3><p>Зависит от модели, комплектации и бункера. Перед оформлением заказа проверим состав оборудования, цену выбранного исполнения и необходимость дополнительных материалов.</p></article>
<article class="tile"><h3>Можно заказать котёл с установкой?</h3><p>Да, обсуждаем поставку котла, состав монтажных работ и пусконаладку для конкретного объекта в Екатеринбурге и Свердловской области.</p><a class="text-link" href="/servisiremont/">Обслуживание после запуска →</a></article>
</div><div class="actions"><a class="btn" href="#zayavka">Запросить подбор FACI →</a><a class="btn light" href="/nashi-raboty/montazh-kotlov/">Примеры монтажных работ →</a></div>
</div></section>'''
 return ''

def catalog(path,title,brand=None):
 prods=[p for p in PRODUCTS if p.get('product_type') not in ('biotep_spare','vulkan_spare','start_spare') and (not brand or p['brand']==brand)]
 lead=biotep_intro() if brand=='BIOTEP' else faci_intro() if brand=='FACI' else start_intro() if brand=='СТАРТ' else 'Подберём оборудование и комплектацию. Организуем доставку и сервис.'
 tabs='<div class="brand-tabs"><a href="/katalog/">Все марки</a>'+''.join(f'<a class="{"active" if brand==b else ""}" href="{brandroutes[b]}">{e(b)}</a>' for b in brands)+'</div>'
 filters='<div class="filters"><input id="search" aria-label="Поиск модели" placeholder="Название модели или артикул">'+('' if brand else '<select id="brand-filter" aria-label="Марка"><option value="">Все марки</option>'+''.join(f'<option>{b}</option>' for b in brands)+'</select>')+'</div>'
 section_tabs='<div class="brand-tabs"><a class="active" href="/biotep/">Котлы BIOTEP</a><a href="/biotep/zapchasti/">Запчасти BIOTEP</a></div>' if brand=='BIOTEP' else '<div class="brand-tabs"><a class="active" href="/start/">Котлы СТАРТ</a><a href="/start/zapchasti/">Запчасти СТАРТ</a></div>' if brand=='СТАРТ' else ''
 if brand=='BIOTEP':
  lead='Автоматическое пеллетное отопление для дома и других объектов. Подберём мощность и комплектацию, обсудим монтаж и обслуживание в Екатеринбурге и Свердловской области.'
  section_tabs+='''<section class="biotep-selection" aria-label="Подбор котла BIOTEP"><div><h2>Начните с расчёта для вашего объекта</h2><p>Укажите площадь и условия отопления — поможем выбрать модель. В калькуляторе сравните расходы на пеллеты и электричество по вашим тарифам.</p><div class="actions"><a class="btn" href="#zayavka">Подобрать котёл под мой объект →</a><a class="btn light" href="/kalkulyator-pellet/">Сравнить расходы с электричеством →</a></div></div><div class="biotep-selection__support"><p>Поставка оборудования, монтаж и сервис — состав работ согласуем под ваш объект. В карточках — характеристики и официальные паспорта.</p><a class="text-link" href="/nashi-raboty/montazh-kotlov/">Реальные примеры монтажа →</a></div></section>'''
 body=crumbs(title)+f'<div class="wrap"><div class="page-head"><span class="eyebrow">Каталог PelletsGrupp</span><h1>{e(title)}</h1><p class="lead">{e(lead)}</p></div>{tabs}{section_tabs}{filters}<p class="fine" id="count">{len(prods)} товаров</p><div class="grid products">'+''.join(card(p) for p in prods)+'</div><div id="empty" class="empty" hidden><p>По вашему запросу ничего не найдено. Проверьте название или артикул.</p><div class="actions"><button type="button" class="btn light" id="empty-clear">Показать все товары</button><a class="btn" href="/kontakty/">Помочь с подбором →</a></div></div></div>'+brand_commercial_section(brand)+cta()
 write(path,title+' — PelletsGrupp',body,'Каталог пеллетного отопления: модели, комплектации и цены. Подбор оборудования, доставка и сервис в Екатеринбурге.')
catalog('/katalog/','Котлы и горелки')
write(CALCULATOR_PATH,CALCULATOR_TITLE,crumbs('Калькулятор отопления')+calculator_page(),CALCULATOR_DESCRIPTION)
write(COMPARE_PATH,'Сравнение котлов — характеристики и комплектации | PelletsGrupp',comparison_page(),'Сравните модели котлов по мощности, цене, комплектации, характеристикам и описанию.')
plumbing_body=crumbs('Сантехника')+f'''<section class="section"><div class="wrap"><div class="page-head plumbing-head"><span class="eyebrow">Каталог PelletsGrupp · S‑TANK</span><h1>Сантехника и ёмкостное оборудование</h1><p class="lead">Бойлеры косвенного нагрева, теплоаккумуляторы, баки электронагрева, холодоаккумуляторы, ТЭНы и аноды S‑TANK. В каталоге {len(STANK_PRODUCTS)} моделей с внутренними артикулами и РРЦ.</p></div><div class="grid plumbing-grid">{stank_category_tiles(e)}</div></div></section><section class="section white"><div class="wrap"><div class="plumbing-brand"><div><span class="eyebrow">Первый производитель</span><h2>S‑TANK</h2><p>Оборудование российского производителя для отопления, горячего водоснабжения и систем охлаждения.</p></div><div><span class="badge">Каталог опубликован</span><p class="fine">Цены указаны по прайсу S‑TANK от 06.11.2026. Наличие и срок поставки уточняются при заказе.</p><a class="btn" href="/santehnika/bojlery/">Перейти к товарам →</a></div></div></div></section>'''+cta()
write('/santehnika/','Сантехника S-TANK — бойлеры, баки и теплоаккумуляторы | PelletsGrupp',plumbing_body,'Сантехника S-TANK: 187 моделей бойлеров, теплоаккумуляторов, баков электронагрева, холодоаккумуляторов, ТЭНов и анодов с РРЦ.')
for category in STANK_CATEGORIES:
 stank_products=[product for product in STANK_PRODUCTS if product['category_key']==category['key']]
 stank_body=crumbs(category['label'])+stank_catalog(stank_products,e,money,category['label']+' S‑TANK',category['description'],category['key'])+cta()
 write('/santehnika/'+category['key']+'/',category['label']+' S-TANK — цены | PelletsGrupp',stank_body,category['description']+' Модели, внутренние артикулы и РРЦ S-TANK.')
for product in STANK_PRODUCTS:
 stank_body=stank_product(product,e,money)+cta()
 stank_schema={'@context':'https://schema.org','@type':'Product','sku':product['internal_article'],'mpn':product['supplierArticle'],'name':product['full_name'],'brand':{'@type':'Brand','name':'S-TANK'},'category':product['category_label'],'url':ORIGIN+product['path'],'image':[ORIGIN+image for image in product['images']]}
 if product['price'] is not None:stank_schema['offers']={'@type':'Offer','priceCurrency':'RUB','price':product['price'],'url':ORIGIN+product['path']}
 write(product['path'],product['full_name']+' — цена | PelletsGrupp',stank_body,product['full_name']+'. РРЦ, артикул, описание и характеристики.',stank_schema)
for b in brands:
 if b not in ('Вулкан','ZOTA'):catalog(brandroutes[b],'Пеллетные котлы '+b,b)
write('/vulkan/','Автоматические котлы Vulkan — серии и цены | PelletsGrupp',vulkan_catalog(PRODUCTS,card)+cta(),'64 модели автоматических котлов Vulkan: Boss, Eko, Eko-Max, Max-Duo и Optimum. Характеристики, фотографии, цены и подбор оборудования.')
for series in VULKAN_SERIES:
 key,label,_=series
 write('/vulkan/'+key+'/',f'Котлы Vulkan {label} — модели и цены | PelletsGrupp',vulkan_catalog(PRODUCTS,card,series)+cta(),f'Автоматические котлы Vulkan {label}: модели, цены, характеристики и фотографии. Подбор, доставка и монтаж в Екатеринбурге.')
write('/zota/','Пеллетные горелки и комплектующие ZOTA — цены | PelletsGrupp',zota_catalog(PRODUCTS,card)+cta(),'Пеллетные горелки ZOTA FOX G2 и RAY G2, бункеры, механизмы подачи, адаптеры, отбойники и автоматика. Цены, характеристики и документы.')
for key,label,_,route in ZOTA_CATEGORIES:
 path='/zota/'+route+'/'
 subset=[p for p in PRODUCTS if p['brand']=='ZOTA' and p['zota_category']==key]
 if key=='gorelki':
  title='Пеллетные горелки ZOTA в Екатеринбурге — цены | PelletsGrupp'
  desc='Горелки ZOTA FOX G2 25 и 43 кВт, RAY G2 25 кВт. Цены, характеристики, подбор адаптера, бункера и подачи. Доставка по Свердловской области.'
  schema={'@context':'https://schema.org','@graph':[{'@type':'CollectionPage','name':'Пеллетные горелки ZOTA в Екатеринбурге','url':ORIGIN+path,'inLanguage':'ru'},{'@type':'ItemList','name':'Пеллетные горелки ZOTA','numberOfItems':len(subset),'itemListElement':[{'@type':'ListItem','position':i,'name':p['name'],'url':ORIGIN+p['path']} for i,p in enumerate(subset,1)]}]}
 else:
  title=f'{label} ZOTA — цены | PelletsGrupp';desc=f'{label} ZOTA для пеллетных горелок: актуальные цены, фотографии, описание и подбор совместимости.';schema=None
 write(path,title,zota_catalog(PRODUCTS,card,key)+cta(),desc,schema)
write('/biotep/zapchasti/','Запчасти BIOTEP — РРЦ и подбор | PelletsGrupp',biotep_spares_catalog(PRODUCTS,card)+cta(),'Оригинальные запчасти для пеллетных котлов BIOTEP: автоматика, вентиляторы, шнеки, розжиг, горелка, уплотнения и комплект проводов. РРЦ производителя с НДС.')
for key,label,route in BIOTEP_SPARE_CATEGORIES:
 write('/biotep/zapchasti/'+route+'/',f'{label} для котлов BIOTEP — РРЦ | PelletsGrupp',biotep_spares_catalog(PRODUCTS,card,key)+cta(),f'{label} для котлов BIOTEP: РРЦ производителя с НДС, внутренние артикулы и подбор совместимости.')
write('/vulkan/zapchasti/','Запчасти Vulkan — РРЦ и подбор | PelletsGrupp',vulkan_spares_catalog(PRODUCTS,card)+cta(),'Запчасти, горелки, бункеры, шнеки, приводы, автоматика и дополнительное оборудование для котлов Vulkan. РРЦ производителя.')
for key,label,route in VULKAN_SPARE_CATEGORIES:
 write('/vulkan/zapchasti/'+route+'/',f'{label} для котлов Vulkan — РРЦ | PelletsGrupp',vulkan_spares_catalog(PRODUCTS,card,key)+cta(),f'{label} для котлов Vulkan: РРЦ производителя, внутренние артикулы и подбор совместимости.')
write('/start/zapchasti/','Запчасти для котлов СТАРТ — цены | PelletsGrupp',start_spares_catalog(PRODUCTS,card)+cta(),'Запчасти, расходники, шнеки, приводы, автоматика и бункеры для пеллетных котлов СТАРТ. Цены производителя и подбор совместимости.')
for key,label,route in START_SPARE_CATEGORIES:
 write('/start/zapchasti/'+route+'/',f'{label} для котлов СТАРТ — цены | PelletsGrupp',start_spares_catalog(PRODUCTS,card,key)+cta(),f'{label} для котлов СТАРТ: цены производителя, артикулы PelletsGrupp и подбор совместимости.')
for p in PRODUCTS:
 images=p['images'];gallery=f'<div class="gallery"><img id="main-image" src="{images[0]}" alt="{e(p["name"])}">' if images else '<div class="gallery"><p>Фотография уточняется</p>'
 gallery+='<div class="thumbs">'+''.join(f'<button data-src="{src}" data-alt="{e(p["name"])}" aria-label="Фото {i+1}"><img src="{src}" alt="" loading="lazy"></button>' for i,src in enumerate(images))+'</div></div>'
 conf=''
 if p['variants']:
  conf='<label for="variant">Комплектация</label><select id="variant">'+''.join(f'<option value="{i}">{e(v["name"])}</option>' for i,v in enumerate(p['variants']))+'</select>' if len(p['variants'])>1 else '<p>Комплектация: <strong>'+e(p['variants'][0]['name'])+'</strong></p>'
  conf+=('<label for="bunker">Объём бункера</label><select id="bunker">'+''.join(f'<option value="{i}">{e(b["name"])}</option>' for i,b in enumerate(p['bunkers']))+'</select>') if len(p['bunkers'])>1 else '<p>Штатный бункер: <strong>'+e(p['bunkers'][0]['name'])+'</strong></p>'
  conf+='<ul class="includes" id="includes"></ul>'
 specs='<table class="specs"><tbody>'+''.join(f'<tr><th scope="row">{e(k)}</th><td>{e(v)}</td></tr>' for k,v in p['specs'].items())+'</tbody></table>'
 view_data=dict(p)
 if p['brand']=='FACI':
  view_data['configuration_views']=faci_views(p)
  specs=faci_specs(p,view_data['configuration_views'][p['offers'][0]['sku']])
 if p['brand']=='СТАРТ' and p.get('product_type')!='start_spare':
  view_data['configuration_views']=start_views(p)
  specs=start_specs(view_data['configuration_views'][p['offers'][0]['sku']])
 data=json.dumps(view_data,ensure_ascii=False).replace('</','<\\/')
 is_biotep_spare=p.get('product_type')=='biotep_spare'
 is_vulkan_spare=p.get('product_type')=='vulkan_spare'
 is_start_spare=p.get('product_type')=='start_spare'
 is_spare=is_biotep_spare or is_vulkan_spare or is_start_spare
 breadcrumb=biotep_spares_crumbs(p) if is_biotep_spare else vulkan_spares_crumbs(p) if is_vulkan_spare else start_spares_crumbs(p) if is_start_spare else vulkan_crumbs(product=p) if p.get('series') else biotep_crumbs(p) if p['brand']=='BIOTEP' else faci_crumbs(p) if p['brand']=='FACI' else start_crumbs(p) if p['brand']=='СТАРТ' else zota_crumbs(p) if p['brand']=='ZOTA' else crumbs(p['name'])
 detail_intro=biotep_spares_facts(p) if is_biotep_spare else vulkan_spares_facts(p) if is_vulkan_spare else start_spares_facts(p) if is_start_spare else vulkan_facts(p) if p.get('series') else biotep_facts(p) if p['brand']=='BIOTEP' else faci_facts(p) if p['brand']=='FACI' else start_facts(p) if p['brand']=='СТАРТ' else zota_facts(p,rich) if p['brand']=='ZOTA' else ''
 detail_docs='' if is_spare else vulkan_documents(p) if p.get('series') else biotep_documents(p) if p['brand']=='BIOTEP' else faci_documents(p) if p['brand']=='FACI' else start_documents(p) if p['brand']=='СТАРТ' else zota_documents(p) if p['brand']=='ZOTA' else ''
 related_services = ''
 if p['brand'] in ('BIOTEP', 'FACI', 'СТАРТ', 'Вулкан') and not is_spare:
  related_services = ('<section class="section"><div class="wrap">'
   '<span class="eyebrow">После покупки котла</span>'
   '<h2>Монтаж, топливо и техническое обслуживание</h2>'
   '<p>Поможем согласовать монтаж котла в Екатеринбурге и Свердловской области, '
   'подобрать подходящие древесные пеллеты и запланировать обслуживание оборудования.</p>'
   '<div class="actions">'
   '<a class="btn light" href="/otoplenie/">Монтаж пеллетного котла →</a>'
   '<a class="btn light" href="/tekhnicheskoe-obsluzhivanie-kotla/">Обслуживание котла →</a>'
   '<a class="btn light" href="/pellety/">Пеллеты с доставкой →</a>'
   '</div></div></section>')
 lead_model=p['name'] if not is_spare and p['brand'] in ('BIOTEP','FACI','СТАРТ','Вулкан') else None
 consultation_link='<a class="btn light" href="#zayavka">Получить консультацию</a>' if lead_model else ''
 body=breadcrumb+f'<section class="section"><div class="wrap detail">{gallery}<div class="buybox"><span class="badge">{e(p.get("display_brand",p["brand"]))}'+(' · флагман PelletsGrupp' if p['brand']=='BIOTEP' and not is_spare else '')+f'</span><h1>{e(p["name"])}</h1><p class="sku-line">Артикул: <span id="product-sku">{e(p["sku"])}</span></p><p class="fine">Подбор, доставка и сервисное сопровождение</p>{conf}<div id="chosen-price" class="bigprice">{money(p["price"])}</div><p class="fine">'+('Цена сверена с источником '+p['checked_at']+'. Наличие уточняется при заказе.' if p['checked_at'] else 'Актуальная цена и комплектация уточняются у специалиста.')+f'</p><div class="actions"><a class="btn" href="tel:+73433455225">Позвонить: +7 (343) 345-52-25</a>{consultation_link}{comparison_button(p)}</div><p class="fine">Назовите специалисту модель, артикул и выбранную комплектацию.</p><button class="btn light" id="copy-quote">Скопировать выбранную модель</button><p id="copy-status" class="fine" aria-live="polite"></p></div></div></section>'+detail_intro+f'<section class="section white"><div class="wrap"><h2>Характеристики</h2>{specs if p["specs"] else "<p>Подробные характеристики уточним при подборе оборудования.</p>"}<p class="fine"><a href="{e(p["source"])}" target="_blank" rel="noopener">Источник данных →</a></p></div></section>'+detail_docs+related_services+f'<script type="application/json" id="product-data">{data}</script>'+cta()
 schema={'@context':'https://schema.org','@type':'Product','sku':p['sku'],'name':p['name'],'brand':{'@type':'Brand','name':p.get('display_brand',p['brand'])},'url':ORIGIN+p['path']}
 if p.get('series'):schema['category']='Vulkan '+p['series_name']
 if p['brand']=='ZOTA':schema['category']='ZOTA · '+p['zota_category_label'];schema['mpn']=p['manufacturer_article']
 if is_spare:
  schema['category']=('Запчасти BIOTEP · '+p['biotep_spare_category_label']) if is_biotep_spare else ('Запчасти Vulkan · '+p['vulkan_spare_category_label']) if is_vulkan_spare else ('Запчасти СТАРТ · '+p['start_spare_category_label'])
  if p.get('manufacturer_article'):schema['mpn']=p['manufacturer_article']
 if images:schema['image']=[ORIGIN+i for i in images]
 if p['price'] is not None:schema['offers']={'@type':'Offer','priceCurrency':'RUB','price':p['price'],'url':ORIGIN+p['path']}
 write(p['path'],p['name']+' — цена и подбор | PelletsGrupp',body,p['name']+'. Комплектация, цена и характеристики. Подбор, доставка и сервис в Екатеринбурге.',schema,lead_model=lead_model)
skip={'87','89','91','93','95','97','107','109','111','113','123','125','127','129','131','133','135','153','159','155','157','161','175'}
from pellets import page as pellets_page,detail as pellet_detail
from service_page import page as service_page
from maintenance_page import page as maintenance_page
from service_pro_page import page as service_pro_page
from repair_page import FAQ as repair_faq, page as repair_page
from valdai_page import page as valdai_page
from pellets_guide import page as pellets_guide_page
write('/tekhnicheskoe-obsluzhivanie-kotla/','Техническое обслуживание пеллетных котлов — PelletsGrupp',maintenance_page(),'Сезонное ТО пеллетных котлов: чистка горелки, шнека, теплообменника, дымохода и камеры сгорания, диагностика датчиков и настройка автоматики.',{'@context':'https://schema.org','@type':'Service','serviceType':'Техническое обслуживание пеллетных котлов','provider':{'@type':'Organization','name':'PelletsGrupp'},'areaServed':'Екатеринбург и Свердловская область','url':ORIGIN+'/tekhnicheskoe-obsluzhivanie-kotla/'})
write('/servis-pro/','Сервис PRO для пеллетных котлов — тарифы | PelletsGrupp',service_pro_page(),'Программа сезонного обслуживания пеллетных котлов для физических и юридических лиц: тарифы, состав работ, плановые и аварийные выезды.',{'@context':'https://schema.org','@type':'Service','serviceType':'Программа сезонного обслуживания пеллетных котлов «Сервис PRO»','provider':{'@type':'Organization','name':'PelletsGrupp','telephone':'+73433455225'},'areaServed':'Екатеринбург и Свердловская область','url':ORIGIN+'/servis-pro/'})
write('/servisiremont/','Сервис и ремонт пеллетных котлов в Екатеринбурге — PelletsGrupp',service_page(),'Техническое обслуживание от 5 000 ₽, ремонт от 7 500 ₽, программа «Сервис PRO» от 12 000 ₽. Сезонная чистка, диагностика и настройка пеллетных котлов.',{'@context':'https://schema.org','@type':'Service','serviceType':'Сервис и ремонт пеллетных котлов','provider':{'@type':'Organization','name':'PelletsGrupp','telephone':'+73433455225'},'areaServed':'Екатеринбург и Свердловская область','url':ORIGIN+'/servisiremont/'})
write('/remont-kotla/','Ремонт пеллетных котлов в Екатеринбурге — цена | PelletsGrupp',repair_page(),'Диагностика и ремонт пеллетных котлов от 7 500 ₽ в Екатеринбурге и Свердловской области. Проверка автоматики, горелки, шнека и других узлов.',{'@context':'https://schema.org','@graph':[{'@type':'Service','serviceType':'Диагностика и ремонт пеллетных котлов','provider':{'@type':'Organization','name':'PelletsGrupp','telephone':'+73433455225'},'areaServed':['Екатеринбург','Свердловская область'],'url':ORIGIN+'/remont-kotla/','offers':{'@type':'Offer','priceSpecification':{'@type':'PriceSpecification','minPrice':'7500','priceCurrency':'RUB'}}},{'@type':'FAQPage','mainEntity':[{'@type':'Question','name':question,'acceptedAnswer':{'@type':'Answer','text':answer}} for question,answer in repair_faq]}]})
write('/valdai/','Котлы Валдай 15, 15ВС, 22, 22ВС — ремонт и сервис в Екатеринбурге | PelletsGrupp',valdai_page(),'Информация для владельцев пеллетных котлов Валдай 15, 15ВС, 22 и 22ВС. Проверка модели, обслуживание, ремонт или подбор современной замены в Екатеринбурге.')
write(PELLETS_GUIDE_PATH,'Что такое пеллеты: состав, виды и применение | PelletsGrupp',pellets_guide_page(),'Что такое древесные пеллеты, из чего и как их производят, чем отличаются белые и серые гранулы и как выбрать топливо для пеллетного котла.',{'@context':'https://schema.org','@type':'Article','headline':'Что такое пеллеты: состав, виды и применение','inLanguage':'ru','mainEntityOfPage':ORIGIN+PELLETS_GUIDE_PATH,'author':{'@type':'Organization','name':'PelletsGrupp'},'publisher':{'@type':'Organization','name':'PelletsGrupp'},'about':['древесные пеллеты','топливные гранулы','пеллетное отопление']})
pellets_source=next(p for p in PAGES if p['path']=='/pellety/')
pellets_sections=[]
for sec in pellets_source['sections'][9:]:
 if 'form' in sec['code']:continue
 parts=[]
 for title in sec['titles']:
  if plain(title):parts.append('<h2>'+e(plain(title))+'</h2>')
 for text in sec['texts']:
  if plain(text):parts.append(rich(text))
 if parts:pellets_sections.append('<section>'+''.join(parts)+'</section>')
pellets_extra=('<section class="section"><div class="wrap"><article class="article">'+''.join(pellets_sections)+'</article></div></section>').replace('Белые','Светлые').replace('белые','светлые')
for p in PELLET_TYPES:
 if not p.get('path'):continue
 pellet_schema={'@context':'https://schema.org','@type':'Product','sku':p['sku'],'name':p['name'],'image':ORIGIN+p['image'],'brand':{'@type':'Brand','name':'PelletsGrupp'},'category':'Пеллеты для розжига','offers':{'@type':'Offer','price':p['price'],'priceCurrency':'RUB','url':ORIGIN+p['path'],'availability':'https://schema.org/InStock'}}
 write(p['path'],p['name']+' — купить в Екатеринбурге | PelletsGrupp',pellet_detail(p)+cta(),p['description']+' Цена 150 ₽ за упаковку 3 кг.',pellet_schema)
write('/pellety/','Топливные пеллеты в Екатеринбурге — цены и доставка | PelletsGrupp',pellets_page(pellets_extra),'Серые и светлые топливные пеллеты, а также пеллеты для розжига мангала в упаковке 3 кг. Самовывоз в Екатеринбурге и доставка.',{'@context':'https://schema.org','@graph':[{'@type':'Product','sku':p['sku'],'name':p['name'],'image':ORIGIN+p['image'],'brand':{'@type':'Brand','name':'PelletsGrupp'},'offers':{'@type':'Offer','price':p['price'],'priceCurrency':'RUB','url':ORIGIN+p.get('path','/pellety/#'+p['id']),'description':'Цена за '+p.get('price_unit','тонну')}} for p in PELLET_TYPES]})
reviews=crumbs('Отзывы')+'''<section class="section reviews-section"><div class="wrap">
  <div class="page-head">
    <h1>Отзывы о PelletsGrupp</h1>
    <a class="btn" href="#ostavit-otzyv">Оставить отзыв</a>
  </div>
  <div class="reviews-layout">
    <section aria-labelledby="maps-reviews-title">
      <h2 id="maps-reviews-title">Отзывы в Яндекс Картах</h2>
      <iframe class="reviews-widget" title="Отзывы о PelletsGrupp в Яндекс Картах"
        src="https://yandex.ru/maps-reviews-widget/121109401353?comments"></iframe>
      <p class="reviews-link"><a href="https://yandex.ru/maps/org/pelletsgrupp/121109401353/reviews/"
        target="_blank" rel="noopener">Открыть отзывы в Яндекс Картах</a></p>
    </section>
    <section id="ostavit-otzyv" aria-labelledby="review-form-title">
      <h2 id="review-form-title">Оставить отзыв на сайте</h2>
      <p>Расскажите о покупке или услуге. Отзыв получит команда PelletsGrupp.</p>
      <iframe class="review-frame ym-hide-content" title="Форма отзыва PelletsGrupp"
        src="https://forms.yandex.ru/u/6afd3e4d49af47b54d22be85?iframe=1"
        name="ya-form-6afd3e4d49af47b54d22be85" loading="lazy" referrerpolicy="origin"></iframe>
      <p class="reviews-link"><a href="https://forms.yandex.ru/u/6afd3e4d49af47b54d22be85"
        target="_blank" rel="noopener">Открыть форму в новой вкладке</a></p>
    </section>
  </div>
</div></section>'''
write('/otzyvy/','Отзывы о PelletsGrupp в Екатеринбурге',reviews,
      'Отзывы о покупке пеллетных котлов и пеллет, монтаже и сервисе PelletsGrupp в Екатеринбурге. Оставьте отзыв через форму на сайте.')
SEO_PAGE_MOVES = {
 '/pustayastranitsa/': '/nashi-raboty/montazh-kotlov/',
 '/pustayastranitsa_qspm/': '/nashi-raboty/servis-kotlov/',
}
CASE_STUDY_PAGES = {
 '/nashi-raboty/montazh-kotlov/': (
  'Примеры монтажа пеллетных котлов — PelletsGrupp',
  '''<div class="wrap crumbs"><a href="/">Главная</a> / <a href="/otoplenie/">Монтаж</a> / Выполненные работы</div>
<section class="section"><div class="wrap">
<div class="page-head"><span class="eyebrow">Объекты из архива PelletsGrupp</span>
<h1>Примеры монтажа пеллетных котлов и систем отопления</h1>
<p class="lead">В архиве PelletsGrupp представлены решения на базе котлов BIOTEP для частных домов и производственных помещений. Ниже — сведения об оборудовании и объектах из описаний этих работ. Подбор для нового объекта выполняем индивидуально.</p></div>
<div class="grid">
<article class="tile"><h2>BIOTEP 25 — дом и баня</h2>
<p>В описании объекта указан дом площадью 150 м² с баней. Система отопления включает радиаторные контуры и контур бойлера горячего водоснабжения.</p>
<p class="fine">Фактический расход топлива зависит от утепления, температурного режима и условий эксплуатации.</p>
<a class="text-link" href="/biotep/">Смотреть котлы BIOTEP →</a></article>
<article class="tile"><h2>BIOTEP 32 — производственное помещение</h2>
<p>В архиве описано отопление цеха площадью 200 м² с двумя тепловентиляторами ГРЕЕРС. Для подобных помещений подбор оборудования зависит от теплопотерь и режима работы.</p>
<a class="text-link" href="/otoplenie/">Узнать о монтаже отопления →</a></article>
<article class="tile"><h2>BIOTEP 32 — частный дом</h2>
<p>Ещё один архивный пример — применение котла BIOTEP 32 для отопления дома площадью 100 м². Мощность котла не следует подбирать только по площади здания.</p>
<a class="text-link" href="/kotly/">Подобрать котёл по параметрам →</a></article>
</div></div></section>
<section class="section white"><div class="wrap">
<div class="section-head"><div><span class="eyebrow">Фотографии</span><h2>Котельные и монтаж оборудования</h2></div></div>
<div class="grid installation-gallery">
<figure><img src="/assets/archive-44187.webp" alt="Котельное оборудование и трубопроводы на фотографии из архива PelletsGrupp" loading="lazy"><figcaption>Фото котельного оборудования</figcaption></figure>
<figure><img src="/assets/archive-44205.webp" alt="Монтаж котельного оборудования на архивной фотографии PelletsGrupp" loading="lazy"><figcaption>Монтаж оборудования</figcaption></figure>
<figure><img src="/assets/archive-44279.webp" alt="Объект с системой отопления на фотографии из архива PelletsGrupp" loading="lazy"><figcaption>Система отопления</figcaption></figure>
</div>
<p class="fine">Фотографии из архива монтажных материалов PelletsGrupp; не все снимки привязаны к описанным выше объектам.</p>
</div></section>
<section class="section"><div class="wrap">
<h2>Что уточняем перед монтажом</h2>
<p>Чтобы подготовить предложение, понадобятся назначение и площадь здания, теплопотери или сведения об утеплении, место для котла и дымохода, существующая схема отопления и желаемая комплектация.</p>
<div class="actions"><a class="btn" href="#zayavka">Обсудить монтаж и оставить заявку →</a><a class="btn light" href="/otoplenie/">Все услуги монтажа →</a></div>
</div></section>'''
 ),
 '/nashi-raboty/servis-kotlov/': (
  'Обслуживание пеллетных котлов — фото и этапы ТО | PelletsGrupp',
  '''<div class="wrap crumbs"><a href="/">Главная</a> / <a href="/servisiremont/">Сервис и ремонт</a> / Фото и этапы обслуживания</div>
<section class="section"><div class="wrap">
<div class="page-head"><span class="eyebrow">Сервис PelletsGrupp</span>
<h1>Обслуживание пеллетных котлов: фотографии и этапы ТО</h1>
<p class="lead">Фотографии из архива PelletsGrupp и основные этапы технического обслуживания пеллетного котла. Конкретный перечень операций зависит от марки, модели, состояния оборудования и регламента производителя.</p></div>
<div class="grid">
<article class="tile"><h2>Очистка узлов</h2>
<p>При плановом ТО проверяют загрязнение камеры сгорания, горелки и теплообменника, при необходимости проводят очистку доступных узлов в соответствии с инструкцией производителя.</p></article>
<article class="tile"><h2>Проверка топливоподачи</h2>
<p>Оценивают работу механизма подачи пеллет и состояние шнека. При заедании, посторонних звуках или ошибках автоматики необходима диагностика причины.</p></article>
<article class="tile"><h2>Датчики и автоматика</h2>
<p>Проверяют показания датчиков и работу автоматики котла, выполняют необходимые настройки по технической документации оборудования.</p></article>
</div></div></section>
<section class="section white"><div class="wrap">
<div class="section-head"><div><span class="eyebrow">Фотоархив</span><h2>Обслуживание котельного оборудования</h2></div></div>
<div class="grid installation-gallery">
<figure><img src="/assets/archive-44285.webp" alt="Фотография сервисных работ с котельным оборудованием из архива PelletsGrupp" loading="lazy"><figcaption>Фото сервисных работ</figcaption></figure>
<figure><img src="/assets/archive-44287.webp" alt="Фотография узлов котельного оборудования из архива сервисной службы PelletsGrupp" loading="lazy"><figcaption>Оборудование при обслуживании</figcaption></figure>
</div>
<p class="fine">В этом разделе показаны архивные фотографии и типовые операции, а не отчёт о конкретном заказе с подтверждёнными результатами измерений.</p>
</div></section>
<section class="section"><div class="wrap">
<h2>Что сообщить при обращении в сервис</h2>
<p>Подготовьте марку и модель котла, описание неисправности или требуемого обслуживания, адрес объекта и, по возможности, фотографии оборудования. Стоимость и объём работ согласуем после уточнения задачи.</p>
<div class="actions"><a class="btn" href="#zayavka">Оставить заявку на обслуживание →</a>
<a class="btn light" href="/servisiremont/">Услуги сервиса и ремонта →</a>
<a class="text-link" href="/tekhnicheskoe-obsluzhivanie-kotla/">Что входит в ТО →</a></div>
</div></section>'''
 )
}
for p in PAGES:
 path=SEO_PAGE_MOVES.get(p['path'],p['path'])
 if p['PUBLIC']!='Y' or p['ACTIVE']!='Y' or p['ID'] in skip or path in written or path=='/kotly_rxdg/' or path in SEO_REDIRECTS:continue
 # Layout fragments and blank templates have no independent public content.
 if p['TITLE'].startswith('Область') or p['TITLE']=='Пустой шаблон':continue
 if p['ID']=='199':write(path,'Блог о пеллетном отоплении — PelletsGrupp',crumbs('Блог')+'<div class="wrap"><div class="page-head"><span class="eyebrow">Полезные материалы</span><h1>Разбираемся в отоплении</h1></div>'+tiles(articles)+'</div>');continue
 if path in CASE_STUDY_PAGES:
  case_title,case_body=CASE_STUDY_PAGES[path]
  write(path,case_title,case_body)
  continue
 seen=set();sections=[]
 for sec in p['sections']:
  if 'form' in sec['code'] or 'menu' in sec['code']:continue
  parts=[]
  for t in sec['titles']:
   tx=plain(t)
   if tx and tx!=p['TITLE'] and tx not in seen:parts.append('<h2>'+e(tx)+'</h2>');seen.add(tx)
  for text in sec['texts']:
   tx=plain(text)
   if tx and tx not in seen:parts.append(rich(text));seen.add(tx)
  if parts:
   for im in sec['images'][:3]:parts.append(f'<img src="{im["src"]}" alt="{e(im["alt"] or p["TITLE"])}" loading="lazy">')
   sections.append('<section>'+''.join(parts)+'</section>')
 seo=p.get('ADDITIONAL_FIELDS',{});title=seo.get('METAMAIN_TITLE') or p['TITLE']+' — PelletsGrupp';desc=seo.get('METAMAIN_DESCRIPTION') or ''
 article_cta=cta()
 if path=='/servisnoe-obsluzhivanie-pelletnykh-kotlov-chto-vkhodit-i-kak-chasto-nuzhno/':
  article_cta='''<section class="section"><div class="wrap"><h2>Запланируем обслуживание вашего котла</h2>
<p>Укажите марку и модель котла, адрес объекта, дату последнего ТО и замечания к работе. Согласуем состав обслуживания и время визита в Екатеринбурге или Свердловской области.</p>
<div class="actions"><a class="btn" href="#zayavka">Оставить заявку на обслуживание →</a>
<a class="btn light" href="/tekhnicheskoe-obsluzhivanie-kotla/">Состав работ по ТО →</a>
<a class="text-link" href="/nashi-raboty/servis-kotlov/">Примеры сервисных работ →</a></div></div></section>'''
 elif path=='/normativnye-trebovaniya-k-ustanovke-pelletnykh-kotlov/':
  article_cta='''<section class="section"><div class="wrap"><h2>Обсудим монтаж для вашей котельной</h2>
<p>Сообщите модель котла, адрес объекта и состояние котельной. Фотографии помещения и схема отопления помогут уточнить состав работ; окончательное решение принимают с учётом проекта и документации оборудования.</p>
<div class="actions"><a class="btn" href="#zayavka">Запросить расчёт монтажа →</a>
<a class="btn light" href="/otoplenie/">Этапы монтажа →</a>
<a class="text-link" href="/nashi-raboty/montazh-kotlov/">Примеры выполненных работ →</a></div></div></section>'''
 elif path=='/pellety-ili-elektricheskoe-otoplenie-polnyj-raschet-zatrat/':
  article_cta='''<section class="section"><div class="wrap"><h2>От расчёта расходов — к выбору отопления</h2>
<p>Начните с предварительной оценки расхода пеллет для вашего дома. Затем сравните характеристики котлов и обсудите оборудование, монтаж и обслуживание со специалистом.</p>
<p class="fine">Расчёт калькулятора ориентировочный. Для окончательного подбора нужны теплопотери здания и условия эксплуатации; цену топлива и действующий тариф на электроэнергию учитывают отдельно.</p>
<div class="actions"><a class="btn" href="/kalkulyator-pellet/">Рассчитать расход пеллет →</a>
<a class="btn light" href="/kotly/">Выбрать котёл →</a>
<a class="text-link" href="#zayavka">Обсудить отопление дома →</a></div></div></section>'''
 body=crumbs(p['TITLE'])+f'<div class="wrap"><div class="page-head"><h1>{e(p["TITLE"])}</h1></div><article class="article">'+''.join(sections)+'</article></div>'+article_cta
 write(path,title,body,desc)
contacts=crumbs('Контакты')+'<div class="wrap"><div class="page-head"><span class="eyebrow">Всегда на связи</span><h1>Контакты PelletsGrupp в Екатеринбурге</h1></div><div class="contact-grid"><div class="tile"><h2>Продажи и консультации</h2><p><a href="tel:+73433455225">+7 (343) 345-52-25</a><br><a href="mailto:office@pelletsgrupp.ru">office@pelletsgrupp.ru</a></p><p>Пн–Пт, 09:00–18:00</p><a class="btn" href="tel:+73433455225">Позвонить: +7 (343) 345-52-25</a></div><div class="tile"><h2>Офис в Екатеринбурге</h2><p>ул. Лукиных, д. 1, оф. 4</p><p>ООО «ПЕЛЛЕТС ГРУПП»<br>ИНН 6678134556<br>ОГРН 1236600075910</p><p class="fine">Перед визитом согласуйте время по телефону.</p></div></div></div>'
contacts+=social_contacts()
write('/kontakty/','Контакты PelletsGrupp — Екатеринбург',contacts,'Телефон, email и адрес PelletsGrupp в Екатеринбурге. Подбор котлов, поставка пеллет, сервис и ремонт.')
for path,(title,text) in LEGAL_PAGES.items():
 write(path,title+' | PelletsGrupp',legal_page(title,text),title+' ООО «ПЕЛЛЕТС ГРУПП».')
# Retain aliases referenced in exported pages, while excluding retired brands from navigation.
aliases={'/kotly-i-gorelki/':'/katalog/','/kotly_rxdg/':'/katalog/','/katalog/katalog/':'/katalog/'}
# Confirmed old search-result URLs; static redirects until an HTTP redirect layer is available.
aliases.update(SEO_REDIRECTS)
aliases.update(SEO_PAGE_MOVES)
assert all(target in written for target in aliases.values())
for p in PAGES:
 if p['path'] not in written and p['path'] not in aliases and p['PUBLIC']=='Y':aliases[p['path']]='/katalog/'
for path,target in aliases.items():
 if path in written:continue
 source_page=next((p for p in PAGES if p['path']==path),None)
 target_title=written.get(target,'Актуальная страница')
 legacy_title=(source_page or {}).get('TITLE') or target_title
 if path in SEO_REDIRECTS:
  # The archived address is a redirect, not a separate indexable document.
  # Keep its visible copy and metadata aligned with the actual destination.
  legacy_title=target_title
 action_label='Перейти на актуальную страницу'
 write(path,legacy_title,crumbs('Обновление адреса')+f'<section class="section"><div class="wrap"><h1>{e(legacy_title)}</h1><p>Эта страница переехала. Актуальная информация доступна по новому адресу.</p><a class="btn" href="{target}">{action_label} →</a></div></section>',f'Страница перенесена. Актуальная информация: {target_title}.')
 alias_file=DIST/path.strip('/')/'index.html'
 alias_html=alias_file.read_text()
 alias_html=alias_html.replace(
  f'<link rel="canonical" href="{e(ORIGIN+path)}">',
  f'<meta name="robots" content="noindex,follow"><link rel="canonical" href="{e(ORIGIN+target)}"><meta http-equiv="refresh" content="0; url={e(target)}">',
  1,
 )
 alias_file.write_text(alias_html)
# Rewrite archived internal URLs only after all final routes are known.
for file in DIST.rglob('*.html'):
 s=file.read_text()
 def fix(m):
  href=m.group(1)
  if href.startswith('/') and not href.startswith('/assets/'):
   parsed=urlparse(esc.unescape(href))
   if parsed.path in SEO_PAGE_MOVES:
    return 'href="'+e(parsed._replace(path=SEO_PAGE_MOVES[parsed.path]).geturl())+'"'
   if parsed.path not in written and not parsed.path.endswith(('.css','.js','.csv','.json')):return 'href="/katalog/"'
  return m.group(0)
 s=re.sub(r'href="([^"]+)"',fix,s)
 file.write_text('\n'.join(line.rstrip() for line in s.splitlines()))
for name in ['site.css','site.js','vulkan.css','comparison.js','comparison.css']:shutil.copy(ROOT/name,DIST/name)
shutil.copytree(ROOT/'assets',DIST/'assets',dirs_exist_ok=True)
(DIST/'downloads').mkdir(exist_ok=True)
import csv
all_rows=export_rows(PRODUCTS,PELLET_TYPES)
headers=['Артикул','Наименование','Бренд','Модель','Комплектация','Единица','Цена сайта, руб.','ID сайта','Страница товара','Источник','Код 1С','GUID 1С']
def write_price_csv(path,rows):
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(headers);w.writerows(list(row.values()) for row in rows)
write_price_csv(DIST/'downloads'/'prajs-pelletsgrupp.csv',all_rows)
start_ids={p['id'] for p in PRODUCTS if p.get('product_type')=='start_spare'}
write_price_csv(DIST/'downloads'/'zapchasti-start-1c.csv',[row for row in all_rows if row['site_id'] in start_ids])
shutil.copytree(ROOT/'downloads',DIST/'downloads',dirs_exist_ok=True)
for verification in ROOT.glob('yandex_*.html'):
 shutil.copy(verification,DIST/verification.name)
(DIST/'robots.txt').write_text('User-agent: *\nDisallow: /\n' if PREVIEW else 'User-agent: *\nAllow: /\nSitemap: '+ORIGIN+'/sitemap.xml\n')
(DIST/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+e(ORIGIN+p)+'</loc></url>' for p in written if p not in aliases and p!=COMPARE_PATH)+'</urlset>')
if not PREVIEW:
 (DIST/'CNAME').write_text('pelletsgrupp.ru\n')
 (DIST/'.nojekyll').write_text('')
(ROOT/'data/routes.json').write_text(json.dumps(written,ensure_ascii=False,indent=2))
write('/404/','Страница не найдена — PelletsGrupp','<section class="section"><div class="wrap"><h1>Страница не найдена</h1><p>Воспользуйтесь каталогом или свяжитесь с нами.</p><a class="btn" href="/katalog/">Открыть каталог</a></div></section>')
shutil.copy(DIST/'404/index.html',DIST/'404.html')
print('Built',len(written),'routes;',len(PRODUCTS),'products; preview noindex:',PREVIEW)
