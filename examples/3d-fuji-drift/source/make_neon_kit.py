# The kit of Neon Bay: each building, lamp or sign is a small model that can be moved in the scene editor. Run by make_neon.py.
# In these models, X goes to the street, Y goes along it, and Z goes up. The origin is on the ground, in the middle.
# Their pictures already have their light: they are drawn as they are ("unlit"), which is also the fastest for phones.

FACADES = os.environ.get('FACADES', os.path.join(HERE, 'facades'))  # Made by render_neon_facades.py.
kit_lights = {}  # The lights of each model, reflected by the wet ground.
kit_sizes = {}


def night(name, dark, windows, threshold=0.42, hue=(0.5, 0.56, 0.8)):
    """A facade of ambientCG at night: its walls are darkened, and its lighted windows are kept."""
    picture = np.asarray(Image.open(os.path.join(STORE, '3D Cubes', 'AmbientCG', 'ambientcg-facade-%s-color.jpg' % name)).convert('RGB')).astype(float) / 255
    bright = picture.max(-1)
    colored = (picture.max(-1) - picture.min(-1)) / np.maximum(bright, 0.05)
    lit = smoothstep(bright, threshold, threshold + 0.2)
    if name == '017':  # Its concrete is as bright as its windows, but grey.
        lit = smoothstep(colored, 0.12, 0.3) * smoothstep(bright, 0.12, 0.3)
    lit = blur(lit, 0.6)[..., None]
    if name[:3] in ('018', '019', '020'):  # 6 windows by 6: some rooms are dark, others only have a small lamp.
        rooms = np.random.default_rng(int(name[:3])).choice([0.06, 0.18, 0.4, 0.75, 1], (6, 6), p=[0.3, 0.2, 0.2, 0.18, 0.12])
        cells = (np.indices(bright.shape) + 0.5) / (bright.shape[0] / 6)
        rows, columns = np.floor(cells[0]).astype(int) % 6, np.floor(cells[1] + (0 if name[:3] == '019' else 0.35)).astype(int) % 6
        picture = picture * np.where(lit > 0.3, rooms[rows, columns][..., None], 1)
    result = picture * np.array(hue) * dark * (1 - lit) + picture ** 1.15 * windows * lit
    return Image.fromarray((result.clip(0, 1) * 255).astype('u1'))


class Kit(Model):
    """A model with one picture and one material: it's drawn in one draw call. Without a picture, faces have their color."""

    def __init__(self, name, picture=None, white=(0.5, 0.5)):
        super().__init__()
        self.name, self.picture, self.white, self.lights = name, picture, white, []

    def plain(self, x, y, z, along, across, tall, color, angle=0, **options):
        """A box of one color, darker at its base."""
        u, v = self.white
        self.box('look', x, y, z, along, across, tall, angle, color, uv=lambda *_: (u, v, u, v), tops=False, **options)
        c, s = math.cos(angle), math.sin(angle)
        to = lambda a, b, h: (x + a * c - b * s, y + a * s + b * c, z + h)
        a, b = along / 2, across / 2
        for h, order in ((tall, 1), (0, -1)):
            self.face('look', [to(-a, -b, h), to(-a, b, h), to(a, b, h), to(a, -b, h)][::order], (u, v, u, v), np.array(color, float) * (0.8 if h else 0.45))

    def tube(self, start, end, thick, hue, strength=1.9):
        """A tube of light. Colors over 1 glow with the bloom effect."""
        start, end = np.array(start, float), np.array(end, float)
        way = (end - start) / max(np.linalg.norm(end - start), 1e-6)
        first = np.cross(way, (0, 0, 1) if abs(way[2]) < 0.9 else (1, 0, 0))
        first = first / np.linalg.norm(first) * thick / 2
        second = np.cross(way, first)
        u, v = self.white
        color = linear(hue) * strength
        corners = [start - first, start + second, start + first, start - second]
        for index in range(4):
            a, b = corners[index], corners[(index + 1) % 4]
            self.face('look', [a, b, b + end - start, a + end - start], (u, v, u, v), color)

    def panel(self, center, width, tall, turn, area, strength=1.0):
        """A flat picture facing `turn` (radians), standing on `center`."""
        x, y, z = center
        c, s = math.cos(turn), math.sin(turn)
        ax, ay = -s * width / 2, c * width / 2
        self.face('look', [(x + ax, y + ay, z), (x - ax, y - ay, z), (x - ax, y - ay, z + tall), (x + ax, y + ay, z + tall)], area, (strength,) * 3)

    def light(self, x, y, z, hue, strength, width, tall, glow=0):
        self.lights.append((x, y, z, hue, strength, width, tall, glow))

    def export(self, quality=84):
        kit_lights[self.name] = '\n'.join('%d;%d;%d;%02x%02x%02x;%.2f;%d;%d;%d' % (
            round(x * PIXELS), round(y * PIXELS), round(z * PIXELS), *[int(min(255, v)) for v in hue], strength, max(4, round(width * PIXELS)), max(4, round(tall * PIXELS)), round(glow * PIXELS))
            for x, y, z, hue, strength, width, tall, glow in self.lights)
        points = np.concatenate(self.parts['look'][0])
        kit_sizes[self.name] = [float(v) for v in (points.max(0) - points.min(0))]
        look = {'unlit': True, 'double': False}
        if self.picture:
            look['image'] = encoded(self.picture, quality)
        self.save('bay-' + self.name, {'look': look})


def linear(hue):
    """Colors of faces are linear, unlike the ones of pictures."""
    return (np.array(hue, float) / 255) ** 2.2


# ---------------------------------------------------------------- signs
JAPANESE = os.path.join(STORE, 'Open Font License', 'Japanese')
letters = lambda name, size: ImageFont.truetype(os.path.join(JAPANESE, name + '.ttf'), size)
BOARDS = [((250, 248, 240), (190, 20, 24)), ((206, 22, 26), (255, 250, 240)), ((255, 212, 30), (24, 22, 30)), ((18, 70, 170), (255, 255, 255)), ((24, 128, 78), (255, 255, 250)),
          ((250, 250, 250), (20, 50, 130)), ((24, 22, 28), (255, 196, 90)), ((232, 92, 20), (255, 252, 240)), ((120, 40, 150), (255, 240, 255)), ((250, 160, 190), (120, 20, 60))]


