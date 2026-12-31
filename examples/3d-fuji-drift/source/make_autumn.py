#!/usr/bin/env python3
"""Makes the models and textures of Momiji Pass: autumn colors for the plants of the first track, gates, lanterns and the bridge.

Only needed to change them: python3 source/make_autumn.py <folder of the GDevelop-assets repository>
"""
import io
import json
import math
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
rng = np.random.default_rng(3)


def smoothstep(value, low, high):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- autumn colors
def gradient(light, colors):
    positions = np.linspace(0, 1, len(colors))
    return np.stack([np.interp(light, positions, [color[i] for color in colors]) for i in range(3)], -1)


CRIMSON = [(34, 9, 9), (104, 22, 20), (166, 42, 30), (204, 78, 44), (236, 146, 90)]
ORANGE = [(38, 15, 7), (128, 56, 20), (196, 100, 36), (226, 148, 60), (246, 202, 120)]
GOLD = [(44, 28, 4), (148, 98, 14), (220, 162, 28), (244, 202, 62), (254, 232, 140)]
RUSSET = [(24, 12, 6), (92, 44, 20), (150, 80, 32), (196, 122, 54), (228, 176, 100)]
STRAW = [(40, 28, 14), (112, 82, 44), (168, 132, 80), (204, 170, 116), (226, 198, 150)]


def autumn(image, colors, strength=1.0, gain=1.0):
    """Replaces the greens by a gradient, and keeps the bark and the shades."""
    pixels = np.asarray(image.convert('RGBA')).astype(float)
    red, green, blue, alpha = [pixels[..., i] for i in range(4)]
    light = (0.35 * red + 0.55 * green + 0.1 * blue) / 255
    visible = light[alpha > 128]
    low, high = np.percentile(visible, [2, 98])
    level = np.clip((light - low) / (high - low), 0, 1) * gain
    is_leaf = smoothstep(green - np.maximum(red * 0.93, blue), -4, 14) * strength
    if colors is STRAW:
        is_leaf = np.full_like(is_leaf, strength)
    painted = gradient(np.clip(level, 0, 1), colors)
    result = pixels[..., :3] * (1 - is_leaf[..., None]) + painted * is_leaf[..., None]
    return Image.fromarray(np.dstack([result, alpha]).clip(0, 255).astype('u1'))


def read_glb(name):
    data = open(os.path.join(ASSETS, name + '.glb'), 'rb').read()
    length = struct.unpack('<I', data[12:16])[0]
    return json.loads(data[20:20 + length]), data[28 + length:]


