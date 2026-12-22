#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Hex Stacks graphics (needs Pillow): hexagon tiles in eight
# colours (each with a mark of its own), the empty cells, the cursor and the
# frame of the chosen stack.  Original design.  Usage: python3 tools/make_hexsort.py
import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "src", "E2games")
OUT = 2
SS = 3
K = OUT * SS
HW, HH = 64, 74               # a hexagon (pointy top), src/E2games/hexsort.py
SIDE = 6                      # the thickness of a tile
COLOURS = [(226, 64, 60), (246, 146, 40), (246, 212, 50), (70, 180, 80), (40, 196, 210), (56, 112, 226), (150, 84, 214), (236, 110, 170)]


def hexagon(cx, cy, w, h):
	return [(cx, cy - h / 2.0), (cx + w / 2.0, cy - h / 4.0), (cx + w / 2.0, cy + h / 4.0), (cx, cy + h / 2.0), (cx - w / 2.0, cy + h / 4.0), (cx - w / 2.0, cy - h / 4.0)]


def shade(c, f):
	return tuple(max(0, min(255, int(v * f))) for v in c)


def scaled(points):
	return [(x * K, y * K) for x, y in points]


def tile(i):
	w, h = HW, HH + SIDE
	img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	c = COLOURS[i]
	cx, cy = w / 2.0, HH / 2.0
	# the side, then the top face
	d.polygon(scaled(hexagon(cx, cy + SIDE, HW - 2, HH - 2)), fill=shade(c, 0.55))
	d.polygon(scaled(hexagon(cx, cy, HW - 2, HH - 2)), fill=c, outline=shade(c, 0.45))
	d.polygon(scaled(hexagon(cx, cy - 2, HW - 14, HH - 16)), fill=shade(c, 1.12))
	# a mark of its own
	m = (255, 255, 255, 150)
	r = 6
	x, y = cx, cy - 14            # the mark sits high, the count of the stack below it
	lw = int(2.4 * K)
	if i == 0:
		d.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], outline=m, width=lw)
	elif i == 1:
		d.rectangle([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], outline=m, width=lw)
	elif i == 2:
		d.polygon(scaled([(x, y - r * 1.2), (x + r * 1.1, y + r * 0.8), (x - r * 1.1, y + r * 0.8)]), outline=m, width=lw)
	elif i == 3:
		d.polygon(scaled([(x, y - r * 1.2), (x + r * 1.2, y), (x, y + r * 1.2), (x - r * 1.2, y)]), outline=m, width=lw)
	elif i == 4:
		d.line(scaled([(x - r, y - r), (x + r, y + r)]), fill=m, width=lw)
		d.line(scaled([(x - r, y + r), (x + r, y - r)]), fill=m, width=lw)
	elif i == 5:
		d.line(scaled([(x - r, y), (x + r, y)]), fill=m, width=lw)
		d.line(scaled([(x, y - r), (x, y + r)]), fill=m, width=lw)
	elif i == 6:
		d.polygon(scaled([(x - r * 1.1, y - r * 0.8), (x + r * 1.1, y - r * 0.8), (x, y + r * 1.2)]), outline=m, width=lw)
	else:
		d.ellipse([(x - r * 0.45) * K, (y - r * 0.45) * K, (x + r * 0.45) * K, (y + r * 0.45) * K], fill=m)
	return img.resize((w * OUT, h * OUT), Image.LANCZOS)


def slot(lit=False):
	w, h = HW, HH + SIDE
	img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	cx, cy = w / 2.0, HH / 2.0 + SIDE
	d.polygon(scaled(hexagon(cx, cy, HW - 2, HH - 2)), fill=(40, 46, 68), outline=(80, 92, 128))
	d.polygon(scaled(hexagon(cx, cy + 2, HW - 10, HH - 12)), fill=(30, 34, 52))
	return img.resize((w * OUT, h * OUT), Image.LANCZOS)


def cursor(colour=(255, 220, 60)):
	w, h = HW + 8, HH + 8
	img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.polygon(scaled(hexagon(w / 2.0, h / 2.0, HW + 4, HH + 4)), outline=colour, width=int(3.2 * K))
	return img.resize((w * OUT, h * OUT), Image.LANCZOS)


def frame():
	w, h = 110, 120
	img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([K, K, (w - 1) * K, (h - 1) * K], radius=14 * K, fill=(255, 220, 60, 40), outline=(255, 220, 60), width=int(3 * K))
	return img.resize((w * OUT, h * OUT), Image.LANCZOS)


def sparkle():
	w = 80
	img = Image.new("RGBA", (w * K, w * K), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	c = w / 2.0
	for k in range(12):
		a = k * math.pi / 6
		r1, r2 = 10, 36 if k % 2 else 24
		d.line(scaled([(c + math.cos(a) * r1, c + math.sin(a) * r1), (c + math.cos(a) * r2, c + math.sin(a) * r2)]), fill=(255, 250, 200, 230), width=int(3 * K))
	d.ellipse([(c - 9) * K, (c - 9) * K, (c + 9) * K, (c + 9) * K], fill=(255, 255, 230))
	return img.resize((w * OUT, w * OUT), Image.LANCZOS)


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "hexsort")
	os.makedirs(outdir, exist_ok=True)
	for i in range(len(COLOURS)):
		tile(i).save(os.path.join(outdir, "tile%d.png" % i))
	slot().save(os.path.join(outdir, "slot.png"))
	cursor().save(os.path.join(outdir, "cursor.png"))
	cursor((255, 90, 70)).save(os.path.join(outdir, "cursor_no.png"))
	frame().save(os.path.join(outdir, "frame.png"))
	sparkle().save(os.path.join(outdir, "sparkle.png"))
	print("hex stacks graphics written")


if __name__ == "__main__":
	main()