def light_box(width, tall, text, board, font_name='NotoSansJP-Black', vertical=False, seed=0):
    """A lighted plastic sign, as there are everywhere in Tokyo: brighter near its tubes, a bit dirty, with a dark frame."""
    back, ink = BOARDS[board % len(BOARDS)]
    scale = 2
    picture = Image.new('RGB', (width * scale, tall * scale), back)
    draw = ImageDraw.Draw(picture)
    if vertical:
        step = (tall - 14) * scale / len(text)
        size = int(min(width * scale * 0.78, step * 0.98))
        for order, letter in enumerate(text):
            middle = 7 * scale + step * (order + 0.5)
            if letter in 'ー〜':
                draw.line((width * scale / 2, middle - size * 0.34, width * scale / 2, middle + size * 0.34), fill=ink, width=max(6, size // 9))
            else:
                draw.text((width * scale / 2, middle), letter, font=letters(font_name, size), fill=ink, anchor='mm')
    else:
        size = int(tall * scale * 0.72)
        while letters(font_name, size).getlength(text) > width * scale * 0.88:
            size -= 2
        draw.text((width * scale / 2, tall * scale * 0.48), text, font=letters(font_name, size), fill=ink, anchor='mm')
    picture = np.asarray(picture.resize((width, tall), Image.LANCZOS)).astype(float)
    seeds = np.random.default_rng(seed)
    rows, columns = np.mgrid[0:tall, 0:width]
    tubes = 0.86 + 0.14 * np.cos((columns / width - 0.5) * 2 * np.pi * (1 if vertical else 3)) * np.cos((rows / tall - 0.5) * np.pi)
    dirt = 1 - 0.12 * smoothstep(blur(seeds.standard_normal((tall, width)), (12, 3)) * 12, 0.3, 1.6)
    edge = np.minimum(np.minimum(rows, tall - 1 - rows), np.minimum(columns, width - 1 - columns))
    picture *= (tubes * dirt * (0.72 + 0.28 * smoothstep(edge, 2, 12)))[..., None]
    picture[edge < 2] = (26, 26, 30)
    return Image.fromarray(picture.clip(0, 255).astype('u1'))


TENANTS = ['3F 歯科', 'BAR 雨', '美容室', 'カラオケ', '占い', '焼肉', '英会話', '整体', '麻雀', 'まんが喫茶', 'ダンス', 'ネイル', '居酒屋 月', '囲碁', '5F クリニック', '餃子', '写真館', 'JAZZ', '質屋', '時計修理']


def tenants_sign(width, tall, seeds):
    """One sign for each floor."""
    picture, count = Image.new('RGB', (width, tall), (12, 12, 15)), 6
    for part, tenant in enumerate(seeds.choice(len(TENANTS), count, replace=False)):
        high = tall // count
        picture.paste(light_box(width - 4, high - 4, TENANTS[tenant], int(seeds.integers(10)), seed=part), (2, part * high + 2))
    return picture


SHOP_SIGNS = {  # Text of the shop, board, font, text of the tall sign, its board.
    'konbini': ('コンビニ ひかり 24H', 4, 'NotoSansJP-Black', 'コンビニ', 5), 'ramen': ('ラーメン 一番星', 6, 'YujiBoku-Regular', 'ラーメン', 1),
    'arcade': ('GAME ゲームセンター 夢', 8, 'DelaGothicOne-Regular', 'ゲーム', 2), 'books': ('本 古書 みどり堂', 0, 'NotoSansJP-Bold', '古書', 4),
    'cafe': ('喫茶 雨音 COFFEE', 6, 'MochiyPopPOne-Regular', '喫茶店', 6), 'boutique': ('LUMEN TOKYO BAY', 6, 'NotoSansJP-Medium', '洋服', 5),
    'drugstore': ('ドラッグ くすり 薬 化粧品', 2, 'DelaGothicOne-Regular', 'くすり', 1), 'sushi': ('寿司 みなと', 6, 'YujiBoku-Regular', '寿司', 3),
    'karaoke': ('カラオケ 銀河', 8, 'ReggaeOne-Regular', 'カラオケ', 8), 'electronics': ('電器館 カメラ パソコン', 1, 'DelaGothicOne-Regular', '電器館', 2)}
SHOP_HUES = {'konbini': COOL, 'ramen': AMBER, 'arcade': PINK, 'books': WARM, 'cafe': WARM, 'boutique': WHITE, 'drugstore': WHITE, 'sushi': AMBER, 'karaoke': VIOLET, 'electronics': COOL}
WIDE, SHOP_TALL, PART_TALL = 12, 4.6, 13.2  # The sizes of the pictures of facades, in meters.
area = lambda x0, y0, x1, y1, size=1024: ((x0 + 0.5) / size, (y0 + 0.5) / size, (x1 - 0.5) / size, (y1 - 0.5) / size)
SHOP, FRONT, SIDE, TALL_SIGN, TENANT_SIGN, ROOF_SIGN, ROOF = (
    area(0, 632, 1024, 1024), area(0, 0, 512, 563), area(512, 0, 768, 563), area(774, 0, 870, 420), area(878, 0, 974, 420), area(774, 428, 1022, 560), area(512, 572, 768, 628))


def deeper(picture, light=1.0):
    """More contrast: darker walls, and windows as bright as before."""
    values = np.asarray(picture.convert('RGB')).astype(float) / 255
    bright = values.max(-1, keepdims=True)
    return Image.fromarray(((values * (0.42 + 0.62 * smoothstep(bright, 0.3, 0.8))) * light * 255).clip(0, 255).astype('u1'))


def street_atlas(name, seeds):
    atlas = Image.new('RGB', (1024, 1024), (10, 10, 13))
    load = lambda part: deeper(Image.open(os.path.join(FACADES, '%s-%s.png' % (name, part))), 0.95 if part == 'shop' else 1)
    text, board, font_name, tall_text, tall_board = SHOP_SIGNS[name]
    shop = load('shop')
    shop.paste(light_box(900, 82, text, board, font_name, seed=3), (62, 12))
    for part, places in ((shop, (0, 632)), (load('front'), (0, 0)), (load('side'), (512, 0))):
        atlas.paste(part, places)
    atlas.paste(light_box(96, 420, tall_text, tall_board, font_name, True, 5), (774, 0))
    atlas.paste(tenants_sign(96, 420, seeds), (878, 0))
    atlas.paste(light_box(248, 132, tall_text, tall_board + 3, 'DelaGothicOne-Regular', seed=7), (774, 428))
    concrete = Image.open(os.path.join(STORE, '3D Cubes', 'AmbientCG', 'ambientcg-concrete-034-color.jpg')).convert('RGB').resize((256, 256)).crop((0, 0, 256, 56))
    atlas.paste(concrete.point(lambda value: int(value * 0.2)), (512, 572))
    ImageDraw.Draw(atlas).rectangle((984, 8, 1016, 40), fill=(255, 255, 255))
    return atlas


FLOOR = 3.3


def street_building(name, floors, depth, roof_sign=False, tubes=None, tank=True):
    """A building with a shop: `floors` floors over it."""
    seeds = np.random.default_rng(zlib.crc32(name.encode()))
    kit = Kit(name, street_atlas(name, seeds), (1000 / 1024, 24 / 1024))
    front, half, hue = depth / 2, WIDE / 2, SHOP_HUES[name]
    shade = lambda z: (max(0.78, 1.32 - z * 0.014),) * 3
    kit.face('look', [(front, half, 0), (front, -half, 0), (front, -half, SHOP_TALL), (front, half, SHOP_TALL)], SHOP, (1.2,) * 3)
    # The sign of the shop sticks out, over the pavement.
    u0, v0, u1, v1 = SHOP
    part = lambda a, b, h0, h1: (u0 + (u1 - u0) * a, v1 + (v0 - v1) * h1 / SHOP_TALL, u0 + (u1 - u0) * b, v1 + (v0 - v1) * h0 / SHOP_TALL)
    out = front + 0.55
    kit.face('look', [(out, 5.35, 3.42), (out, -5.35, 3.42), (out, -5.35, 4.52), (out, 5.35, 4.52)], part(0.055, 0.945, 3.42, 4.52), (1.5,) * 3)
    dark = np.array((0.02, 0.02, 0.025))
    u, v = kit.white
    kit.face('look', [(front, 5.35, 3.42), (front, -5.35, 3.42), (out, -5.35, 3.42), (out, 5.35, 3.42)], (u, v, u, v), linear(hue) * 0.5)
    kit.face('look', [(out, 5.35, 4.52), (out, -5.35, 4.52), (front, -5.35, 4.52), (front, 5.35, 4.52)], (u, v, u, v), dark)
    for side in (-1, 1):
        corners = [(front, side * 5.35, 3.42), (out, side * 5.35, 3.42), (out, side * 5.35, 4.52), (front, side * 5.35, 4.52)]
        kit.face('look', corners[::side] if side > 0 else [corners[1], corners[0], corners[3], corners[2]], (u, v, u, v), linear(hue) * 0.12)
    # Floors, 4 by 4. The picture is mirrored on the way up, so that it's not seen twice.
    z, done, top = SHOP_TALL, 0, SHOP_TALL + floors * FLOOR
    while done < floors:
        count = min(4, floors - done)
        high = z + count * FLOOR
        u0, v0, u1, v1 = FRONT
        if done // 4 % 2:
            u0, u1 = u1, u0
        lights_on = [shade(z), shade(z), shade(high), shade(high)]
        kit.face('look', [(front, half, z), (front, -half, z), (front, -half, high), (front, half, high)], (u0, v1 + (v0 - v1) * count / 4, u1, v1), shades=lights_on)
        z, done = high, done + count
    # The other sides.
    def wall(a, b, z0, z1, v_low, v_high, flip, light):
        u0, u1 = (SIDE[2], SIDE[0]) if flip else (SIDE[0], SIDE[2])
        kit.face('look', [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], (u0, v_high, u1, v_low), shades=[(light,) * 3] * 2 + [(light * 0.75,) * 3] * 2)
    for a, b in (((front, -half), (-front, -half)), ((-front, half), (front, half)), ((-front, -half), (-front, half))):
        a, b = np.array(a), np.array(b)
        pieces = max(1, round(np.linalg.norm(b - a) / 6))
        for number in range(pieces):
            p, q = a + (b - a) * number / pieces, a + (b - a) * (number + 1) / pieces
            z = 0
            while z < top:
                high = min(top, z + PART_TALL if z else SHOP_TALL)
                share = (high - z) / PART_TALL
                wall(p, q, z, high, SIDE[3], SIDE[3] + (SIDE[1] - SIDE[3]) * share, number % 2, max(0.55, 1.05 - z * 0.012))
                z = high
    # The roof: a low wall, air conditioners, a water tank.
    kit.face('look', [(-front, -half, top), (-front, half, top), (front, half, top), (front, -half, top)], ROOF, (0.8,) * 3)
    for x, y, along, across in ((front - 0.1, 0, 0.2, WIDE), (-front + 0.1, 0, 0.2, WIDE), (0, half - 0.1, depth, 0.2), (0, -half + 0.1, depth, 0.2)):
        kit.plain(x, y, top, along, across, 0.9, (0.05, 0.05, 0.065))
    for _ in range(3):
        kit.plain(seeds.uniform(-front + 1.5, front - 3), seeds.uniform(-half + 1.5, half - 1.5), top, 1.6, 1.1, seeds.uniform(1.1, 1.8), (0.09, 0.09, 0.1))
    if tank:
        x, y = -front * 0.4, half * 0.45
        for leg in ((-0.9, -0.9), (0.9, -0.9), (0.9, 0.9), (-0.9, 0.9)):
            kit.plain(x + leg[0], y + leg[1], top, 0.14, 0.14, 1.8, (0.05, 0.05, 0.06))
        for turn in range(2):
            kit.plain(x, y, top + 1.8, 2.3, 2.3, 2.4, (0.12, 0.125, 0.14), turn * math.pi / 4)
    # Signs, seen from both ways of the street.
    def blade(y, z, width, tall, place, sign_hue, strength):
        x = front + 0.25 + width / 2
        for turn in (-1, 1):
            kit.panel((x, y + turn * 0.16, z), width, tall, turn * math.pi / 2, place, strength)
        kit.plain(x + width / 2 + 0.03, y, z, 0.06, 0.32, tall, (0.06, 0.06, 0.07))
        for level in (0.15, 0.85):
            kit.plain(front + 0.15, y, z + tall * level, 0.5, 0.08, 0.08, (0.05, 0.05, 0.06))
        kit.light(x, y, z + tall / 2, sign_hue, 0.85, width, tall)
    room_over = floors * FLOOR
    board_hue = lambda number: BOARDS[number % len(BOARDS)][0] if sum(BOARDS[number % len(BOARDS)][0]) > 160 else BOARDS[number % len(BOARDS)][1]
    side = 1 if seeds.integers(2) else -1
    tall = min(room_over - 1, 7.6)
    blade(side * (half - 0.5), SHOP_TALL + 0.7, tall * 96 / 420, tall, TALL_SIGN, board_hue(SHOP_SIGNS[name][4]), 1.6)
    tall = min(room_over - 0.6, 10)
    blade(-side * (half - 0.5), SHOP_TALL + 0.4, tall * 96 / 420, tall, TENANT_SIGN, WHITE, 1.35)
    if roof_sign:
        width, high = 9, 9 * 132 / 248
        for turn, x in ((0, front - 1.1), (math.pi, front - 1.5)):
            kit.panel((x, 0, top + 1.6), width, high, turn, ROOF_SIGN, 1.7)
        for post in (-3.6, -1.2, 1.2, 3.6):
            kit.plain(front - 1.3, post, top, 0.2, 0.2, 1.7 + high, (0.05, 0.05, 0.06))
        kit.light(front - 1, 0, top + 4, board_hue(SHOP_SIGNS[name][4] + 3), 0.8, width, high)
    if tubes:
        for edge in (-1, 1):
            kit.tube((front + 0.12, edge * (half - 0.1), SHOP_TALL + 0.2), (front + 0.12, edge * (half - 0.1), top + 0.6), 0.16, tubes)
        kit.tube((front + 0.12, half - 0.1, top + 0.6), (front + 0.12, -half + 0.1, top + 0.6), 0.16, tubes)
        kit.light(front, half - 0.1, top / 2, tubes, 0.4, 0.5, top)
    kit.light(front + 0.4, 0, 2.2, hue, 0.5, 9.5, 3, 6)
    kit.export()


STREET_BUILDINGS = {  # Floors, depth, a sign on the roof, tubes of light.
    'konbini': (5, 12, False, None), 'ramen': (4, 11, True, None), 'arcade': (7, 14, True, PINK), 'books': (5, 12, False, None), 'cafe': (4, 13, False, None),
    'boutique': (6, 14, False, WHITE), 'drugstore': (8, 12, True, None), 'sushi': (6, 12, False, None), 'karaoke': (8, 13, True, VIOLET), 'electronics': (9, 15, True, CYAN)}
for name, options in STREET_BUILDINGS.items():
    street_building(name, options[0], options[1], options[2], options[3], tank=name not in ('boutique', 'electronics'))


# ---------------------------------------------------------------- old wooden houses
def wooden_house(kind):
    atlas = Image.new('RGB', (1024, 1024), (10, 10, 13))
    front = Image.open(os.path.join(FACADES, 'house-%d.png' % kind)).convert('RGB')
    atlas.paste(front.resize((1024, 614), Image.LANCZOS), (0, 0))
    store = lambda name: Image.open(os.path.join(STORE, '3D Cubes', 'AmbientCG', 'ambientcg-%s-color.jpg' % name)).convert('RGB')
    tiles = np.asarray(store('roofingtiles-003').resize((400, 400), Image.LANCZOS)).astype(float).mean(-1, keepdims=True)
    atlas.paste(Image.fromarray((tiles * np.array([0.2, 0.23, 0.32])).clip(0, 255).astype('u1')), (0, 618))
    planks = np.asarray(store('planks-021').resize((400, 400), Image.LANCZOS)).astype(float)
    atlas.paste(Image.fromarray((planks * np.array([0.2, 0.15, 0.13])).clip(0, 255).astype('u1')), (408, 618))
    atlas.paste(light_box(96, 380, ('居酒屋', '骨董品', '茶房')[kind], (1, 0, 6)[kind], 'YujiBoku-Regular', True, kind), (816, 618))
    ImageDraw.Draw(atlas).rectangle((984, 700, 1016, 732), fill=(255, 255, 255))
    kit = Kit('house-%d' % kind, atlas, (1000 / 1024, 716 / 1024))
    roof, wood, sign_place = area(0, 618, 400, 1018), area(408, 618, 808, 1018), area(816, 618, 912, 998)
    depth, half, tall = 9, 5, 6
    x = depth / 2
    kit.face('look', [(x, half, 0), (x, -half, 0), (x, -half, tall), (x, half, tall)], area(0, 0, 1024, 614), (1.35,) * 3)
    for a, b in (((x, -half), (-x, -half)), ((-x, -half), (-x, half)), ((-x, half), (x, half))):
        kit.face('look', [(*a, 0), (*b, 0), (*b, tall), (*a, tall)], wood, (0.8,) * 3)
    u0, v0, u1, v1 = roof
    ridge, out = tall + 2.5, x + 1.2
    for way in (1, -1):  # The roof, its underside lighted by the lanterns, and a small one over the shop.
        low, high = tall - 0.25, ridge
        kit.face('look', [(way * out, way * (half + 0.6), low), (way * out, -way * (half + 0.6), low), (0, -way * (half + 0.6), high), (0, way * (half + 0.6), high)], roof, (1.0,) * 3)
        kit.face('look', [(way * out, -way * (half + 0.6), low - 0.02), (way * out, way * (half + 0.6), low - 0.02), (0, way * (half + 0.6), high - 0.3), (0, -way * (half + 0.6), high - 0.3)], wood, (1.5, 1.1, 0.8))
        kit.face('look', [(-way * x, way * half, tall), (way * x, way * half, tall), (0, way * half, ridge - 0.2), (0, way * half, ridge - 0.2)], wood, (0.7,) * 3)
    kit.plain(0, 0, ridge - 0.1, 0.5, 2 * half + 1.3, 0.35, (0.03, 0.033, 0.045))
    kit.face('look', [(x + 1.1, half + 0.2, 2.85), (x + 1.1, -half - 0.2, 2.85), (x, -half - 0.2, 3.45), (x, half + 0.2, 3.45)], (u0, v0, u1, v0 + (v1 - v0) * 0.2), (1.1,) * 3)
    kit.face('look', [(x + 1.1, -half - 0.2, 2.84), (x + 1.1, half + 0.2, 2.84), (x, half + 0.2, 3.4), (x, -half - 0.2, 3.4)], wood, (2.2, 1.4, 0.9))
    for y in (-3.8, 3.8) if kind else (-4, -2.6, 2.6, 4):
        lantern(kit, x + 0.8, y, 2.0, 0.55, kind != 1)
        kit.light(x + 0.8, y, 2.3, (255, 110, 50), 0.4, 0.9, 1.4, 5)
    for turn in (-1, 1):
        kit.panel((x + 0.75, half - 0.3 + turn * 0.12, 3.6), 0.62, 2.45, turn * math.pi / 2, sign_place, 1.5)
    kit.plain(x + 1.08, half - 0.3, 3.6, 0.06, 0.24, 2.45, (0.05, 0.03, 0.02))
    kit.light(x + 0.7, half - 0.3, 4.8, AMBER, 0.35, 0.7, 2.4)
    kit.light(x + 0.3, 0, 1.6, (255, 170, 90), 0.45, 8, 2.2, 5)
    kit.export()


def lantern(kit, x, y, z, size, red=True):
    """A paper lantern: brighter in its middle."""
    hue = np.array((1.0, 0.16, 0.045) if red else (1.0, 0.6, 0.28))
    rings = [(0.45, 0, 0.5), (0.95, 0.25, 1.3), (1, 0.5, 1.9), (0.95, 0.75, 1.3), (0.45, 1, 0.5)]
    u, v = kit.white
    for (r0, h0, b0), (r1, h1, b1) in zip(rings[:-1], rings[1:]):
        for part in range(8):
            a0, a1 = part / 8 * 2 * math.pi, (part + 1) / 8 * 2 * math.pi
            point = lambda a, r, h: (x + math.cos(a) * r * size / 2, y + math.sin(a) * r * size / 2, z + h * size * 1.25)
            kit.face('look', [point(a1, r0, h0), point(a0, r0, h0), point(a0, r1, h1), point(a1, r1, h1)], (u, v, u, v), shades=[hue * b0, hue * b0, hue * b1, hue * b1])
    kit.plain(x, y, z - 0.06, size * 0.4, size * 0.4, 0.06, (0.01, 0.01, 0.01))
    kit.plain(x, y, z + size * 1.25, size * 0.4, size * 0.4, 0.06, (0.01, 0.01, 0.01))


for kind in range(3):
    wooden_house(kind)

# ---------------------------------------------------------------- towers. They also are the scattered models of the background: their look only uses one picture.
class Tower(Model):
    """Its walls repeat a picture, `tile` meters wide."""

    def __init__(self, picture, tile):
        super().__init__()
        self.picture, self.tile = picture, tile
        data = np.asarray(picture).astype(float).sum(-1)
        flat = ndimage.uniform_filter(data, 5)
        spot = lambda index: tuple(((np.array(np.unravel_index(index, data.shape))[::-1] + 0.5) / data.shape[0]).tolist())
        self.dark, self.bright = spot(flat.argmin()), spot(flat.argmax())
        self.start = 0

    def block(self, x, y, z, along, across, tall, angle=0):
        self.start += 0.375
        start = self.start % 1
        # A whole number of repetitions, for the windows not to be cut at the corners.
        self.box('look', x, y, z, along, across, tall, angle, uv=lambda length, high: (start, 1 - high / self.tile, start + max(0.25, round(length / self.tile * 4) / 4), 1), tops=False)
        c, s = math.cos(angle), math.sin(angle)
        to = lambda a, b: (x + a * c - b * s, y + a * s + b * c, z + tall)
        a, b = along / 2, across / 2
        self.face('look', [to(-a, -b), to(-a, b), to(a, b), to(a, -b)], (*self.dark, *self.dark))

    def spot_box(self, x, y, z, along, across, tall, bright=False):
        spot = self.bright if bright else self.dark
        self.box('look', x, y, z, along, across, tall, 0, uv=lambda *_: (*spot, *spot), tops=False)
        a, b = along / 2, across / 2
        self.face('look', [(x - a, y - b, z + tall), (x - a, y + b, z + tall), (x + a, y + b, z + tall), (x + a, y - b, z + tall)], (*spot, *spot))

    def export(self, name, strength=1.1):
        points = np.concatenate(self.parts['look'][0])
        kit_sizes[name], kit_lights[name] = [float(v) for v in (points.max(0) - points.min(0))], ''
        self.save('bay-' + name, {'look': {'light': encoded(self.picture, 86), 'strength': strength, 'color': [0, 0, 0, 1], 'rough': 0.55}})


offices = Tower(night('017', 0.22, 1.25), 34)
offices.block(0, 0, 0, 26, 30, 68)
offices.block(-3, 0, 68, 16, 20, 7)
offices.spot_box(0, 0, 75, 5, 7, 3)
offices.export('tower-offices')
glazed = night('009', 1, 1.15, 0.1)
panes = np.asarray(glazed).astype(int) + (np.indices((512, 512))[1] % 21 > 1)[..., None] * (np.indices((512, 512))[0] % 32 > 2)[..., None] * np.array([7, 10, 19]) + np.array([4, 5, 9])
glazed = Image.fromarray(panes.clip(0, 255).astype('u1'))
glass_tower = Tower(glazed, 56)
glass_tower.block(0, 0, 0, 26, 26, 112)
glass_tower.block(0, 0, 112, 19, 19, 14)
glass_tower.block(9, 6, 0, 20, 22, 78)
for corner in ((-9.6, -9.6), (9.6, -9.6), (9.6, 9.6), (-9.6, 9.6)):
    glass_tower.spot_box(*corner, 112, 0.35, 0.35, 14.3, True)
glass_tower.spot_box(0, 0, 126, 0.7, 0.7, 16)
glass_tower.export('tower-glass')
hotel = Tower(night('019-b', 0.17, 0.95, 0.5), 21)
hotel.block(0, 0, 0, 18, 42, 46)
hotel.block(0, -16, 46, 14, 9, 5)
for y in np.arange(-19, 20, 4.2):
    hotel.spot_box(9.3, y, 47, 0.3, 2.4, 0.5, True)
hotel.spot_box(0, 0, 46, 18.4, 42.4, 0.9)
hotel.export('tower-hotel')
flats = Tower(night('018-b', 0.24, 0.85, 0.52), 20)
flats.block(0, 0, 0, 17, 26, 53)
flats.block(-4, 6, 53, 7, 8, 5)
flats.spot_box(4, -7, 53, 2.6, 2.6, 4)
flats.export('tower-flats')
crown = Tower(night('020-b', 0.2, 0.95, 0.5), 21)
for level, (size, high) in enumerate(((30, 40), (25, 30), (19, 20), (11, 9))):
    base = sum(h for _, h in ((30, 40), (25, 30), (19, 20), (11, 9))[:level])
    crown.block(0, 0, base, size, size, high)
    for corner in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        crown.spot_box(corner[0] * size / 2, corner[1] * size / 2, base + high - 3.2, 0.4, 0.4, 3.4, True)
crown.spot_box(0, 0, 99, 0.5, 0.5, 18)
crown.export('tower-crown')

# ---------------------------------------------------------------- large screens, and the round building of the crossing
def screen_picture(number):
    place = sign_places['screen%d' % number][0]
    x0, y0, x1, y1 = [round(v * ATLAS) for v in place]
    picture = np.asarray(sign_picture.crop((x0, y0, x1, y1))).astype(float)
    # The dots of the screen.
    picture *= np.where((np.indices(picture.shape[:2]).sum(0) % 2)[..., None] == 0, 0.92, 1.0)
    return Image.fromarray(picture.astype('u1'))


for number in range(4):
    atlas = Image.new('RGB', (512, 704), (10, 10, 13))
    atlas.paste(screen_picture(number), (0, 0))
    ImageDraw.Draw(atlas).rectangle((8, 660, 40, 692), fill=(255, 255, 255))
    kit = Kit('screen-%d' % number, atlas, (24 / 512, 676 / 704))
    kit.panel((0.32, 0, 0.4), 8, 10, 0, (1 / 512, 1 / 704, 511 / 512, 639 / 704), 1.55)
    kit.plain(0, 0, 0, 0.6, 8.6, 10.8, (0.03, 0.03, 0.036))
    kit.light(0.5, 0, 5, sign_places['screen%d' % number][1], 1.0, 8, 10, 10)
    kit.export(86)

for number, sign_name in enumerate(('tall9', 'tall3', 'tall14', 'tall4', 'wide0', 'wide1', 'wide2', 'wide6')):  # Signs made of neon tubes, to hang on the fronts of buildings.
    place, hue = sign_places[sign_name]
    x0, y0, x1, y1 = [round(v * ATLAS) for v in place]
    is_tall = sign_name.startswith('tall')
    atlas = Image.new('RGB', (x1 - x0, y1 - y0 + 24), (10, 10, 13))
    atlas.paste(sign_picture.crop((x0, y0, x1, y1)), (0, 0))
    ImageDraw.Draw(atlas).rectangle((4, y1 - y0 + 4, 20, y1 - y0 + 20), fill=(255, 255, 255))
    across, down = atlas.size
    kit = Kit('neon-sign-%d' % number, atlas, (12 / across, (down - 12) / down))
    picture = (1 / across, 1 / down, 1 - 1 / across, 1 - 25 / down)
    if is_tall:  # Seen from both ways of the street.
        for turn in (-1, 1):
            kit.panel((1.3, turn * 0.14, 0), 2.1, 8.4, turn * math.pi / 2, picture, 2.3)
        kit.plain(1.3, 0, 0, 2.1, 0.26, 8.4, (0.02, 0.02, 0.026))
        kit.light(1.3, 0, 4.2, hue, 1.25, 2.1, 8.4, 3)
    else:
        kit.panel((0.32, 0, 0), 9.6, 3.6, 0, picture, 2.3)
        kit.plain(0.15, 0, 0, 0.3, 9.6, 3.6, (0.02, 0.02, 0.026))
        kit.light(0.5, 0, 1.8, hue, 1.25, 9.6, 3.6, 3)
    kit.export(88)
drum = Image.new('RGB', (1024, 1024), (10, 10, 13))
curtain = np.asarray(deeper(Image.open(os.path.join(FACADES, 'boutique-front.png'))).resize((1024, 512), Image.LANCZOS))
drum.paste(Image.fromarray(curtain), (0, 0))
for number, name in enumerate((0, 2)):
    drum.paste(screen_picture(name).resize((512, 384), Image.LANCZOS).crop((0, 20, 512, 340)), (number * 512, 516))
drum.paste(light_box(860, 150, 'BAY LADY 湾岸ファッション', 1, 'DelaGothicOne-Regular'), (0, 850))
ImageDraw.Draw(drum).rectangle((900, 860, 940, 900), fill=(255, 255, 255))
kit = Kit('round-building', drum, (920 / 1024, 880 / 1024))
RADIUS, PARTS = 11, 24
for part in range(PARTS):
    a0, a1 = part / PARTS * 2 * math.pi, (part + 1) / PARTS * 2 * math.pi
    ring = lambda r, z0, z1: [(math.cos(a1) * r, math.sin(a1) * r, z0), (math.cos(a0) * r, math.sin(a0) * r, z0), (math.cos(a0) * r, math.sin(a0) * r, z1), (math.cos(a1) * r, math.sin(a1) * r, z1)]
    step = part % 6 / 6
    for level, (z0, z1) in enumerate(((0, 13.2), (13.2, 19.8), (30.8, 37.4))):
        share = (z1 - z0) / 13.2
        kit.face('look', ring(RADIUS, z0, z1), (step + 0.002, 0.5 * (1 - share) + 0.001, step + 1 / 6 - 0.002, 0.499), (1.35 - 0.12 * level,) * 3)
    index = (part + PARTS // 2) % PARTS  # Two screens, on the side of the street.
    if 6 <= index < 18:
        u = (17 - index) / 12
        kit.face('look', ring(RADIUS + 0.5, 20.2, 30.4), (u + 0.0005, 517 / 1024, u + 1 / 12 - 0.0005, 835 / 1024), (1.7,) * 3)
    else:
        kit.face('look', ring(RADIUS + 0.3, 19.8, 30.8), (*kit.white,) * 2, (0.03, 0.03, 0.04))
    if 7 <= index < 17:
        u = (16 - index) / 10
        kit.face('look', ring(RADIUS + 0.7, 38, 43.6), (u * 860 / 1024 + 0.001, 851 / 1024, (u + 0.1) * 860 / 1024 - 0.001, 999 / 1024), (1.8,) * 3)
        kit.face('look', ring(RADIUS + 0.6, 38, 43.6)[::-1], (*kit.white,) * 2, (0.03, 0.03, 0.04))
    kit.face('look', [(0, 0, 37.4), (math.cos(a1) * RADIUS, math.sin(a1) * RADIUS, 37.4), (math.cos(a0) * RADIUS, math.sin(a0) * RADIUS, 37.4), (0, 0, 37.4)], (*kit.white,) * 2, (0.02, 0.02, 0.025))
    for z, hue in ((19.9, PINK), (30.6, CYAN), (37.5, WHITE)):
        kit.tube((math.cos(a0) * (RADIUS + 0.6), math.sin(a0) * (RADIUS + 0.6), z), (math.cos(a1) * (RADIUS + 0.6), math.sin(a1) * (RADIUS + 0.6), z), 0.22, hue)
kit.light(RADIUS, 0, 25, PINK, 1.3, 18, 10, 16)
kit.light(RADIUS, 0, 41, RED, 0.9, 16, 5)
kit.light(RADIUS, 0, 3, WHITE, 0.7, 14, 5, 9)
kit.export()

# ---------------------------------------------------------------- a radio tower, over the city
kit = Kit('radio-tower')
width_at = lambda z: 23 * (1 - z / 150) ** 2.1 + 1.6
STEEL, PALE = linear((255, 104, 24)), linear((255, 214, 170))
levels = [150 * (1 - (1 - part / 15) ** 1.12) for part in range(16)]
for number, (z0, z1) in enumerate(zip(levels[:-1], levels[1:])):
    w0, w1 = width_at(z0), width_at(z1)
    tone = (PALE if number % 4 == 3 else STEEL) * (1.35 - 0.5 * number / 15)
    spots = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for (ax, ay), (bx, by) in zip(spots, spots[1:] + spots[:1]):
        beams = [((ax * w0, ay * w0, z0), (ax * w1, ay * w1, z1), 1.3), ((ax * w1, ay * w1, z1), (bx * w1, by * w1, z1), 0.7)]
        if number > 1:
            beams += [((ax * w0, ay * w0, z0), (bx * w1, by * w1, z1), 0.6), ((bx * w0, by * w0, z0), (ax * w1, ay * w1, z1), 0.6)]
        for start, end, thick in beams:
            kit.tube(start, end, thick * (1 - 0.45 * number / 15), (255, 255, 255), 1)
            for faces in kit.parts['look'][3][-4:]:
                faces[:] = tone
for z, size, high in ((52, 11, 5), (103, 6, 4)):  # The floors for visitors.
    kit.plain(0, 0, z, size * 1.6, size * 1.6, high, linear((255, 226, 170)) * 1.1)
    kit.plain(0, 0, z + high, size * 1.8, size * 1.8, 1, (0.1, 0.05, 0.03))
kit.tube((0, 0, 148), (0, 0, 176), 0.9, (255, 210, 160), 1.1)
kit.tube((0, 0, 176), (0, 0, 178), 1.8, RED, 2.4)
kit.light(0, 0, 70, (255, 120, 40), 0.8, 30, 130)
kit.export()

# ---------------------------------------------------------------- things of the street
GREY = np.array((0.045, 0.048, 0.06))
for name, hue, tall in (('lamp-warm', AMBER, 8.5), ('lamp-white', WHITE, 8.5), ('lamp-cool', COOL, 10.5)):  # The arm goes over the road.
    kit = Kit('street-' + name)
    kit.plain(0, 0, 0, 0.2, 0.2, tall, GREY)
    kit.plain(1.3, 0, tall - 0.1, 2.8, 0.12, 0.12, GREY)
    kit.plain(2.6, 0, tall - 0.12, 1.2, 0.36, 0.14, GREY)
    kit.plain(2.6, 0, tall - 0.2, 1.1, 0.3, 0.08, linear(hue) * 3)
    kit.light(2.6, 0, tall - 0.3, hue, 0.75, 1.4, 1.1, 13)
    kit.export()
kit = Kit('traffic-light')
kit.plain(0, 0, 0, 0.24, 0.24, 6.6, GREY)
kit.plain(2.6, 0, 6.2, 5.4, 0.16, 0.16, GREY)
kit.plain(4.4, 0, 5.75, 1.5, 0.3, 0.5, (0.02, 0.02, 0.025))
for part, hue in enumerate(((255, 60, 40), (255, 170, 40), (30, 255, 190))):
    for turn in (-1, 1):
        kit.face('look', [(4.0 + part * 0.42 + math.cos(a) * 0.17 * turn, turn * 0.16, 6 + math.sin(a) * 0.17) for a in (3.9, 5.5, 7.07, 8.64)][::-1], (0.5,) * 4, linear(hue) * (2.6 if part == 2 else 0.12))
kit.plain(0, 0.2, 2.6, 0.34, 0.2, 0.7, (0.02, 0.02, 0.025))
kit.light(4.8, 0, 6, (30, 255, 190), 0.6, 0.6, 0.6)
kit.export()

atlas = Image.new('RGB', (512, 288), (10, 10, 13))
for number in range(4):
    x0, y0, x1, y1 = [round(v * ATLAS) for v in sign_places['drinks%d' % number][0]]
    atlas.paste(sign_picture.crop((x0, y0, x1, y1)), (number * 128, 0))
ImageDraw.Draw(atlas).rectangle((8, 262, 28, 282), fill=(255, 255, 255))
kit = Kit('vending-machines', atlas, (18 / 512, 272 / 288))
for number in range(3):
    y = (number - 1) * 1.15
    kit.panel((0.42, y, 0.05), 1.06, 1.95, 0, ((number * 128 + 1) / 512, 1 / 288, (number * 128 + 127) / 512, 255 / 288), 1.5)
    kit.plain(0, y, 0, 0.8, 1.08, 2.02, linear((RED, BLUE, WHITE)[number]) * 0.12)
kit.light(0.5, 0, 1.1, COOL, 0.7, 3.2, 1.8, 6)
kit.export()

for number in range(3):  # People walking under clear umbrellas, which catch the light.
    kit = Kit('walkers-%d' % number)
    seeds = np.random.default_rng(number + 3)
    for walker in range(3):
        x, y, angle = seeds.uniform(-0.8, 0.8), (walker - 1) * 2.1 + seeds.uniform(-0.5, 0.5), math.pi / 2 * (1 if (walker + number) % 2 else -1) + seeds.uniform(-0.3, 0.3)
        coat = np.array([(0.012, 0.012, 0.02), (0.05, 0.008, 0.01), (0.06, 0.045, 0.025), (0.01, 0.025, 0.03), (0.07, 0.07, 0.075)][seeds.integers(5)])
        c, s = math.cos(angle), math.sin(angle)
        stride = seeds.uniform(0.08, 0.2)
        # Legs, coat, arms and head are made of a few tapered rings.
        def limb(points, color):
            u, v = kit.white
            for (p0, r0, l0), (p1, r1, l1) in zip(points[:-1], points[1:]):
                for part in range(6):
                    a0, a1 = part / 6 * 2 * math.pi, (part + 1) / 6 * 2 * math.pi
                    spot = lambda p, r, a: (x + p[0] * c - p[1] * s + math.cos(a) * r[0] * c - math.sin(a) * r[1] * s, y + p[0] * s + p[1] * c + math.cos(a) * r[0] * s + math.sin(a) * r[1] * c, p[2])
                    side = 0.75 + 0.5 * math.cos((a0 + a1) / 2 + angle)
                    kit.face('look', [spot(p0, r0, a1), spot(p0, r0, a0), spot(p1, r1, a0), spot(p1, r1, a1)], (u, v, u, v), shades=[np.array(color) * side * l0] * 2 + [np.array(color) * side * l1] * 2)
        for leg in (-1, 1):
            limb([((leg * stride, leg * 0.09, 0), (0.07, 0.05), 0.7), ((leg * stride * 0.5, leg * 0.09, 0.45), (0.06, 0.06), 1), ((0, leg * 0.08, 0.88), (0.09, 0.08), 1.2)], (0.012, 0.013, 0.02))
        limb([((0, 0, 0.72), (0.17, 0.2), 0.9), ((0, 0, 1.05), (0.12, 0.17), 1.2), ((0, 0, 1.36), (0.13, 0.22), 1.8), ((0, 0, 1.47), (0.05, 0.06), 1.8)], coat)
        limb([((0, 0.21, 1.38), (0.05, 0.05), 1.5), ((0.12, 0.25, 1.1), (0.045, 0.045), 1.3), ((0.26, 0.1, 1.25), (0.04, 0.04), 1.5)], coat)
        limb([((0, 0, 1.45), (0.045, 0.045), 1), ((0.01, 0, 1.55), (0.09, 0.075), 1.3), ((0, 0, 1.68), (0.1, 0.085), 1.3), ((-0.01, 0, 1.76), (0.05, 0.045), 1)], (0.05, 0.025, 0.016))
        hue = linear(PALETTE[[0, 1, 3, 4, 9, 9, 1][seeds.integers(7)]])
        top, u, v = 2.12, *kit.white
        kit.tube((x + 0.2 * c, y + 0.2 * s, 1.2), (x + 0.2 * c, y + 0.2 * s, top), 0.025, (120, 124, 130), 0.5)
        for part in range(8):
            a0, a1 = part / 8 * 2 * math.pi, (part + 1) / 8 * 2 * math.pi
            rim = lambda a, r, h: (x + 0.2 * c + math.cos(a) * r, y + 0.2 * s + math.sin(a) * r, top + h)
            for corners, inner, outer in (([rim(a1, 0.62, -0.28), rim(a0, 0.62, -0.28), rim(a0, 0.3, -0.05), rim(a1, 0.3, -0.05)], 0.16, 0.5),
                                          ([rim(a1, 0.3, -0.05), rim(a0, 0.3, -0.05), rim(a0, 0.01, 0.02), rim(a1, 0.01, 0.02)], 0.1, 0.16)):
                kit.face('look', corners, (u, v, u, v), shades=[hue * outer] * 2 + [hue * inner] * 2)
            kit.face('look', [rim(a0, 0.62, -0.28), rim(a1, 0.62, -0.28), rim(a1, 0.01, 0), rim(a0, 0.01, 0)], (u, v, u, v), hue * 0.3)
    kit.export()

for name, hues, tall in (('string-of-lights', (AMBER, WARM), 7.6), ('string-of-lanterns', None, 6.6)):  # Between two posts: Y is across the road.
    kit = Kit(name)
    half = 8.2 if hues is None else 11
    for side in (-1, 1):
        kit.plain(0, side * half, 0, 0.18, 0.18, tall, (0.03, 0.018, 0.013))
    count = 9 if hues is None else 21
    spot = lambda t: (0, -half + 2 * half * t, tall - 0.15 - (0.9 if hues is None else 1.3) * math.sin(t * math.pi))
    for part in range(count + 1):
        kit.tube(spot(part / (count + 1)), spot((part + 1) / (count + 1)), 0.03, (30, 26, 24), 1)
    for part in range(1, count + 1):
        x, y, z = spot(part / (count + 1))
        if hues is None:
            lantern(kit, x, y, z - 1.0, 0.72, part % 3 != 0)
        else:
            kit.tube((x, y, z), (x, y, z - 0.3), 0.22, hues[part % 2], 2.2)
    kit.light(0, 0, tall - 1.4, (255, 96, 40) if hues is None else AMBER, 0.7, half * 1.3, 1, 8)
    kit.export()

kit = Kit('footbridge', atlas := Image.new('RGB', (1024, 128), (10, 10, 13)), (1000 / 1024, 100 / 128))  # Over the road, along Y.
atlas.paste(light_box(960, 128, '湾岸通り BAYSIDE AVENUE ネオン湾', 3, 'NotoSansJP-Black'), (0, 0))
ImageDraw.Draw(atlas).rectangle((980, 80, 1020, 120), fill=(255, 255, 255))
SPAN = 36
kit.plain(0, 0, 6.6, 3, SPAN, 0.55, GREY * 1.4)
for side in (-1, 1):
    kit.plain(side * 1.45, 0, 7.15, 0.08, SPAN, 1.1, GREY * 1.8)
    kit.tube((side * 1.56, -SPAN / 2, 6.7), (side * 1.56, SPAN / 2, 6.7), 0.14, CYAN if side > 0 else PINK)
    kit.panel((side * 1.55, 0, 7.05), 15, 2, 0 if side > 0 else math.pi, (1 / 1024, 1 / 128, 959 / 1024, 127 / 128), 1.5)
    for x in (-0.9, 0.9):
        kit.plain(x, side * (SPAN / 2 - 1), 0, 0.5, 0.5, 6.6, GREY * 1.3)
    kit.plain(-0.2, side * (SPAN / 2 + 1), 3, 2.4, 2, 0.3, GREY)
    kit.light(side * 1.6, 0, 8, BLUE, 0.9, 15, 2)
kit.export()

for number in range(2):  # Road signs over the road, seen when X goes to the car.
    x0, y0, x1, y1 = [round(v * ATLAS) for v in sign_places['panel%d' % number][0]]
    atlas = Image.new('RGB', (1024, 288), (10, 10, 13))
    atlas.paste(sign_picture.crop((x0, y0, x1, y1)), (0, 0))
    ImageDraw.Draw(atlas).rectangle((8, 262, 28, 282), fill=(255, 255, 255))
    kit = Kit('road-sign-%d' % number, atlas, (18 / 1024, 272 / 288))
    half = 13
    for side in (-1, 1):
        kit.plain(0, side * half, 0, 0.4, 0.4, 8.4, GREY)
    kit.plain(0, 0, 8.2, 0.35, half * 2, 0.35, GREY)
    kit.panel((0.3, 0, 6.2), 13, 3.25, 0, (1 / 1024, 1 / 288, 1023 / 1024, 255 / 288), 1.0)
    kit.plain(0.1, 0, 6.2, 0.2, 13, 3.25, GREY)
    kit.light(0.4, 0, 7.6, GREEN, 0.4, 13, 3)
    kit.export()

# ---------------------------------------------------------------- the railway over the street, along Y, and its train
kit = Kit('viaduct')
CONCRETE = np.array((0.055, 0.056, 0.068))
kit.plain(0, 0, 8.2, 9, 48, 1.1, CONCRETE)
for side in (-1, 1):
    kit.plain(side * 4.4, 0, 9.3, 0.2, 48, 1.1, CONCRETE * 1.3)
    kit.tube((side * 4.55, -24, 8.4), (side * 4.55, 24, 8.4), 0.12, BLUE, 1.4)
for y in (-24, 0):
    kit.plain(0, y, -12, 2.2, 1.8, 20.2, CONCRETE)
    kit.plain(0, y, 7.2, 7.5, 1.8, 1, CONCRETE * 1.1)
    kit.plain(4.2, y, 9.3, 0.2, 0.2, 6, GREY)
    kit.plain(1.6, y, 15, 5.4, 0.12, 0.12, GREY)
kit.export()
seeds = np.random.default_rng(31)
atlas = Image.new('RGB', (1024, 160), (62, 66, 74))
draw = ImageDraw.Draw(atlas)
for row in range(160):
    draw.line((0, row, 1024, row), fill=tuple(int(v * (0.5 + 0.35 * row / 160)) for v in (120, 126, 140)))
draw.rectangle((0, 100, 1024, 110), fill=(30, 150, 90))
for window in range(16):
    x = 14 + window * 63
    is_door = window % 4 == 1
    top, low = (24, 138) if is_door else (34, 86)
    for row in range(top, low):
        draw.line((x, row, x + 46, row), fill=tuple(int(v * (1 - 0.35 * (row - top) / (low - top))) for v in (255, 246, 222)))
    if is_door:
        draw.line((x + 23, top, x + 23, low), fill=(50, 54, 60), width=3)
        draw.rectangle((x, 92, x + 46, 138), fill=(74, 80, 90))
    for _ in range(3):
        head = x + seeds.integers(4, 42)
        draw.ellipse((head - 5, 58, head + 5, 70), fill=(40, 30, 28))
        draw.rectangle((head - 8, 69, head + 8, 86), fill=tuple(int(v) for v in seeds.integers(24, 80, 3)))
ImageDraw.Draw(atlas).rectangle((1004, 4, 1020, 20), fill=(255, 255, 255))
kit = Kit('train', atlas, (1012 / 1024, 12 / 160))
for car in range(4):
    y = (car - 1.5) * 20.4
    for side in (-1, 1):
        kit.panel((side * 1.45, y, 0.9), 20, 3.1, 0 if side > 0 else math.pi, (1 / 1024, 1 / 160, 1003 / 1024, 159 / 160), 1.5)
    kit.plain(0, y, 0.2, 2.5, 19.4, 0.7, (0.02, 0.02, 0.025))
    kit.plain(0, y, 4, 2.8, 20, 0.16, (0.06, 0.062, 0.07))
    kit.plain(0, y, 0.95, 2.86, 19.96, 3.05, (0.05, 0.053, 0.06))
for side in (-1, 1):
    y = side * 40.7
    for lamp in (-0.9, 0.9):
        kit.tube((lamp, y, 1.4), (lamp, y + side * 0.1, 1.4), 0.4, WHITE if side > 0 else RED, 2.6)
    kit.plain(0, y, 2.4, 2.3, 0.12, 1.1, linear(WARM) * 0.6)
kit.light(0, 0, 2.6, WARM, 0.9, 40, 2)
kit.export()

# ---------------------------------------------------------------- the port
stacks = np.asarray(Image.open(io.BytesIO(container_pictures()))).astype(float)
stacks = Image.fromarray((stacks * np.array([0.62, 0.6, 0.66])).clip(0, 255).astype('u1'))
ImageDraw.Draw(stacks).rectangle((1008, 1008, 1023, 1023), fill=(255, 255, 255))


def container(kit, x, y, z, seeds, light):
    index = int(seeds.integers(8))
    u, v = index % 2 / 2, index // 2 / 4
    kit.box('look', x, y, z, 12.2, 2.5, 2.55, 0, (light,) * 3, tops=False, dark_base=0.75,
            uv=lambda length, _: (u + 0.003, v + 0.003, u + 0.39, v + 0.247) if length > 5 else (u + 0.395, v + 0.003, u + 0.497, v + 0.247))
    kit.face('look', [(x - 6.1, y - 1.25, z + 2.55), (x - 6.1, y + 1.25, z + 2.55), (x + 6.1, y + 1.25, z + 2.55), (x + 6.1, y - 1.25, z + 2.55)],
             (*kit.white,) * 2, linear(CONTAINERS[index]) * 0.25)


for name, rows, highest in (('low', 3, 2), ('high', 3, 4), ('long', 6, 3), ('mixed', 3, 3), ('pair', 2, 4)):
    kit = Kit('containers-' + name, stacks, (1016 / 1024, 1016 / 1024))
    seeds = np.random.default_rng(zlib.crc32(name.encode()))
    for row in range(rows):
        for level in range(int(seeds.integers(max(1, highest - 1), highest + 1))):
            container(kit, seeds.uniform(-0.25, 0.25), (row - (rows - 1) / 2) * 2.75, level * 2.6, seeds, 0.85 + 0.25 * level)
    if name in ('high', 'mixed'):  # A lamp at the end of the stack.
        for side in (-1, 1):
            kit.plain(side * 6.3, 0, 4.4, 0.3, 1.1, 0.3, linear(AMBER) * 3)
        kit.light(6.5, 0, 4.4, AMBER, 0.55, 1.2, 0.6, 8)
    kit.export()
kit = Kit('crane')
paint = np.array((0.2, 0.022, 0.012))
for ox in (0, 17):
    for oy in (-8, 8):
        kit.plain(ox, oy, 0, 1.4, 1.4, 34, paint)
    kit.plain(ox, 0, 13, 1.2, 17, 1.4, paint)
    kit.plain(ox, 0, 33, 1.4, 18, 1.6, paint)
for oy in (-3, 3):
    kit.plain(-12, oy, 35, 78, 0.9, 2, paint)
    for far in (-50, 26):
        kit.tube((2, 0, 53), (far, oy, 37), 0.35, (255, 255, 255), 1)
        for faces in kit.parts['look'][3][-4:]:
            faces[:] = paint
kit.plain(8, 0, 37, 9, 7, 5, (0.08, 0.08, 0.09))
kit.plain(2, 0, 36, 1.3, 1.3, 17, paint)
for lamp in range(-46, 24, 10):
    kit.tube((lamp, -3.6, 35), (lamp + 1.4, -3.6, 35), 0.6, COOL)
kit.tube((2, 0, 53), (2, 0, 54.5), 1.2, RED)
kit.tube((-50, 0, 37.5), (-50, 0, 39), 1.2, RED)
kit.light(8, 0, 30, COOL, 0.7, 14, 3)
kit.export()
kit = Kit('port-mast')
kit.plain(0, 0, 0, 0.7, 0.7, 25, GREY)
kit.plain(0, 0, 24.4, 1, 6.4, 0.5, GREY)
for lamp in range(-2, 3):
    for way in (-1, 1):
        kit.plain(way * 0.6, lamp * 1.25, 24, 0.5, 0.9, 0.7, linear(COOL) * 3)
kit.light(0, 0, 24, COOL, 0.9, 7, 2.5, 26)
kit.export()
kit = Kit('cargo-ship', stacks, (1016 / 1024, 1016 / 1024))  # X goes to its bow.
seeds = np.random.default_rng(77)
kit.plain(-4, 0, -3, 140, 26, 13, (0.012, 0.016, 0.03))
kit.plain(70, 0, 2, 14, 15, 8, (0.012, 0.016, 0.03))
kit.plain(-60, 0, 10, 14, 20, 18, (0.16, 0.16, 0.17))
for level in range(4):
    for side in (-1, 1):
        kit.plain(-60, 0, 13.4 + level * 3.6, 14.2, 20.2, 1.0, linear(WARM) * 1.0)
for column in range(8):
    for row in range(8):
        for level in range(int(seeds.integers(1, 5))):
            container(kit, -42 + column * 12.8, (row - 3.5) * 2.7, 10 + level * 2.6, seeds, 0.8 + 0.1 * level)
kit.light(-60, 0, 20, WARM, 0.8, 16, 12)
kit.export()

# ---------------------------------------------------------------- what is painted on the ground
lines = Kit('crosswalk')  # Across a road of 24 meters, along Y.
for stripe in range(26):
    y = -11.7 + stripe * 0.94
    lines.face('look', [(-2, y - 0.23, 0), (-2, y + 0.23, 0), (2, y + 0.23, 0), (2, y - 0.23, 0)], (0.5,) * 4, (0.16, 0.165, 0.2))
lines.export()