def write_glb(name, gltf, binary):
    text = json.dumps(gltf, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    binary += b'\0' * (-len(binary) % 4)
    gltf_size = 12 + 8 + len(text) + 8 + len(binary)
    with open(os.path.join(ASSETS, name + '.glb'), 'wb') as file:
        file.write(b'glTF' + struct.pack('<II', 2, gltf_size) + struct.pack('<I', len(text)) + b'JSON' + text
                   + struct.pack('<I', len(binary)) + b'BIN\0' + binary)
    print(name, gltf_size // 1024, 'KB')


def recolor(source, name, colors, **options):
    gltf, binary = read_glb(source)
    parts = [binary[view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']] for view in gltf['bufferViews']]
    for image in gltf['images']:
        if image['name'] == 'wood':
            continue
        picture = autumn(Image.open(io.BytesIO(parts[image['bufferView']])), colors, **options)
        output = io.BytesIO()
        picture.save(output, 'WEBP', quality=84, method=6, exact=False)
        parts[image['bufferView']] = output.getvalue()
    for material in gltf['materials']:
        material['pbrMetallicRoughness'].pop('baseColorFactor', None)
    binary = b''
    for view, part in zip(gltf['bufferViews'], parts):
        binary += b'\0' * (-len(binary) % 4)
        view['byteOffset'], view['byteLength'] = len(binary), len(part)
        binary += part
    gltf['buffers'] = [{'byteLength': len(binary) + (-len(binary) % 4)}]
    write_glb(name, gltf, binary)


def read_accessor(gltf, binary, index):
    accessor = gltf['accessors'][index]
    view = gltf['bufferViews'][accessor['bufferView']]
    kind = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[accessor['componentType']]
    size = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[accessor['type']]
    width = np.dtype(kind).itemsize * size
    stride = view.get('byteStride', width)
    start = view.get('byteOffset', 0) + accessor.get('byteOffset', 0)
    rows = np.stack([np.frombuffer(binary, 'u1', width, start + i * stride) for i in range(accessor['count'])])
    values = np.frombuffer(rows.tobytes(), kind).reshape(-1, size).astype(float)
    return values / np.iinfo(kind).max if accessor.get('normalized') else values


def draw_far_model(name, cards_model):
    """The far model of a tree is 3 crossed cards, with pictures of the detailed tree seen from 3 sides.

    They are drawn from the detailed model, to have exactly its colors.
    """
    gltf, binary = read_glb(name)
    cards, cards_binary = read_glb(cards_model)
    image = cards['images'][0]['bufferView']
    corners = read_accessor(cards, cards_binary, cards['meshes'][0]['primitives'][0]['attributes']['POSITION'])
    corners = corners * cards['nodes'][0].get('scale', [1, 1, 1]) + cards['nodes'][0].get('translation', [0, 0, 0])
    radius, height = np.hypot(corners[:, 0], corners[:, 2]).max(), corners[:, 1].max()
    zoom, tall = 3, 512
    old = Image.open(io.BytesIO(cards_binary[cards['bufferViews'][image].get('byteOffset', 0):][:cards['bufferViews'][image]['byteLength']]))
    wide = old.width // 3
    picture = np.zeros((tall * zoom, wide * 3 * zoom, 4))
    depth = np.full(picture.shape[:2], -np.inf)
    for node in gltf['nodes']:
        for primitive in gltf['meshes'][node['mesh']]['primitives'] if 'mesh' in node else ():
            read = lambda key: read_accessor(gltf, binary, primitive['attributes'][key])
            positions = read('POSITION') * node.get('scale', [1, 1, 1]) + node.get('translation', [0, 0, 0])
            uvs, shades = read('TEXCOORD_0'), read('COLOR_0')[:, :3]
            faces = read_accessor(gltf, binary, primitive['indices']).astype(int).reshape(-1, 3)
            material = gltf['materials'][primitive['material']]
            texture = gltf['textures'][material['pbrMetallicRoughness']['baseColorTexture']['index']]
            view = gltf['bufferViews'][gltf['images'][texture['extensions']['EXT_texture_webp']['source']]['bufferView']]
            pixels = np.asarray(Image.open(io.BytesIO(binary[view.get('byteOffset', 0):][:view['byteLength']])).convert('RGBA')).astype(float) / 255
            for card in range(3):
                angle = card * math.pi / 3
                across = positions[:, 0] * math.cos(angle) - positions[:, 2] * math.sin(angle)
                x = (across / radius + 1) / 2 * wide * zoom
                y = (1 - positions[:, 1] / height) * tall * zoom
                near = positions[:, 0] * math.sin(angle) + positions[:, 2] * math.cos(angle)
                for face in faces:
                    fx, fy = x[face], y[face]
                    area = (fx[1] - fx[0]) * (fy[2] - fy[0]) - (fx[2] - fx[0]) * (fy[1] - fy[0])
                    if abs(area) < 1e-6:
                        continue
                    left, right = max(0, int(fx.min())), min(wide * zoom, int(fx.max()) + 2)
                    top, bottom = max(0, int(fy.min())), min(tall * zoom, int(fy.max()) + 2)
                    if left >= right or top >= bottom:
                        continue
                    px, py = np.meshgrid(np.arange(left, right) + 0.5, np.arange(top, bottom) + 0.5)
                    b = ((px - fx[0]) * (fy[2] - fy[0]) - (fx[2] - fx[0]) * (py - fy[0])) / area
                    c = ((fx[1] - fx[0]) * (py - fy[0]) - (px - fx[0]) * (fy[1] - fy[0])) / area
                    weights = np.stack([1 - b - c, b, c], -1)
                    uv = weights @ uvs[face]
                    color = pixels[(uv[..., 1] % 1 * pixels.shape[0]).astype(int) % pixels.shape[0], (uv[..., 0] % 1 * pixels.shape[1]).astype(int) % pixels.shape[1]]
                    where = (slice(top, bottom), slice(left + card * wide * zoom, right + card * wide * zoom))
                    level = weights @ near[face]
                    visible = (weights >= 0).all(-1) & (color[..., 3] >= material.get('alphaCutoff', 0)) & (level > depth[where])
                    depth[where][visible] = level[visible]
                    # Colors of the vertices are linear.
                    shaded = (color[..., :3] ** 2.2 * (weights @ shades[face])).clip(0, 1) ** (1 / 2.2)
                    picture[where][visible] = np.dstack([shaded, np.ones(level.shape)])[visible]
    parts = picture.reshape(tall, zoom, wide * 3, zoom, 4)
    alpha = parts[..., 3].mean((1, 3))
    color = parts[..., :3].sum((1, 3)) / np.maximum(parts[..., 3].sum((1, 3)), 1)[..., None]
    # Colors continue around the shape, so that its edges are not dark from afar.
    known = alpha > 0.25
    for _ in range(40):
        total, count = np.zeros_like(color), np.zeros(known.shape)
        for axis, move in ((0, 1), (0, -1), (1, 1), (1, -1)):
            beside = np.roll(known, move, axis)
            total += np.roll(color, move, axis) * beside[..., None]
            count += beside
        new = ~known & (count > 0)
        color[new] = total[new] / count[new][:, None]
        known |= new
    color[~known] = color[alpha > 0.5].mean(0)
    output = io.BytesIO()
    Image.fromarray((np.dstack([color, alpha * 1.18]) * 255).clip(0, 255).astype('u1')).save(output, 'WEBP', quality=84, method=6, exact=True)
    parts = [cards_binary[view.get('byteOffset', 0):][:view['byteLength']] for view in cards['bufferViews']]
    parts[image] = output.getvalue()
    binary = b''
    for view, part in zip(cards['bufferViews'], parts):
        binary += b'\0' * (-len(binary) % 4)
        view['byteOffset'], view['byteLength'] = len(binary), len(part)
        binary += part
    cards['buffers'] = [{'byteLength': len(binary) + (-len(binary) % 4)}]
    write_glb(name + '-far', cards, binary)


# ---------------------------------------------------------------- the ground, covered with leaves
def add_leaves(picture, count, light, sizes=(15, 31), find_x=None):
    """Draw maple leaves and their shadows on a picture repeating without seams."""
    size = picture.width
    palettes = [CRIMSON[1:], CRIMSON[1:], ORANGE[1:], ORANGE[1:], GOLD[1:], RUSSET[1:]]
    sheet, shadow = Image.new('RGBA', picture.size, (0, 0, 0, 0)), Image.new('RGBA', picture.size, (0, 0, 0, 0))
    draw, draw_shadow = ImageDraw.Draw(sheet), ImageDraw.Draw(shadow)
    for _ in range(count):
        x, y, radius, turn = find_x() if find_x else rng.uniform(0, size), rng.uniform(0, size), rng.uniform(*sizes), rng.uniform(0, 6.28)
        palette = palettes[rng.integers(len(palettes))]
        color = tuple(int(c * rng.uniform(0.62, 1) * light) for c in palette[rng.integers(1, len(palette) - 1)])
        squash, skew = rng.uniform(0.55, 1), rng.uniform(0, 3.14)
        # Five pointed lobes.
        points = []
        for index in range(20):
            angle = -math.pi / 2 + (index / 20) * 2 * math.pi
            length = {0: 1, 1: 0.52, 2: 0.34, 3: 0.52}[index % 4] * (0.72 if index in (8, 12) else 0.3 if index == 10 else 1)
            px, py = math.cos(angle) * length * radius, math.sin(angle) * length * radius
            u, v = px * math.cos(skew) + py * math.sin(skew), (-px * math.sin(skew) + py * math.cos(skew)) * squash
            points.append((x + u * math.cos(turn) - v * math.sin(turn), y + u * math.sin(turn) + v * math.cos(turn)))
        for dx in (-size, 0, size):
            for dy in (-size, 0, size):
                if not (-40 < x + dx < size + 40 and -40 < y + dy < size + 40):
                    continue
                moved = [(px + dx, py + dy) for px, py in points]
                draw_shadow.polygon([(px + 3, py + 4) for px, py in moved], fill=(12, 5, 2, 150))
                draw.polygon(moved, fill=color + (255,))
                draw.line([moved[0], moved[10]], fill=tuple(int(c * 0.72) for c in color) + (255,), width=1)
                draw.line([moved[4], moved[16]], fill=tuple(int(c * 0.8) for c in color) + (255,), width=1)
    picture = Image.alpha_composite(picture, shadow.filter(ImageFilter.GaussianBlur(2.5)))
    return Image.alpha_composite(picture, sheet)


def make_road(asset_store):
    """The road of a mountain pass, with leaves on its sides."""
    folder = os.path.join(asset_store, 'assets', 'public', '3D Road', 'Roads')
    road = Image.open(os.path.join(folder, 'road-highway-color.jpg')).convert('RGB')
    size = road.width
    # The asphalt is older: paler, with the traces of the wheels.
    pixels = np.asarray(road).astype(float)
    road = Image.fromarray((pixels * 1.12 + np.array([26, 24, 24])).clip(0, 255).astype('u1')).convert('RGBA')

    def beside():
        return (abs(rng.normal(0, 0.075)) if rng.uniform() < 0.86 else rng.uniform(0, 0.5)) * size

    for layer in range(3):
        road = add_leaves(road, 230, 0.7 + 0.12 * layer, (13, 24), lambda: beside() if rng.uniform() < 0.5 else size - beside())
    road.convert('RGB').resize((1024, 1024), Image.LANCZOS).save(os.path.join(ASSETS, 'road-pass.webp'), quality=80, method=6)
    Image.open(os.path.join(folder, 'road-highway-normal.jpg')).convert('RGB').resize((512, 512), Image.LANCZOS).save(
        os.path.join(ASSETS, 'road-pass-normal.webp'), quality=80, method=6)


def make_sky(asset_store):
    """The sunset of the asset store, turned by a quarter so that the sun is beside Mount Fuji."""
    folder = os.path.join(asset_store, 'assets', 'public', '3D Skyboxes')
    for name, source in (('left', 'Front'), ('front', 'Right'), ('right', 'Back'), ('back', 'Left'), ('top', 'Top'), ('bottom', 'Bottom')):
        face = Image.open(os.path.join(folder, 'Golden Sunset_%s.jpg' % source)).convert('RGB')
        if name in ('top', 'bottom'):
            face = face.rotate(90 if name == 'top' else -90)
        face.save(os.path.join(ASSETS, 'sunset-%s.webp' % name), quality=82 if name != 'bottom' else 60, method=6)


def make_leaves():
    ground = Image.open(os.path.join(ASSETS, 'ground-forest.webp')).convert('RGB')
    size = ground.width
    base = np.asarray(ground).astype(float)
    light = base.mean(-1) / 255
    ground = Image.fromarray((gradient(np.clip(light * 1.5, 0, 1), RUSSET) * 0.55 + base * 0.3).clip(0, 255).astype('u1'))
    zoom = 2
    big = ground.resize((size * zoom, size * zoom), Image.LANCZOS).convert('RGBA')
    for layer in range(5):
        big = add_leaves(big, 420, 0.62 + 0.09 * layer)
    big.convert('RGB').resize((size, size), Image.LANCZOS).save(os.path.join(ASSETS, 'ground-leaves.webp'), quality=82, method=6)
    # Straw colored grass.
    grass = np.asarray(Image.open(os.path.join(ASSETS, 'ground-grass.webp')).convert('RGB')).astype(float)
    light = grass.mean(-1)
    low, high = np.percentile(light, [1, 99])
    dry = gradient(np.clip((light - low) / (high - low), 0, 1), [(46, 36, 16), (120, 96, 44), (172, 142, 72), (212, 184, 110)])
    Image.fromarray((dry * 0.8 + grass * 0.2).clip(0, 255).astype('u1')).save(os.path.join(ASSETS, 'ground-dry-grass.webp'), quality=80, method=6)


def make_cliff():
    """A cliff of fractured rock and its normal map. It repeats without seams."""
    from scipy.ndimage import gaussian_filter
    from scipy.spatial import cKDTree
    size = 1024
    seeds = np.random.default_rng(21)

    def noise(across, along=None):
        grid = gaussian_filter(seeds.standard_normal((size, size)), (across, along or across), mode='wrap')
        return grid / grid.std()

    rows, columns = np.mgrid[0:size, 0:size].astype(float)
    height, tone = np.zeros((size, size)), np.zeros((size, size))
    # Blocks of rock are wider than high. Each one is a tilted face, broken in smaller ones.
    for count, weight, bend in ((46, 1.0, 16), (240, 0.42, 7), (1300, 0.16, 3)):
        stretch = 1.9
        centers = seeds.uniform(0, size, (count, 2))
        x, y = columns + noise(30) * bend, rows + noise(30) * bend
        copies = np.concatenate([centers + (dx, dy) for dx in (-size, 0, size) for dy in (-size, 0, size)])
        tree = cKDTree(copies * (1 / stretch, 1))
        _, nearest_cell = tree.query(np.dstack([x / stretch, y]).reshape(-1, 2))
        cell = nearest_cell % count
        offset = np.stack([x.ravel(), y.ravel()], 1) - copies[nearest_cell]
        tilt = seeds.normal(0, 1, (count, 2)) * (0.6, 1) + (0, 0.7)
        radius = size / math.sqrt(count)
        height += weight * (seeds.uniform(0, 1, count)[cell] * 0.9 + (offset * tilt[cell]).sum(1) / radius * 0.42).reshape(size, size)
        tone += weight * seeds.normal(0, 1, count)[cell].reshape(size, size)
    height += noise(2.2) * 0.022 + noise(5) * 0.03
    dx, dy = np.roll(height, -1, 1) - np.roll(height, 1, 1), np.roll(height, -1, 0) - np.roll(height, 1, 0)
    dx, dy = np.clip(dx, -0.35, 0.35), np.clip(dy, -0.35, 0.35)
    hollow = np.clip(gaussian_filter(height, 9, mode='wrap') - height, -0.4, 0.7) + 0.6 * np.clip(gaussian_filter(height, 28, mode='wrap') - height, -0.4, 0.7)
    crack = smoothstep(np.hypot(dx, dy), 0.12, 0.34)
    light = 0.82 + np.clip(-dy * 2.4 - dx * 0.8, -0.4, 0.34)
    shade = np.clip(light * (1 - 0.75 * np.clip(hollow, 0, 1)) * (1 - 0.35 * crack) + 0.12 * np.clip(-hollow, 0, 1), 0.1, 1.1)
    shade *= 1 + noise(0.8) * 0.045 + noise(2) * 0.04
    mix = smoothstep(tone * 0.5 + noise(60) * 0.5, -1.2, 1.4)[..., None]
    color = np.array([142, 124, 114]) * (1 - mix) + np.array([206, 186, 166]) * mix
    rust = (smoothstep(noise(34, 20) + tone * 0.35, 0.7, 2.4) * 0.45)[..., None]
    color = color * (1 - rust) + np.array([184, 118, 78]) * rust
    lichen = (smoothstep(noise(7) * 0.7 + noise(44), 0.9, 2.3) * smoothstep(-hollow, -0.15, 0.2) * 0.55)[..., None]
    color = color * (1 - lichen) + np.array([150, 150, 104]) * lichen
    Image.fromarray((color * shade[..., None]).clip(0, 255).astype('u1')).save(os.path.join(ASSETS, 'ground-cliff-layers.webp'), quality=80, method=6)
    normal = np.dstack([-dx * 4.5, dy * 4.5, np.ones_like(dx)])
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    Image.fromarray(((normal * 0.5 + 0.5) * 255).astype('u1')).resize((768, 768), Image.LANCZOS).save(
        os.path.join(ASSETS, 'ground-cliff-layers-normal.webp'), quality=82, method=6)


# ---------------------------------------------------------------- models
class Mesh:
    """Parts sharing a texture, colored by vertex. Y is up, in meters."""

    def __init__(self):
        self.positions, self.normals, self.colors, self.uvs, self.indices = [], [], [], [], []

    def add(self, positions, normals, uvs, indices, color):
        start = sum(len(part) for part in self.positions)
        self.positions.append(np.array(positions, 'f4'))
        self.normals.append(np.array(normals, 'f4'))
        self.uvs.append(np.array(uvs, 'f4'))
        self.colors.append(np.tile(np.array([(c / 255) ** 2.2 for c in color], 'f4'), (len(positions), 1)))
        self.indices.append(np.array(indices, 'u4').reshape(-1) + start)

    def box(self, center, size, color, turn=0, tilt=0, along=None):
        """`turn` is around Y, `tilt` around Z."""
        center, half = np.array(center, float), np.array(size, float) / 2
        ct, st, cz, sz = math.cos(turn), math.sin(turn), math.cos(tilt), math.sin(tilt)
        rotation = np.array([[ct, 0, st], [0, 1, 0], [-st, 0, ct]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        positions, normals, uvs, indices = [], [], [], []
        for axis in range(3):
            for sign in (-1, 1):
                a, b = (axis + 1) % 3, (axis + 2) % 3
                normal = np.zeros(3)
                normal[axis] = sign
                start = len(positions)
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    corner = np.zeros(3)
                    corner[axis], corner[a], corner[b] = sign * half[axis], u * half[a], v * half[b]
                    positions.append(rotation @ corner + center)
                    normals.append(rotation @ normal)
                    uvs.append((u * half[a] / 2, v * half[b] / 2))
                order = (0, 1, 2, 0, 2, 3) if sign > 0 else (0, 2, 1, 0, 3, 2)
                indices += [start + i for i in order]
        self.add(positions, normals, uvs, indices, color)

    def turned(self, profile, color, center=(0, 0, 0), sides=20, sharp=False, lean=0):
        """A shape turned around Y, from its (radius, height) profile. `sharp` sides are flat."""
        positions, normals, uvs, indices = [], [], [], []
        length = 0
        for (r0, y0), (r1, y1) in zip(profile[:-1], profile[1:]):
            run = math.hypot(r1 - r0, y1 - y0)
            if run == 0:
                continue
            nr, ny = (y1 - y0) / run, -(r1 - r0) / run
            for side in range(sides):
                start = len(positions)
                for column in (0, 1):
                    angle = (side + column) / sides * 2 * math.pi
                    normal_angle = (side + 0.5) / sides * 2 * math.pi if sharp else angle
                    for r, y, v in ((r0, y0, length), (r1, y1, length + run)):
                        positions.append((center[0] + r * math.cos(angle) + lean * (y - profile[0][1]), center[1] + y, center[2] + r * math.sin(angle)))
                        normals.append((nr * math.cos(normal_angle), ny, nr * math.sin(normal_angle)))
                        uvs.append((angle * max(r0, r1) / 2, v / 2))
                indices += [start, start + 1, start + 2, start + 1, start + 3, start + 2]
            length += run
        self.add(positions, normals, uvs, indices, color)

    def ribbon(self, points, width, height, color):
        """A beam following points (x, y) in a vertical plane, centered on z = 0."""
        for (x0, y0), (x1, y1) in zip(points[:-1], points[1:]):
            length = math.hypot(x1 - x0, y1 - y0)
            self.box(((x0 + x1) / 2, (y0 + y1) / 2, 0), (length * 1.01, height, width), color, tilt=math.atan2(y1 - y0, x1 - x0))

    def arrays(self):
        return [np.concatenate(part) for part in (self.positions, self.normals, self.uvs, self.colors, self.indices)]


def texture(kind):
    size = 256
    grid = np.random.default_rng(8).standard_normal((size, size))
    from scipy.ndimage import gaussian_filter
    if kind == 'paint':
        # Vertical strokes of a painted wood, slightly worn.
        value = gaussian_filter(grid, (18, 0.8), mode='wrap')
        value = value / value.std() * 0.05 + gaussian_filter(grid[::-1], 14, mode='wrap') * 1.1
        value = 0.9 + value
        color = np.stack([value, value * 0.985, value * 0.97], -1)
    else:
        value = sum(gaussian_filter(np.roll(grid, k * 31, 0), k, mode='wrap') / gaussian_filter(grid, k, mode='wrap').std() * a
                    for k, a in ((0.7, 0.05), (2, 0.06), (9, 0.07)))
        moss = smoothstep(gaussian_filter(grid.T, 10, mode='wrap') / gaussian_filter(grid, 10, mode='wrap').std(), 0.5, 1.8)[..., None]
        color = (0.86 + value)[..., None] * (np.array([1, 0.99, 0.96]) * (1 - moss) + np.array([0.66, 0.74, 0.42]) * moss)
    output = io.BytesIO()
    Image.fromarray((color * 255).clip(0, 255).astype('u1')).save(output, 'WEBP', quality=82, method=6)
    return output.getvalue()


def save_model(name, parts):
    """parts: (mesh, texture kind or None, roughness, emissive color)."""
    binary, views, accessors, primitives, materials, images, kinds = b'', [], [], [], [], [], []

    def add_view(data, target=None):
        nonlocal binary
        binary += b'\0' * (-len(binary) % 4)
        views.append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(data), **({'target': target} if target else {})})
        binary += data
        return len(views) - 1

    for mesh, kind, roughness, emissive in parts:
        positions, normals, uvs, colors, indices = mesh.arrays()
        attributes = {}
        for key, data, type_name in (('POSITION', positions, 'VEC3'), ('NORMAL', normals, 'VEC3'), ('TEXCOORD_0', uvs, 'VEC2'), ('COLOR_0', colors, 'VEC3')):
            accessor = {'bufferView': add_view(data.astype('<f4').tobytes(), 34962), 'componentType': 5126, 'count': len(data), 'type': type_name}
            if key == 'POSITION':
                accessor.update(min=[float(v) for v in data.min(0)], max=[float(v) for v in data.max(0)])
            attributes[key] = len(accessors)
            accessors.append(accessor)
        accessors.append({'bufferView': add_view(indices.astype('<u4').tobytes(), 34963), 'componentType': 5125, 'count': len(indices), 'type': 'SCALAR'})
        material = {'name': kind or 'light', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': roughness}}
        if kind:
            if kind not in kinds:
                kinds.append(kind)
                images.append({'bufferView': add_view(texture(kind)), 'mimeType': 'image/webp', 'name': kind})
            material['pbrMetallicRoughness']['baseColorTexture'] = {'index': kinds.index(kind)}
        if emissive:
            material['emissiveFactor'] = emissive
        primitives.append({'attributes': attributes, 'indices': len(accessors) - 1, 'material': len(materials)})
        materials.append(material)
    gltf = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}],
            'meshes': [{'primitives': primitives}], 'materials': materials, 'accessors': accessors, 'bufferViews': views,
            'extensionsUsed': ['EXT_texture_webp'], 'extensionsRequired': ['EXT_texture_webp'],
            'samplers': [{'wrapS': 10497, 'wrapT': 10497, 'magFilter': 9729, 'minFilter': 9987}], 'images': images,
            'textures': [{'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': i}}} for i in range(len(images))],
            'buffers': [{'byteLength': len(binary) + (-len(binary) % 4)}]}
    write_glb(name, gltf, binary)


