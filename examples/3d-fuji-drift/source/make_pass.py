#!/usr/bin/env python3
"""Makes the map of Momiji Pass (data/pass.json): the ground, the road, the river and where plants grow.

Only needed to change the shape of this track. Lengths are in meters here, and in pixels (20 by meter) in the map.
"""
import base64
import json
import os

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve

HERE = os.path.dirname(os.path.abspath(__file__))
PIXELS = 20
SIZE, CELLS = 1400, 512
STEP = SIZE / CELLS
rng = np.random.default_rng(11)

# ---------------------------------------------------------------- data of the 3D terrain extension


def write_number(out, value):
    while value > 127:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)


def write_grid(out, grid):
    grid = grid.astype(np.int64)
    predicted = np.zeros_like(grid)
    predicted[0, 1:], predicted[1:, 0] = grid[0, :-1], grid[:-1, 0]
    predicted[1:, 1:] = grid[1:, :-1] + grid[:-1, 1:] - grid[:-1, :-1]
    zeros = 0
    for error in (grid - predicted).ravel().tolist():
        if error == 0:
            zeros += 1
            continue
        if zeros:
            out.append(0)
            write_number(out, zeros)
            zeros = 0
        write_number(out, error * 2 if error > 0 else -error * 2 - 1)
    if zeros:
        out.append(0)
        write_number(out, zeros)


def encode_terrain(height, layers, color):
    out = bytearray()
    write_grid(out, np.round(height * 65535))
    for index in range(4):
        write_grid(out, np.round(layers[index]) - (255 if index == 0 else 0))
    for index in range(4):
        write_grid(out, np.round(color[index]) - (255 if index < 3 else 0))
    return '2;%d;%s' % (height.shape[0] - 1, base64.b64encode(bytes(out)).decode())


def encode_paint(amount):
    out = bytearray()
    write_grid(out, np.round(np.clip(amount, 0, 1) * 255))
    return '1;256;' + base64.b64encode(bytes(out)).decode()


# ---------------------------------------------------------------- helpers


def smoothstep(value, low, high):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


blur = ndimage.gaussian_filter
line = np.arange(CELLS + 1) * STEP
X, Y = np.meshgrid(line, line)


def noise(scale, seed, shape=X.shape):
    """Smooth noise between about -1 and 1, with details of `scale` cells."""
    grid = np.random.default_rng(seed).standard_normal(shape)
    grid = blur(grid, scale, mode='wrap')
    return grid / grid.std() * 0.45


def ridges(scale, seed):
    """Mountain ridges: sharp crests, that split into smaller ones."""
    total, weight, amplitude = 0, 1, 1
    warp_x, warp_y = noise(scale * 0.9, seed + 50) * scale * 0.9, noise(scale * 0.9, seed + 51) * scale * 0.9
    rows, columns = np.mgrid[0:X.shape[0], 0:X.shape[1]].astype(float)
    for octave in range(5):
        layer = 1 - np.abs(noise(scale / 2 ** octave, seed + octave)) * 1.3
        layer = ndimage.map_coordinates(np.clip(layer, 0, 1), [rows + warp_y, columns + warp_x], order=1, mode='nearest') ** 2
        total = total + layer * amplitude * weight
        weight, amplitude = np.clip(layer * 1.4, 0, 1), amplitude * 0.5
    return total / 1.7


