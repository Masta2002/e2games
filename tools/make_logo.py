#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates plugin.png, the picture in the receiver's plugin list (needs Pillow):
# four menu icons (tools/make_icons.py first) over the name on coloured blocks.
# 200 x 80 is what a WQHD skin shows; smaller skins scale it down.
# The shipped picture has the letters in Bahnschrift, a font of Windows; on a
# system without it the letters are drawn in DejaVu Sans Bold and look a little
# different.
# Usage: python3 tools/make_logo.py
import os

import svgsheet
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "src", "E2games")
FONTS = ("C:/Windows/Fonts/bahnschrift.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
W, H = 100, 40                # all places are measured on this size
K = 12                        # drawn larger, then made smaller
TOP, BOTTOM = (34, 58, 120), (12, 20, 46)
BLOCKS = ((222, 62, 58), (255, 176, 32), (62, 176, 92), (46, 132, 230), (150, 84, 214))


def q(*values):
	return [int(round(v * K)) for v in values]


def layer(color=(0, 0, 0, 0)):
	return Image.new("RGBA", (W * K, H * K), color)


def letterFont(size):
	font = ImageFont.truetype([path for path in FONTS if os.path.exists(path)][0], int(size * K))
	if "bahnschrift" in font.path:
		font.set_variation_by_name("Bold")
	return font


def frame():
	img = layer()
	ImageDraw.Draw(img).rounded_rectangle(q(1, 1, 99, 39), radius=int(7.5 * K), outline=(255, 255, 255, 120), width=K)
	return img


def background():
	img = Image.new("RGBA", (1, 256))
	for y in range(256):
		img.putpixel((0, y), tuple(int(a + (b - a) * y / 255.0) for a, b in zip(TOP, BOTTOM)) + (255,))
	return img.resize((W * K, H * K), Image.BICUBIC)


def icon(img, name, x, y, size, angle):
	"""A game's menu icon with a soft shadow, x, y is its middle."""
	pic = svgsheet.picture("menu", name, int(size * K), int(size * K)).rotate(angle, expand=True, resample=Image.BICUBIC)
	left, top = int(x * K - pic.width / 2), int(y * K - pic.height / 2)
	shadow = layer()
	shadow.paste((0, 0, 0, 255), (left + int(0.7 * K), top + K), pic.getchannel("A").point(lambda v: v * 150 // 255))
	img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(K * 0.7)))
	front = layer()
	front.paste(pic, (left, top), pic)
	img.alpha_composite(front)


def block(img, x, y, w, h, color, letter, font):
	d = ImageDraw.Draw(img)
	dark = tuple(int(c * 0.62) for c in color)
	light = tuple(int(c + (255 - c) * 0.35) for c in color)
	d.rounded_rectangle(q(x, y, x + w, y + h), radius=3 * K, fill=dark)
	d.rounded_rectangle(q(x, y, x + w, y + h - 2), radius=3 * K, fill=color)
	d.rounded_rectangle(q(x + 1.2, y + 1, x + w - 1.2, y + h * 0.32), radius=int(2.1 * K), fill=light)
	d.rounded_rectangle(q(x + 1.2, y + h * 0.18, x + w - 1.2, y + h * 0.5), radius=int(1.5 * K), fill=color)
	shadow = layer()
	ImageDraw.Draw(shadow).text(q(x + w / 2.0 + 0.6, y + 9), letter, font=font, fill=(0, 0, 0, 150), anchor="mm")
	img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(K * 0.6)))
	d.text(q(x + w / 2.0, y + 8), letter, font=font, fill=(255, 255, 255), anchor="mm")


def main():
	img = background()
	for i, (name, angle) in enumerate((("chess", 8), ("blocks", -6), ("dice", 7), ("pinball", -7))):
		icon(img, name, 13.5 + i * 24.3, 12.5, 20, angle)
	band = layer()
	ImageDraw.Draw(band).rectangle(q(0, 22, W, H), fill=(8, 14, 34, 215))
	img.alpha_composite(band)
	font = letterFont(13)
	for i, letter in enumerate("E2GAMES"):
		block(img, 7.2 + i * 12.35, 20.6, 11.6, 17, BLOCKS[i % len(BLOCKS)], letter, font)
	shape = Image.new("L", img.size, 0)
	ImageDraw.Draw(shape).rounded_rectangle(q(0.5, 0.5, 99.5, 39.5), radius=8 * K, fill=255)
	img.putalpha(ImageChops.multiply(img.getchannel("A"), shape))
	img.alpha_composite(frame())
	img.resize((W * 2, H * 2), Image.LANCZOS).save(os.path.join(PLUGIN, "plugin.png"), optimize=True)


if __name__ == "__main__":
	main()
