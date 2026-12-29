"""Draws the iPhone launch screens into public/.  python3 tools/make_splash.py [path to Red Hat Display 900 woff2]

iOS ignores the manifest here and needs one image per exact screen size. For a new size, add it below,
run this, then rebuild: build.js writes the matching <link> tags. Needs playwright and pillow.
"""
import base64, os, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

SIZES = [  # width, height, pixel ratio (portrait)
    (320, 568, 2),  # SE 1st gen
    (375, 667, 2),  # SE 2nd and 3rd gen, 6 to 8
    (414, 736, 3),  # 6 Plus to 8 Plus
    (375, 812, 3),  # X, XS, 11 Pro, 12 mini, 13 mini
    (414, 896, 2),  # XR, 11
    (414, 896, 3),  # XS Max, 11 Pro Max
    (390, 844, 3),  # 12, 13, 14, 12 Pro, 13 Pro, 16e
    (428, 926, 3),  # 12 Pro Max, 13 Pro Max, 14 Plus
    (393, 852, 3),  # 14 Pro, 15, 15 Pro, 16
    (430, 932, 3),  # 14 Pro Max, 15 Plus, 15 Pro Max, 16 Plus
    (402, 874, 3),  # 16 Pro, 17, 17 Pro, 18 Pro
    (420, 912, 3),  # Air
    (440, 956, 3),  # 16 Pro Max, 17 Pro Max, 18 Pro Max
]
PUBLIC = Path(__file__).resolve().parent.parent / 'public'
b64 = lambda p: base64.b64encode(Path(p).read_bytes()).decode()
face = f"@font-face{{font-family:D;src:url(data:font/woff2;base64,{b64(sys.argv[1])})}}" if len(sys.argv) > 1 else ''
# The icon's square ground is the page colour, so only the globe shows.
html = f"""<style>{face}*{{margin:0}}body{{height:100vh;background:#062a2f;display:grid;place-content:center;justify-items:center}}
img{{width:46vw}}h1{{font:900 8vw/1 D,"Red Hat Display",sans-serif;letter-spacing:-.02em;color:#eef6ee}}</style>
<img src="data:image/png;base64,{b64(PUBLIC / 'icon-512.png')}"><h1>Globe Radio</h1>"""

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROME'), args=['--no-sandbox'])
    for w, h, r in SIZES:
        page = browser.new_page(viewport={'width': w, 'height': h}, device_scale_factor=r)
        page.set_content(html)
        page.evaluate('document.fonts.ready')
        out = PUBLIC / f'splash-{w}-{h}-{r}.png'
        page.screenshot(path=out)
        Image.open(out).convert('RGB').quantize(128).save(out, optimize=True)
        page.close()
    browser.close()