VERMILION, INK, STONE, GOLDEN = (214, 58, 24), (26, 24, 26), (150, 148, 140), (214, 164, 62)


def make_torii():
    """A gate over the road: 13.6 m between its pillars."""
    mesh = Mesh()
    half, top = 7.6, 9.2
    for side in (-1, 1):
        lean = -side * 0.035
        mesh.turned([(0.95, -4), (0.95, 0.5), (0.8, 0.72), (0.62, 0.74)], INK, (side * half, 0, 0), 24)
        mesh.turned([(0.62, 0.5), (0.52, top)], VERMILION, (side * half, 0, 0), 24, lean=lean)
        mesh.box((side * 7.33, 6.85, 0), (0.5, 0.34, 1.3), INK)
    mesh.box((0, 6.85, 0), (18.4, 0.75, 0.46), VERMILION)
    mesh.box((0, 7.95, 0), (0.9, 1.5, 0.4), VERMILION)
    mesh.box((0, 8.0, 0.26), (1.3, 1.75, 0.14), INK)
    mesh.box((0, 8.0, 0.35), (1.0, 1.42, 0.06), GOLDEN)
    curve = lambda x, base: base + 0.95 * abs(x / 10.6) ** 2.6
    xs = np.linspace(-9.9, 9.9, 17)
    mesh.ribbon([(x, curve(x, top + 0.0)) for x in xs], 0.86, 0.62, VERMILION)
    xs = np.linspace(-10.7, 10.7, 19)
    mesh.ribbon([(x, curve(x, top + 0.56)) for x in xs], 1.22, 0.52, VERMILION)
    mesh.ribbon([(x, curve(x, top + 0.92)) for x in xs], 1.5, 0.24, INK)
    save_model('torii', [(mesh, 'paint', 0.5, None)])