def smooth_path(points, step, closed):
    """A Catmull-Rom curve through the points, resampled every `step` meters."""
    points = np.array(points, float)
    count = len(points)
    result = []
    for index in range(count if closed else count - 1):
        if closed:
            a, b, c, d = [points[(index + k) % count] for k in (-1, 0, 1, 2)]
        else:
            a, b, c, d = [points[np.clip(index + k, 0, count - 1)] for k in (-1, 0, 1, 2)]
        # Centripetal: no loop in tight bends.
        t = [0]
        for p, q in ((a, b), (b, c), (c, d)):
            t.append(t[-1] + max(np.linalg.norm(q[:2] - p[:2]), 1e-3) ** 0.5)
        for time in np.linspace(t[1], t[2], 60, endpoint=False):
            mix = lambda p, q, i, j: p * (t[j] - time) / (t[j] - t[i]) + q * (time - t[i]) / (t[j] - t[i])
            ab, bc, cd = mix(a, b, 0, 1), mix(b, c, 1, 2), mix(c, d, 2, 3)
            result.append(mix(mix(ab, bc, 0, 2), mix(bc, cd, 1, 3), 1, 2))
    result = np.array(result + ([result[0]] if closed else [points[-1]]))
    lengths = np.r_[0, np.cumsum(np.hypot(*np.diff(result[:, :2], axis=0).T))]
    samples = np.linspace(0, lengths[-1], max(2, round(lengths[-1] / step)) + 1)
    path = np.stack([np.interp(samples, lengths, result[:, i]) for i in range(result.shape[1])], 1)
    return path[:-1] if closed else path


def nearest(path):
    """For every cell: the distance to the path, and the index of its nearest point."""
    distance, index = np.full(X.shape, 1e9), np.zeros(X.shape, int)
    for start in range(0, len(path), 200):
        part = path[start:start + 200]
        square = (X[..., None] - part[:, 0]) ** 2 + (Y[..., None] - part[:, 1]) ** 2
        best = square.argmin(-1)
        value = np.take_along_axis(square, best[..., None], -1)[..., 0]
        closer = value < distance
        distance[closer], index[closer] = value[closer], best[closer] + start
    return np.sqrt(distance), index


# ---------------------------------------------------------------- the track: x, y, height above the clouds

ROAD = [
    (760, 330, 118), (620, 298, 122), (480, 306, 126), (345, 350, 123),  # The ridge, and its gates.
    (240, 442, 113), (205, 580, 99), (262, 715, 86),  # The west cliff.
    (400, 768, 77), (520, 736, 71), (585, 792, 65), (525, 862, 59), (385, 868, 51), (272, 898, 44), (238, 968, 38),
    (312, 1022, 33), (460, 1000, 28),  # Hairpins in the maples.
    (600, 1008, 23), (740, 1056, 18), (880, 1046, 14.5), (985, 965, 14),  # Along the clouds.
    (1022, 868, 18), (1012, 792, 21.5), (1007, 754, 22), (1003, 724, 22), (998, 686, 22.5), (1008, 650, 26), (1050, 598, 36),  # The bridge over the gorge.
    (1140, 545, 48), (1178, 455, 60), (1105, 398, 70), (1010, 455, 80), (915, 512, 90), (846, 452, 101), (838, 372, 111),
]
RIVER = [(735, 640, 112, 5), (800, 652, 104, 6), (838, 664, 98, 7), (850, 668, 70, 9), (858, 671, 40, 12), (880, 682, 33, 12),
         (912, 696, 26, 11), (924, 702, 6, 12), (960, 716, 2, 13), (1003, 731, -2, 13), (1060, 745, -7, 14), (1130, 770, -14, 18), (1210, 800, -26, 24)]
