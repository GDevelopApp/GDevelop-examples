# The city of Neon Bay, and its map. Run by make_neon.py.
# What follows the road or the shore (the quay, the bridge, the tunnel) is drawn at its place in the scene.
# Everything else is a list of objects, placed one by one: they can then be moved in the scene editor.

sign_picture, sign_places = sign_atlas()
MATERIALS = {'plain': PLAIN, 'neon': NEON, 'signs': {'image': encoded(sign_picture.point(lambda v: v * 0.2), 60), 'light': encoded(sign_picture, 86), 'strength': 1.35, 'rough': 0.4}}
for kind, strength in (('office', 0.95), ('flats', 0.95), ('glass', 1.15)):
    wall, light = facade(kind)
    MATERIALS[kind] = {'image': wall, 'light': light, 'strength': strength, 'rough': 0.45 if kind == 'glass' else 0.8}
wall, light = shop_windows()
MATERIALS['shops'] = {'image': wall, 'light': light, 'strength': 1.05, 'rough': 0.5}
exec(compile(open(os.path.join(HERE, 'make_neon_kit.py')).read(), 'make_neon_kit.py', 'exec'))
TILE = 25.6  # Meters covered by the picture of a facade of the skyline.
city, fixed_lights, fixed_places = Model(), {}, {}


def windows(turn=0):
    start_u, start_v = rng.integers(8) / 8, rng.integers(8) / 8
    return lambda length, tall: (start_u, start_v, start_u + max(1, round(length / TILE * 8)) / 8, start_v + max(1, round(tall / TILE * 8)) / 8)


def sign(kind, x, y, z, width, tall, angle, both=True, thick=0.25, reflected=0.8):
    """A lighted sign, facing `angle` (radians)."""
    place, hue = sign_places[kind]
    c, s = math.cos(angle), math.sin(angle)
    for turn in ((1, -1) if both else (1,)):
        ax, ay = -s * width / 2 * turn, c * width / 2 * turn
        ox, oy = x + c * thick / 2 * turn, y + s * thick / 2 * turn
        city.face('signs', [(ox + ax, oy + ay, z), (ox - ax, oy - ay, z), (ox - ax, oy - ay, z + tall), (ox + ax, oy + ay, z + tall)], place)
    if reflected:
        add_light(x, y, z + tall / 2, hue, reflected, width, tall)



def save_fixed(name):
    """Save what was drawn since the last call as a model, whose origin is in its middle."""
    global city
    points = np.concatenate([corners[:, :2] for part in city.parts.values() for corners in part[0]])
    middle = np.round((points.min(0) + points.max(0)) / 2)
    city.save('bay-' + name, {key: MATERIALS[key] for key in city.parts}, middle)
    fixed_places[name] = [float(v) * PIXELS for v in middle]
    fixed_lights[name] = [(x - middle[0], y - middle[1], *others) for x, y, *others in lights]
    lights.clear()
    city = Model()


# ---------------------------------------------------------------- the seafront: lamps, a quay, and the platform of the Ferris wheel
cross_2d = lambda a, b: a[0] * b[1] - a[1] * b[0]
quay = smooth_path([(x, y) for x, y in SHORE], 9, False)
for a, b in zip(quay[:-1], quay[1:]):
    way = (b - a) / np.linalg.norm(b - a)
    inland = np.array([-way[1], way[0]])
    if a[1] > 1500 and b[1] > 1500:
        continue
    # Land is on the left of the path when it goes north, east, then south.
    if height[min(CELLS, max(0, int((a + inland * 14)[1] / STEP))), min(CELLS, max(0, int((a + inland * 14)[0] / STEP)))] < -10:
        inland = -inland
    top = 2.1
    corners = [(*a, -4), (*b, -4), (*b, top + 0.35), (*a, top + 0.35)]
    outside = -inland
    # Seen from the sea.
    if cross_2d(way, outside) > 0:
        corners = [corners[1], corners[0], corners[3], corners[2]]
    city.face('plain', corners, shades=[(0.02, 0.022, 0.03)] * 2 + [(0.16, 0.16, 0.19)] * 2)
    a2, b2 = a + inland * 11, b + inland * 11
    flat = [(*a, top + 0.3), (*b, top + 0.3), (*b2, top - 0.1), (*a2, top - 0.1)]
    if cross_2d(b - a, inland) > 0:
        flat = [flat[1], flat[0], flat[3], flat[2]]
    city.face('plain', flat, shade=(0.13, 0.13, 0.15))
    if 560 < a[1] < 1000 and a[0] < 420 or a[1] < 640:
        ax, ay = a + inland * 0.6
        city.neon(ax, ay, top + 0.4, ax, ay, top + 1.3, 0.16, WARM)

save_fixed('quay')

# ---------------------------------------------------------------- the bridge over the bay
deck = range(RAMP - 2, OLD_TOWN + 8, 3)
for index in deck:
    i, j = index % COUNT, (index + 3) % COUNT
    corner = lambda k, side, down: (*edge(k, side), road[k, 2] - down)
    thick = min(1.5, max(0.5, road[i, 2] - 3))
    for side in (-1, 1):
        a, b = corner(i, side * 7.1, thick), corner(j, side * 7.1, thick)
        c, d = corner(j, side * 7.1, -0.35), corner(i, side * 7.1, -0.35)
        city.face('plain', [a, b, c, d] if side > 0 else [b, a, d, c], shade=(0.13, 0.14, 0.18))
        u = (PALETTE.index(CYAN) + 0.5) / 10
        a, b = corner(i, side * 7.14, 0.55), corner(j, side * 7.14, 0.55)
        c, d = corner(j, side * 7.14, 0.3), corner(i, side * 7.14, 0.3)
        city.face('neon', [a, b, c, d], (u, 0.5, u, 0.5))
        inner, outer = corner(i, side * 5.7, 0.05), corner(j, side * 5.7, 0.05)
        c, d = corner(j, side * 7.1, 0.05), corner(i, side * 7.1, 0.05)
        city.face('plain', [inner, outer, c, d] if side > 0 else [outer, inner, d, c], shade=(0.09, 0.09, 0.11))
    city.face('plain', [corner(i, 7.1, thick), corner(i, -7.1, thick), corner(j, -7.1, thick), corner(j, 7.1, thick)], shade=(0.05, 0.055, 0.075))