def make_lantern():
    mesh, light = Mesh(), Mesh()
    mesh.turned([(0.0, 0.0), (0.62, 0.0), (0.62, 0.22), (0.5, 0.34), (0.3, 0.42), (0.21, 0.5)], STONE, sides=6, sharp=True)
    mesh.turned([(0.2, 0.42), (0.17, 0.8), (0.21, 0.86), (0.21, 0.94), (0.17, 1.0), (0.2, 1.4)], STONE, sides=14)
    mesh.turned([(0.2, 1.38), (0.44, 1.56), (0.46, 1.68), (0.32, 1.7)], STONE, sides=6, sharp=True)
    for k in range(6):
        angle = k / 6 * 2 * math.pi
        mesh.box((math.cos(angle) * 0.28, 1.93, math.sin(angle) * 0.28), (0.09, 0.48, 0.09), STONE, turn=-angle)
    mesh.turned([(0.31, 2.12), (0.33, 2.18), (0.66, 2.2), (0.68, 2.27), (0.4, 2.46), (0.16, 2.66), (0.1, 2.7)], STONE, sides=6, sharp=True)
    mesh.turned([(0.09, 2.68), (0.13, 2.78), (0.12, 2.88), (0.0, 3.04)], STONE, sides=12)
    light.turned([(0.23, 1.7), (0.23, 2.15)], (255, 190, 96), sides=6, sharp=True)
    save_model('stone-lantern', [(mesh, 'stone', 0.92, None), (light, None, 1, [1.0, 0.56, 0.2])])