road = smooth_path(ROAD, 2, True)
# The slope of the road changes slowly.
road[:, 2] = ndimage.gaussian_filter1d(road[:, 2], 16, mode='wrap')
river = smooth_path(RIVER, 3, False)
lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([road, road[:1]]), axis=0), axis=1))]
LENGTH = lengths[-1]
at = lambda x, y: int(np.hypot(road[:, 0] - x, road[:, 1] - y).argmin())
bridge_center = at(1004.5, 735)
BRIDGE_HALF = 17  # Points of 2 meters.
on_bridge = np.abs((np.arange(len(road)) - bridge_center + len(road) // 2) % len(road) - len(road) // 2) <= BRIDGE_HALF

road_distance, road_index = nearest(road)
river_distance, river_index = nearest(river)
road_height, river_height = road[road_index, 2], river[river_index, 2]
direction = np.roll(road, -1, 0) - np.roll(road, 1, 0)
direction = direction[:, :2] / np.hypot(direction[:, 0], direction[:, 1])[:, None]
# Which side of the road a cell is: positive on the right (y goes south).
side = direction[road_index, 0] * (Y - road[road_index, 1]) - direction[road_index, 1] * (X - road[road_index, 0])

# ---------------------------------------------------------------- the ground
# The mountain is a smooth surface through the road, a few summits and the bottom of the clouds, with ridges added far from the road.
SUMMITS = [(560, 545, 196, 34), (700, 500, 168, 30), (430, 560, 158, 28), (1040, 300, 118, 26), (690, 820, 74, 22), (1080, 480, 86, 12),
           (420, 940, 62, 14), (880, 880, 52, 26), (1130, 640, 58, 26), (800, 590, 134, 16), (905, 620, 78, 14)]
FLOOR = -70
fixed, value = np.zeros(X.shape, bool), np.zeros(X.shape)


def fix(where, height):
    fixed[where] = True
    value[where] = np.broadcast_to(height, X.shape)[where]


outside = np.maximum.reduce([np.abs(X - 690) / 640, np.abs(Y - 660) / 560])
shore = np.hypot((X - 690) / 610, (Y - 670) / 520) + noise(26, 3) * 0.09
fix(shore > 1.02, FLOOR)
for x, y, height, radius in SUMMITS:
    fix(np.hypot(X - x, Y - y) < radius, height)
far_from_bridge = ~on_bridge[road_index]
fix((road_distance < 12) & far_from_bridge, road_height)
fix(river_distance < 5, river_height - 1.5)
unknown = ~fixed
number = -np.ones(X.shape, int)
number[unknown] = np.arange(unknown.sum())
rows, columns, data, right = [], [], [], np.zeros(unknown.sum())
inner = np.argwhere(unknown)
diagonal = np.zeros(len(inner))
for move in ((0, 1), (0, -1), (1, 0), (-1, 0)):
    other = inner + move
    valid = (other >= 0).all(1) & (other <= CELLS).all(1)
    own = np.arange(len(inner))[valid]
    other = other[valid]
    diagonal[own] += 1
    known = fixed[other[:, 0], other[:, 1]]
    np.add.at(right, own[known], value[other[known][:, 0], other[known][:, 1]])
    rows.append(own[~known])
    columns.append(number[other[~known][:, 0], other[~known][:, 1]])
    data.append(-np.ones((~known).sum()))
matrix = sparse.csr_matrix((np.r_[tuple(data)], (np.r_[tuple(rows)], np.r_[tuple(columns)])), (len(inner), len(inner)))
height = value.copy()
height[unknown] = spsolve(matrix + sparse.diags(diagonal), right)
height = blur(height, 2)

away = smoothstep(road_distance, 14, 90) * smoothstep(river_distance, 6, 60)
relief = ridges(38, 20) - 0.52
height += relief * away * (26 + 40 * smoothstep(height, -40, 110)) * smoothstep(height, FLOOR + 2, -20)
height += (noise(5, 8) * 2.2 + noise(2.2, 9) * 0.7) * smoothstep(road_distance, 12, 40)
# Steep walls along the gorge, wider at the top.
wall = river_height - 1.5 + np.clip(river_distance - 6 - noise(4, 12) * 1.5, 0, None) * (1.9 + 0.5 * noise(7, 13))
gorge = smoothstep(X, 770, 830) * (1 - smoothstep(X, 1130, 1230))
height = np.where(gorge > 0, height * (1 - gorge) + np.minimum(height, np.maximum(wall, river_height - 1.5)) * gorge, height)
# A cliff falls on the outer side of the road where it follows the ridge and the clouds.
index = road_index
sections = ((at(600, 298), at(205, 600), 1), (at(560, 1003), at(985, 965), -1))
cliff = np.zeros(X.shape)
for start, end, cliff_side in sections:
    along = smoothstep(index, start, start + 30) * (1 - smoothstep(index, end - 30, end))
    # The loop goes west first: the outside is on the right along the ridge, and at the right along the clouds too.
    outer = np.hypot(X - 640, Y - 640) > np.hypot(road[index, 0] - 640, road[index, 1] - 640)
    cliff = np.maximum(cliff, along * outer)
# Buttresses and gullies go down the cliff, and ledges cut it.
below = np.clip(road_distance - 10, 0, None)
buttress = 1 - np.abs(noise(11, 14)) * 1.6 + 0.35 * (1 - np.abs(noise(4.5, 15)) * 1.6)
ribs = smoothstep(buttress, 0.1, 1.15)
fall = road_height - below * (0.75 + 2.1 * (1 - ribs)) - (1 - ribs) * 9 * smoothstep(below, 0, 8) + noise(3, 22) * 3 * smoothstep(below, 2, 10)
height = np.where(cliff > 0, height * (1 - cliff) + np.minimum(height, np.maximum(fall, FLOOR)) * cliff, height)
# The sides of the mountain, out of the loop, are as rough.
sides = smoothstep(road_distance, 14, 40) * (1 - smoothstep(shore, 1.0, 1.08)) * smoothstep(shore, 0.72, 0.86) * (1 - gorge)
height -= (1.15 - buttress) * 30 * sides
height += (noise(7, 19) * 9 + noise(3, 21) * 3.5) * sides
ledge_size = 11 + noise(20, 17) * 3
level = (height + noise(9, 18) * 9) / ledge_size
part = level - np.floor(level)
ledges = (np.floor(level) + np.clip((part - 0.5) * 2.6 + 0.5, 0, 1) ** 1.5) * ledge_size - noise(9, 18) * 9
steep = smoothstep(np.degrees(np.arctan(np.hypot(*np.gradient(blur(height, 2), STEP)))), 36, 50)
height += (ledges - height) * 0.7 * steep * smoothstep(road_distance, 11, 18) * smoothstep(river_distance, 8, 20)
# The road is a separate object: the ground is flat and slightly lower under it.
under = 1 - smoothstep(road_distance, 8.5, 15)
target = road_height - 0.35
height = np.where(far_from_bridge, height * (1 - under) + target * under, np.where(road_distance < 12, np.minimum(height, target - 1.2), height))
height = np.clip(height, FLOOR, None)
low, high = height.min() - 0.1, height.max() + 0.1

slope = np.degrees(np.arctan(np.hypot(*np.gradient(height, STEP))))

# ---------------------------------------------------------------- layers of the ground: grass, fallen leaves, rock, gravel
meadow = np.clip(smoothstep(noise(16, 30) + 0.9 * np.exp(-((X - 480) ** 2 + (Y - 330) ** 2) / 150 ** 2) * 2
                            + 1.5 * np.exp(-((X - 800) ** 2 + (Y - 1060) ** 2) / 130 ** 2), 0.35, 0.75), 0, 1)
gravel = np.maximum((1 - smoothstep(road_distance, 6.5, 10)) * 0.95, 1 - smoothstep(river_distance, 6, 12))
meadow *= 1 - np.exp(-((X - 1080) ** 2 + (Y - 740) ** 2) / 170 ** 2)
PLATEAU = (780, 296)
plateau = 1 - smoothstep(np.hypot((X - PLATEAU[0]) / 1.5, Y - PLATEAU[1]) + noise(4, 31) * 4, 22, 28)
leaves = (1 - meadow) * smoothstep(road_distance, 7, 10)
layers = np.zeros((4,) + X.shape)
layers[3] = np.round(np.maximum(gravel, 0) * 255)
layers[1] = np.round(np.clip(leaves, 0, 1) * (255 - layers[3]))
layers[0] = 255 - layers[1] - layers[3]
color = np.full((4,) + X.shape, 255.0)
shade = np.clip(1 - 0.12 * np.abs(noise(6, 32) + noise(20, 33)), 0.7, 1)
for channel, keep in ((0, 0.4), (1, 0), (2, 0)):
    color[channel] = 255 * (keep + (1 - keep) * shade)
color[3] = np.maximum(1 - smoothstep(river_distance, 6, 14), 0) * 230

# ---------------------------------------------------------------- plants, painted from 0 to 1
half = lambda grid: grid[::2, ::2]
free = half(smoothstep(road_distance, 10, 13) * smoothstep(river_distance, 9, 13) * (height > -14))
forest = half(1 - meadow)
gentle = half(1 - smoothstep(slope, 48, 62))
altitude = half(height)
near_road = half(1 - smoothstep(road_distance, 30, 140))
patch = half(noise(9, 40))
patch_2 = half(noise(13, 41))
patch_3 = half(noise(5, 42))
clearing = half(1 - plateau)
# No tree under the bridge: it would go through it.
near_bridge = half(1 - smoothstep(np.where(on_bridge[road_index], road_distance, 99), 20, 28))
paints = {
    'RedMaples': forest * gentle * smoothstep(patch + 0.55 * near_road, -0.15, 0.25),
    'OrangeMaples': forest * gentle * smoothstep(-patch + 0.3 * near_road, -0.05, 0.4),
    'GoldenMaples': forest * gentle * smoothstep(patch_2, 0.2, 0.6),
    'Cedars': gentle * np.maximum(smoothstep(-patch_2, 0.12, 0.5) * forest, 0.25 * smoothstep(altitude, 90, 150)),
    'Bushes': gentle * smoothstep(patch_3, 0, 0.6) * (0.35 + 0.65 * near_road),
    'Ferns': forest * gentle * smoothstep(-patch_3, 0, 0.5) * near_road,
    'Pampas': half(meadow) * gentle * smoothstep(patch_3 + patch * 0.5, -0.7, -0.1),
    'Verge': half(1 - smoothstep(road_distance, 14, 30)) * smoothstep(patch_3, -0.4, 0.3) * gentle,
    'Boulders': half(smoothstep(slope, 30, 44) * (1 - smoothstep(slope, 62, 72)) * smoothstep(noise(5, 43), -0.3, 0.4)) + 0.5 * half(1 - smoothstep(river_distance, 12, 24)),
    'Rocks': np.maximum(half(1 - smoothstep(river_distance, 14, 26)) * 0.9, half(smoothstep(slope, 25, 45)) * 0.35),
}
# Trees beyond 60 meters of the road are separate objects: only simple models, fewer of them, and nothing to collide with.
beside_road = half(1 - smoothstep(road_distance, 52, 62))
for name in ('RedMaples', 'OrangeMaples', 'GoldenMaples', 'Cedars'):
    paints['Far' + name] = paints[name] * (1 - beside_road)
    paints[name] = paints[name] * beside_road
scatter = {}
for name, paint in paints.items():
    amount = np.clip(paint, 0, 1) * clearing * (free if name not in ('Rocks', 'Boulders') else half(smoothstep(road_distance, 12, 15) * (river_distance > 5)))
    if 'Maples' in name or 'Cedars' in name:
        amount = amount * (1 - near_bridge)
    amount[amount < 0.05] = 0
    scatter[name] = encode_paint(amount)

# ---------------------------------------------------------------- other mountains, out of the clouds
OUTER_CELLS, OUTER_SIZE = 128, 9000
outer_line = np.arange(OUTER_CELLS + 1) * OUTER_SIZE / OUTER_CELLS - (OUTER_SIZE - SIZE) / 2
OX, OY = np.meshgrid(outer_line, outer_line)
shape = OX.shape
outer = np.full(shape, -200.0)
peaks = np.random.default_rng(5)
for _ in range(30):
    angle, distance = peaks.uniform(0, 2 * np.pi), peaks.uniform(1500, 4100)
    x, y = 700 + np.cos(angle) * distance, 700 + np.sin(angle) * distance
    top, width = peaks.uniform(40, 420) * (0.6 + distance / 6000), peaks.uniform(260, 620)
    turn, stretch = peaks.uniform(0, np.pi), peaks.uniform(1.4, 3)
    warp_x, warp_y = noise(4.5, 70, shape) * 260, noise(4.5, 71, shape) * 260
    u = ((OX + warp_x - x) * np.cos(turn) + (OY + warp_y - y) * np.sin(turn)) / stretch
    v = -(OX + warp_x - x) * np.sin(turn) + (OY + warp_y - y) * np.cos(turn)
    outer = np.maximum(outer, -200 + (top + 200) * np.exp(-(np.hypot(u, v) / width) ** 1.15 * 1.5))
crests = sum((1 - np.abs(noise(scale, 60 + scale, shape)) * 1.5) * weight for scale, weight in ((4, 1), (2, 0.5), (1, 0.25)))
outer += (crests - 0.9) * 105 * smoothstep(outer, -170, 60)
inside = smoothstep(np.hypot(OX - 700, OY - 700), 950, 1350)
outer = -200 + (outer + 200) * inside
outer_low, outer_high = outer.min() - 1, outer.max() + 1
outer_layers = np.zeros((4,) + shape)
outer_slope = np.degrees(np.arctan(np.hypot(*np.gradient(outer, OUTER_SIZE / OUTER_CELLS))))
outer_layers[2] = np.round(255 * np.maximum(smoothstep(outer_slope, 24, 40), smoothstep(outer, 330, 420) * 0.6))
outer_layers[1] = 255 - outer_layers[2]
outer_color = np.full((4,) + shape, 255.0)
outer_color[3] = 0

# Mount Fuji, far away.
FUJI_CELLS, FUJI_SIZE = 64, 5200
fuji_line = np.linspace(-1, 1, FUJI_CELLS + 1)
FX, FY = np.meshgrid(fuji_line, fuji_line)
radius, angle = np.hypot(FX, FY), np.arctan2(FY, FX)
gullies = sum(np.sin(angle * k + p) * a for k, p, a in ((7, 0.3, 0.5), (13, 1.7, 0.35), (23, 0.9, 0.3), (41, 2.2, 0.2)))
cone = np.exp(-np.clip(radius - 0.055, 0, None) * 3.6)
fuji = np.where(radius < 0.055, 1 - 0.03 * (1 - radius / 0.055), cone) + gullies * 0.012 * smoothstep(radius, 0.05, 0.2) * (1 - radius)
fuji = np.clip((fuji - np.exp(-(1 - 0.055) * 3.6)) / 0.98, 0, 1)
snow = smoothstep(fuji + gullies * 0.05, 0.5, 0.62)
fuji_layers = np.zeros((4,) + FX.shape)
fuji_layers[3] = np.round(snow * 255)
fuji_layers[0] = 255 - fuji_layers[3]
fuji_color = np.full((4,) + FX.shape, 255.0)
fuji_color[3] = 0


# ---------------------------------------------------------------- the file
def row(*values):
    return ';'.join(('%.1f' % (value * PIXELS)).rstrip('0').rstrip('.') for value in values)


def section(start, end, sides):
    return ['%d;%d;%d' % (lengths[at(*start)] * PIXELS, lengths[at(*end)] * PIXELS, s) for s in sides]


wetness = 0.85 * smoothstep(-road[:, 2], -52, -22) * smoothstep(road[:, 1], 760, 860)
wetness = np.maximum(wetness * (0.75 + 0.4 * ndimage.gaussian_filter1d(rng.standard_normal(len(road)), 14, mode='wrap') * 6), 0).clip(0, 0.9)
road_lines = ['%s;%.2f' % (row(*point[:3]), wetness[i]) for i, point in enumerate(road) if i % 5 == 0]
where = lambda x, y, offset=0: road[at(x, y)]
result = {
    'road': '\n'.join(road_lines), 'length': LENGTH * PIXELS,
    'river': '\n'.join(row(*point) for point in river[::3]),
    'rails': '\n'.join(section((600, 298), (225, 640), [1]) + section((560, 1003), (1010, 900), [1]) + section((1080, 585), (1150, 420), [1])),
    'main': {'size': SIZE * PIXELS, 'z': low * PIXELS, 'depth': (high - low) * PIXELS, 'resolution': CELLS,
             'data': encode_terrain((height - low) / (high - low), layers, color)},
    'outer': {'x': outer_line[0] * PIXELS, 'size': OUTER_SIZE * PIXELS, 'z': outer_low * PIXELS, 'depth': (outer_high - outer_low) * PIXELS,
              'resolution': OUTER_CELLS, 'data': encode_terrain((outer - outer_low) / (outer_high - outer_low), outer_layers, outer_color)},
    'fuji': {'size': FUJI_SIZE * PIXELS, 'resolution': FUJI_CELLS, 'data': encode_terrain(fuji, fuji_layers, fuji_color)},
    'scatter': scatter,
    'bridge': {'x': road[bridge_center, 0] * PIXELS, 'y': road[bridge_center, 1] * PIXELS, 'z': road[bridge_center, 2] * PIXELS,
               'angle': float(np.degrees(np.arctan2(direction[bridge_center, 1], direction[bridge_center, 0])))},
}
if __name__ == '__main__':
    json.dump(result, open(os.path.join(HERE, 'data', 'pass.json'), 'w'))
    bend = np.abs(np.diff(np.unwrap(np.arctan2(direction[:, 1], direction[:, 0]))))
    grade = np.diff(road[:, 2]) / 2
    print('%.0f m, tightest bend %.0f m, slope %.1f%% to %.1f%%, height %.0f to %.0f, %d KB' % (
        LENGTH, 2 / bend.max(), grade.min() * 100, grade.max() * 100, low, high, os.path.getsize(os.path.join(HERE, 'data', 'pass.json')) // 1024))
    preview = os.environ.get('PREVIEW')
    if preview:
        from PIL import Image
        gy, gx = np.gradient(height, STEP)
        light = np.clip((0.75 + 0.6 * gx + 0.35 * gy) / np.sqrt(1 + gx ** 2 + gy ** 2), 0, 1.2) / 1.2
        rgb = np.stack([light * 255 * c for c in (0.9, 0.75, 0.6)], -1)
        clouds = height < 0
        rgb[clouds] = rgb[clouds] * 0.25 + np.array([225, 215, 225]) * 0.75
        rgb[slope > 45] *= np.array([0.75, 0.8, 0.95])
        for name, tint in (('RedMaples', (215, 40, 25)), ('OrangeMaples', (235, 120, 30)), ('GoldenMaples', (240, 190, 50)), ('Cedars', (30, 80, 50))):
            amount = np.kron(np.clip(paints[name], 0, 1) * free, np.ones((2, 2)))[:CELLS + 1, :CELLS + 1, None] * 0.45
            rgb = rgb * (1 - amount) + np.array(tint) * amount * (0.4 + light[..., None])
        rgb[river_distance < 5] = (90, 170, 220)
        rgb[road_distance < 6] = (40, 40, 44)
        rgb[(road_distance < 6) & on_bridge[road_index]] = (255, 0, 0)
        Image.fromarray(np.clip(rgb, 0, 255).astype('u1')).resize((1026, 1026)).save(preview)
