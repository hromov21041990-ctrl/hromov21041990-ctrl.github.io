"""Build the portable calculator, including the current comparison catalogue."""
import base64
import json
import mimetypes
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parents[1]))
from boiler_comparison import catalogue
from catalog_identity import prepare_catalog

payload = json.dumps(catalogue(prepare_catalog()[0]), ensure_ascii=False, separators=(',', ':'))
(BASE/'comparison-data.json').write_text(payload)
text = (BASE/'index.html').read_text()
for name in ['calculator.css', 'comparison.css']:
    text = text.replace(f'<link rel="stylesheet" href="{name}">', '<style>'+(BASE/name).read_text()+'</style>')
scripts = []
for name in ['engine.js', 'models.js', 'calculator.js']:
    text = text.replace(f'<script src="{name}" defer></script>', '')
    scripts.append('<script>'+(BASE/name).read_text().replace('</script', '<\\/script')+'</script>')
needle = '<script id="boiler-comparison-script" src="comparison.js" data-catalog="comparison-data.json" data-site="https://pelletsgrupp.ru" defer></script>'
assert needle in text
text = text.replace(needle, '')
scripts.append('<script type="application/json" id="boiler-comparison-data">'+payload.replace('</', '<\\/')+'</script>')
scripts.append('<script id="boiler-comparison-script" data-site="https://pelletsgrupp.ru">'+(BASE/'comparison.js').read_text().replace('</script', '<\\/script')+'</script>')
text = text.replace('</body>', '\n'+'\n'.join(scripts)+'\n</body>')


def embed(match):
    file = BASE/match.group(0)
    return 'data:'+mimetypes.guess_type(file)[0]+';base64,'+base64.b64encode(file.read_bytes()).decode()


# Site-relative comparison images are used on the website, not embedded again.
text = re.sub(r'(?<!/)assets/[\w.-]+\.(?:webp|png|jpe?g|svg)', embed, text)
out = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE/'PelletsGrupp_calculator_preview.html'
out.write_text(text)
print('Portable calculator:', out, out.stat().st_size, 'bytes')
