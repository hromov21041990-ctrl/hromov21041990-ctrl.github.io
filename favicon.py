"""Build browser icons from the leaf mark in the existing company logo."""
import hashlib
from io import BytesIO

from PIL import Image, ImageFilter


def assets(root, dist):
    source = root / 'assets' / 'pelletsgrupp-logo.png'
    version = hashlib.sha256(source.read_bytes() + (root / 'favicon.py').read_bytes()).hexdigest()[:12]
    # The wordmark is too wide for a browser tab; keep the original leaves.
    mark = Image.open(source).convert('RGBA').crop((121, 5, 229, 87))
    # Strengthen the faint outline for 16px tabs without changing its shape.
    alpha = mark.getchannel('A').filter(ImageFilter.MaxFilter(3)).point(lambda a: min(255, round(a * 1.5)))
    mark = Image.new('RGBA', mark.size, '#8aa500')
    mark.putalpha(alpha)
    # Trim unused source padding and fill the tab icon with the leaf mark.
    mark = mark.crop(alpha.point(lambda a: 255 if a > 8 else 0).getbbox())
    icon = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    mark = mark.resize((248, round(mark.height * 248 / mark.width)), Image.Resampling.LANCZOS)
    icon.alpha_composite(mark, ((256 - mark.width) // 2, (256 - mark.height) // 2))
    output = dist / 'assets'
    output.mkdir(exist_ok=True)
    for size, name in ((32, 'favicon-32.png'), (192, 'favicon-192.png'), (180, 'apple-touch-icon.png')):
        icon.resize((size, size), Image.Resampling.LANCZOS).save(output / name)
    ico = BytesIO()
    icon.save(ico, format='ICO', sizes=[(16, 16), (32, 32), (48, 48)])
    (output / 'favicon.ico').write_bytes(ico.getvalue())
    (dist / 'favicon.ico').write_bytes(ico.getvalue())
    return (
        f'<link rel="icon" href="/assets/favicon.ico?v={version}" sizes="any">'
        f'<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png?v={version}">'
        f'<link rel="icon" type="image/png" sizes="192x192" href="/assets/favicon-192.png?v={version}">'
        f'<link rel="apple-touch-icon" sizes="180x180" href="/assets/apple-touch-icon.png?v={version}">'
    )
