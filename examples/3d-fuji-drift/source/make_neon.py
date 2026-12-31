#!/usr/bin/env python3
"""Makes Neon Bay: its map (data/neon.json), and the models and textures of the city, the bridge and the tunnel.

Only needed to change them: FACADES=<folder of the pictures made by render_neon_facades.py> python3 source/make_neon.py <folder of the GDevelop-assets repository>
Lengths are in meters here, and in pixels (20 by meter) in the map. X goes east, Y goes south, Z goes up from the sea.
"""
import io
import json
import math
import os
import subprocess
import sys
import tempfile
import wave
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

from make_autumn import write_glb
from map_tools import encode_paint, encode_terrain, smooth_path, smoothstep

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')
STORE = os.path.join(sys.argv[1], 'assets', 'public') if len(sys.argv) > 1 else ''
PIXELS = 20
SIZE, CELLS = 1400, 256
STEP = SIZE / CELLS
CENTER = (700, 700)
rng = np.random.default_rng(21)
blur = ndimage.gaussian_filter

# ---------------------------------------------------------------- the track
ROAD = [
    (306, 880, 3.2), (305, 800, 3), (311, 700, 3), (326, 600, 3), (368, 512, 3), (445, 458, 3),  # The seafront.
    (540, 446, 3), (630, 470, 3), (720, 446, 3), (810, 428, 3), (900, 452, 3),  # The neon street.
    (985, 498, 3), (1062, 560, 3), (1100, 640, 3),  # The tunnel.
    (1108, 720, 3), (1162, 785, 3), (1180, 850, 3), (1130, 900, 3), (1066, 928, 3), (1058, 990, 3.4), (1120, 1032, 5),  # The port.
    (1190, 1082, 8), (1182, 1168, 13), (1092, 1205, 19.5), (980, 1190, 27.5), (860, 1165, 35), (700, 1150, 39), (540, 1150, 37.5),
    (420, 1165, 30.5), (325, 1200, 23), (245, 1235, 16.5), (165, 1232, 11.5),  # The bridge.
    (102, 1182, 9), (84, 1105, 8.5), (140, 1045, 8), (108, 972, 7), (150, 912, 6), (212, 924, 5), (243, 972, 4.2), (288, 966, 3.6),  # The old town.
]
SHORE = [(352, 1700), (350, 1400), (345, 1150), (338, 900), (338, 720), (352, 640), (410, 575), (520, 545), (700, 540), (880, 555), (968, 620),
         (990, 720), (978, 900), (990, 1080), (1015, 1230), (1030, 1400), (1030, 1700)]
road = smooth_path(ROAD, 2, True)
road[:, 2] = ndimage.gaussian_filter1d(road[:, 2], 14, mode='wrap')
COUNT = len(road)
lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([road, road[:1]]), axis=0), axis=1))]
LENGTH = lengths[-1]
direction = np.roll(road, -1, 0) - np.roll(road, 1, 0)
direction = direction[:, :2] / np.hypot(direction[:, 0], direction[:, 1])[:, None]
right = np.stack([-direction[:, 1], direction[:, 0]], 1)
angles = np.arctan2(direction[:, 1], direction[:, 0])
at = lambda x, y: int(np.hypot(road[:, 0] - x, road[:, 1] - y).argmin())
SEAFRONT, STREET, TUNNEL, PORT, RAMP, BRIDGE, BRIDGE_END, OLD_TOWN = (
    at(306, 880), at(430, 466), at(890, 449), at(1101, 645), at(1165, 1060), at(1010, 1196), at(345, 1192), at(170, 1233))
CROSSING, RAILWAY = STREET + 88, STREET + 142
# The width of the road, for a normal width of 1: large along the sea, a boulevard until the crossing, large in the port, narrow in the old town.
HALF_WIDTH = 5.9
WIDTHS_ALONG = [(0, 1.55), (STREET - 20, 1.55), (STREET + 12, 2), (CROSSING + 12, 2), (CROSSING + 42, 1.1), (TUNNEL - 6, 1), (PORT + 6, 1), (PORT + 36, 1.75),
                (RAMP - 34, 1.75), (RAMP + 6, 1.25), (OLD_TOWN, 1.25), (OLD_TOWN + 24, 0.88), (COUNT - 34, 0.88), (COUNT, 1.55)]
