"""Favicons and link-preview cards for brokestudios.xyz.

python3 design/social/build.py

Renders HTML cards with headless Chrome (real brand fonts), then writes:
  favicon.svg, favicon.ico, assets/icons/*.png, assets/social/*.jpg
"""
import os, re, subprocess, tempfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
FONTS = 'file://' + os.path.join(ROOT, 'assets', 'fonts')
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
os.makedirs(os.path.join(ROOT, 'assets', 'icons'), exist_ok=True)
os.makedirs(os.path.join(ROOT, 'assets', 'social'), exist_ok=True)

svg = open(os.path.join(ROOT, 'assets', 'emblem.svg')).read()
svg = re.sub(r'<\?xml[^?]*\?>|<!--.*?-->', '', svg, flags=re.S).strip()
# One colour: the emblem takes whatever `color` its container sets.
EMBLEM = re.sub(r'(\.st\d)\{fill:#[0-9A-Fa-f]+;\}', r'\1{fill:currentColor;}', svg).replace('id="Layer_1"', 'class="emblem"')

BASE = f"""
@font-face {{ font-family: Gilda; src: url({FONTS}/GildaDisplay-Regular.ttf); }}
@font-face {{ font-family: Ortica; src: url({FONTS}/OrticaLinear-Light.otf); font-weight: 300; }}
@font-face {{ font-family: Ortica; src: url({FONTS}/OrticaLinear-Regular.otf); font-weight: 400; }}
@font-face {{ font-family: Figtree; src: url({FONTS}/Figtree-VariableFont_wght.ttf); font-weight: 100 900; }}
* {{ margin: 0; box-sizing: border-box; }}
html, body {{ background: #050505; color: #f5f5f5; overflow: hidden; }}
"""

def shot(name, w, h, css, body):
    html = f'<!doctype html><meta charset="utf-8"><style>{BASE}{css}</style><body>{body}</body>'
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False) as f:
        f.write(html)
    out = os.path.join(tempfile.gettempdir(), name + '.png')
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars',
                    '--allow-file-access-from-files', '--force-device-scale-factor=1',
                    '--virtual-time-budget=3000', f'--window-size={w},{h}',
                    f'--screenshot={out}', 'file://' + f.name],
                   check=True, capture_output=True)
    os.unlink(f.name)
    return Image.open(out).convert('RGB')

# --- App icon: pink vase on page black, tall emblem centred in a square.
ICON_CSS = """
body { width: 1024px; height: 1024px; display: grid; place-items: center; color: #FF73D7; }
.emblem { height: 940px; width: 513px; }
"""
icon = shot('icon', 1024, 1024, ICON_CSS, EMBLEM)
for size, name in [(180, 'apple-touch-icon.png'), (192, 'icon-192.png'), (512, 'icon-512.png')]:
    icon.resize((size, size), Image.LANCZOS).save(os.path.join(ROOT, 'assets', 'icons', name), optimize=True)
# Tab sizes: crop tight so the vase fills the tile.
tab = icon.crop((40, 40, 984, 984))
tab.resize((32, 32), Image.LANCZOS).save(os.path.join(ROOT, 'assets', 'icons', 'favicon-32.png'), optimize=True)
tab.save(os.path.join(ROOT, 'favicon.ico'), sizes=[(16, 16), (32, 32), (48, 48)])

# Vector favicon: same mark, black rounded tile so it reads on light and dark tabs.
vb = '0 0 300 550'
inner = re.search(r'<svg[^>]*>(.*)</svg>', EMBLEM, re.S).group(1)
inner = re.sub(r'<style.*?</style>', '', inner, flags=re.S)
fav = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-137 -6 574 574">'
       f'<rect x="-137" y="-6" width="574" height="574" rx="100" fill="#050505"/>'
       f'<g fill="#FF73D7">{inner}</g></svg>')
open(os.path.join(ROOT, 'favicon.svg'), 'w').write(fav)

# --- Link preview, site-wide: emblem left, wordmark lockup right, noir metadata strip.
CARD_CSS = """
body { width: 1200px; height: 630px; position: relative; }
.strip { position: absolute; z-index: 2; background: #050505; top: 0; left: 0; right: 0; height: 44px; border-bottom: 1px solid rgba(245,245,245,.14);
  display: flex; align-items: center; justify-content: space-between; padding: 0 56px;
  font: 500 13px/1 Figtree; letter-spacing: .22em; text-transform: uppercase; color: rgba(245,245,245,.55); }
.strip b { color: #FF73D7; font-weight: 500; }
.mark { position: absolute; left: 120px; top: 92px; color: #FF73D7; }
.mark .emblem { height: 480px; width: 262px; display: block; }
.lock { position: absolute; left: 470px; top: 0; bottom: 0; display: flex; flex-direction: column; justify-content: center; padding-top: 30px; }
.word { font: 400 176px/.9 Gilda; letter-spacing: .04em; color: #f5f5f5; }
.place { font: 300 46px/1 Ortica; letter-spacing: .02em; color: #BFC2C5; margin-top: 22px; }
.rule { width: 64px; height: 2px; background: #CE0505; margin: 40px 0 22px; }
.line { font: 400 18px/1.5 Figtree; letter-spacing: .18em; text-transform: uppercase; color: rgba(245,245,245,.6); }
"""
CARD = f"""
<div class="strip"><span>Jordan Hill · <b>Noir Issue</b></span><span>Marrickville, Australia</span></div>
<div class="mark">{EMBLEM}</div>
<div class="lock"><div class="word">BROKE</div><div class="place">Marrickville</div>
<div class="rule"></div><div class="line">Authenticity in Objects<br>Romance in Craftsmanship</div></div>
"""
shot('og', 1200, 630, CARD_CSS, CARD).save(os.path.join(ROOT, 'assets', 'social', 'og-broke.jpg'), quality=88, optimize=True, progressive=True)

# --- Link preview, Edition 01: the open onyx lighter on the same black.
LIGHTER = 'file://' + os.path.join(ROOT, 'assets', 'ed01', 'onyx-03-open.jpg')
ED_CSS = CARD_CSS + """
.shot { position: absolute; right: 30px; top: 44px; width: 586px; height: 586px; }
.lock { left: 80px; padding-top: 20px; }
.kicker { font: 500 15px/1 Figtree; letter-spacing: .26em; text-transform: uppercase; color: #FF73D7; margin-bottom: 26px; }
.title { font: 400 104px/.95 Gilda; color: #f5f5f5; }
.title i { font-style: italic; }
.meta { font: 400 18px/1.5 Figtree; letter-spacing: .18em; text-transform: uppercase; color: rgba(245,245,245,.6); }
"""
ED = f"""
<div class="strip"><span>BROKE · <b>Edition 01</b></span><span>Marrickville, Australia</span></div>
<img class="shot" src="{LIGHTER}">
<div class="lock"><div class="kicker">Edition 01 — Object</div><div class="title">The Lighter</div>
<div class="rule"></div><div class="meta">Pre-order · 50 per finish<br>Brass · Onyx · Steel</div></div>
"""
shot('og-ed01', 1200, 630, ED_CSS, ED).save(os.path.join(ROOT, 'assets', 'social', 'og-ed01.jpg'), quality=88, optimize=True, progressive=True)
print('done')