PYLONS = [at(870, 1167), at(560, 1150)]
for index in range(RAMP + 6, OLD_TOWN - 4, 19):
    if min(abs(index - pylon) for pylon in PYLONS) < 16 or PYLONS[0] < index < PYLONS[1]:
        continue
    x, y = road[index, :2]
    cell = (min(CELLS, int(y / STEP)), min(CELLS, int(x / STEP)))
    base = max(height[cell], -6) - 2
    city.box('plain', x, y, base, 2.6, 5, road[index, 2] - 1.3 - base, angles[index], (0.1, 0.105, 0.13), tops=False)
for pylon in PYLONS:
    angle, z = angles[pylon], road[pylon, 2]
    top = z + 62
    for side in (-1, 1):
        bx, by = edge(pylon, side * 11.5)
        tx, ty = edge(pylon, side * 3.2)
        parts = 14
        for part in range(parts):
            t0, t1 = part / parts, (part + 1) / parts
            low_z, high_z = -6 + (top + 6) * t0, -6 + (top + 6) * t1
            lean = lambda level: np.clip((level - z) / 62, 0, 1) ** 1.2
            m = lean((low_z + high_z) / 2)
            glow = 0.12 + 0.5 * smoothstep((low_z + high_z) / 2, z - 4, z + 14) * (1 - 0.6 * smoothstep((low_z + high_z) / 2, z + 10, top))
            city.box('plain', bx + (tx - bx) * m, by + (ty - by) * m, low_z, 4.4 - 1.6 * t0, 3.2 - 1 * t0, high_z - low_z + 0.6, angle, np.array((0.62, 0.7, 1)) * glow)
        city.neon(*edge(pylon, side * 9.7, -2.4), z + 1, *edge(pylon, side * 2.2, -1.5), top, 0.4, CYAN)
        city.neon(*edge(pylon, side * 9.7, 2.4), z + 1, *edge(pylon, side * 2.2, 1.5), top, 0.4, CYAN)
        # The cables, in the colors of the sunrise.
        for number in range(1, 15):
            for way in (-1, 1):
                along = number * 9.2
                end = pylon + way * int(along / 2)
                ex, ey = edge(end, side * 7)
                hue = (CYAN, BLUE, VIOLET, VIOLET, PINK, PINK, PINK)[min(6, number // 2)]
                sx, sy = edge(pylon, side * 3)
                city.neon(sx, sy, top - 3 - (14 - number) * 2.1, ex, ey, road[end % COUNT, 2] + 0.3, 0.13, hue)
                if number % 3 == 0:
                    add_light(ex, ey, road[end % COUNT, 2] + 8, hue, 0.5, 1.2, 16)
    for level in (0.52, 0.97):
        x, y = road[pylon, :2]
        city.box('plain', x, y, z + 62 * level, 2.4, 14 - 7 * level, 2, angle, (0.2, 0.23, 0.34), bottom=True)
    city.neon(*road[pylon, :2], top + 1, *road[pylon, :2], top + 4, 1.4, RED)

save_fixed('bridge')

# ---------------------------------------------------------------- the tunnel, with rings of light going from orange to blue
ring_colors = [np.array(hue, float) for hue in (AMBER, RED, PINK, VIOLET, BLUE, CYAN)]
hue_at = lambda t: ring_colors[min(4, int(t * 5))] * (1 - (t * 5 - min(4, int(t * 5)))) + ring_colors[min(4, int(t * 5)) + 1] * (t * 5 - min(4, int(t * 5)))
arch = [(-8.2, -0.6), (-8.2, 3.6), (-7.2, 5.8), (-4.6, 7.4), (0, 8), (4.6, 7.4), (7.2, 5.8), (8.2, 3.6), (8.2, -0.6)]
inside = lambda index, point: (*beside(index, point[0]), road[index % COUNT, 2] + point[1])
for index in range(TUNNEL, PORT, 2):
    t = (index - TUNNEL) / (PORT - TUNNEL)
    phase = (index - TUNNEL) % 8
    tint = hue_at(t) / 255
    near = [0.42, 0.24, 0.17, 0.24][phase // 2], [0.24, 0.17, 0.24, 0.42][phase // 2]
    for p, q in zip(arch[:-1], arch[1:]):
        city.face('plain', [inside(index, p), inside(index + 2, p), inside(index + 2, q), inside(index, q)],
                  shades=[(tint * 0.8 + 0.2) * near[k] * 1.7 for k in (0, 1, 1, 0)])
    if phase == 0:
        u = (PALETTE.index((AMBER, RED, PINK, VIOLET, BLUE, CYAN)[min(5, int(t * 6))]) + 0.5) / 10
        for p, q in zip(arch[:-1], arch[1:]):
            p, q = [(v[0] * 0.985, v[1] - 0.06) for v in (p, q)]
            a, b = inside(index, p), inside(index, q)
            way = direction[index % COUNT] * 0.32
            city.face('neon', [(a[0] + way[0], a[1] + way[1], a[2]), a, b, (b[0] + way[0], b[1] + way[1], b[2])], (u, 0.5, u, 0.5))
        add_light(*road[index % COUNT, :2], road[index % COUNT, 2] + 7.6, hue_at(t), 1.0, 8, 0.8, 9)
        for side in (-1, 1):
            add_light(*beside(index, side * 8), road[index % COUNT, 2] + 3, hue_at(t), 0.55, 0.6, 5)
concrete = np.asarray(Image.open(os.path.join(STORE, '3D Cubes', 'AmbientCG', 'ambientcg-concrete-034-color.jpg')).convert('RGB').resize((512, 512), Image.LANCZOS)).astype(float)
joints = np.minimum(np.indices((512, 512))[0] % 256, np.indices((512, 512))[1] % 128) < 2
concrete[joints] *= 0.45
MATERIALS['concrete'] = {'image': encoded(Image.fromarray(concrete.astype('u1'))), 'rough': 0.6}
for index, way in ((TUNNEL, -1), (PORT, 1)):  # The entrances: a wall around the arch, lighted by its neon tubes.
    z, hue = road[index % COUNT, 2], AMBER if way < 0 else CYAN
    spot = lambda side, h, out=0.0: (*edge(index, side, way * (1.0 + out)), z + h)
    glow = lambda side, h: (0.035 + 0.5 * math.exp(-max(0, math.hypot(side, h - 2) - 8) / 3.2)) * (0.35 + 0.65 * np.array(hue) / 255)
    columns = np.r_[np.linspace(-24, -8.4, 7), np.linspace(-7.2, 7.2, 9), np.linspace(8.4, 24, 7)]
    top_at = lambda side: float(np.interp(side, [p[0] for p in arch[1:-1]], [p[1] for p in arch[1:-1]])) if abs(side) < 8.3 else -2.0
    for a, b in zip(columns[:-1], columns[1:]):
        for part in range(5):
            low_a, low_b = [top_at(s) + (13 - top_at(s)) * part / 5 for s in (a, b)]
            high_a, high_b = [top_at(s) + (13 - top_at(s)) * (part + 1) / 5 for s in (a, b)]
            points = [(a, low_a), (b, low_b), (b, high_b), (a, high_a)]
            if way > 0:
                points = [points[1], points[0], points[3], points[2]]
            city.face('concrete', [spot(*p) for p in points], uvs=[(p[0] / 8, -p[1] / 8) for p in points], shades=[glow(*p) for p in points])
    angle = angles[index % COUNT]
    for side in (-24.6, 24.6):  # Pillars, and a beam on the wall.
        city.box('concrete', *edge(index, side, way * 0.9), z - 2, 2.4, 1.6, 16, angle, (0.09, 0.09, 0.1), uv=lambda length, high: (0, 0, length / 8, high / 8))
    city.box('concrete', *edge(index, 0.001, way * 0.9), z + 13, 2.4, 51, 1.2, angle, (0.1, 0.1, 0.115), uv=lambda length, high: (0, 0, length / 8, high / 8), bottom=True)
    for side in np.arange(-22, 23, 4.4):
        if abs(side) > 9:
            city.box('neon', *edge(index, side, way * 1.3), z + 12.6, 0.3, 1.6, 0.16, angle, uv=lambda *_: ((PALETTE.index(hue) + 0.5) / 10, 0.5) * 2, tops=False)
    ring = [(*edge(index, p[0] * 1.03, way * 1.2), z + p[1] + 0.2) for p in arch]
    for a, b in zip(ring[:-1], ring[1:]):
        city.neon(*a, *b, 0.45, hue)
    sign('wide%d' % (4 if way < 0 else 0), *edge(index, 0, way * 1.25), z + 9, 13, 3.6, angle + (math.pi if way < 0 else 0), both=False, reflected=1)
for index in range(TUNNEL + 1, PORT - 1, 4):  # The outside of the tunnel.
    z, angle = road[index, 2], angles[index]
    city.box('concrete', *road[index, :2], z + 8.1, 9.6, 26, 0.6, angle, (0.09, 0.09, 0.1), uv=lambda length, high: (0, 0, length / 8, high / 8))
    for side in (-1, 1):
        city.box('concrete', *beside(index, side * 12.6), z - 2, 9.6, 1, 10.1, angle, (0.1, 0.1, 0.115), uv=lambda length, high: (0, 0, length / 8, high / 8), tops=False)
        city.neon(*beside(index, side * 13.15, -4.4), z + 7.7, *beside(index, side * 13.15, 4.4), z + 7.7, 0.14, VIOLET)
save_fixed('tunnel')

# ---------------------------------------------------------------- small lights along the barriers
GUIDES = [(0, STREET, 1, WARM), (at(1104, 690), RAMP, 1, AMBER), (at(1104, 690), RAMP, -1, AMBER), (RAMP, OLD_TOWN, 1, BLUE), (RAMP, OLD_TOWN, -1, BLUE)]
for start, end, side, hue in GUIDES:
    for index in range(start, end, 5):
        x, y = edge(index, side * 6.32)
        city.neon(x, y, road[index, 2] + 0.98, x, y, road[index, 2] + 1.16, 0.16, hue)
save_fixed('barrier-lights')

# ---------------------------------------------------------------- objects
placed = {}  # Positions and angles, by object.
taken = []  # Rectangles on the ground, to keep buildings apart: center, axes, half sizes.
DEPTHS = {**{name: options[1] for name, options in STREET_BUILDINGS.items()}, **{'house-%d' % kind: 9 for kind in range(3)},
          'tower-offices': 26, 'tower-glass': 33, 'tower-hotel': 18, 'tower-flats': 17, 'tower-crown': 30, 'round-building': 23}
WIDTHS = {**{name: 12 for name in STREET_BUILDINGS}, **{'house-%d' % kind: 11.2 for kind in range(3)},
          'tower-offices': 30, 'tower-glass': 28, 'tower-hotel': 42, 'tower-flats': 26, 'tower-crown': 30, 'round-building': 23}


def ground_at(x, y):
    return float(ndimage.map_coordinates(height, [[min(CELLS, max(0, y / STEP))], [min(CELLS, max(0, x / STEP))]], order=1)[0])


def put(name, x, y, z, angle):
    """`angle` in radians: where the X axis of the model goes."""
    placed.setdefault(name, []).append([round(float(value), 1) for value in (x * PIXELS, y * PIXELS, z * PIXELS, math.degrees(angle) % 360)])


def put_building(name, x, y, angle, margin=0.2, from_road=3.2):
    """Nothing is done if there is no room."""
    along, across = DEPTHS[name] / 2, WIDTHS[name] / 2
    ax, ay = np.array((math.cos(angle), math.sin(angle))), np.array((-math.sin(angle), math.cos(angle)))
    corners = [np.array((x, y)) + ax * along * a + ay * across * b for a in (-1, 0, 1) for b in (-1, 0, 1)]
    for corner in corners:
        gaps = np.hypot(road[:, 0] - corner[0], road[:, 1] - corner[1])
        if gaps.min() < half_width[gaps.argmin()] + from_road:
            return False
    for center, bx, by, b_along, b_across in taken:
        away = center - (x, y)
        if all(abs(away @ axis) < abs(ax @ axis) * along + abs(ay @ axis) * across + abs(bx @ axis) * b_along + abs(by @ axis) * b_across + margin
               for axis in (ax, ay, bx, by)):
            return False
    if min(from_sea[min(CELLS, max(0, int(c[1] / STEP))), min(CELLS, max(0, int(c[0] / STEP)))] for c in corners) < 10:
        return False
    taken.append((np.array((x, y)), ax, ay, along, across))
    put(name, x, y, min(ground_at(*corner) for corner in corners) - 0.05, angle)
    return True


def to_road(index, side):
    """The angle of what looks at the road from its side."""
    return math.atan2(-right[index % COUNT, 1] * side, -right[index % COUNT, 0] * side)


def put_beside(name, index, side, gap, along=0, **options):
    x, y = beside(index, side * (half_width[index % COUNT] + gap + DEPTHS[name] / 2), along)
    return put_building(name, x, y, to_road(index, side), **options)


def put_thing(name, index, side, gap, along=0, turn=0.0, z=None):
    index %= COUNT
    x, y = beside(index, side * (half_width[index] + gap) if side else gap, along)
    put(name, x, y, ground_at(x, y) if z is None else z, (to_road(index, side) if side else angles[index]) + turn)


rng = np.random.default_rng(5)
taken.append((np.array((road[RAILWAY, 0], road[RAILWAY, 1] - 200)), np.array((1, 0)), np.array((0, 1)), 5.5, 195))
taken.append((np.array((road[RAILWAY, 0], road[RAILWAY, 1] + 60)), np.array((1, 0)), np.array((0, 1)), 5.5, 55))
# The great crossing: the round building, screens, and a street on both sides.
for side, name in ((-1, 'round-building'), (1, 'electronics')):
    put_beside(name, CROSSING + (12 if side < 0 else 11), side, 5)
for side, name in ((-1, 'karaoke'), (1, 'boutique')):
    put_beside(name, CROSSING - 10, side, 5)
for way in (-1, 1):
    put_thing('crosswalk', CROSSING + way * 6, 0, 0, z=road[CROSSING + way * 6, 2] + 0.09)
for side in (-1, 1):
    x, y = beside(CROSSING, side * (half_width[CROSSING] + 3))
    put('crosswalk', x, y, ground_at(x, y) + 0.14, angles[CROSSING] + math.pi / 2)
    put_thing('traffic-light', CROSSING + (8 if side < 0 else -8), side, 0.9)
    taken.append((beside(CROSSING, side * 60), direction[CROSSING], right[CROSSING], 9, 45))  # The side street.
    for far in (24, 42, 60, 78):  # Its buildings.
        for way in (-1, 1):
            name = ('ramen', 'cafe', 'sushi', 'books', 'konbini', 'arcade')[rng.integers(6)]
            x, y = beside(CROSSING, side * (half_width[CROSSING] + far), way * (9.6 + DEPTHS[name] / 2))
            put_building(name, x, y, angles[CROSSING] + (math.pi if way > 0 else 0))
    put_beside('tower-crown' if side < 0 else 'tower-glass', CROSSING, side, 112)
    put_thing('walkers-%d' % (side + 1), CROSSING, side, 5, 1)
    put_thing('screen-%d' % (1 + side), CROSSING - 10, side, 9, 0, z=ground_at(*beside(CROSSING - 10, side * 24)) + (SHOP_TALL + 6 * FLOOR + 0.6 if side > 0 else SHOP_TALL + 8 * FLOOR + 0.6))
# The neon street: a boulevard, then a narrower street after the crossing.
order = {-1: ['arcade', 'ramen', 'drugstore', 'cafe', 'books', 'karaoke', 'konbini', 'electronics', 'sushi', 'boutique'],
         1: ['drugstore', 'konbini', 'karaoke', 'sushi', 'electronics', 'ramen', 'boutique', 'arcade', 'cafe', 'books']}
for side in (-1, 1):
    index, count = STREET - 4, 0
    while index < TUNNEL - 9:
        if RAILWAY - 4 <= index <= RAILWAY + 4:
            index += 1
            continue
        gap = 4.6 if index < CROSSING else 3.6
        name = order[side][count % 10]
        if put_beside(name, index, side, gap, from_road=2.6):
            count += 1
            # Neon signs on the front, over the ones of the shops.
            top = STREET_BUILDINGS[name][0] * FLOOR + SHOP_TALL
            z = ground_at(*beside(index, side * (half_width[index] + gap + 2)))
            if count % 3 == 0 and top > 24:
                put_thing('neon-sign-%d' % (4 + count // 3 % 4), index, side, gap, 0, z=z + top - 7)
            elif count % 3 == 1 and top > 15:
                put_thing('neon-sign-%d' % (count // 3 % 4), index, side, gap, 3.1 if count % 2 else -3.1, z=z + min(top - 9, 9))
            index += 6
        else:
            index += 1
for number, index in enumerate(range(STREET + 6, TUNNEL - 12, 15)):  # Towers behind.
    side = 1 if number % 2 else -1
    put_beside(('tower-offices', 'tower-hotel', 'tower-glass', 'tower-flats', 'tower-crown')[number % 5], index, side, 24 + rng.uniform(0, 6), margin=1.5)
# The railway goes over the street, then over the sea and under the bridge.
RAILS = [road[RAILWAY, 0], 60, 1356]  # X, and where it starts and ends.
for number in range(27):
    put('viaduct', RAILS[0], RAILS[1] + 24 + number * 48, road[RAILWAY, 2] - 0.2, 0)
for index in range(CROSSING + 34, TUNNEL - 12, 13):
    put_thing('string-of-lights', index, 0, 0, z=road[index, 2] - 0.3)
put_thing('footbridge', STREET + 38, 0, 0, z=road[STREET + 38, 2] - 0.3)
for number in range(46):
    index = int(rng.integers(STREET, TUNNEL - 8))
    put_thing('walkers-%d' % (number % 3), index, 1 if number % 2 else -1, 2.4 + rng.uniform(-0.4, 0.4))
for index, side in ((STREET + 21, 1), (CROSSING + 47, -1), (TUNNEL - 26, 1), (at(306, 760), 1)):
    put_thing('vending-machines', index, side, 3.4 if index > CROSSING else 4.3)

# The seafront: hotels on the other side of the road, with shops between them.
index, count = 6, 0
while index < STREET - 12:
    name = ('tower-hotel', 'cafe', 'konbini', 'tower-flats', 'sushi', 'boutique', 'tower-offices', 'books', 'ramen')[count % 9]
    if put_beside(name, index, -1, 8 if name.startswith('tower') else 5, margin=1.2):
        count += 1
        index += int(WIDTHS[name] / 4)
    index += 1
for number in range(12):
    put_thing('walkers-%d' % (number % 3), int(rng.integers(10, STREET - 10)), 1 if number % 3 == 0 else -1, rng.uniform(2, 3.5))
put_building('round-building', *beside(at(1035, 520), -60), to_road(at(1035, 520), -1))
put('radio-tower', 1090, 385, ground_at(1090, 385) - 0.3, 0.35)

# Over the tunnel.
for number, index in enumerate(range(TUNNEL + 9, PORT - 8, 13)):
    x, y = road[index, :2]
    put(('tower-flats', 'tower-hotel', 'tower-flats')[number % 3], x, y, road[index, 2] + 8.6, angles[index])
for index in range(TUNNEL + 4, PORT, 5):  # They stay on the ground.
    taken.append((road[index, :2], direction[index], right[index], 6, 19))

# The port: containers, cranes and a ship.
for gx in np.arange(1006, 1395, 16):
    for gy in np.arange(655, 1330, 19):
        name = ('high', 'low', 'long', 'mixed', 'pair')[rng.integers(5)]
        half = {'long': 8.3, 'pair': 2.8}.get(name, 4.2)
        spots = [(gx + a, gy + b) for a in (-6.1, 0, 6.1) for b in (-half, 0, half)]
        gaps = [np.hypot(road[:, 0] - x, road[:, 1] - y) for x, y in spots]
        gap = min(v.min() - half_width[v.argmin()] for v in gaps)
        cell = (min(CELLS, int(gy / STEP)), min(CELLS, int(gx / STEP)))
        if gap < 5 or gap > 48 or from_sea[cell] < 24 or height[cell] > 6.5 or rng.uniform() < 0.12:
            continue
        put('containers-' + name, gx, gy, min(ground_at(*spot) for spot in spots) - 0.05, math.pi * rng.integers(2))
for cx, cy in ((1002, 760), (1002, 830), (1002, 905), (1012, 1120)):
    put('crane', cx, cy, 2, 0)
put('cargo-ship', 958, 840, 0, math.pi / 2)
for number, index in enumerate(range(at(1108, 700), RAMP - 10, 26)):
    put_thing('port-mast', index, 1 if number % 2 else -1, 3.2)

# The old town.
for side in (-1, 1):
    index, count = at(120, 1210) + (0 if side < 0 else 3), side
    while index < COUNT + 2:
        if beside(index, side * 12)[0] < 292 and put_beside('house-%d' % (count % 3), index, side, 2.6, from_road=1.6):
            count += 1
            index += 5
        else:
            index += 1
for index in range(at(140, 1235), COUNT - 6, 11):
    put_thing('string-of-lanterns', index, 0, 0, z=road[index % COUNT, 2] - 0.6)

# Street lamps and road signs.
for number, index in enumerate(range(4, CROSSING + 20, 16)):
    for side in ((-1, 1) if index > STREET - 6 else ((-1, 1)[number % 2],)):
        if abs(index - CROSSING) > 9:
            put_thing('street-lamp-warm', index, side, 1.6)
for number, index in enumerate(range(PORT + 6, RAMP, 15)):
    put_thing('street-lamp-cool', index, 1 if number % 2 else -1, 1.9)
for number, index in enumerate(range(RAMP, OLD_TOWN, 19)):
    put_thing('street-lamp-white', index, 1 if number % 2 else -1, 0.9, z=road[index, 2] - 0.3)
for number, index in enumerate((at(1140, 1040), at(400, 1172), at(380, 497))):
    put_thing('road-sign-%d' % (number % 2), index, 0, 0, turn=math.pi, z=road[index, 2] - 0.6)

# ---------------------------------------------------------------- lights of the city in the sea, and the skyline
sea_lights = Model()
STREAKS = {'light': reflection_streaks(), 'strength': 1.0, 'color': [0, 0, 0, 1], 'double': True}
run = 0
for a, b in zip(quay[:-1], quay[1:]):
    length = np.linalg.norm(b - a)
    if a[1] < 1300:
        bright = 34 if a[0] < 900 else 26
        way = (b - a) / length
        out = np.array([way[1], -way[0]])
        test = (a + out * 14) / STEP
        if height[min(CELLS, max(0, int(test[1]))), min(CELLS, max(0, int(test[0])))] > -10:
            out = -out
        p, q = a + out * 1.2, b + out * 1.2
        sea_lights.face('streaks', [(*p, -bright), (*q, -bright), (*q, 0.1), (*p, 0.1)], (run / 90, 0, (run + length) / 90, 1))
    run += length
for index in range(at(1000, 1192), at(360, 1185), 4):  # Under the bridge.
    p, q = road[index, :2], road[index + 4, :2]
    sea_lights.face('streaks', [(*p, -30), (*q, -30), (*q, 0.1), (*p, 0.1)], (index / 60, 0, (index + 4) / 60, 1))
seeds = np.random.default_rng(12)
rng = seeds
for number in range(120):  # Low buildings along the other shore.
    turn = number / 120 * 2 * math.pi
    if 0.62 < turn < 2.35:
        continue
    x, y = 700 + math.cos(turn) * 1330, 700 + math.sin(turn) * 1330
    sea_lights.box('flats', x, y, -1, 72, 20, seeds.uniform(8, 17), turn + math.pi / 2, (0.5, 0.5, 0.6), windows(), tops=False)
for number in range(330):
    turn = seeds.uniform(0, 2 * math.pi)
    far = seeds.uniform(1350, 2300)
    x, y = 700 + math.cos(turn) * far, 700 + math.sin(turn) * far
    if 0.62 < turn < 2.35 and seeds.uniform() < 0.75:
        continue  # The open sea, in the south.
    cluster = 0.5 + 0.5 * math.sin(turn * 5) * math.sin(turn * 3 + 1)
    tall = seeds.uniform(25, 70) + 170 * cluster ** 2 * seeds.uniform(0.2, 1)
    width = seeds.uniform(30, 60)
    sea_lights.box(seeds.choice(['office', 'glass']), x, y, -2, width, width, tall, turn + math.pi / 2, (0.5, 0.5, 0.6), windows(), tops=False)
    if tall > 120:
        sea_lights.neon(x, y, tall, x, y, tall + 9, 4, RED)
sea_lights.save('neon-skyline', {**{k: MATERIALS[k] for k in ('office', 'glass', 'flats', 'neon')}, 'streaks': STREAKS}, CENTER)

# ---------------------------------------------------------------- the Ferris wheel: a wheel turning, on its stand
WHEEL_RADIUS = 27
wheel = Model()
point = lambda angle, radius, depth=0: (math.cos(angle) * radius, depth, math.sin(angle) * radius)
for number in range(48):
    a0, a1 = number / 48 * 2 * math.pi, (number + 1) / 48 * 2 * math.pi
    for depth in (-1.6, 1.6):
        wheel.neon(*point(a0, WHEEL_RADIUS, depth), *point(a1, WHEEL_RADIUS, depth), 0.34, (PINK, VIOLET, CYAN)[number // 2 % 3])
        wheel.neon(*point(a0, WHEEL_RADIUS * 0.62, depth), *point(a1, WHEEL_RADIUS * 0.62, depth), 0.22, WHITE)
    if number % 2 == 0:
        for part in range(5):
            r0, r1 = 1.5 + part * (WHEEL_RADIUS - 1.5) / 5, 1.5 + (part + 0.86) * (WHEEL_RADIUS - 1.5) / 5
            wheel.neon(*point(a0, r0, -1.6 + 3.2 * (number % 4 // 2)), *point(a0, r1, -1.6 + 3.2 * (number % 4 // 2)), 0.24, (CYAN, BLUE, VIOLET, PINK, AMBER)[part])
        x, _, z = point(a0, WHEEL_RADIUS + 1.7)
        # Round cabins look right whatever their angle.
        for part in range(8):
            b0, b1 = part / 8 * 2 * math.pi, (part + 1) / 8 * 2 * math.pi
            cabin = lambda b, depth: (x + math.cos(b) * 1.35, depth, z + math.sin(b) * 1.35)
            wheel.face('plain', [cabin(b0, -1.1), cabin(b0, 1.1), cabin(b1, 1.1), cabin(b1, -1.1)][::-1], shade=np.array(PALETTE[number // 2 % 10]) / 255 * 0.5)
        for depth in (-1.12, 1.12):
            wheel.neon(x - 0.8, depth, z, x + 0.8, depth, z, 1.4, WARM)
wheel.save('ferris-wheel', {'plain': PLAIN, 'neon': NEON})
stand = Model()
for side in (-1, 1):
    for way in (-1, 1):
        for part in range(8):
            t0, t1 = part / 8, (part + 1) / 8
            stand.box('plain', way * 13 * (1 - (t0 + t1) / 2), side * 4.2, 30 * t0, 1.7, 0.9, 30 / 8 + 0.4, 0, (0.3, 0.3, 0.42))
        stand.neon(way * 13, side * 4.8, 0.5, 0, side * 4.8, 30, 0.3, WHITE)
stand.box('plain', 0, 0, 28.6, 2.6, 10.5, 2.8, 0, (0.4, 0.4, 0.5))
stand.box('plain', 0, 0, -6, 46, 20, 6.4, 0, (0.13, 0.13, 0.16))
stand.box('shops', 0, -8, 0.4, 21, 3, 4, 0, uv=lambda length, _: (0.25, 0, 0.25 + 4 / 12, 1), tops=True)
stand.save('ferris-wheel-stand', {'plain': PLAIN, 'neon': NEON, 'shops': MATERIALS['shops']})

# ---------------------------------------------------------------- the hologram of a carp, swimming over the street
KOI = 24
picture = np.zeros((256, 512, 3))
rows, columns = np.mgrid[0:256, 0:512]
scale = np.abs(np.sin(columns / 512 * 46 + (rows // 14 % 2) * 1.57)) * 0.7 + (rows % 14 < 3) * 0.6
patches = smoothstep(blur(np.random.default_rng(4).standard_normal((256, 512)), 26, mode='wrap') * 26 * 3.2, 0.15, 0.5)[..., None]
picture = (np.array([255, 70, 130]) * patches + np.array([60, 205, 255]) * (1 - patches)) * (0.35 + 0.65 * scale[..., None] * 0.9)
picture *= (0.72 + 0.28 * (rows % 6 < 4))[..., None]
KOI_LOOK = {'light': encoded(Image.fromarray(picture.clip(0, 255).astype('u1'))), 'strength': 1.5, 'color': [0.05, 0.1, 0.16, 0.5], 'blend': True, 'double': True}
koi = Model()
body = lambda t: (0.02 + 1.0 * math.sin(math.pi * min(1, t * 0.93 + 0.05)) ** 0.8 * (1 - 0.62 * t)) * KOI * 0.125
for ring in range(26):
    t0, t1 = ring / 26, (ring + 1) / 26
    for part in range(16):
        a0, a1 = part / 16 * 2 * math.pi, (part + 1) / 16 * 2 * math.pi
        spot = lambda t, a: ((0.5 - t) * KOI, math.cos(a) * body(t) * 0.74, math.sin(a) * body(t))
        koi.face('koi', [spot(t0, a0), spot(t1, a0), spot(t1, a1), spot(t0, a1)], uvs=[(t0, part / 16), (t1, part / 16), (t1, part / 16 + 1 / 16), (t0, part / 16 + 1 / 16)])
fin = lambda *corners: koi.face('koi', [(x * KOI, y * KOI, z * KOI) for x, y, z in corners], (0.1, 0.1, 0.5, 0.4))
for step in range(5):
    t0, t1 = step / 5, (step + 1) / 5
    for way in (1, -1):  # The tail.
        fin((-0.48 - 0.24 * t0, 0, way * 0.02), (-0.48 - 0.24 * t1, 0, way * 0.02 * (1 - t1)), (-0.48 - 0.27 * t1, 0, way * (0.03 + 0.17 * t1)), (-0.48 - 0.27 * t0, 0, way * (0.03 + 0.17 * t0)))
fin((0.14, 0, 0.11), (-0.18, 0, 0.09), (-0.24, 0, 0.17), (0.06, 0, 0.22))
for way in (1, -1):
    fin((0.24, way * 0.08, -0.04), (0.14, way * 0.08, -0.05), (0.04, way * 0.26, -0.1), (0.17, way * 0.25, -0.08))
    for step in range(3):  # Whiskers.
        fin((0.47 + 0.025 * step, way * (0.03 + 0.02 * step), -0.03 - 0.01 * step), (0.47 + 0.025 * step, way * (0.03 + 0.02 * step), -0.024 - 0.01 * step),
            (0.495 + 0.025 * step, way * (0.05 + 0.02 * step), -0.034 - 0.01 * step), (0.495 + 0.025 * step, way * (0.05 + 0.02 * step), -0.04 - 0.01 * step))
places = np.concatenate(koi.parts['koi'][0])
back = np.clip(0.42 - places[:, 0] / KOI, 0, None) ** 1.6 * KOI * 0.075
phase = places[:, 0] / KOI * 5.2
moves = [np.stack([np.zeros(len(places)), back * shape(phase), np.zeros(len(places))], 1) for shape in (np.sin, np.cos)]
koi.save('hologram-koi', {'koi': KOI_LOOK}, extra={'koi': moves})

# ---------------------------------------------------------------- lights of the car
car_lights = Model()
for side in (-1, 1):
    car_lights.face('beam', [(2.15, side * 0.62 - 0.12, 0), (2.15, side * 0.62 + 0.12, 0), (17, side * 1.5 + 1.7, -0.5), (17, side * 1.5 - 1.7, -0.5)],
                    uvs=[(0.42, 1), (0.58, 1), (1, 0), (0, 0)])
    for lamp_side, size in ((0.655, 0.12), (0.47, 0.095)):  # Round lamps at the back.
        for part in range(8):
            a0, a1 = part / 8 * 2 * math.pi, (part + 1) / 8 * 2 * math.pi
            spot = lambda a, r: (-2.31, side * lamp_side + math.cos(a) * r, 0.66 + math.sin(a) * r)
            car_lights.face('tail', [spot(a0, size), spot(a1, size), spot(a1, size * 0.35), spot(a0, size * 0.35)])
    car_lights.neon(2.16, side * 0.62 - 0.17, 0, 2.16, side * 0.62 + 0.17, 0, 0.13, WHITE)
rows, columns = np.mgrid[0:128, 0:128] / 127
shape = np.exp(-((columns - 0.5) / 0.2) ** 2) * smoothstep(rows, 0, 0.95) ** 1.5 * (1 - 0.7 * smoothstep(rows, 0.8, 1))
beam = np.dstack([np.full((128, 128), v) for v in (255, 238, 205)] + [shape * 80]).clip(0, 255).astype('u1')
output = io.BytesIO()
Image.fromarray(beam, 'RGBA').save(output, 'WEBP', quality=90)
tail = io.BytesIO()
Image.new('RGB', (8, 8), (255, 12, 8)).save(tail, 'WEBP', lossless=True)
car_lights.save('car-lights', {'neon': NEON, 'tail': {'light': tail.getvalue(), 'strength': 1.0, 'color': [0.1, 0, 0, 1], 'double': True}, 'beam': {'image': output.getvalue(), 'light': output.getvalue(), 'strength': 0.2, 'blend': True, 'double': True}})

# The largest models are compressed: 6 times smaller.
for name in ('bay-bridge', 'bay-tunnel', 'bay-quay', 'neon-skyline'):
    path = os.path.join(ASSETS, name + '.glb')
    subprocess.run(['npx', '--yes', '@gltf-transform/cli', 'draco', path, path, '--quantize-position', '16', '--quantize-normal', '8',
                    '--quantize-texcoord', '14', '--quantize-color', '8'], check=True, stdout=subprocess.DEVNULL)

# ---------------------------------------------------------------- pictures of the ground, the road and the sky
if STORE:
    concrete = Image.open(os.path.join(STORE, '3D Cubes', 'AmbientCG', 'ambientcg-concrete-034-color.jpg')).convert('RGB').resize((512, 512), Image.LANCZOS)
    pavement = concrete.point(lambda value: int(value * 0.62))
    draw = ImageDraw.Draw(pavement)
    for step in range(0, 512, 64):
        draw.line((0, step, 512, step), fill=(38, 38, 42), width=2)
        for row in range(8):
            shift = step + (32 if row % 2 else 0)
            draw.line((shift % 512, row * 64, shift % 512, row * 64 + 64), fill=(38, 38, 42), width=2)
    pavement.save(os.path.join(ASSETS, 'ground-pavement.webp'), quality=80, method=6)
    highway = np.asarray(Image.open(os.path.join(STORE, '3D Road', 'Roads', 'road-highway-color.jpg')).convert('RGB').resize((1024, 1024), Image.LANCZOS)).astype(float)
    light = highway.mean(-1, keepdims=True)
    mark = smoothstep(light, 120, 175)
    dark = highway * 0.62 + np.array([2, 4, 10])
    Image.fromarray((dark * (1 - mark) + (highway * 1.12) * mark).clip(0, 255).astype('u1')).save(os.path.join(ASSETS, 'road-city.webp'), quality=80, method=6)
    # The boulevard: 4 lanes of 5.5 meters, on 12 meters.
    asphalt = np.asarray(Image.open(os.path.join(STORE, '3D Cubes', 'AmbientCG', 'ambientcg-asphalt-010-color.jpg')).convert('RGB').resize((512, 512), Image.LANCZOS)).astype(float)
    asphalt = np.tile(asphalt, (1, 2, 1))
    asphalt = asphalt / asphalt.mean() * dark.mean() * (1 - 0.12 * np.cos(np.arange(1024) / 128 * 2 * np.pi)[None, :, None])  # Darker where wheels go.
    marks = Image.new('RGBA', (1024, 512))
    draw = ImageDraw.Draw(marks)
    for center in (26, 997):
        draw.rectangle((center - 4, 0, center + 4, 512), fill=(196, 200, 206, 235))
    for center in (505, 519):
        draw.rectangle((center - 3, 0, center + 3, 512), fill=(214, 138, 40, 235))
    for center in (268, 756):
        draw.rectangle((center - 3, 0, center + 3, 256), fill=(196, 200, 206, 235))
    marks = np.asarray(marks).astype(float)
    worn = 0.62 + 0.38 * smoothstep(blur(np.random.default_rng(8).standard_normal((512, 1024)), 3, mode='wrap') * 9, -1, 0.4)
    cover = marks[..., 3:] / 255 * worn[..., None]
    Image.fromarray((asphalt * (1 - cover) + marks[..., :3] * cover).clip(0, 255).astype('u1')).save(os.path.join(ASSETS, 'road-boulevard.webp'), quality=82, method=6)
    for name in ('Front', 'Right', 'Back', 'Left', 'Top', 'Bottom'):
        face = np.asarray(Image.open(os.path.join(STORE, '3D Skyboxes', 'Hazy Dusk_%s.jpg' % name)).convert('RGB').resize((768, 768), Image.LANCZOS)).astype(float) / 255
        light = face.mean(-1, keepdims=True)
        rise = np.linspace(1, 0, 768)[:, None, None] if name not in ('Top', 'Bottom') else np.full((768, 1, 1), 1.0 if name == 'Top' else 0.4)
        # From the violet glow of the city to a dark blue night, with the shape of the clouds.
        horizon = np.exp(-((rise - 0.5) / 0.17) ** 2)
        clouds = np.clip((light - 0.3) * 1.5, 0, 1) ** 1.3
        tint = np.array([0.045, 0.075, 0.15]) * (1 - horizon) + np.array([0.27, 0.17, 0.30]) * horizon
        night = tint * (0.45 + 1.25 * clouds) + np.array([0.012, 0.016, 0.04])
        if name == 'Bottom':
            night = np.full_like(night, 1) * np.array([0.03, 0.03, 0.05])
        Image.fromarray((np.clip(night, 0, 1) * 255).astype('u1')).save(os.path.join(ASSETS, 'night-%s.webp' % name.lower()), quality=84, method=6)

# ---------------------------------------------------------------- the sound of the rain: noise, and drops near the camera
def make_rain():
    rate, seconds = 32000, 8
    count = rate * seconds
    channels = []
    for channel in range(2):
        seeds = np.random.default_rng(60 + channel)
        spectrum = np.fft.rfft(seeds.standard_normal(count))
        frequency = np.fft.rfftfreq(count, 1 / rate)
        shape = np.exp(-(np.log((frequency + 1) / 1900) / 1.25) ** 2)
        rain = np.fft.irfft(spectrum * shape, count)
        rain /= rain.std()
        for _ in range(900):
            start, tone, size = seeds.integers(count), seeds.uniform(1400, 5200), int(rate * seeds.uniform(0.004, 0.02))
            time = np.arange(size) / rate
            rain[(start + np.arange(size)) % count] += np.sin(2 * np.pi * tone * time) * np.exp(-time * 420) * seeds.uniform(0.6, 3.2)
        channels.append(rain)
    sound = np.stack(channels, 1) * 0.11
    with tempfile.NamedTemporaryFile(suffix='.wav') as file:
        with wave.open(file.name, 'wb') as output:
            output.setnchannels(2)
            output.setsampwidth(2)
            output.setframerate(rate)
            output.writeframes((sound.clip(-1, 1) * 32767).astype('<i2').tobytes())
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', file.name, '-c:a', 'aac', '-b:a', '80k', os.path.join(ASSETS, 'rain.m4a')], check=True)


make_rain()

# ---------------------------------------------------------------- the file
row = lambda *values: ';'.join(('%.1f' % (value * PIXELS)).rstrip('0').rstrip('.') for value in values)
patch = noise(6, 40)
grid = lambda paint: encode_paint(np.where(paint < 0.05, 0, np.clip(paint, 0, 1))[:257, :257])
town_edge = old_town * free * (distance < 60)
for center, ax, ay, along, across in taken:
    away = np.stack([X - center[0], Y - center[1]], -1)
    away = np.maximum(np.abs(away @ ax) - along, np.abs(away @ ay) - across)
    free = free * smoothstep(away, 1, 5)
# Towers of the background: they are painted, and stay away from the road and from the other buildings.
inland = smoothstep(from_sea, 34, 40) * smoothstep(distance, 60, 66) * (height < 9) * ~((X > 985) & (Y > 600)) * smoothstep(-X, -1360, -1340) * smoothstep(X, 30, 50) * smoothstep(Y, 30, 50) * smoothstep(-Y, -900, -880)
downtown = np.exp(-((X - 700) / 330) ** 2 - ((Y - 330) / 170) ** 2)
paints = {'Blossoms': np.maximum(promenade * smoothstep(patch, -0.6, -0.1), old_town * smoothstep(patch, 0.25, 0.6) * 0.8 * (distance < 48)) * free,
          'NightCedars': np.maximum(park, old_town * smoothstep(-patch, 0.25, 0.5) * 0.5) * free,
          'OfficeTowers': inland * (0.25 + 0.5 * downtown), 'GlassTowers': inland * (0.05 + 0.75 * downtown), 'HomeTowers': inland * (0.6 - 0.4 * downtown),
          'NightBushes': np.maximum(old_town * 0.8 * smoothstep(-patch, -0.2, 0.3) * (distance < 40), promenade * 0.6) * free}
sections = lambda start, end, sides: ['%d;%d;%d' % (lengths[start] * PIXELS, lengths[end] * PIXELS, side) for side in sides]
result = {
    'road': '\n'.join('%s;%.2f;%.3f' % (row(*point), 0 if TUNNEL + 4 < i * 5 < PORT - 4 else 0.35, widths[i * 5]) for i, point in enumerate(road[::5])), 'length': LENGTH * PIXELS,
    'rails': '\n'.join(sections(0, CROSSING - 5, [1, -1]) + sections(CROSSING + 5, at(150, 1235), [1, -1])),
    'fences': '\n'.join(sections(at(150, 1235), COUNT, [1, -1])),
    'main': {'size': SIZE * PIXELS, 'z': LOWEST * PIXELS, 'depth': (HIGHEST - LOWEST) * PIXELS, 'resolution': CELLS,
             'data': encode_terrain((height - LOWEST) / (HIGHEST - LOWEST), layers, color)},
    'scatter': {name: grid(paint) for name, paint in paints.items()},
    'center': [CENTER[0] * PIXELS, CENTER[1] * PIXELS],
    'narrow': '\n'.join('%d-%d' % (lengths[start] * PIXELS, lengths[end] * PIXELS) for start, end in NARROW),
    'fixed_lights': {name: '\n'.join('%d;%d;%d;%s;%.2f;%d;%d;%d' % (
        round(x * PIXELS), round(y * PIXELS), round(z * PIXELS), hue, strength, max(4, round(width * PIXELS)), max(4, round(tall * PIXELS)), round(glow * PIXELS))
        for x, y, z, hue, strength, width, tall, glow in items) for name, items in fixed_lights.items()},
    'railway': [*(round(float(v) * PIXELS, 1) for v in (*RAILS, road[RAILWAY, 2] + 9.1))],
    'fixed_places': fixed_places, 'kit_lights': kit_lights, 'objects': placed,
    'wheel': [372 * PIXELS, 655 * PIXELS, 31 * PIXELS],
    'marks': {name: float(lengths[index] * PIXELS) for name, index in (
        ('street', STREET), ('crossing', CROSSING), ('railway', RAILWAY), ('tunnel', TUNNEL), ('port', PORT), ('ramp', RAMP), ('bridge', BRIDGE), ('bridge_end', BRIDGE_END), ('old_town', OLD_TOWN))},
}
json.dump(result, open(os.path.join(HERE, 'data', 'neon.json'), 'w'))
bend = np.abs(np.diff(np.unwrap(angles)))
grade = np.diff(road[:, 2]) / 2
print('%.0f m, tightest bend %.0f m, slope %.1f%% to %.1f%%, %d objects, %d KB' % (
    LENGTH, 2 / bend.max(), grade.min() * 100, grade.max() * 100, sum(map(len, placed.values())), os.path.getsize(os.path.join(HERE, 'data', 'neon.json')) // 1024))
print(result['marks'])
print({name: len(items) for name, items in placed.items()})