widths = ndimage.gaussian_filter1d(np.interp(np.arange(COUNT), *zip(*WIDTHS_ALONG)), 5, mode='wrap')
half_width = widths * HALF_WIDTH
is_wide = widths > 1.42  # 4 lanes instead of 2.
turns = np.flatnonzero(np.diff(is_wide.astype(int)))
NARROW = [(a, b) for a, b in zip(turns[:-1], turns[1:]) if not is_wide[(a + b) // 2]]
is_elevated = (np.arange(COUNT) >= RAMP) & (np.arange(COUNT) <= OLD_TOWN)


def beside(index, side, along=0):
    """A position beside the road: `side` is positive on its right."""
    index %= COUNT
    return road[index, :2] + right[index] * side + direction[index] * along


def edge(index, side, along=0):
    """The same, where the road is wider or narrower: the distance to its border is kept."""
    return beside(index, side + math.copysign(half_width[index % COUNT] - HALF_WIDTH, side) if side else 0, along)


def road_distance_of(x, y):
    return np.hypot(road[:, 0] - x, road[:, 1] - y).min()


# ---------------------------------------------------------------- the ground
line = np.arange(CELLS + 1) * STEP
X, Y = np.meshgrid(line, line)
distance, nearest_index = np.full(X.shape, 1e9), np.zeros(X.shape, int)
for index in range(0, COUNT):
    value = np.hypot(X - road[index, 0], Y - road[index, 1])
    closer = value < distance
    distance[closer], nearest_index[closer] = value[closer], index
shore = smooth_path([(x, y) for x, y in SHORE], 4, False)
shore_picture = Image.new('L', (CELLS + 1, CELLS + 1), 0)
ImageDraw.Draw(shore_picture).polygon([(x / STEP, y / STEP) for x, y in shore], fill=255)
sea = np.asarray(shore_picture) > 0
from_sea = ndimage.distance_transform_edt(~sea) * STEP


def noise(scale, seed, shape=X.shape):
    grid = blur(np.random.default_rng(seed).standard_normal(shape), scale, mode='wrap')
    return grid / grid.std() * 0.45


LAND, FLOOR = 2.2, -90
ground_index = ~is_elevated
weights, total = np.zeros(X.shape), np.zeros(X.shape)
for index in np.flatnonzero(ground_index)[::4]:
    weight = np.exp(-((X - road[index, 0]) ** 2 + (Y - road[index, 1]) ** 2) / (2 * 34 ** 2))
    weights += weight
    total += weight * (road[index, 2] - 0.35)
height = (total + LAND * 0.02) / (weights + 0.02)
hills = smoothstep(-X, -95, 20) * 46 + smoothstep(Y, 1240, 1400) * smoothstep(-X, -260, -60) * 40
height += hills * smoothstep(distance, 16, 80) * (1 + 0.4 * noise(9, 4))
near = distance - (half_width[nearest_index] - HALF_WIDTH)  # As if the road had its normal width.
under = 1 - smoothstep(near, 9, 18)
on_ground = ground_index[nearest_index]
height = np.where(on_ground, height * (1 - under) + (road[nearest_index, 2] - 0.35) * under, height)
height = np.where(from_sea < 5, FLOOR, height)
LOWEST, HIGHEST = height.min() - 0.1, height.max() + 0.1

old_town = smoothstep(-X, -330, -270) * smoothstep(Y, 860, 900)
park = smoothstep(hills, 1, 7)
layers = np.zeros((4,) + X.shape)
layers[1] = np.round(255 * np.clip(old_town * smoothstep(distance, 9, 14) * smoothstep(noise(3, 7), -0.4, 0.2) * 0.8 + park, 0, 1))
layers[0] = 255 - layers[1]
color = np.full((4,) + X.shape, 255.0)
color[3] = 0
half = lambda grid: grid[::1, ::1][:257, :257]
free = smoothstep(near, 13, 17) * smoothstep(from_sea, 9, 14)
promenade = (1 - smoothstep(np.abs(X - 322), 4, 9)) * smoothstep(Y, 610, 660) * smoothstep(-Y, -1020, -960)

# ---------------------------------------------------------------- textures
FONT = os.path.join(STORE, 'Open Font License', 'Japanese', 'NotoSansJP-Black.ttf')
font = lambda size: ImageFont.truetype(FONT, size)
WARM, COOL, AMBER, PINK, CYAN, VIOLET, GREEN, RED, BLUE, WHITE = (
    (255, 208, 142), (196, 222, 255), (255, 168, 62), (255, 62, 150), (40, 226, 255), (158, 84, 255), (70, 255, 160), (255, 52, 40), (56, 110, 255), (255, 244, 226))
PALETTE = [WARM, COOL, AMBER, PINK, CYAN, VIOLET, GREEN, RED, BLUE, WHITE]


def encoded(image, quality=82):
    output = io.BytesIO()
    image.convert('RGB').save(output, 'WEBP', quality=quality, method=6)
    return output.getvalue()


def facade(kind):
    """For the skyline, far behind: 8 windows and 8 floors, some of them lighted. The picture of the wall, and the one of its lights."""
    seeds = np.random.default_rng({'office': 1, 'flats': 2, 'glass': 3}[kind])
    size = 768
    cell = size // 8
    walls = {'office': (58, 60, 70), 'flats': (74, 68, 70), 'glass': (22, 28, 40)}
    wall, light = Image.new('RGB', (size, size), walls[kind]), Image.new('RGB', (size, size))
    draw, glow = ImageDraw.Draw(wall), ImageDraw.Draw(light)
    for row in range(8):
        busy = seeds.uniform(0.15, 0.85) if kind == 'office' else 0.42 if kind == 'flats' else 0.3
        tone = [WARM, COOL, WHITE][seeds.integers(3)]
        for column in range(8):
            x, y = column * cell, row * cell
            boxes = {'office': [(4, 24, cell - 4, 76)], 'glass': [(3, 5, cell - 3, cell - 5)],
                     'flats': [(10, 26, 52, 80), (62, 26, 86, 60)]}[kind]
            is_lit = seeds.uniform() < busy
            for box in boxes:
                area = (x + box[0], y + box[1], x + box[2], y + box[3])
                draw.rectangle(area, fill=(14, 18, 28))
                if not is_lit and seeds.uniform() < 0.92:
                    continue
                hue = np.array(tone if kind == 'office' else (WARM, WARM, AMBER, COOL, WHITE)[seeds.integers(5)] if kind == 'flats'
                               else (COOL, CYAN, WARM, VIOLET)[seeds.choice(4, p=[0.5, 0.12, 0.3, 0.08])], float)
                strength = seeds.uniform(0.35, 1) if kind != 'glass' else seeds.uniform(0.15, 0.8)
                for step in range(area[1], area[3]):
                    fade = 1 - 0.55 * (step - area[1]) / (area[3] - area[1])
                    glow.line((area[0], step, area[2], step), fill=tuple((hue * strength * fade).astype(int)))
                if kind in ('flats', 'office') and seeds.uniform() < 0.45:  # A curtain or somebody.
                    start = seeds.integers(area[0], area[2] - 10)
                    glow.rectangle((start, area[1] + seeds.integers(0, 24), start + seeds.integers(6, 24), area[3]), fill=tuple((hue * strength * 0.3).astype(int)))
            if kind == 'flats':
                draw.rectangle((x, y + 80, x + cell, y + 88), fill=(96, 92, 92))
                draw.rectangle((x, y + 88, x + cell, y + cell), fill=(40, 38, 42))
                glow.rectangle((x, y + 80, x + cell, y + cell), fill=(3, 3, 3))
        if kind == 'office':
            draw.line((0, row * cell + 86, size, row * cell + 86), fill=(84, 86, 98), width=4)
    grain = np.asarray(wall).astype(float) * (1 + blur(seeds.standard_normal((size, size)), (9, 1.2), mode='wrap')[..., None] * 0.5)
    halo = np.asarray(light.filter(ImageFilter.GaussianBlur(7))).astype(float)
    picture = np.maximum(np.asarray(light).astype(float), halo * 0.5)
    return (encoded(Image.fromarray(grain.clip(0, 255).astype('u1'))), encoded(Image.fromarray(picture.clip(0, 255).astype('u1'))))


SHOPS = ['コンビニ 24H', 'ラーメン 一番星', '薬 くすり', '本 BOOKS', 'カフェ 雨音', 'ゲーム ARCADE', '寿司 みなと', '花 FLOWER', 'レコード', '居酒屋 灯', 'たこ焼き', '時計店']


def shop_windows():
    """12 shops, 64 meters by 4 meters."""
    seeds = np.random.default_rng(5)
    width, tall = 2304, 192
    light = Image.new('RGB', (width, tall))
    draw = ImageDraw.Draw(light)
    for index, name in enumerate(SHOPS):
        x = index * 192
        hue = np.array([COOL, WARM, GREEN, WARM, AMBER, VIOLET, WHITE, PINK, CYAN, AMBER, RED, WHITE][index], float)
        inside = hue * 0.35 + np.array([255, 236, 205]) * 0.65
        for row in range(56, 186):
            draw.line((x + 8, row, x + 183, row), fill=tuple((inside * (0.95 - 0.5 * (row - 56) / 130)).astype(int)))
        if index in (1, 4, 6, 9, 10):  # A bar: lamps, bottles, and people from behind.
            for lamp in (34, 96, 158):
                draw.line((x + lamp, 56, x + lamp, 76), fill=(30, 24, 20), width=2)
                draw.ellipse((x + lamp - 10, 74, x + lamp + 10, 90), fill=(255, 250, 225))
            for bottle in range(x + 14, x + 178, 7):
                draw.rectangle((bottle, 112 - seeds.integers(6, 15), bottle + 3, 112), fill=tuple((np.array(PALETTE[seeds.integers(10)]) * 0.5).astype(int)))
            draw.rectangle((x + 8, 112, x + 183, 115), fill=(70, 44, 28))
            for person in range(x + 24, x + 176, 26):
                if seeds.uniform() < 0.7:
                    tone = tuple(seeds.integers(22, 70, 3).tolist())
                    draw.ellipse((person - 6, 122, person + 6, 136), fill=(34, 24, 20))
                    draw.rounded_rectangle((person - 10, 136, person + 10, 176), 7, fill=tone)
            draw.rectangle((x + 8, 158, x + 183, 188), fill=(86, 54, 34))
        elif index in (5, 8, 11):  # Large objects in a window.
            for item in range(4):
                left = x + 16 + item * 42
                hue_2 = np.array(PALETTE[seeds.integers(10)])
                draw.rounded_rectangle((left, 84, left + 32, 150), 5, fill=tuple((hue_2 * 0.32).astype(int)))
                draw.rounded_rectangle((left + 5, 92, left + 27, 118), 3, fill=tuple(hue_2.tolist()))
            draw.rectangle((x + 8, 150, x + 183, 188), fill=tuple((hue * 0.22).astype(int)))
        for shelf in range(3 if index in (0, 2, 3, 7) else 0):
            level = 96 + shelf * 30
            for item in range(x + 14, x + 178, 9):
                goods = np.array(PALETTE[seeds.integers(10)]) * seeds.uniform(0.15, 0.75)
                draw.rectangle((item, level - seeds.integers(8, 20), item + 6, level), fill=tuple(goods.astype(int)))
            draw.line((x + 8, level + 1, x + 183, level + 1), fill=(46, 38, 34), width=3)
        for post in (8, 66, 124, 182):
            draw.line((x + post, 56, x + post, 188), fill=(12, 12, 14), width=5)
        if index in (1, 6, 9, 10):  # A curtain at the door.
            for part in range(4):
                draw.rectangle((x + 68 + part * 14, 58, x + 80 + part * 14, 96), fill=(150, 26, 24) if index != 6 else (28, 42, 110))
        draw.rectangle((x + 3, 4, x + 188, 50), fill=tuple((hue * 0.32).astype(int)))
        size = 30
        while font(size).getlength(name) > 172:
            size -= 1
        draw.text((x + 96, 27), name, font=font(size), fill=tuple(np.minimum(hue * 0.4 + 160, 255).astype(int)), anchor='mm')
    return encoded(light.point(lambda value: value * 0.3)), encoded(light)


SIGNS = [  # Vertical signs: text, color.
    ('居酒屋', RED), ('ラーメン', AMBER), ('カラオケ', PINK), ('酒場', CYAN), ('ホテル', VIOLET), ('寿司', BLUE), ('喫茶店', GREEN), ('銭湯', CYAN),
    ('焼き鳥', RED), ('ネオン湾', PINK), ('夜カフェ', AMBER), ('麻雀', GREEN), ('映画館', VIOLET), ('うどん', WARM), ('ドリフト', CYAN), ('薬局', GREEN)]
WIDE_SIGNS = [('NEON BAY', PINK), ('ドリフト DRIFT', CYAN), ('雨の街', VIOLET), ('GDEVELOP', BLUE), ('湾岸 BAYSIDE', AMBER), ('夜景', RED), ('踊る CLUB 鯉', PINK), ('深夜営業', GREEN)]
PANELS = [('湾岸線', 'Bay Bridge', '港 Port'), ('旧市街', 'Old Town', '海岸 Seafront')]
ATLAS = 2048


def sign_atlas():
    light = Image.new('RGB', (ATLAS, ATLAS), (4, 4, 7))
    places = {}

    def neon(area, hue, write, back=0.1):
        x0, y0, x1, y1 = area
        part = Image.new('RGB', (x1 - x0, y1 - y0))
        draw = ImageDraw.Draw(part)
        draw.rounded_rectangle((9, 9, part.width - 10, part.height - 10), 14, outline=hue, width=6)
        write(draw, tuple(hue))
        halo = np.asarray(part.filter(ImageFilter.GaussianBlur(11))).astype(float) * 0.9 + np.asarray(part.filter(ImageFilter.GaussianBlur(3))).astype(float) * 0.7
        core = Image.new('RGB', part.size)
        draw = ImageDraw.Draw(core)
        draw.rounded_rectangle((11, 11, part.width - 12, part.height - 12), 12, outline=tuple((np.array(hue) * 0.4 + 150).clip(0, 255).astype(int)), width=2)
        write(draw, tuple((np.array(hue) * 0.45 + 140).clip(0, 255).astype(int)))
        picture = np.maximum(halo, np.asarray(core)) + np.array(hue) * back
        light.paste(Image.fromarray(picture.clip(0, 255).astype('u1')), (x0, y0))
        return x0 / ATLAS, y0 / ATLAS, x1 / ATLAS, y1 / ATLAS

    for index, (text, hue) in enumerate(SIGNS):
        x, y = index % 16 * 128, 0

        def write(draw, fill, text=text):
            step = 470 / len(text)
            size = int(min(100, step * 0.95))
            for order, letter in enumerate(text):
                if letter == 'ー':  # Long vowels are vertical in vertical texts.
                    middle = 21 + step * (order + 0.5)
                    draw.line((64, middle - size * 0.36, 64, middle + size * 0.36), fill=fill, width=max(6, size // 10))
                else:
                    draw.text((64, 21 + step * (order + 0.5)), letter, font=font(size), fill=fill, anchor='mm')
        places['tall%d' % index] = (neon((x, y, x + 128, 512), hue, write), hue)
    for index, (text, hue) in enumerate(WIDE_SIGNS):
        x, y = index % 4 * 512, 512 + index // 4 * 192

        def write(draw, fill, text=text):
            size = 120
            while font(size).getlength(text) > 455:
                size -= 2
            draw.text((256, 94), text, font=font(size), fill=fill, anchor='mm')
        places['wide%d' % index] = (neon((x, y, x + 512, y + 192), hue, write), hue)
    draw = ImageDraw.Draw(light)
    for index, (title, first, second) in enumerate(PANELS):  # Road signs over the road.
        x, y = index * 1024, 896
        draw.rounded_rectangle((x + 6, y + 6, x + 1017, y + 249), 20, fill=(4, 62, 44), outline=(190, 220, 205), width=8)
        draw.text((x + 50, y + 128), title, font=font(104), fill=(214, 236, 226), anchor='lm')
        draw.text((x + 900, y + 78), first, font=font(66), fill=(214, 236, 226), anchor='rm')
        draw.text((x + 900, y + 178), second, font=font(66), fill=(214, 236, 226), anchor='rm')
        draw.polygon([(x + 945, y + 52), (x + 975, y + 88), (x + 915, y + 88)], fill=(214, 236, 226))
        draw.rectangle((x + 937, y + 86, x + 953, y + 110), fill=(214, 236, 226))
        draw.polygon([(x + 980, y + 178), (x + 944, y + 148), (x + 944, y + 208)], fill=(214, 236, 226))
        draw.rectangle((x + 918, y + 170, x + 946, y + 186), fill=(214, 236, 226))
        places['panel%d' % index] = ((x / ATLAS, y / ATLAS, (x + 1024) / ATLAS, (y + 256) / ATLAS), GREEN)
    # Large screens: a wave at sunset, a car at night, a cat, and a drink.
    for index in range(4):
        x, y, width, tall = index * 512, 1152, 512, 640
        rows, columns = np.mgrid[0:tall, 0:width] / np.array([tall, width]).reshape(2, 1, 1)
        top, bottom = np.array([[(60, 10, 110), (255, 90, 90)], [(8, 14, 70), (30, 210, 255)], [(255, 90, 160), (255, 190, 90)], [(8, 90, 90), (150, 255, 170)]][index], float)
        picture = top + (bottom - top) * rows[..., None]
        if index == 0:
            sun = np.hypot((columns - 0.5) * width, (rows - 0.45) * tall) < 130
            picture[sun & ((rows * 40 % 1 > 0.35) | (rows < 0.42))] = (255, 214, 120)
            for wave in range(5):
                crest = 0.62 + wave * 0.08 + 0.018 * np.sin(columns * 18 + wave * 2)
                picture[rows > crest] = np.array([40, 60, 170]) * (1 - wave * 0.13) + np.array([0, 40, 60])
        part = Image.fromarray(picture.clip(0, 255).astype('u1'))
        pen = ImageDraw.Draw(part)
        if index == 0:
            pen.text((256, 70), '夏の海へ', font=font(88), fill=(255, 250, 235), anchor='mm')
        elif index == 1:
            pen.polygon([(60, 420), (110, 372), (180, 360), (240, 306), (350, 306), (404, 366), (454, 380), (462, 430), (60, 430)], fill=(6, 8, 26))
            pen.polygon([(200, 358), (250, 318), (340, 318), (378, 360)], fill=(90, 230, 255))
            for wheel in (142, 384):
                pen.ellipse((wheel - 38, 392, wheel + 38, 468), fill=(6, 8, 26), outline=(255, 60, 160), width=7)
            for streak in range(9):
                pen.line((0, 490 + streak * 15, 512, 490 + streak * 15), fill=(255, 60, 160) if streak % 2 else (40, 226, 255), width=4)
            pen.text((256, 120), '走れ', font=font(150), fill=(255, 255, 255), anchor='mm')
        elif index == 2:
            pen.polygon([(130, 260), (150, 130), (226, 200)], fill=(40, 20, 60))
            pen.polygon([(382, 260), (362, 130), (286, 200)], fill=(40, 20, 60))
            pen.ellipse((112, 170, 400, 440), fill=(40, 20, 60))
            for eye in (196, 316):
                pen.ellipse((eye - 34, 262, eye + 34, 340), fill=(120, 255, 190))
                pen.ellipse((eye - 9, 266, eye + 9, 336), fill=(20, 10, 30))
            pen.polygon([(244, 352), (268, 352), (256, 368)], fill=(255, 130, 170))
            pen.text((256, 545), 'ねこカフェ', font=font(84), fill=(255, 255, 255), anchor='mm')
        else:
            pen.polygon([(170, 200), (342, 200), (318, 470), (194, 470)], fill=(236, 255, 246))
            pen.polygon([(178, 280), (334, 280), (318, 462), (196, 462)], fill=(255, 150, 50))
            pen.line((286, 90, 250, 440), fill=(255, 60, 120), width=14)
            for x0, y0 in ((206, 300), (262, 340), (222, 390)):
                pen.rounded_rectangle((x0, y0, x0 + 42, y0 + 42), 8, fill=(255, 214, 150))
            pen.text((256, 560), '冷たい一杯', font=font(80), fill=(4, 50, 50), anchor='mm')
        light.paste(part, (x, y))
        places['screen%d' % index] = ((x / ATLAS, y / ATLAS, (x + width) / ATLAS, (y + tall) / ATLAS), tuple(int(v) for v in (top + bottom) / 2 + 40))
    # Drinks machines, and paper lanterns with a character.
    for index, hue in enumerate((RED, BLUE, WHITE, GREEN)):
        x, y = index * 128, 1792
        draw.rectangle((x, y, x + 127, y + 255), fill=tuple((np.array(hue) * 0.5).astype(int)))
        draw.rectangle((x + 10, y + 12, x + 117, y + 150), fill=(238, 244, 250))
        for row in range(3):
            for column in range(6):
                can = PALETTE[(row * 5 + column * 3 + index) % 10]
                draw.rounded_rectangle((x + 15 + column * 17, y + 20 + row * 44, x + 27 + column * 17, y + 50 + row * 44), 3, fill=tuple(int(v * 0.8) for v in can))
        draw.rectangle((x + 20, y + 200, x + 107, y + 236), fill=(10, 10, 14))
        places['drinks%d' % index] = ((x / ATLAS, y / ATLAS, (x + 128) / ATLAS, (y + 256) / ATLAS), WHITE)
    for index, letter in enumerate('祭酒湯福'):
        x, y = 512 + index * 128, 1792
        rows = np.linspace(-1, 1, 256)
        bright = (1 - 0.55 * rows ** 2) * (0.88 + 0.12 * np.cos(rows * 46))
        part = Image.fromarray((np.array([255, 74, 30]) * bright[:, None, None] * np.ones((1, 128, 1))).clip(0, 255).astype('u1'))
        ImageDraw.Draw(part).text((64, 128), letter, font=font(88), fill=(30, 6, 4), anchor='mm')
        light.paste(part, (x, y))
        places['lantern%d' % index] = ((x / ATLAS, y / ATLAS, (x + 128) / ATLAS, (y + 256) / ATLAS), (255, 90, 40))
    return light, places


CONTAINERS = [(150, 34, 26), (24, 62, 118), (188, 92, 20), (22, 92, 74), (132, 134, 140), (112, 24, 56), (28, 102, 134), (196, 160, 40)]
BRANDS = ['KAIUN', 'NEON LINE', '湾岸物流', 'AOBA LINE', 'BLUE KOI', '鶴丸', 'MINATO', 'OCEAN 9']


def container_pictures():
    """The long side of 8 containers, and their doors."""
    picture = Image.new('RGB', (1024, 1024))
    seeds = np.random.default_rng(14)
    for index, hue in enumerate(CONTAINERS):
        x, y = index % 2 * 512, index // 2 * 256
        waves = 0.82 + 0.18 * np.sign(np.sin(np.arange(400) / 400 * 2 * np.pi * 26))
        side = np.array(hue, float) * waves[None, :, None] * np.ones((256, 1, 1))
        rust = blur(seeds.standard_normal((256, 400)), (22, 3)) * 22
        side = side * (1 - 0.35 * smoothstep(rust, 0.6, 2)[..., None])
        part = Image.new('RGB', (512, 256), tuple(int(v * 0.8) for v in hue))
        part.paste(Image.fromarray(side.clip(0, 255).astype('u1')), (0, 0))
        draw = ImageDraw.Draw(part)
        size = 92
        while font(size).getlength(BRANDS[index]) > 330:
            size -= 2
        draw.text((200, 122), BRANDS[index], font=font(size), fill=(226, 228, 230), anchor='mm')
        for bar in (420, 446, 478, 502):
            draw.line((bar, 14, bar, 244), fill=tuple(int(v * 0.45) for v in hue), width=5)
        draw.line((461, 0, 461, 256), fill=(16, 16, 18), width=4)
        draw.rectangle((0, 0, 511, 255), outline=tuple(int(v * 0.5) for v in hue), width=7)
        draw.line((402, 0, 402, 256), fill=tuple(int(v * 0.5) for v in hue), width=7)
        picture.paste(part, (x, y))
    return encoded(picture)


def reflection_streaks():
    """What the sea shows of the lights of the city: long streaks, fading with the depth."""
    seeds = np.random.default_rng(9)
    width, tall = 1024, 256
    picture = np.zeros((tall, width, 3))
    rows = np.arange(tall)[:, None] / tall
    for _ in range(330):
        center, thick = seeds.uniform(0, width), seeds.uniform(1.2, 7)
        hue = np.array([WARM, WARM, AMBER, COOL, PINK, CYAN, VIOLET, RED][seeds.integers(8)], float)
        columns = (np.arange(width) - center + width / 2) % width - width / 2
        shape = np.exp(-(columns / thick) ** 2)[None, :]
        reach = seeds.uniform(0.15, 0.6)
        ripple = 0.72 + 0.28 * np.sin(rows * seeds.uniform(90, 200) + seeds.uniform(0, 6))
        picture += (shape * np.exp(-rows / reach * 1.6) * ripple)[..., None] * hue * seeds.uniform(0.12, 0.6)
    picture *= smoothstep(1 - rows, 0, 0.3)[..., None]
    return encoded(Image.fromarray(picture.clip(0, 255).astype('u1')), 85)


# ---------------------------------------------------------------- models, written in the coordinates of the scene
class Model:
    """Flat faces, by material. The colors of the faces are the light they get: nothing else is computed at night."""

    def __init__(self):
        self.parts = {}

    def face(self, material, corners, uv=(0, 0, 1, 1), shade=(1, 1, 1), uvs=None, shades=None):
        """4 corners: bottom left, bottom right, top right, top left, seen from outside."""
        corners = np.array(corners, float)
        normal = np.cross(corners[1] - corners[0], corners[3] - corners[0])
        # Axes of the scene are left-handed.
        normal = -normal / max(np.linalg.norm(normal), 1e-9)
        u0, v0, u1, v1 = uv
        part = self.parts.setdefault(material, ([], [], [], []))
        part[0].append(corners)
        part[1].append(np.tile(normal, (4, 1)))
        part[2].append(np.array(uvs if uvs is not None else [(u0, v1), (u1, v1), (u1, v0), (u0, v0)], float))
        part[3].append(np.array(shades if shades is not None else np.tile(shade, (4, 1)), float))

    def box(self, material, x, y, z, along, across, tall, angle=0, shade=(1, 1, 1), uv=None, tops=True, bottom=False, dark_base=1.0):
        """A box standing on z, turned by `angle` radians. `uv(length, height)` gives the part of the texture of a side."""
        c, s = math.cos(angle), math.sin(angle)
        to = lambda a, b, h: (x + a * c - b * s, y + a * s + b * c, z + h)
        a, b = along / 2, across / 2
        shade = np.array(shade, float)
        for (a0, b0), (a1, b1), length in (((-a, b), (a, b), along), ((a, -b), (-a, -b), along), ((a, b), (a, -b), across), ((-a, -b), (-a, b), across)):
            self.face(material, [to(a0, b0, 0), to(a1, b1, 0), to(a1, b1, tall), to(a0, b0, tall)], uv(length, tall) if uv else (0, 0, 1, 1),
                      shades=[shade * dark_base, shade * dark_base, shade, shade])
        if tops:
            self.face('plain', [to(-a, b, tall), to(-a, -b, tall), to(a, -b, tall), to(a, b, tall)][::-1], shade=(0.05, 0.055, 0.07))
        if bottom:
            self.face('plain', [to(-a, b, 0), to(-a, -b, 0), to(a, -b, 0), to(a, b, 0)], shade=shade * 0.5)

    def neon(self, x0, y0, z0, x1, y1, z1, thick, hue):
        """A tube of light between two points: two crossed faces, seen from both sides."""
        start, end = np.array((x0, y0, z0), float), np.array((x1, y1, z1), float)
        way = (end - start) / max(np.linalg.norm(end - start), 1e-6)
        first = np.cross(way, (0, 0, 1) if abs(way[2]) < 0.9 else (1, 0, 0))
        first = first / np.linalg.norm(first) * thick / 2
        second = np.cross(way, first)
        u = (PALETTE.index(hue) + 0.5) / len(PALETTE)
        for side in (first, second):
            self.face('neon', [start - side, end - side, end + side, start + side], (u, 0.5, u, 0.5))

    def save(self, name, materials, center=(0, 0), extra=None):
        binary, views, accessors, primitives, images, textures, used = b'', [], [], [], [], {}, []

        def add_view(data, target=None):
            nonlocal binary
            binary += b'\0' * (-len(binary) % 4)
            views.append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(data), **({'target': target} if target else {})})
            binary += data
            return len(views) - 1

        def add_accessor(data, kind, component=5126, target=34962, **more):
            data = np.ascontiguousarray(data, {5126: '<f4', 5125: '<u4', 5121: 'u1', 5120: 'i1'}[component])
            view = add_view(data.tobytes(), target)
            if component == 5120:  # Normals are padded to 4 bytes.
                views[view]['byteStride'] = 4
            accessors.append({'bufferView': view, 'componentType': component, 'count': len(data), 'type': kind, **more})
            return len(accessors) - 1

        def add_texture(data):
            if data not in textures:
                textures[data] = len(images)
                images.append({'bufferView': add_view(data), 'mimeType': 'image/webp'})
            return {'index': textures[data]}

        count = 0
        for material_name, (positions, normals, uvs, shades) in self.parts.items():
            positions, normals = np.concatenate(positions), np.concatenate(normals)
            turn = lambda data: data[:, [0, 2, 1]]
            padded = lambda data, last: np.concatenate([data, np.full((len(data), 1), last)], 1)
            positions = turn(positions - (center[0], center[1], 0)).astype('f4')
            faces = np.arange(len(positions)).reshape(-1, 4)
            indices = faces[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
            a, b, c = positions[indices[:, 0]], positions[indices[:, 1]], positions[indices[:, 2]]
            flipped = (np.cross(b - a, c - a) * turn(normals)[indices[:, 0]]).sum(1) < 0
            indices[flipped] = indices[flipped][:, [0, 2, 1]]
            count += len(indices)
            look = materials[material_name]
            attributes = {'POSITION': add_accessor(positions, 'VEC3', min=positions.min(0).tolist(), max=positions.max(0).tolist()), 'TEXCOORD_0': add_accessor(np.concatenate(uvs), 'VEC2')}
            if look.get('unlit'):  # Colors over 1 are brighter than white, normals are not used.
                attributes['COLOR_0'] = add_accessor(padded(np.concatenate(shades), 1), 'VEC4')
            else:
                attributes.update(NORMAL=add_accessor(padded(np.round(turn(normals) * 127), 0), 'VEC3', 5120, normalized=True),
                                  COLOR_0=add_accessor(padded(np.round(np.concatenate(shades).clip(0, 1) * 255), 255), 'VEC4', 5121, normalized=True))
            primitive = {'attributes': attributes, 'indices': add_accessor(indices.ravel(), 'SCALAR', 5125, 34963), 'material': len(used)}
            if extra and material_name in extra:
                primitive['targets'] = [{'POSITION': add_accessor(turn(t).astype('f4'), 'VEC3', min=turn(t).min(0).tolist(), max=turn(t).max(0).tolist())}
                                        for t in extra[material_name]]
            primitives.append(primitive)
            data = {'name': material_name, 'pbrMetallicRoughness': {'metallicFactor': look.get('metal', 0), 'roughnessFactor': look.get('rough', 0.7)}}
            if 'image' in look:
                data['pbrMetallicRoughness']['baseColorTexture'] = add_texture(look['image'])
            if 'light' in look:
                data.update(emissiveTexture=add_texture(look['light']), emissiveFactor=[1, 1, 1],
                            extensions={'KHR_materials_emissive_strength': {'emissiveStrength': look.get('strength', 1)}})
            if look.get('unlit'):
                data['extensions'] = {'KHR_materials_unlit': {}}
            if 'color' in look:
                data['pbrMetallicRoughness']['baseColorFactor'] = look['color']
            if look.get('blend'):
                data['alphaMode'] = 'BLEND'
            if look.get('double'):
                data['doubleSided'] = True
            used.append(data)
        mesh = {'primitives': primitives}
        gltf = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}], 'meshes': [mesh],
                'materials': used, 'accessors': accessors, 'bufferViews': views,
                'extensionsUsed': ['EXT_texture_webp', 'KHR_materials_emissive_strength', 'KHR_materials_unlit', 'KHR_mesh_quantization'], 'extensionsRequired': ['EXT_texture_webp', 'KHR_mesh_quantization']}
        if images:
            gltf.update(images=images, samplers=[{'wrapS': 10497, 'wrapT': 10497, 'magFilter': 9729, 'minFilter': 9987}],
                        textures=[{'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': i}}} for i in range(len(images))])
        if extra:
            # The model swims: two shapes, a quarter of a period apart.
            times = np.linspace(0, 3.2, 25, dtype='f4')
            turns = times / 3.2 * 2 * np.pi
            mesh['weights'] = [0, 1]
            gltf['animations'] = [{'name': 'Swim', 'channels': [{'sampler': 0, 'target': {'node': 0, 'path': 'weights'}}], 'samplers': [{
                'input': add_accessor(times, 'SCALAR', target=None, min=[0], max=[float(times[-1])]), 'interpolation': 'LINEAR',
                'output': add_accessor(np.stack([np.sin(turns), np.cos(turns)], 1).ravel(), 'SCALAR', target=None)}]}]
        gltf['buffers'] = [{'byteLength': len(binary) + (-len(binary) % 4)}]
        write_glb(name, gltf, binary)
        print('   ', count, 'triangles,', len(primitives), 'draw calls')


palette_picture = Image.new('RGB', (len(PALETTE) * 8, 8))
for index, hue in enumerate(PALETTE):
    palette_picture.paste(hue, (index * 8, 0, index * 8 + 8, 8))
buffer = io.BytesIO()
palette_picture.save(buffer, 'WEBP', lossless=True)
NEON = {'light': buffer.getvalue(), 'strength': 2.2, 'color': [0.02, 0.02, 0.02, 1], 'double': True}
PLAIN = {'rough': 0.75}

lights = []  # Reflected by the wet ground: x, y, z, color, intensity, width, height, lighted distance.


def add_light(x, y, z, hue, intensity, width, tall, glow=0):
    lights.append((x, y, z, '%02x%02x%02x' % tuple(int(min(255, v)) for v in hue), intensity, width, tall, glow))


exec(compile(open(os.path.join(HERE, 'make_neon_city.py')).read(), 'make_neon_city.py', 'exec'))
