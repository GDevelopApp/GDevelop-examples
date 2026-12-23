#!/usr/bin/env python3
"""Draws the images of the interface: python3 source/make_interface.py aerial-map.webp

aerial-map.webp is assets/north-shore.webp of the original game.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')
WHITE, YELLOW, RED, DARK = (255, 255, 255, 235), (255, 182, 34, 255), (240, 66, 72, 255), (11, 28, 37, 255)
SMOOTH = 3


def font(size, bold=True):
    return ImageFont.truetype(os.path.join(ASSETS, 'Barlow-BoldItalic.ttf' if bold else 'Barlow-SemiBold.ttf'), size * SMOOTH)


def canvas(width, height):
    image = Image.new('RGBA', (width * SMOOTH, height * SMOOTH), (255, 255, 255, 0))
    return image, ImageDraw.Draw(image)


def save(image, name, shadow=True):
    if shadow:
        dark = Image.new('RGBA', image.size, (5, 19, 28, 0))
        dark.putalpha(image.getchannel('A').filter(ImageFilter.GaussianBlur(4 * SMOOTH)).point(lambda value: value * 0.55))
        image = Image.alpha_composite(dark, image)
    image.resize((image.width // SMOOTH, image.height // SMOOTH), Image.LANCZOS).save(os.path.join(ASSETS, name), optimize=True)


def scaled(*values):
    return [value * SMOOTH for value in values]


# Dial: 0 to 9 (x 1000 rpm) on 270 degrees, from the bottom left.
SIZE, CENTER, RADIUS = 420, 210, 178
image, draw = canvas(SIZE, SIZE)
box = scaled(CENTER - RADIUS, CENTER - RADIUS, CENTER + RADIUS, CENTER + RADIUS)
draw.arc(box, 135, 375, fill=WHITE, width=18 * SMOOTH)
draw.arc(box, 375, 405, fill=RED, width=18 * SMOOTH)
for step in range(0, 37):
    angle = math.radians(135 + step * 7.5)
    inner = RADIUS - (18 if step % 4 == 0 else 9)
    draw.line(scaled(CENTER + math.cos(angle) * inner, CENTER + math.sin(angle) * inner,
                     CENTER + math.cos(angle) * RADIUS, CENTER + math.sin(angle) * RADIUS),
              fill=(60, 78, 88, 210), width=(3 if step % 4 == 0 else 2) * SMOOTH)
    if step % 4 == 0:
        draw.text(scaled(CENTER + math.cos(angle) * (RADIUS - 40), CENTER + math.sin(angle) * (RADIUS - 40)), str(step // 4),
                  font=font(26), fill=WHITE, anchor='mm')
draw.text(scaled(CENTER, 372), 'RPM × 1000', font=font(17, False), fill=WHITE, anchor='mm')
draw.text(scaled(CENTER + 52, 238), 'KM/H', font=font(24), fill=WHITE, anchor='mm')
points = [(92, 126), (150, 126), (134, 248), (76, 248)]
draw.polygon([(x * SMOOTH + 12 * SMOOTH, (y + 12) * SMOOTH) for x, y in points], fill=YELLOW)
save(image, 'dial.png')

# The needle points to 0 degrees and turns around the center of the image.
image, draw = canvas(SIZE, SIZE)
draw.polygon(scaled(CENTER + RADIUS - 34, CENTER - 2, CENTER + RADIUS + 8, CENTER - 5, CENTER + RADIUS + 8, CENTER + 5,
                    CENTER + RADIUS - 34, CENTER + 2), fill=YELLOW)
save(image, 'needle.png')

image, draw = canvas(64, 64)
draw.polygon(scaled(32, 8, 48, 52, 32, 43), fill=YELLOW)
draw.polygon(scaled(32, 8, 16, 52, 32, 43), fill=WHITE)
save(image, 'compass.png')

for name, crossed in (('sound-on.png', False), ('sound-off.png', True)):
    image, draw = canvas(64, 64)
    draw.polygon(scaled(12, 25, 21, 25, 33, 14, 33, 50, 21, 39, 12, 39), fill=WHITE)
    if crossed:
        draw.line(scaled(40, 26, 52, 38), fill=WHITE, width=4 * SMOOTH)
        draw.line(scaled(52, 26, 40, 38), fill=WHITE, width=4 * SMOOTH)
    else:
        draw.arc(scaled(28, 22, 46, 42), -55, 55, fill=WHITE, width=4 * SMOOTH)
        draw.arc(scaled(26, 14, 56, 50), -50, 50, fill=WHITE, width=4 * SMOOTH)
    save(image, name)

image, draw = canvas(64, 64)
draw.arc(scaled(14, 14, 50, 50), -30, 270, fill=WHITE, width=5 * SMOOTH)
draw.polygon(scaled(30, 4, 30, 26, 44, 14), fill=WHITE)
save(image, 'restart.png')

image, draw = canvas(64, 64)
draw.rounded_rectangle(scaled(17, 22, 47, 60), 10 * SMOOTH, fill=YELLOW)
draw.rectangle(scaled(26, 10, 38, 24), fill=YELLOW)
draw.rectangle(scaled(22, 5, 42, 12), fill=YELLOW)
draw.polygon(scaled(35, 28, 24, 43, 31, 43, 28, 55, 41, 38, 33, 38), fill=DARK)
save(image, 'nitro.png')

for name, color in (('bar.png', YELLOW), ('bar-background.png', (255, 255, 255, 70))):
    Image.new('RGBA', (120, 8), color).save(os.path.join(ASSETS, name))

# Three slanted stripes, before the title.
image, draw = canvas(64, 32)
for left, width in ((8, 18), (30, 8), (42, 4)):
    draw.polygon(scaled(left + 8, 6, left + 8 + width, 6, left + width, 26, left, 26), fill=YELLOW)
save(image, 'stripes.png')


def round_button(name, draw_icon):
    image, draw = canvas(140, 140)
    draw.ellipse(scaled(6, 6, 134, 134), fill=(12, 34, 44, 120), outline=WHITE, width=4 * SMOOTH)
    draw_icon(draw)
    save(image, name, shadow=False)


def pedal(up):
    def draw_icon(draw):
        for y in (0, 22):
            points = [(42, 72 + y), (70, 46 + y), (98, 72 + y)] if up else [(42, 46 + y), (70, 72 + y), (98, 46 + y)]
            draw.line([(x * SMOOTH, y * SMOOTH) for x, y in points], fill=WHITE, width=9 * SMOOTH, joint='curve')
    return draw_icon


round_button('button-accelerate.png', pedal(True))
round_button('button-brake.png', pedal(False))
round_button('button-drift.png', lambda draw: draw.text(scaled(70, 70), 'DRIFT', font=font(34), fill=WHITE, anchor='mm'))
round_button('button-nitro.png', lambda draw: draw.text(scaled(70, 70), 'NITRO', font=font(34), fill=YELLOW, anchor='mm'))
image, draw = canvas(140, 140)
draw.ellipse(scaled(6, 6, 134, 134), fill=(12, 34, 44, 70), outline=(255, 255, 255, 130), width=4 * SMOOTH)
draw.polygon(scaled(14, 70, 30, 58, 30, 82), fill=WHITE)
draw.polygon(scaled(126, 70, 110, 58, 110, 82), fill=WHITE)
save(image, 'joystick-border.png', shadow=False)
image, draw = canvas(64, 64)
draw.ellipse(scaled(3, 3, 61, 61), fill=(255, 255, 255, 215))
save(image, 'joystick-thumb.png', shadow=False)

image, draw = canvas(240, 76)
draw.polygon(scaled(22, 6, 234, 6, 218, 70, 6, 70), fill=YELLOW)
draw.text(scaled(120, 38), 'PLAY', font=font(40), fill=DARK, anchor='mm')
save(image, 'button-play.png')

# The map of the menu: the aerial view of the original game, with the route seen from the same camera.
if len(sys.argv) > 1:
    aerial = Image.open(sys.argv[1]).convert('RGB').resize((1920, 1280), Image.LANCZOS)
    position, target = np.array([709, 1779, 1405.0]), np.array([709, 52, 520.0])
    forward = (target - position) / np.linalg.norm(target - position)
    right = np.cross(forward, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    focal = 640 / math.tan(math.radians(14))
    road = json.load(open(os.path.join(HERE, 'data', 'map.json')))['road']
    route = []
    for line in road.split('\n'):
        x, y, z = [float(value) / 17.265 for value in line.split(';')[:3]]
        offset = np.array([x, z, y]) - position
        depth = offset @ forward
        route.append((960 + focal * (offset @ right) / depth, 640 - focal * (offset @ up) / depth))
    route.append(route[0])
    layer = Image.new('RGBA', aerial.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.line(route, fill=(8, 28, 40, 190), width=13, joint='curve')
    draw.line(route, fill=WHITE, width=7, joint='curve')
    x, y = route[0]
    draw.ellipse((x - 15, y - 15, x + 15, y + 15), fill=YELLOW, outline=DARK, width=4)
    aerial.paste(layer, (0, 0), layer)
    shade = Image.new('L', aerial.size, 0)
    ImageDraw.Draw(shade).rectangle((0, 0, 760, 420), fill=200)
    aerial.paste((6, 27, 36), (0, 0), shade.filter(ImageFilter.GaussianBlur(190)))
    aerial.save(os.path.join(ASSETS, 'menu-map.webp'), quality=80, method=6)
