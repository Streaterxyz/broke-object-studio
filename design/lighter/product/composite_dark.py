"""Lay the transparent passes on a near-black stage for the home page Edition 01 band.

python3 design/lighter/product/composite_dark.py  ->  assets/ed01/<finish>-<shot>.jpg

Edges fade to the site background (#050505) so the image sits on the page with no visible frame.
"""
import os
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
PASSES = os.path.join(HERE, 'passes')
OUT = os.path.join(HERE, '..', '..', '..', 'assets', 'ed01')
os.makedirs(OUT, exist_ok=True)
N = 1620
SIZE = 1200
EDGE = (5, 5, 5)
LIFT = (46, 46, 48)

def backdrop():
    bg = Image.new('RGB', (N, N), EDGE)
    glow = Image.new('L', (N, N), 0)
    ImageDraw.Draw(glow).ellipse((N * .16, N * .10, N * .84, N * .86), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(N * .16))
    return Image.composite(Image.new('RGB', (N, N), LIFT), bg, glow)

def floor_shadow(path):
    """Keep only the darkest contact shadow; on a black stage the soft falloff reads as haze."""
    s = Image.open(path).convert('RGBA')
    a = s.getchannel('A').point(lambda v: 0 if v < 70 else min(255, (v - 70) * 2))
    black = Image.new('RGBA', (N, N), (0, 0, 0, 255))
    black.putalpha(a.filter(ImageFilter.GaussianBlur(6)))
    return black

base = backdrop()
for finish in ('brass', 'onyx', 'steel'):
    for shot in ('03-closed', '03-open'):
        name = f'{finish}-{shot}'
        out = base.copy()
        sp = os.path.join(PASSES, name + '.shadow.png')
        if os.path.exists(sp):
            sh = floor_shadow(sp)
            out.paste(sh, (0, 0), sh)
        layer = Image.open(os.path.join(PASSES, name + '.png')).convert('RGBA')
        out.paste(layer, (0, 0), layer)
        out = out.resize((SIZE, SIZE), Image.LANCZOS)
        out.save(os.path.join(OUT, name + '.jpg'), quality=86, optimize=True, progressive=True)
        print('wrote', name)
