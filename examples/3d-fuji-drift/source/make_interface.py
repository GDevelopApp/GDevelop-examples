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

image, draw = canvas(64, 64)
for left in (17, 36):
    draw.rounded_rectangle(scaled(left, 14, left + 11, 50), 3 * SMOOTH, fill=WHITE)
save(image, 'pause.png')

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
