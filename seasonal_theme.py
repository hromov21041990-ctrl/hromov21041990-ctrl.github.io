"""Optional New Year presentation. Enable with NEW_YEAR_THEME=1 at build time."""
import hashlib
import os
import shutil

SNOWFLAKE = '<svg viewBox="0 0 32 32" fill="none" aria-hidden="true"><path d="M16 3v26M4.74 9.5l22.52 13M4.74 22.5l22.52-13M12 5l4 4 4-4M12 27l4-4 4 4M5 14l5-1-1-5M23 24l-1-5 5-1M5 18l5 1-1 5M23 8l-1 5 5 1" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def assets(root, dist):
    if os.environ.get('NEW_YEAR_THEME', '1') != '1':
        return ''
    css = root / 'new-year.css'
    version = hashlib.sha256(css.read_bytes()).hexdigest()[:12]
    shutil.copy(css, dist / css.name)
    return f'<link rel="stylesheet" href="/new-year.css?v={version}">'


def greeting():
    return f'''<aside class="ny-greeting" aria-label="Новогоднее поздравление">
      <div class="wrap ny-greeting__inner"><span class="ny-greeting__icon">{SNOWFLAKE}</span>
      <span>С наступающим Новым годом!</span><strong>Тепла и уюта в 2027 году</strong></div>
    </aside>'''


def decorate_home(body):
    body = body.replace('<section class="hero">', '<section class="hero ny-home">', 1)
    body = body.replace('<div class="eyebrow">PelletsGrupp · пеллетное отопление</div>',
        f'<div class="ny-kicker">{SNOWFLAKE}<span>Новый год — с теплом дома</span></div>', 1)
    return body


def footer_greeting():
    return f'<div class="ny-footer-note">{SNOWFLAKE}<span>Пусть дома всегда будет тепло.<small>С Новым 2027 годом! Команда PelletsGrupp</small></span></div>'