def make_bridge():
    """A vermilion bridge along X, 74 m long. The road is a separate object, at y = 0."""
    paint, stone = Mesh(), Mesh()
    half, width = 37, 7.1
    for side in (-1, 1):
        z = side * width
        for index in range(26):
            x = -half + index * (2 * half / 25)
            paint.box((x, 0.55, z), (0.26, 1.7, 0.26), VERMILION)
            if index % 5 == 0:
                paint.box((x, 0.72, z), (0.42, 2.2, 0.42), VERMILION)
                paint.box((x, 1.86, z), (0.5, 0.16, 0.5), INK)
                paint.turned([(0.17, 1.92), (0.22, 2.02), (0.2, 2.16), (0.07, 2.36), (0.0, 2.5)], GOLDEN, (x, 0, z), 14)
        for y, thick in ((1.32, 0.24), (0.86, 0.13), (0.46, 0.13)):
            paint.box((0, y, z), (2 * half, thick, thick), VERMILION)
        paint.box((0, -0.75, z), (2 * half, 0.9, 0.5), VERMILION)
        paint.box((0, -0.26, z), (2 * half, 0.1, 0.8), INK)
        # The arch under the deck.
        arch = lambda x: -1.6 - 12.5 * (x / half) ** 2
        steps = np.linspace(-half, half, 27)
        for x0, x1 in zip(steps[:-1], steps[1:]):
            y0, y1 = arch(x0), arch(x1)
            paint.box(((x0 + x1) / 2, (y0 + y1) / 2, z * 0.86), (math.hypot(x1 - x0, y1 - y0) * 1.02, 0.95, 0.7), VERMILION, tilt=math.atan2(y1 - y0, x1 - x0))
        for x in steps[1:-1:2]:
            y = arch(x)
            if y < -2.6:
                paint.box((x, (y - 1.1) / 2, z * 0.86), (0.36, -1.1 - y, 0.36), VERMILION)
    for x in np.linspace(-half, half, 20):
        paint.box((x, -0.85, 0), (0.45, 0.5, 2 * width), (150, 44, 24))
    for x in np.linspace(-half, half, 27)[1:-1:2]:
        y = -1.6 - 12.5 * (x / half) ** 2
        paint.box((x, y, 0), (0.4, 0.4, 2 * width * 0.86), VERMILION)
    paint.box((0, -0.55, 0), (2 * half, 0.16, 2 * width), (84, 58, 44))
    for side in (-1, 1):
        stone.box((side * (half + 1.6), -9.6, 0), (5, 18.4, 2 * width + 2.4), STONE)
        for z in (-width - 0.4, width + 0.4):
            stone.box((side * (half + 1.2), 0.9, z), (1.3, 3.0, 1.3), STONE)
            stone.turned([(1.0, 2.4), (0.95, 2.6), (0.0, 3.1)], STONE, (side * (half + 1.2), 0, z), 4, True)
    save_model('vermilion-bridge', [(paint, 'paint', 0.45, None), (stone, 'stone', 0.92, None)])


