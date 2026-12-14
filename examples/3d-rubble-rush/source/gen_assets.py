"""Generates the original textures and UI images of Rubble Rush."""
import os, random
import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'gen')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)
S = 256

def save(img, name):
    img.save(os.path.join(OUT, name))

def add_noise(img, amp=10):
    a = np.asarray(img).astype(np.float32)
    n = rng.normal(0, amp, a.shape[:2])[..., None]
    a[..., :3] = np.clip(a[..., :3] + n, 0, 255)
    return Image.fromarray(a.astype(np.uint8), img.mode)

def concrete(base=(165, 162, 155), cracks=True):
    img = Image.new('RGB', (S, S), base)
    a = np.asarray(img).astype(np.float32)
    small = rng.normal(0, 1, (16, 16))
    big = np.asarray(Image.fromarray(((small + 3) * 40).astype(np.uint8)).resize((S, S), Image.BICUBIC)).astype(np.float32) - 120
    a += (big * 0.25)[..., None] + rng.normal(0, 8, (S, S))[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if cracks:
        d = ImageDraw.Draw(img)
        for _ in range(5):
            x, y = random.randint(0, S), random.randint(0, S)
            for _ in range(14):
                nx, ny = x + random.randint(-18, 18), y + random.randint(-18, 18)
                d.line([x, y, nx, ny], fill=tuple(int(c * 0.55) for c in base), width=2)
                x, y = nx, ny
    return img

def asphalt():
    img = Image.new('RGB', (S, S), (72, 74, 78))
    a = np.asarray(img).astype(np.float32) + rng.normal(0, 9, (S, S))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def sidewalk():
    img = Image.new('RGB', (S, S), (182, 178, 170))
    img = add_noise(img, 7)
    d = ImageDraw.Draw(img)
    for i in range(0, S, 64):
        d.line([i, 0, i, S], fill=(140, 136, 130), width=3)
        d.line([0, i, S, i], fill=(140, 136, 130), width=3)
    return img

def road_dashes():
    # One period of the center line: a 120 px dash and a 100 px gap of asphalt, tiled along the road.
    img = asphalt().crop((0, 0, 220, 10))
    ImageDraw.Draw(img).rectangle([0, 0, 119, 9], fill=(236, 236, 228))
    return add_noise(img, 6)

def crosswalk():
    img = asphalt()
    d = ImageDraw.Draw(img)
    for x in range(8, S, 64):
        d.rectangle([x, 0, x + 34, S], fill=(232, 232, 226))
    return add_noise(img, 4)

def plain(color, size=16):
    return Image.new('RGB', (size, size), color)

# ---------- UI ----------
def rounded_panel(w, h, r, fill, outline=None, width=0):
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], r, fill=fill, outline=outline, width=width)
    return img

