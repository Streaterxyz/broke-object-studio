"""Lay transparent passes on the soft grey seamless used across the BROKE catalogue.

python3 design/lighter/product/composite.py  ->  product/final/*.jpg (1620 square)
"""
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
PASSES = os.path.join(HERE, 'passes')
FINAL = os.path.join(HERE, 'final')
os.makedirs(FINAL, exist_ok=True)
N = 1620

def backdrop():
    top, bottom = (238, 238, 239), (196, 196, 198)
    g = Image.new('RGB', (1, N))
    for y in range(N):
        t = (y / (N - 1)) ** 1.35
        g.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    bg = g.resize((N, N))
    glow = Image.new('L', (N, N), 0)
    ImageDraw.Draw(glow).ellipse((N * .12, N * .05, N * .88, N * .78), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(N * .14))
    lift = Image.new('RGB', (N, N), (246, 246, 247))
    return Image.composite(lift, bg, glow.point(lambda v: v * .55))

def feather_floor(layer):
    """The shadow pass is pure floor shadow; fade it in from the horizon so the floor has no hard edge."""
    r, g, b, a = layer.split()
    rows = [sum(a.crop((0, y, N, y + 1)).get_flattened_data()) / N for y in range(N)]
    horizon = next((y for y, v in enumerate(rows) if v > .4), N)
    ramp = Image.new('L', (1, N))
    span = N * .30
    for y in range(N):
        t = min(1, max(0, (y - horizon) / span))
        ramp.putpixel((0, y), round(255 * t * t * (3 - 2 * t)))
    a = ImageChops.multiply(a, ramp.resize((N, N)))
    return Image.merge('RGBA', (r, g, b, a))

base = backdrop()
for f in sorted(os.listdir(PASSES)):
    if not f.endswith('.png') or f.endswith('.shadow.png'):
        continue
    out = base.copy()
    shadow_path = os.path.join(PASSES, f.replace('.png', '.shadow.png'))
    if os.path.exists(shadow_path):
        shadow = feather_floor(Image.open(shadow_path).convert('RGBA'))
        out.paste(shadow, (0, 0), shadow)
    layer = Image.open(os.path.join(PASSES, f)).convert('RGBA')
    out.paste(layer, (0, 0), layer)
    out.save(os.path.join(FINAL, f.replace('.png', '.jpg')), quality=92, optimize=True, progressive=True)
    print('composited', f)
