"""Generates the tileable material textures of the destructible buildings.

Every texture tiles seamlessly (noise is made in the frequency domain, shapes
wrap around the edges). Materials with relief also get a normal map computed
from a height map. Output: game/assets/mat/<name>.png and <name>_n.png.
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'assets', 'mat')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def noise(size, beta=2.0, seed=None):
    """Tileable fractal noise in [0, 1], larger beta = smoother."""
    r = np.random.default_rng(seed) if seed is not None else rng
    white = r.normal(size=(size, size))
    f = np.fft.fftfreq(size)
    fx, fy = np.meshgrid(f, f)
    radius = np.sqrt(fx * fx + fy * fy)
    radius[0, 0] = 1
    spectrum = np.fft.fft2(white) / radius ** (beta / 2)
    spectrum[0, 0] = 0
    n = np.real(np.fft.ifft2(spectrum))
    n -= n.min()
    return n / max(1e-9, n.max())


def blur(a, k=1):
    out = a.copy()
    for _ in range(k):
        out = (out + np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 5
    return out


def save_rgb(arr, name):
    Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), 'RGB').save(os.path.join(OUT, name + '.jpg'), quality=88)


def save_normal(height, name, strength=2.0):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(height)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    save_rgb(n * 0.5 + 0.5, name + '_n')


def colorize(base, value, amount):
    """base: (3,) color in 0..1; value: (H,W) in 0..1 modulating the brightness."""
    return np.clip(np.array(base)[None, None, :] * (1 - amount + 2 * amount * value[..., None]), 0, 1)


def concrete(size=1024):
    n = noise(size, 1.6) * 0.6 + noise(size, 3.0) * 0.4
    pores = (rng.random((size, size)) > 0.996).astype(float)
    pores = blur(pores, 1) * 3
    stains = noise(size, 3.4)
    tex = colorize([0.62, 0.61, 0.58], n, 0.18) * (1 - 0.25 * pores[..., None]) * (0.9 + 0.12 * stains[..., None])
    save_rgb(tex, 'concrete')
    save_normal(n * 0.6 - pores * 0.5, 'concrete', 3.0)


def brick(size=1024, cols=8, rows=24):
    y, x = np.mgrid[0:size, 0:size]
    course = size / rows
    width = size / cols
    row = (y // course).astype(int)
    shift = (row % 2) * width / 2
    bx = ((x + shift) // width).astype(int) % cols
    fx = ((x + shift) % width) / width
    fy = (y % course) / course
    mortar_x, mortar_y = 0.045, 0.14
    is_mortar = (fx < mortar_x) | (fy < mortar_y)
    ids = (row * 31 + bx * 17) % 997
    tone = rng.random(1000)[ids]
    hue = rng.random(1000)[(ids * 7) % 1000]
    base = np.stack([0.55 + 0.12 * tone, 0.24 + 0.08 * tone + 0.04 * hue, 0.18 + 0.05 * tone], -1)
    grain = noise(size, 1.2)
    tex = base * (0.85 + 0.3 * grain[..., None])
    mortar = colorize([0.70, 0.67, 0.62], noise(size, 1.5), 0.15)
    tex = np.where(is_mortar[..., None], mortar, tex)
    edge = np.minimum(np.minimum(fx - mortar_x, 1 - fx) * width, np.minimum(fy - mortar_y, 1 - fy) * course)
    height = np.where(is_mortar, 0.0, np.clip(edge / 4, 0, 1)) + grain * 0.15
    save_rgb(tex, 'brick')
    save_normal(height, 'brick', 2.5)


def stone(size=1024, cols=4, rows=8):
    y, x = np.mgrid[0:size, 0:size]
    course = size / rows
    width = size / cols
    row = (y // course).astype(int)
    shift = (row % 2) * width * 0.5
    bx = ((x + shift) // width).astype(int) % cols
    fx = ((x + shift) % width) / width
    fy = (y % course) / course
    joint = (fx < 0.012) | (fy < 0.025)
    tone = rng.random(1000)[(row * 13 + bx * 7) % 1000]
    grain = noise(size, 1.4) * 0.6 + noise(size, 2.6) * 0.4
    base = np.stack([0.80 + 0.06 * tone, 0.76 + 0.05 * tone, 0.68 + 0.04 * tone], -1)
    tex = base * (0.86 + 0.24 * grain[..., None])
    tex = np.where(joint[..., None], tex * 0.62, tex)
    edge = np.minimum(np.minimum(fx, 1 - fx) * width, np.minimum(fy, 1 - fy) * course)
    height = np.clip(edge / 6, 0, 1) * 0.8 + grain * 0.2
    save_rgb(tex, 'stone')
    save_normal(height, 'stone', 2.0)


def plaster(size=512):
    n = noise(size, 2.2) * 0.7 + noise(size, 1.0) * 0.3
    save_rgb(colorize([0.86, 0.84, 0.80], n, 0.06), 'plaster')
    save_normal(n, 'plaster', 1.2)


def limestone(size=512):
    n = noise(size, 1.8)
    save_rgb(colorize([0.88, 0.85, 0.78], n, 0.08), 'limestone')
    save_normal(n * 0.5, 'limestone', 1.5)


def wood_floor(size=512, planks=4):
    y, x = np.mgrid[0:size, 0:size]
    pw = size / planks
    plank = (x // pw).astype(int)
    seg = ((y + (plank * 0.37 % 1) * size) // (size / 2)).astype(int)
    tone = rng.random(64)[(plank * 5 + seg * 3) % 64]
    grain = noise(size, 1.0)
    streaks = np.sin((x / pw * 9 + noise(size, 2.5) * 6) * np.pi) * 0.5 + 0.5
    base = np.stack([0.52 + 0.1 * tone, 0.34 + 0.07 * tone, 0.20 + 0.05 * tone], -1)
    tex = base * (0.8 + 0.18 * streaks[..., None] + 0.1 * grain[..., None])
    gap = ((x % pw) < 2) | (((y + (plank * 0.37 % 1) * size) % (size / 2)) < 2)
    tex = np.where(gap[..., None], tex * 0.45, tex)
    save_rgb(tex, 'wood_floor')
    save_normal(np.where(gap, 0.0, 1.0) * 0.5 + grain * 0.1, 'wood_floor', 2.0)


def tile_floor(size=512, tiles=4):
    y, x = np.mgrid[0:size, 0:size]
    t = size / tiles
    checker = ((x // t + y // t) % 2).astype(float)
    n = noise(size, 1.6)
    tex = np.where(checker[..., None] > 0, colorize([0.88, 0.87, 0.84], n, 0.05), colorize([0.30, 0.32, 0.34], n, 0.08))
    grout = ((x % t) < 3) | ((y % t) < 3)
    tex = np.where(grout[..., None], 0.55, tex)
    save_rgb(tex, 'tile_floor')
    save_normal(np.where(grout, 0.0, 1.0) + n * 0.05, 'tile_floor', 1.5)


def carpet(size=512):
    n = noise(size, 0.6) * 0.5 + noise(size, 2.0) * 0.5
    save_rgb(colorize([0.33, 0.36, 0.42], n, 0.12), 'carpet')


def ceiling(size=512, panels=2):
    y, x = np.mgrid[0:size, 0:size]
    t = size / panels
    n = noise(size, 1.2)
    tex = colorize([0.90, 0.90, 0.88], n, 0.04)
    grid = ((x % t) < 4) | ((y % t) < 4)
    tex = np.where(grid[..., None], 0.62, tex)
    save_rgb(tex, 'ceiling')


def roof(size=512):
    n = noise(size, 0.5) * 0.6 + noise(size, 2.4) * 0.4
    save_rgb(colorize([0.36, 0.35, 0.34], n, 0.3), 'roof')
    save_normal(n, 'roof', 2.0)


def siding(size=512, boards=10):
    """Horizontal clapboards: each board is thicker at its bottom edge, with a shadow line under it."""
    y, x = np.mgrid[0:size, 0:size]
    bh = size / boards
    t = (y % bh) / bh
    grain = noise(size, 2.6) * 0.6 + noise(size, 1.0) * 0.4
    shade = 0.84 + 0.12 * t
    shadow = np.where(t > 0.93, 0.55, 1.0)
    tex = colorize([0.93, 0.92, 0.89], grain, 0.05) * (shade * shadow)[..., None]
    save_rgb(tex, 'siding')
    save_normal(t * 0.9 + grain * 0.05, 'siding', 2.0)


def shingles(size=512, rows=10, tabs=4):
    """Asphalt shingles: staggered rows of tabs with slots, granular."""
    y, x = np.mgrid[0:size, 0:size]
    rh = size / rows
    row = (y // rh).astype(int)
    tw = size / tabs
    xs = x + (row % 2) * tw / 2
    tab = (xs // tw).astype(int)
    t = (y % rh) / rh
    tone = rng.random(256)[(tab * 7 + row * 13) % 256]
    grains = noise(size, 0.2) * 0.6 + noise(size, 1.8) * 0.4
    base = np.array([0.30, 0.29, 0.29])
    tex = base[None, None, :] * (0.75 + 0.35 * tone[..., None]) * (0.8 + 0.4 * grains[..., None])
    slot = ((xs % tw) < 3) & (t > 0.45)
    edge = t > 0.92
    tex = np.where((slot | edge)[..., None], tex * 0.35, tex)
    save_rgb(tex, 'shingles')
    save_normal((1 - t) * 0.6 - slot * 0.5 + grains * 0.1, 'shingles', 2.0)


def metal(size=256):
    n = noise(size, 2.8)
    brushed = blur(rng.random((size, size)), 1)
    brushed = np.mean([np.roll(brushed, k, 1) for k in range(12)], 0)
    save_rgb(colorize([0.85, 0.85, 0.85], n * 0.5 + brushed * 0.5, 0.06), 'metal')


def wood(size=256):
    y, x = np.mgrid[0:size, 0:size]
    rings = np.sin((x / size * 18 + noise(size, 2.6, 3) * 4) * np.pi) * 0.5 + 0.5
    save_rgb(colorize([0.50, 0.33, 0.20], rings * 0.6 + noise(size, 1.0) * 0.4, 0.18), 'wood')


def fabric(size=256, stripes=6):
    y, x = np.mgrid[0:size, 0:size]
    s = (x // (size / stripes)).astype(int) % 2
    weave = (np.sin(x * 1.3) * np.sin(y * 1.3)) * 0.04 + 0.96
    tex = np.where(s[..., None] > 0, np.array([0.95, 0.93, 0.88]), np.array([1.0, 1.0, 1.0]) * 0.72)
    save_rgb(tex * weave[..., None], 'fabric')


def white(size=16):
    save_rgb(np.ones((size, size, 3)), 'white')


def rubble(size=512):
    """Broken core of concrete and masonry: aggregate in a gray matrix."""
    n = noise(size, 1.4)
    stones = noise(size, 0.4)
    blobs = np.clip((noise(size, 2.2, 11) - 0.55) * 6, 0, 1)
    tex = colorize([0.55, 0.53, 0.50], n, 0.22) * (0.8 + 0.35 * stones[..., None])
    tex = tex * (1 - 0.25 * blobs[..., None]) + np.array([0.48, 0.40, 0.34])[None, None, :] * 0.25 * blobs[..., None]
    save_rgb(tex, 'rubble')
    save_normal(n * 0.7 + stones * 0.5 + blobs * 0.4, 'rubble', 4.0)


FONTS = os.path.join(os.environ.get('GDEVELOP_ASSETS') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE)))), 'GDevelop-assets', 'assets', 'public'),
    'Open Font License') + '/'
# name, font, text color, background color: one row of 1024x128 per sign.
SIGNS = [
    ('GRAND HOTEL', 'Graduate-Regular.ttf', (255, 226, 160), (38, 30, 24)),
    ('BAKERY', 'BerkshireSwash-Regular.ttf', (255, 246, 230), (150, 40, 36)),
    ('CAFE', 'CarterOne-Regular.ttf', (40, 30, 20), (236, 200, 120)),
    ('BOOKS', 'AlfaSlabOne-Regular.ttf', (240, 236, 220), (28, 64, 52)),
    ('PHARMACY', 'Roboto-Bold.ttf', (255, 255, 255), (30, 140, 80)),
    ('DELI & MARKET', 'Graduate-Regular.ttf', (255, 240, 200), (120, 30, 30)),
    ('OFFICES', 'Roboto-Bold.ttf', (235, 240, 245), (40, 48, 60)),
    ('PIZZA', 'Chango-Regular.ttf', (255, 220, 90), (180, 30, 20)),
]


def signs(size=1024):
    from PIL import ImageDraw, ImageFont
    row = size // 8
    img = Image.new('RGB', (size, size), (0, 0, 0))
    d = ImageDraw.Draw(img)
    for k, (label, font, fg, bg) in enumerate(SIGNS):
        y0 = k * row
        d.rectangle([0, y0, size, y0 + row], fill=bg)
        d.rectangle([6, y0 + 6, size - 7, y0 + row - 7], outline=tuple(int(c * 0.75) for c in fg), width=3)
        f = ImageFont.truetype(FONTS + font, 80)
        w = d.textlength(label, font=f)
        if w > size - 80:
            f = ImageFont.truetype(FONTS + font, int(80 * (size - 80) / w))
            w = d.textlength(label, font=f)
        box = d.textbbox((0, 0), label, font=f)
        d.text(((size - w) / 2, y0 + (row - (box[3] - box[1])) / 2 - box[1]), label, font=f, fill=fg)
    img.save(os.path.join(OUT, 'signs.jpg'), quality=92)


def clock(size=512):
    from PIL import ImageDraw
    img = Image.new('RGB', (size, size), (205, 196, 176))
    d = ImageDraw.Draw(img)
    c, r = size / 2, size * 0.46
    d.ellipse([c - r, c - r, c + r, c + r], fill=(60, 52, 40))
    d.ellipse([c - r * 0.93, c - r * 0.93, c + r * 0.93, c + r * 0.93], fill=(244, 238, 222))
    for k in range(60):
        a = k / 60 * np.pi * 2
        long = k % 5 == 0
        r0 = r * (0.74 if long else 0.84)
        d.line([c + np.sin(a) * r0, c - np.cos(a) * r0, c + np.sin(a) * r * 0.88, c - np.cos(a) * r * 0.88],
               fill=(30, 26, 22), width=9 if long else 3)
    for a, length, width in [(np.pi * 2 * 10.2 / 12, 0.5, 16), (np.pi * 2 * 0.37, 0.75, 9)]:
        d.line([c, c, c + np.sin(a) * r * length, c - np.cos(a) * r * length], fill=(20, 18, 16), width=width)
    d.ellipse([c - 14, c - 14, c + 14, c + 14], fill=(20, 18, 16))
    img.save(os.path.join(OUT, 'clock.jpg'), quality=92)


for fn in [rubble, signs, clock, concrete, brick, stone, plaster, limestone, wood_floor, tile_floor, carpet, ceiling, roof, metal, wood, fabric, white, siding, shingles]:
    fn()
print('Wrote', len(os.listdir(OUT)), 'textures to', OUT)
