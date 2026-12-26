# The models of Neon Bay, and its map. Run by make_neon.py.

sign_picture, sign_places = sign_atlas()
MATERIALS = {'plain': PLAIN, 'neon': NEON, 'signs': {'image': encoded(sign_picture.point(lambda v: v * 0.2), 60), 'light': encoded(sign_picture, 86), 'strength': 1.35, 'rough': 0.4},
             'containers': {'image': container_pictures(), 'rough': 0.55}}
for kind, strength in (('office', 0.95), ('flats', 0.95), ('glass', 1.15), ('machiya', 1.4)):
    wall, light = facade(kind)
    MATERIALS[kind] = {'image': wall, 'light': light, 'strength': strength, 'rough': 0.45 if kind == 'glass' else 0.8}
wall, light = shop_windows()
MATERIALS['shops'] = {'image': wall, 'light': light, 'strength': 1.05, 'rough': 0.5}
city = Model()
TILE = 25.6  # Meters covered by the picture of a facade.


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


# ---------------------------------------------------------------- the neon street: shops, signs and offices along the road
buildings = []  # x, y, radius: to keep them apart.
sign_count = 0
for side in (-1, 1):
    index = STREET + 4
    while index < TUNNEL - 8:
        width = rng.uniform(11, 21)
        steps = int(width / 2 / 2)
        middle = index + steps
        depth = rng.uniform(13, 18)
        offset = 10.6 + depth / 2
        x, y = beside(middle, side * offset)
        angle = angles[middle % COUNT]
        tall = rng.uniform(17, 48) if rng.uniform() < 0.75 else rng.uniform(52, 84)
        z = road[middle % COUNT, 2] - 1
        kind = rng.choice(['office', 'flats', 'glass'], p=[0.35, 0.4, 0.25])
        tint = rng.uniform(0.75, 1.25)
        city.box(kind, x, y, z + 5.2, width - 0.3, depth, tall, angle, (tint,) * 3, windows())
        shop = rng.integers(12)
        shops = max(1, round(width / 5.6))
        city.box('shops', x, y, z, width - 0.5, depth - 0.5, 5.2, angle, uv=lambda length, _: (shop / 12, 0, (shop + shops) / 12, 1), tops=False)
        # The light of the shops on the ground.
        fx, fy = beside(middle, side * 11)
        add_light(fx, fy, 2.6, [COOL, WARM, GREEN, WARM, AMBER, VIOLET, WHITE, PINK, CYAN, AMBER, RED, WHITE][(shop + shops // 2) % 12], 0.32, width * 0.8, 3.5, 5)
        # An awning, and signs over the pavement.
        ax, ay = beside(middle, side * 10)
        city.box('plain', ax, ay, z + 4.7, width - 1, 1.6, 0.18, angle, tuple(np.array(PALETTE[rng.integers(10)]) / 255 * 0.12))
        level = z + 6
        for part in range(rng.integers(1, 4)):
            along = rng.uniform(-width / 2 + 1, width / 2 - 1)
            high = rng.uniform(5.5, 10)
            if level + high > z + tall:
                break
            sx, sy = beside(middle, side * (9.6 - rng.uniform(0, 0.5)), along)
            sign('tall%d' % ((sign_count * 7 + 3) % 16), sx, sy, level, high * 0.26, high, angle, reflected=0.9)
            sign_count += 1
            level += high + rng.uniform(0.5, 2)
        if rng.uniform() < 0.4:
            sx, sy = beside(middle, side * 10.35)
            sign('wide%d' % (sign_count % 8), sx, sy, z + min(tall, 12) - 2, min(width * 0.75, 11), min(width * 0.75, 11) * 0.375, angle - side * math.pi / 2, both=False, reflected=0.6)
        if tall < 40 and rng.uniform() < 0.45:  # A screen on the roof.
            sx, sy = beside(middle, side * 12)
            sign('screen%d' % (sign_count % 4), sx, sy, z + 5.2 + tall + 0.6, 8, 10, angle + (0.5 if side > 0 else -0.5) + math.pi, both=True, reflected=0.8)
        if rng.uniform() < 0.6:  # Tubes of light along the edges of the building.
            hue = PALETTE[rng.choice([3, 4, 5, 8, 2])]
            for edge in (-1, 1):
                ex, ey = beside(middle, side * 10.5, edge * (width / 2 - 0.4))
                city.neon(ex, ey, z + 5.4, ex, ey, z + 5 + tall, 0.22, hue)
        buildings.append((x, y, max(width, depth) * 0.62))
        index += steps * 2 + (0 if rng.uniform() < 0.8 else 2)
# Bridges for pedestrians over the street, with large screens, and lines of small lamps.
for number, share in enumerate((0.2, 0.5, 0.8)):
    index = int(STREET + (TUNNEL - STREET) * share)
    (x, y), angle, z = road[index, :2], angles[index], road[index, 2] + 7.6
    city.box('plain', x, y, z, 2.8, 23, 0.5, angle, (0.1, 0.1, 0.13), bottom=True)
    for edge in (-1, 1):
        (ax, ay), (bx, by) = beside(index, -11, edge * 1.4), beside(index, 11, edge * 1.4)
        city.neon(ax, ay, z, bx, by, z, 0.22, (CYAN, PINK, AMBER)[number])
    sign('wide%d' % (0, 1, 2)[number], x - direction[index, 0] * 1.6, y - direction[index, 1] * 1.6, z + 0.6, 13, 4.875, angle + math.pi, both=False, reflected=1.1)
for index in range(STREET + 12, TUNNEL - 10, 9):
    (ax, ay), (bx, by), z = beside(index, -10.4), beside(index, 10.4), road[index, 2]
    hue = (AMBER, WARM)[index % 2]
    for part in range(13):
        t = part / 12
        px, py, pz = ax + (bx - ax) * t, ay + (by - ay) * t, z + 9 + rng.uniform(0, 0.1) - 1.6 * math.sin(t * math.pi)
        city.neon(px, py, pz, px, py, pz + 0.34, 0.26, hue)



def person(x, y, z, angle):
    """Somebody walking under a clear umbrella, which catches the light."""
    coat = np.array([(0.1, 0.1, 0.16), (0.2, 0.06, 0.07), (0.24, 0.2, 0.13), (0.05, 0.12, 0.14), (0.22, 0.22, 0.24)][rng.integers(5)])
    c, s = math.cos(angle), math.sin(angle)
    for side in (-1, 1):
        city.box('plain', x - s * side * 0.1 + c * side * 0.14, y + c * side * 0.1 + s * side * 0.14, z, 0.16, 0.16, 0.85, angle, coat * 0.5, tops=False)
    city.box('plain', x, y, z + 0.78, 0.3, 0.46, 0.68, angle, coat)
    city.box('plain', x, y, z + 1.47, 0.22, 0.2, 0.25, angle, (0.16, 0.09, 0.06))
    hue = np.array(PALETTE[[0, 1, 3, 4, 9, 9, 1][rng.integers(7)]]) / 255
    top = z + 2.12
    for part in range(8):
        a0, a1 = part / 8 * 2 * math.pi, (part + 1) / 8 * 2 * math.pi
        rim = lambda a, r, h: (x + math.cos(a) * r, y + math.sin(a) * r, top + h)
        city.face('plain', [rim(a1, 0.62, -0.28), rim(a0, 0.62, -0.28), rim(a0, 0.3, -0.05), rim(a1, 0.3, -0.05)], shades=[hue * 0.8, hue * 0.8, hue * 0.4, hue * 0.4])
        city.face('plain', [rim(a1, 0.3, -0.05), rim(a0, 0.3, -0.05), rim(a0, 0.01, 0.02), rim(a1, 0.01, 0.02)], shade=hue * 0.35)
        city.face('plain', [rim(a0, 0.62, -0.28), rim(a1, 0.62, -0.28), rim(a1, 0.01, 0), rim(a0, 0.01, 0)], shade=hue * 0.6)


for _ in range(110):
    index, side = rng.integers(STREET, TUNNEL - 6), rng.choice([-1, 1])
    x, y = beside(index, side * rng.uniform(7.3, 9))
    person(x, y, road[index, 2] - 0.3, angles[index] + rng.choice([0, math.pi]))
for _ in range(26):
    index = rng.integers(20, STREET)
    x, y = beside(index, rng.uniform(8, 17))
    person(x, y, 2.4, angles[index] + rng.uniform(-0.4, 0.4))

# ---------------------------------------------------------------- towers behind the street, hotels along the seafront
for gx in np.arange(40, 1400, 33):
    for gy in np.arange(20, 900, 33):
        x, y = gx + rng.uniform(-7, 7), gy + rng.uniform(-7, 7)
        cell = (min(CELLS, int(y / STEP)), min(CELLS, int(x / STEP)))
        if from_sea[cell] < 26 or road_distance_of(x, y) < 34 or rng.uniform() < 0.12:
            continue
        if x > 985 and y > 600 or height[cell] > 9:
            continue
        if any(math.hypot(x - bx, y - by) < radius + 15 for bx, by, radius in buildings):
            continue
        downtown = math.exp(-((x - 700) / 330) ** 2 - ((y - 330) / 170) ** 2)
        tall = rng.uniform(16, 40) + downtown * rng.uniform(20, 150) * (1.35 if rng.uniform() < 0.2 else 0.8)
        if 230 < x < 330 and y > 500:
            tall = rng.uniform(20, 46)
        width, depth = rng.uniform(16, 25), rng.uniform(16, 25)
        angle = rng.choice([0, 0.12, -0.2])
        kind = rng.choice(['office', 'flats', 'glass'], p=[0.35, 0.3, 0.35]) if tall > 50 else rng.choice(['office', 'flats'])
        tint = rng.uniform(0.6, 1.1)
        z = height[cell] - 1
        if 230 < x < 330 or road_distance_of(x, y) < 75:  # Shops, seen from the road.
            shop = rng.integers(12)
            city.box('shops', x, y, z + 0.8, width + 0.6, depth + 0.6, 5, angle, uv=lambda length, _: (shop / 12, 0, shop / 12 + round(length / 5.6) / 12, 1), tops=False)
            city.box('plain', x, y, z + 5.8, width + 3, depth + 3, 0.25, angle, tuple(np.array(PALETTE[rng.integers(10)]) / 255 * 0.12), bottom=True)
        city.box(kind, x, y, z, width, depth, tall, angle, (tint,) * 3, windows())
        if tall > 85:
            city.box(kind, x, y, z + tall, width * 0.6, depth * 0.6, tall * 0.16, angle, (tint,) * 3, windows())
            top = z + tall * 1.16
            city.box('plain', x, y, top, 0.8, 0.8, 14, angle, (0.1, 0.1, 0.12))
            city.neon(x, y, top + 13, x, y, top + 14.6, 1.2, RED)
        if tall > 60 and rng.uniform() < 0.55:
            hue = PALETTE[rng.choice([3, 4, 5, 8, 2])]
            for cx, cy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                c, s = math.cos(angle), math.sin(angle)
                ox, oy = x + (cx * width * c - cy * depth * s) / 2, y + (cx * width * s + cy * depth * c) / 2
                nx, ny = x + (cy * -1 * width * c - cx * depth * s) / 2, y + (cy * -1 * width * s + cx * depth * c) / 2
                city.neon(ox, oy, z + tall * 0.55, ox, oy, z + tall, 0.7, hue)
                city.neon(ox, oy, z + tall, nx, ny, z + tall, 0.7, hue)
        elif 230 < x < 330 and rng.uniform() < 0.6:
            sign('wide%d' % rng.integers(8), x + width / 2 + 0.3, y, z + tall - 6, 11, 4.1, angle, both=False, reflected=0)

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

lamp_count = 0


def lamp(index, side, hue=WARM, tall=8.5, offset=8.6, glow=13, strength=0.75):
    x, y = beside(index, side * offset)
    hx, hy = beside(index, side * (offset - 2.6))
    z = road[index % COUNT, 2]
    city.box('plain', x, y, z - 1, 0.22, 0.22, tall + 1, angles[index % COUNT], (0.12, 0.12, 0.15))
    city.box('plain', (x + hx) / 2, (y + hy) / 2, z + tall - 0.1, 0.16, 2.8, 0.16, angles[index % COUNT], (0.12, 0.12, 0.15))
    city.box('neon', hx, hy, z + tall - 0.25, 1.1, 0.34, 0.14, angles[index % COUNT], uv=lambda *_: ((PALETTE.index(hue) + 0.5) / 10, 0.5) * 2, tops=False, bottom=False)
    c = np.array(hue) / 255
    u = (PALETTE.index(hue) + 0.5) / 10
    corners = [(*(np.array((hx, hy)) + direction[index % COUNT] * a * 0.55 + right[index % COUNT] * b * 0.17), z + tall - 0.25) for a, b in ((-1, 1), (-1, -1), (1, -1), (1, 1))]
    city.face('neon', corners, (u, 0.5, u, 0.5))
    add_light(hx, hy, z + tall - 0.3, hue, strength, 1.4, 1.1, glow)


is_near_old_town = lambda index: index % COUNT > at(150, 1235)
for index in list(range(0, STREET, 16)) + list(range(at(1108, 700), RAMP, 15)) + list(range(RAMP, OLD_TOWN, 19)):
    lamp_count += 1
    hue = COOL if at(1108, 700) <= index < RAMP else AMBER if index < STREET else WHITE
    lamp(index, -1 if index < STREET else (1 if lamp_count % 2 else -1), hue)

# ---------------------------------------------------------------- the bridge over the bay
deck = range(RAMP - 2, OLD_TOWN + 8, 3)
for index in deck:
    i, j = index % COUNT, (index + 3) % COUNT
    corner = lambda k, side, down: (*beside(k, side), road[k, 2] - down)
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
        bx, by = beside(pylon, side * 11.5)
        tx, ty = beside(pylon, side * 3.2)
        parts = 14
        for part in range(parts):
            t0, t1 = part / parts, (part + 1) / parts
            low_z, high_z = -6 + (top + 6) * t0, -6 + (top + 6) * t1
            lean = lambda level: np.clip((level - z) / 62, 0, 1) ** 1.2
            m = lean((low_z + high_z) / 2)
            glow = 0.12 + 0.5 * smoothstep((low_z + high_z) / 2, z - 4, z + 14) * (1 - 0.6 * smoothstep((low_z + high_z) / 2, z + 10, top))
            city.box('plain', bx + (tx - bx) * m, by + (ty - by) * m, low_z, 4.4 - 1.6 * t0, 3.2 - 1 * t0, high_z - low_z + 0.6, angle, np.array((0.62, 0.7, 1)) * glow)
        edge = beside(pylon, side * 9.6)
        city.neon(*beside(pylon, side * 9.7, -2.4), z + 1, *beside(pylon, side * 2.2, -1.5), top, 0.4, CYAN)
        city.neon(*beside(pylon, side * 9.7, 2.4), z + 1, *beside(pylon, side * 2.2, 1.5), top, 0.4, CYAN)
        # The cables, in the colors of the sunrise.
        for number in range(1, 15):
            for way in (-1, 1):
                along = number * 9.2
                end = pylon + way * int(along / 2)
                ex, ey = beside(end, side * 7)
                hue = (CYAN, BLUE, VIOLET, VIOLET, PINK, PINK, PINK)[min(6, number // 2)]
                sx, sy = beside(pylon, side * 3)
                city.neon(sx, sy, top - 3 - (14 - number) * 2.1, ex, ey, road[end % COUNT, 2] + 0.3, 0.13, hue)
                if number % 3 == 0:
                    add_light(ex, ey, road[end % COUNT, 2] + 8, hue, 0.5, 1.2, 16)
    for level in (0.52, 0.97):
        x, y = road[pylon, :2]
        city.box('plain', x, y, z + 62 * level, 2.4, 14 - 7 * level, 2, angle, (0.2, 0.23, 0.34), bottom=True)
    city.neon(*road[pylon, :2], top + 1, *road[pylon, :2], top + 4, 1.4, RED)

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
for index, way in ((TUNNEL, -1), (PORT, 1)):  # The entrances.
    angle = angles[index % COUNT]
    for side in (-1, 1):
        x, y = beside(index, side * 15.2, way * -1)
        city.box('plain', x, y, 1, 3, 14, 13, angle, (0.13, 0.13, 0.17))
    x, y = beside(index, 0, way * -1)
    z = road[index % COUNT, 2]
    city.box('plain', x, y, z + 8, 3, 44, 6, angle, (0.13, 0.13, 0.17), bottom=True)
    hue = AMBER if way < 0 else CYAN
    ring = [(*beside(index, p[0] * 1.03, way * 0.6), z + p[1] + 0.2) for p in arch]
    for a, b in zip(ring[:-1], ring[1:]):
        city.neon(*a, *b, 0.45, hue)
    sign('wide%d' % (4 if way < 0 else 0), *beside(index, 0, way * 0.75), z + 9, 13, 4.6, angle + (math.pi if way < 0 else 0), both=False, reflected=1)
# Low buildings over the tunnel.
for index in range(TUNNEL + 8, PORT - 6, 9):
    x, y = road[index, :2]
    city.box(rng.choice(['office', 'flats']), x, y, road[index, 2] + 8.3, 17, rng.uniform(20, 34), rng.uniform(8, 26), angles[index], (0.9,) * 3, windows())
    for side in (-1, 1):
        x, y = beside(index, side * 13)
        city.box('plain', x, y, 1, 18.5, 9, road[index, 2] + 7.4, angles[index], (0.07, 0.07, 0.09))

# ---------------------------------------------------------------- the port: containers, cranes and a ship


def container(x, y, z, angle=0, top=True):
    index = rng.integers(8)
    u, v = index % 2 / 2, index // 2 / 4
    shade = rng.uniform(0.65, 1.0)
    city.box('containers', x, y, z, 12.2, 2.5, 2.55, angle, (shade,) * 3, tops=False, dark_base=0.7,
             uv=lambda length, _: (u + 0.003, v + 0.003, u + 0.39, v + 0.247) if length > 5 else (u + 0.395, v + 0.003, u + 0.497, v + 0.247))
    if top:
        c, s = math.cos(angle), math.sin(angle)
        to = lambda a, b: (x + a * c - b * s, y + a * s + b * c, z + 2.55)
        city.face('plain', [to(-6.1, 1.25), to(6.1, 1.25), to(6.1, -1.25), to(-6.1, -1.25)], shade=np.array(CONTAINERS[index]) / 255 * 0.4)


for gx in np.arange(1006, 1395, 14.5):
    for gy in np.arange(655, 1330, 6.2):
        cell = (min(CELLS, int(gy / STEP)), min(CELLS, int(gx / STEP)))
        gap = road_distance_of(gx, gy)
        if gap < 15 or gap > 120 or from_sea[cell] < 24 or rng.uniform() < 0.22 or int(gy / 6.2) % 7 == 0 or height[cell] > 6.5:
            continue
        stack = rng.integers(1, 5) if gap > 22 else rng.integers(1, 3)
        for level in range(stack):
            container(gx + rng.uniform(-0.3, 0.3), gy, height[cell] + level * 2.62, top=level == stack - 1)
for cx, cy in ((1002, 760), (1002, 830), (1002, 905), (1012, 1120)):  # The cranes, over the water.
    z = 2
    paint = (0.62, 0.1, 0.05)
    for ox in (0, 17):
        for oy in (-8, 8):
            city.box('plain', cx + ox, cy + oy, z, 1.4, 1.4, 34, 0, paint)
        city.box('plain', cx + ox, cy, z + 13, 1.2, 17, 1.4, 0, paint, bottom=True)
        city.box('plain', cx + ox, cy, z + 33, 1.4, 18, 1.6, 0, paint, bottom=True)
    for oy in (-3, 3):
        city.box('plain', cx - 12, cy + oy, z + 35, 78, 0.9, 2, 0, paint, bottom=True)
    city.box('plain', cx + 8, cy, z + 37, 9, 7, 5, 0, (0.4, 0.4, 0.42))
    city.box('plain', cx + 2, cy, z + 36, 1.3, 1.3, 17, 0, paint)
    for far in (-50, 26):
        for oy in (-3, 3):
            a, b = np.array((cx + 2, cy, z + 53)), np.array((cx + far, cy + oy, z + 37))
            for off in (0.12,):
                city.face('plain', [a, b, b + (0, 0, off * 3), a + (0, 0, off * 3)], shade=paint)
                city.face('plain', [b, a, a + (0, 0, off * 3), b + (0, 0, off * 3)], shade=paint)
    for tube in range(-46, 24, 10):
        city.neon(cx + tube, cy - 3.6, z + 35, cx + tube + 1.4, cy - 3.6, z + 35, 0.6, COOL)
    city.neon(cx + 2, cy, z + 53, cx + 2, cy, z + 54.5, 1.2, RED)
    city.neon(cx - 50, cy, z + 37.5, cx - 50, cy, z + 39, 1.2, RED)
    add_light(cx + 8, cy, z + 30, COOL, 0.7, 14, 3)
# High masts light the port.
for index in range(at(1108, 700), RAMP - 10, 26):
    side = 1 if index // 26 % 2 else -1
    x, y = beside(index, side * 13.2)
    z = road[index, 2]
    city.box('plain', x, y, z - 1, 0.7, 0.7, 25, 0, (0.16, 0.17, 0.2))
    city.box('plain', x, y, z + 23.4, 6, 1, 0.5, angles[index] + math.pi / 2, (0.16, 0.17, 0.2))
    for part in range(-2, 3):
        fx, fy = x + right[index, 0] * part * 1.2, y + right[index, 1] * part * 1.2
        for way in (0, math.pi):
            u = (PALETTE.index(COOL) + 0.5) / 10
            c, s = math.cos(angles[index] + way) * 0.6, math.sin(angles[index] + way) * 0.6
            city.face('neon', [(fx + c - s * 0.75, fy + s + c * 0.75, z + 23), (fx + c + s * 0.75, fy + s - c * 0.75, z + 23),
                               (fx + c * 0.4 + s * 0.75, fy + s * 0.4 - c * 0.75, z + 24), (fx + c * 0.4 - s * 0.75, fy + s * 0.4 + c * 0.75, z + 24)], (u, 0.5, u, 0.5))
    add_light(x, y, z + 23, COOL, 0.9, 7, 2.5, 26)
city.box('plain', 955, 835, -3, 26, 150, 13, 0, (0.09, 0.1, 0.14))
city.box('flats', 955, 895, 10, 20, 14, 18, 0, (1, 1, 1), windows())
for row in range(9):
    for column in range(-4, 5):
        for level in range(rng.integers(1, 5)):
            container(955 + column * 2.6, 775 + row * 12.6, 10 + level * 2.6, math.pi / 2)

# ---------------------------------------------------------------- the old town: wooden houses, paper lanterns
lantern_uv = [sign_places['lantern%d' % i][0] for i in range(4)]


def lantern(x, y, z, size=0.7, reflected=0.0):
    """A paper lantern: 8 sides."""
    place = lantern_uv[rng.integers(4)]
    rings = [(0.5, 0), (1, 0.28), (1, 0.72), (0.5, 1)]
    for (r0, h0), (r1, h1) in zip(rings[:-1], rings[1:]):
        for part in range(8):
            a0, a1 = part / 8 * 2 * math.pi, (part + 1) / 8 * 2 * math.pi
            u0, u1 = (place[0] + (place[2] - place[0]) * (part % 4) / 4), (place[0] + (place[2] - place[0]) * (part % 4 + 1) / 4)
            v = lambda h: place[3] + (place[1] - place[3]) * h
            point = lambda a, r, h: (x + math.cos(a) * r * size / 2, y + math.sin(a) * r * size / 2, z + h * size * 1.25)
            city.face('signs', [point(a1, r0, h0), point(a0, r0, h0), point(a0, r1, h1), point(a1, r1, h1)], uvs=[(u0, v(h0)), (u1, v(h0)), (u1, v(h1)), (u0, v(h1))])
    if reflected:
        add_light(x, y, z + size * 0.6, (255, 96, 40), reflected, 1.2, 1.6, 7)


roof = (0.055, 0.06, 0.08)
for side in (-1, 1):
    index = at(120, 1210) if side < 0 else at(120, 1210) + 3
    while index < COUNT + 2:
        bend = angles[(index + 5) % COUNT] - angles[(index - 5) % COUNT]
        width = rng.uniform(8.5, 13)
        depth, tall = rng.uniform(8, 11), rng.uniform(5.6, 6.8)
        middle = index + int(width / 4)
        offset = 9.6 + depth / 2
        x, y = beside(middle, side * offset)
        clear = min(np.hypot(road[:, 0] - px, road[:, 1] - py).min() for px in (x - 5, x, x + 5) for py in (y - 5, y, y + 5))
        cell = (min(CELLS, int(y / STEP)), min(CELLS, int(x / STEP)))
        if clear < 7.2 or any(math.hypot(x - bx, y - by) < radius + width * 0.45 for bx, by, radius in buildings) or from_sea[cell] < 14 or x > 296:
            index += 2
            continue
        angle, z = angles[middle % COUNT], road[middle % COUNT, 2] - 0.6
        start = rng.integers(8) / 8
        city.box('machiya', x, y, z, width, depth, tall, angle, (1.1, 1, 0.95), lambda length, high: (start, start, start + round(length / 1.6) / 8, start + 2 / 8), tops=False)
        c, s = math.cos(angle), math.sin(angle)
        to = lambda a, b, h: (x + a * c - b * s, y + a * s + b * c, z + h)
        a, b = width / 2 + 0.5, depth / 2 + 1.1
        ridge, eave = tall + 2.6, tall - 0.35
        lit = np.array((0.26, 0.12, 0.07))
        for way in (1, -1):
            low_edge = [to(a * way, b * way, eave), to(-a * way, b * way, eave)]
            city.face('plain', [*low_edge, to(-a * way, 0, ridge), to(a * way, 0, ridge)], shade=roof)
            city.face('plain', [low_edge[1], low_edge[0], to(a * way, 0, eave + 0.3), to(-a * way, 0, eave + 0.3)], shade=lit)
            end = [to(a * way - 0.5 * way, -b * way, eave), to(a * way - 0.5 * way, b * way, eave), to(a * way - 0.5 * way, 0, ridge)]
            city.face('plain', [end[0], end[1], end[2], end[2]], shade=(0.09, 0.07, 0.06))
            # A small roof over the door.
            city.face('plain', [to(a * way, (b + 0.5) * way, 2.75), to(-a * way, (b + 0.5) * way, 2.75), to(-a * way, (b - 1.1) * way, 3.4), to(a * way, (b - 1.1) * way, 3.4)], shade=roof)
        for number in range(int(width // 2.6)):
            lx, ly = beside(middle, side * 8.4, -width / 2 + 1.4 + number * 2.6)
            lantern(lx, ly, z + 2.0, 0.62, 0.55 if number == 1 else 0)
        if rng.uniform() < 0.35:
            sx, sy = beside(middle, side * 8.5, width / 2 - 0.4)
            sign('tall%d' % (0, 5, 7, 3, 8)[rng.integers(5)], sx, sy, z + 3, 1, 3.6, angle, reflected=0.5)
        if rng.uniform() < 0.3:
            sx, sy = beside(middle, side * 8.9, -width / 2 - 0.2)
            place = sign_places['drinks%d' % rng.integers(4)][0]
            city.box('signs', sx, sy, z + 0.4, 1.1, 0.8, 2, angle, uv=lambda *_: place, tops=False)
            add_light(sx, sy, z + 1.4, COOL, 0.5, 1.1, 1.8, 5)
        buildings.append((x, y, width * 0.5))
        index += int(width / 2) + 1
for index in range(at(140, 1235), COUNT - 6, 11):  # Lanterns hanging over the road.
    (ax, ay), (bx, by), z = beside(index, -8.8), beside(index, 8.8), road[index, 2]
    for px, py in ((ax, ay), (bx, by)):
        city.box('plain', px, py, z - 1, 0.2, 0.2, 7.6, 0, (0.1, 0.06, 0.05))
    for part in range(1, 8):
        t = part / 8
        lantern(ax + (bx - ax) * t, ay + (by - ay) * t, z + 5.4 - 0.9 * math.sin(t * math.pi), 0.75, 0.8 if part == 4 else 0)

# ---------------------------------------------------------------- road signs, and small lights along the barriers
for index, number, way in ((at(1140, 1040), 0, 0), (at(400, 1172), 1, 0), (at(380, 497), 0, 0)):
    (x, y), angle, z = road[index, :2], angles[index], road[index, 2]
    for side in (-1, 1):
        city.box('plain', *beside(index, side * 8), z - 1, 0.4, 0.4, 9, angle, (0.14, 0.14, 0.17))
    city.box('plain', x, y, z + 7.6, 0.35, 16.4, 0.35, angle, (0.14, 0.14, 0.17), bottom=True)
    place = sign_places['panel%d' % number][0]
    sx, sy = x - direction[index, 0] * 0.3, y - direction[index, 1] * 0.3
    sign('panel%d' % number, sx, sy, z + 5.8, 12, 3, angle + math.pi, both=False, reflected=0.5)
GUIDES = [(0, STREET, 1, WARM), (at(1104, 690), RAMP, 1, AMBER), (at(1104, 690), RAMP, -1, AMBER), (RAMP, OLD_TOWN, 1, BLUE), (RAMP, OLD_TOWN, -1, BLUE)]
for start, end, side, hue in GUIDES:
    for index in range(start, end, 5):
        x, y = beside(index, side * 6.32)
        city.neon(x, y, road[index, 2] + 0.98, x, y, road[index, 2] + 1.16, 0.16, hue)

city.save('neon-city', MATERIALS, CENTER)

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
            edge = lambda b, depth: (x + math.cos(b) * 1.35, depth, z + math.sin(b) * 1.35)
            wheel.face('plain', [edge(b0, -1.1), edge(b0, 1.1), edge(b1, 1.1), edge(b1, -1.1)][::-1], shade=np.array(PALETTE[number // 2 % 10]) / 255 * 0.5)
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

# The two large models are compressed: 6 times smaller.
for name in ('neon-city', 'neon-skyline'):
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
for bx, by, radius in buildings:
    away = np.hypot(X - bx, Y - by)
    free = free * smoothstep(away, radius * 1.05, radius * 1.05 + 5)
paints = {'Blossoms': np.maximum(promenade * smoothstep(patch, -0.6, -0.1), old_town * smoothstep(patch, 0.25, 0.6) * 0.8 * (distance < 48)) * free,
          'NightCedars': np.maximum(park, old_town * smoothstep(-patch, 0.25, 0.5) * 0.5) * free,
          'NightBushes': np.maximum(old_town * 0.8 * smoothstep(-patch, -0.2, 0.3) * (distance < 40), promenade * 0.6) * free}
sections = lambda start, end, sides: ['%d;%d;%d' % (lengths[start] * PIXELS, lengths[end] * PIXELS, side) for side in sides]
result = {
    'road': '\n'.join('%s;%.2f' % (row(*point), 0 if TUNNEL + 4 < i * 5 < PORT - 4 else 0.35) for i, point in enumerate(road[::5])), 'length': LENGTH * PIXELS,
    'rails': '\n'.join(sections(0, at(150, 1235), [1, -1])),
    'fences': '\n'.join(sections(at(150, 1235), COUNT, [1, -1])),
    'main': {'size': SIZE * PIXELS, 'z': low * PIXELS, 'depth': (high - low) * PIXELS, 'resolution': CELLS,
             'data': encode_terrain((height - low) / (high - low), layers, color)},
    'scatter': {name: grid(paint) for name, paint in paints.items()},
    'center': [CENTER[0] * PIXELS, CENTER[1] * PIXELS],
    'lights': '\n'.join('%d;%d;%d;%s;%.2f;%d;%d;%d' % (round((x - CENTER[0]) * PIXELS), round((y - CENTER[1]) * PIXELS), round(z * PIXELS), hue, strength,
                                                         max(4, round(width * PIXELS)), max(4, round(tall * PIXELS)), round(glow * PIXELS))
                        for x, y, z, hue, strength, width, tall, glow in lights),
    'wheel': [372 * PIXELS, 655 * PIXELS, 31 * PIXELS],
    'marks': {name: float(lengths[index] * PIXELS) for name, index in (
        ('street', STREET), ('tunnel', TUNNEL), ('port', PORT), ('ramp', RAMP), ('bridge', BRIDGE), ('bridge_end', BRIDGE_END), ('old_town', OLD_TOWN))},
}
json.dump(result, open(os.path.join(HERE, 'data', 'neon.json'), 'w'))
bend = np.abs(np.diff(np.unwrap(angles)))
grade = np.diff(road[:, 2]) / 2
print('%.0f m, tightest bend %.0f m, slope %.1f%% to %.1f%%, %d lights, %d KB' % (
    LENGTH, 2 / bend.max(), grade.min() * 100, grade.max() * 100, len(lights), os.path.getsize(os.path.join(HERE, 'data', 'neon.json')) // 1024))
print(result['marks'])
if os.environ.get('PREVIEW'):
    sign_picture.save(os.environ['PREVIEW'] + '-signs.jpg')
    Image.open(io.BytesIO(MATERIALS['shops']['light'])).save(os.environ['PREVIEW'] + '-shops.jpg')