def make_leaf():
    """A leaf for the particles: they are colored by the emitter."""
    picture = Image.new('RGBA', (128, 128), (255, 255, 255, 0))
    draw = ImageDraw.Draw(picture)
    points = []
    for index in range(20):
        angle = -math.pi / 2 + (index / 20) * 2 * math.pi
        length = {0: 1, 1: 0.52, 2: 0.34, 3: 0.52}[index % 4] * (0.72 if index in (8, 12) else 0.3 if index == 10 else 1)
        points.append((64 + math.cos(angle) * length * 58, 66 + math.sin(angle) * length * 58))
    draw.polygon(points, fill=(255, 255, 255, 255))
    for index in (0, 4, 8, 12, 16):
        draw.line([(64, 74), points[index]], fill=(200, 200, 200, 255), width=3)
    draw.line([(64, 74), (66, 122)], fill=(190, 190, 190, 255), width=4)
    picture.resize((64, 64), Image.LANCZOS).save(os.path.join(ASSETS, 'leaf.png'), optimize=True)


def make_ghost():
    """The car of the best lap: the same shape, translucent and without textures."""
    gltf, binary = read_glb('car')
    used = set()
    for mesh in gltf['meshes']:
        for primitive in mesh['primitives']:
            primitive['attributes'] = {key: value for key, value in primitive['attributes'].items() if key in ('POSITION', 'NORMAL')}
            primitive['material'] = 0
            used |= {*primitive['attributes'].values(), primitive['indices']}
    gltf['materials'] = [{'name': 'ghost', 'alphaMode': 'BLEND', 'emissiveFactor': [0.1, 0.22, 0.3], 'pbrMetallicRoughness': {
        'baseColorFactor': [0.55, 0.85, 1, 0.22], 'metallicFactor': 0, 'roughnessFactor': 0.35}}]
    for key in ('images', 'textures', 'samplers'):
        gltf.pop(key, None)
    gltf['extensionsUsed'] = [name for name in gltf.get('extensionsUsed', []) if name in ('KHR_mesh_quantization',)]
    gltf['extensionsRequired'] = [name for name in gltf.get('extensionsRequired', []) if name in ('KHR_mesh_quantization',)]
    kept_accessors = sorted(used)
    kept_views = sorted({gltf['accessors'][i]['bufferView'] for i in kept_accessors})
    data = b''
    views = []
    for index in kept_views:
        view = gltf['bufferViews'][index]
        data += b'\0' * (-len(data) % 4)
        start = view.get('byteOffset', 0)
        views.append({**view, 'byteOffset': len(data)})
        data += binary[start:start + view['byteLength']]
    gltf['accessors'] = [{**gltf['accessors'][i], 'bufferView': kept_views.index(gltf['accessors'][i]['bufferView'])} for i in kept_accessors]
    gltf['bufferViews'], gltf['buffers'] = views, [{'byteLength': len(data) + (-len(data) % 4)}]
    for mesh in gltf['meshes']:
        for primitive in mesh['primitives']:
            primitive['attributes'] = {key: kept_accessors.index(value) for key, value in primitive['attributes'].items()}
            primitive['indices'] = kept_accessors.index(primitive['indices'])
    write_glb('car-ghost', gltf, data)


if __name__ == '__main__':
    make_ghost()
    make_leaf()
    for source, name, colors in (('maple', 'maple-red', CRIMSON), ('maple', 'maple-orange', ORANGE), ('cherry', 'maple-gold', GOLD)):
        if source == 'cherry':
            source = 'maple'
        recolor(source, name, colors)
        draw_far_model(name, source + '-far')
    recolor('bushes', 'bushes-red', CRIMSON)
    recolor('shrubs', 'shrubs-orange', ORANGE)
    recolor('ferns', 'ferns-russet', RUSSET, gain=1.1)
    recolor('tufts', 'pampas', STRAW)
    recolor('foxtails', 'foxtails-gold', STRAW)
    make_leaves()
    make_cliff()
    if len(sys.argv) > 1:
        make_road(sys.argv[1])
        make_sky(sys.argv[1])
    make_torii()
    make_lantern()
    make_bridge()
