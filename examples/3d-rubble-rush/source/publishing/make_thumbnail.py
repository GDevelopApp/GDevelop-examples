#!/usr/bin/env python3
"""Compose the 16:9 thumbnail (1920x1080) from a shot rendered by `thumbnail-shots.js`.

usage: python3 source/publishing/make_thumbnail.py <shot.jpg> <thumbnail.jpg or .png>

The title uses Chango (Open Font License), from the "Open Font License" folder of the GDevelop-assets repository, next to
GDevelop-examples or in the folder set by `GDEVELOP_ASSETS` (its `assets/public` folder).
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.environ.get('GDEVELOP_ASSETS') or os.path.join(HERE, '..', '..', '..', '..', '..', 'GDevelop-assets',
                                                            'assets', 'public')
TITLE_FONT = os.path.join(ASSETS, 'Open Font License', 'Chango-Regular.ttf')
LABEL_FONT = os.path.join(HERE, '..', '..', 'assets', 'fonts', 'Goldman-Bold.ttf')
ORANGE = (240, 88, 42)
INK = (28, 30, 38)
SIZE = (1920, 1080)


def text_layer(lines, angle):
    """The title lines, outlined, with a soft drop shadow, rotated by `angle` degrees."""
    layer = Image.new('RGBA', (1300, 700), (0, 0, 0, 0))
    shadow = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    draw, shadow_draw = ImageDraw.Draw(layer), ImageDraw.Draw(shadow)
    y = 40
    for text, font_size, fill in lines:
        font = ImageFont.truetype(TITLE_FONT, font_size)
        shadow_draw.text((60 + 14, y + 18), text, font=font, fill=(0, 0, 0, 150), stroke_width=16,
                         stroke_fill=(0, 0, 0, 150))
        draw.text((60, y), text, font=font, fill=fill, stroke_width=16, stroke_fill=INK)
        y += int(font_size * 1.08)
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    shadow.alpha_composite(layer)
    return shadow.rotate(angle, resample=Image.BICUBIC, expand=True)


def main(shot_path, output_path):
    image = Image.open(shot_path).convert('RGB').resize(SIZE, Image.LANCZOS).convert('RGBA')
    # Darken the sky behind the title a little, so that it reads on the clouds.
    shade = Image.new('L', SIZE, 0)
    ImageDraw.Draw(shade).ellipse((-560, -520, 1100, 600), fill=105)
    shade = shade.filter(ImageFilter.GaussianBlur(160))
    image.alpha_composite(Image.merge('RGBA', (*[Image.new('L', SIZE, 18)] * 3, shade)))

    title = text_layer([('RUBBLE', 196, (255, 255, 255)), ('RUSH', 236, ORANGE)], 4)
    image.alpha_composite(title, (-10, -20))

    # The tag line, in a dark pill like the HUD of the game.
    font = ImageFont.truetype(LABEL_FONT, 54)
    text = 'DEMOLISH THE CITY'
    left, top, right, bottom = font.getbbox(text)
    pill = Image.new('RGBA', SIZE, (0, 0, 0, 0))
    pill_draw = ImageDraw.Draw(pill)
    x, y = 92, 610
    pill_draw.rounded_rectangle((x, y, x + right - left + 72, y + bottom - top + 44), radius=22, fill=INK + (235,))
    pill_draw.rounded_rectangle((x, y, x + 14, y + bottom - top + 44), radius=7, fill=ORANGE + (255,))
    pill_draw.text((x + 42 - left, y + 22 - top), text, font=font, fill=(255, 255, 255))
    image.alpha_composite(pill.rotate(4, resample=Image.BICUBIC, center=(x, y)))

    image.convert('RGB').save(output_path, optimize=True, quality=92)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