def icon_rocket(color=(255, 255, 255, 255)):
    img = Image.new('RGBA', (128, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rectangle([14, 26, 92, 38], fill=color)        # tube
    d.polygon([(92, 22), (116, 32), (92, 42)], fill=color)  # warhead
    d.polygon([(14, 26), (4, 16), (24, 26)], fill=color)
    d.polygon([(14, 38), (4, 48), (24, 38)], fill=color)
    d.rectangle([44, 38, 52, 52], fill=color)           # grip
    return img

def icon_laser(color=(255, 255, 255, 255)):
    img = Image.new('RGBA', (128, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([10, 22, 78, 42], 6, fill=color)
    d.rectangle([78, 28, 96, 36], fill=color)
    for i, x in enumerate(range(100, 126, 8)):
        d.line([x, 32 - 6 + i, x + 5, 32 - 6 + i], fill=color, width=2)
        d.line([x, 32 + 6 - i, x + 5, 32 + 6 - i], fill=color, width=2)
    d.line([96, 32, 126, 32], fill=color, width=3)
    d.rectangle([30, 42, 40, 56], fill=color)
    return img

def icon_charge(color=(255, 255, 255, 255)):
    img = Image.new('RGBA', (128, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for i in range(3):
        d.rounded_rectangle([34 + i * 20, 18, 48 + i * 20, 54], 4, fill=color)
    d.rectangle([30, 30, 96, 36], fill=(0, 0, 0, 0))
    d.rectangle([30, 30, 96, 33], fill=color)
    d.line([90, 18, 104, 6], fill=color, width=3)
    d.ellipse([100, 2, 110, 12], fill=(255, 200, 60, 255))
    return img

def icon_cannon(color=(255, 255, 255, 255)):
    img = Image.new('RGBA', (128, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([14, 20, 70, 42], 5, fill=color)       # body
    d.rectangle([70, 25, 112, 37], fill=color)                 # barrel
    d.rectangle([108, 21, 120, 41], fill=color)                # muzzle
    d.rectangle([28, 42, 40, 56], fill=color)                  # grip
    d.rectangle([30, 14, 54, 20], fill=color)                  # sight
    return img

# ---------- touch controls (drawn 4x larger, then reduced: smooth edges) ----------
def _smooth(draw, size):
    big = Image.new('RGBA', (size * 4, size * 4), (0, 0, 0, 0))
    draw(ImageDraw.Draw(big), 4)
    return big.resize((size, size), Image.LANCZOS)

def round_button(fill, outline, size=160, width=5):
    return _smooth(lambda d, k: d.ellipse([k * width / 2, k * width / 2, k * (size - width / 2), k * (size - width / 2)],
                                          fill=fill, outline=outline, width=k * width), size)

def with_icon(base, icon):
    img = base.copy()
    img.alpha_composite(icon, ((img.width - icon.width) // 2, (img.height - icon.height) // 2))
    return img

def icon_jump(size=72, color=(255, 255, 255, 255)):
    def draw(d, k):
        d.polygon([(k * 36, k * 8), (k * 66, k * 40), (k * 48, k * 40), (k * 48, k * 64), (k * 24, k * 64),
                   (k * 24, k * 40), (k * 6, k * 40)], fill=color)
    return _smooth(draw, size)

def icon_detonate(size=80, color=(255, 255, 255, 255)):
    import math
    def draw(d, k):
        points = []
        for i in range(20):
            r = 36 if i % 2 == 0 else 17
            a = i / 20 * math.tau - math.pi / 2
            points.append((k * (40 + r * math.cos(a)), k * (40 + r * math.sin(a))))
        d.polygon(points, fill=(255, 200, 60, 255))
        d.ellipse([k * 27, k * 27, k * 53, k * 53], fill=color)
    return _smooth(draw, size)

def pause_button(size=96):
    def draw(d, k):
        d.rounded_rectangle([0, 0, k * size - 1, k * size - 1], k * 18, fill=(14, 16, 22, 215),
                            outline=(255, 255, 255, 120), width=k * 3)
        d.rounded_rectangle([k * 32, k * 26, k * 43, k * 70], k * 3, fill=(255, 255, 255, 255))
        d.rounded_rectangle([k * 53, k * 26, k * 64, k * 70], k * 3, fill=(255, 255, 255, 255))
    return _smooth(draw, size)

def touch_controls():
    idle = round_button((14, 16, 22, 170), (255, 255, 255, 150))
    pressed = round_button((232, 76, 36, 235), (255, 255, 255, 210))
    save(idle, 'touch_button.png')
    save(pressed, 'touch_button_pressed.png')
    save(with_icon(round_button((14, 16, 22, 170), (255, 255, 255, 150), 112, 4), icon_jump()), 'touch_jump.png')
    save(with_icon(round_button((14, 16, 22, 170), (255, 255, 255, 150), 112, 4), icon_detonate()), 'touch_detonate.png')
    save(pause_button(), 'touch_pause.png')

if __name__ == '__main__':
    random.seed(3)
    save(concrete(), 'concrete.png')
    save(asphalt(), 'asphalt.png')
    save(sidewalk(), 'sidewalk.png')
    save(road_dashes(), 'road_dashes.png')
    save(crosswalk(), 'crosswalk.png')
    save(plain((40, 40, 44)), 'dark.png')
    save(plain((255, 255, 255)), 'white.png')
    save(rounded_panel(96, 96, 14, (14, 16, 22, 215)), 'ui_panel.png')
    save(rounded_panel(96, 96, 14, (232, 76, 36, 240)), 'ui_panel_active.png')
    save(rounded_panel(96, 96, 14, (14, 16, 22, 215), outline=(232, 76, 36, 255), width=4), 'ui_panel_accent.png')
    save(rounded_panel(32, 32, 6, (255, 255, 255, 40), outline=(255, 255, 255, 160), width=2), 'ui_key.png')
    save(rounded_panel(16, 16, 4, (255, 255, 255, 255)), 'ui_bar.png')
    save(Image.new('RGBA', (16, 16), (12, 14, 20, 150)), 'ui_dim.png')
    save(icon_rocket(), 'icon_rocket.png')
    save(icon_laser(), 'icon_laser.png')
    save(icon_charge(), 'icon_charge.png')
    save(icon_cannon(), 'icon_cannon.png')
    touch_controls()
    print(sorted(os.listdir(OUT)))
