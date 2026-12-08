"""Company social links supplied by PelletsGrupp on 2026-12-08."""
from html import escape

SOCIALS = (
    ('vk', 'ВКонтакте', 'https://vk.ru/pelletsgrupp'),
    ('instagram', 'Instagram', 'https://www.instagram.com/pelletsgrupp/'),
    ('telegram', 'Telegram', 'https://t.me/PelletsGrupp'),
    ('max', 'MAX', 'https://max.ru/channel_pelletsgrupp'),
)

ICONS = {
    'vk': '<path d="M21.547 7.239c.152-.477 0-.826-.684-.826H18.6c-.576 0-.84.303-.992.636 0 0-1.153 2.814-2.785 4.64-.527.527-.77.696-1.058.696-.152 0-.353-.169-.353-.646V7.23c0-.576-.168-.84-.646-.84H9.21c-.358 0-.576.267-.576.518 0 .546.817.672.902 2.208v3.331c0 .73-.134.863-.422.863-.77 0-2.639-2.828-3.75-6.065-.223-.63-.443-.885-1.022-.885H2.08c-.649 0-.778.303-.778.636 0 .602.77 3.584 3.584 7.528 1.876 2.694 4.519 4.155 6.926 4.155 1.443 0 1.622-.324 1.622-.882v-2.037c0-.649.137-.778.594-.778.338 0 .913.169 2.263 1.468 1.544 1.544 1.8 2.236 2.668 2.236h2.263c.646 0 .97-.324.784-.965-.204-.638-.938-1.564-1.912-2.66-.53-.627-1.326-1.299-1.564-1.637-.338-.433-.239-.627 0-1.009 0 0 2.762-3.9 3.049-5.22Z"/>',
    'instagram': '<g fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/></g><circle cx="17.5" cy="6.5" r="1.1"/>',
    'telegram': '<path d="m21.3 3.1-18.5 7.1c-.9.35-.9.9-.18 1.1l4.75 1.48 1.8 5.65c.22.62.42.85.8.85.3 0 .5-.15.8-.45l2.3-2.2 4.8 3.55c.9.5 1.55.25 1.8-.83l3.15-14.9c.33-1.31-.5-1.9-1.52-1.44Z"/><path d="m7.4 12.8 11.5-7.1-8.5 8.7-.3 3.7" fill="none" stroke="white" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>',
    # Monochrome symbol from https://st.max.ru/brandbook/max-full-dark.zip (75×75 mark).
    'max': '<path d="M38.0679 0.196289C58.7196 0.196289 74.9143 16.9481 74.9143 37.6106C74.9143 58.2731 58.2054 74.6177 38.2661 74.6177C31.1893 74.6177 27.7607 73.6213 22.2375 69.7106C21.8571 69.4427 21.3375 69.5124 21.0161 69.8552C16.7679 74.3874 5.8875 77.5695 5.38929 71.382C5.38929 60.5927 0 53.5856 0 37.407C0 16.1659 17.4161 0.196289 38.0679 0.196289ZM38.6464 18.6088C28.8482 18.0945 21.1982 24.8981 19.5107 35.5374C18.1125 44.3499 20.5875 55.0909 22.7089 55.632C23.6089 55.8624 25.7679 54.207 27.3429 52.7231C27.6375 52.4445 28.0875 52.3963 28.4304 52.6106C30.8839 54.1106 33.6589 55.2356 36.7179 55.3963C46.7786 55.9213 55.6929 48.0463 56.2232 37.9856C56.7482 27.9249 48.7071 19.1284 38.6464 18.6034V18.6088Z"/>',
}


def links():
    items = []
    for key, name, url in SOCIALS:
        view_box = '0 0 75 75' if key == 'max' else '0 0 24 24'
        icon = f'<svg viewBox="{view_box}" width="26" height="26" fill="currentColor" aria-hidden="true" focusable="false">{ICONS[key]}</svg>'
        items.append(f'<li><a class="social-link" data-social="{key}" href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" aria-label="PelletsGrupp — {name}, откроется в новой вкладке"><span class="social-icon">{icon}</span><span>{name}</span></a></li>')
    return '<ul class="social-list">' + ''.join(items) + '</ul>'


def footer_block():
    return '<div class="social-block"><p class="social-heading">Мы в соцсетях</p>' + links() + '</div>'


def contact_section():
    return ('<section class="section social-contact"><div class="wrap"><div class="social-contact-card">'
            '<div><span class="eyebrow">PelletsGrupp онлайн</span><h2>Наши сообщества</h2>'
            '<p>Новости компании, наши работы и советы по пеллетному отоплению.</p></div>'
            + links() + '</div></div></section>')
