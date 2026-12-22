#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Minefield graphics (needs Pillow): squares for the three
# square sizes of src/E2games/sweeper.py.  Original design.
# Usage: python3 tools/make_sweeper.py
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "src", "E2games")
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SS = 4
SIZES = (64, 40, 36)          # src/E2games/sweeper.py CELL
NUMBERS = {1: (30, 90, 220), 2: (30, 140, 60), 3: (215, 40, 40), 4: (40, 40, 150), 5: (150, 30, 30),
	6: (0, 140, 150), 7: (30, 30, 30), 8: (110, 110, 110)}


def square(c, kind):
	img = Image.new("RGBA", (c * SS, c * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	g = max(1, c * 0.04) * SS                     # the gap between squares
	box = [g, g, c * SS - g, c * SS - g]
	r = c * 0.12 * SS
	if kind in ("hidden", "flag", "wrong_hidden"):
		d.rounded_rectangle(box, radius=r, fill=(70, 110, 160))
		d.rounded_rectangle([g, g, c * SS - g, c * SS * 0.55], radius=r, fill=(92, 134, 186))
		d.rounded_rectangle([g + c * 0.1 * SS, g + c * 0.1 * SS, c * SS - g - c * 0.1 * SS, c * SS - g - c * 0.1 * SS], radius=r * 0.7, fill=(80, 122, 174))
	else:
		d.rounded_rectangle(box, radius=r, fill=(230, 60, 50) if kind == "boom" else (222, 228, 236))
	m = c * SS / 2.0
	if kind.startswith("open") and kind != "open0":
		n = int(kind[4:])
		font = ImageFont.truetype(BOLD, int(c * 0.62 * SS))
		d.text((m, m + c * 0.02 * SS), str(n), font=font, fill=NUMBERS[n], anchor="mm")
	if kind in ("flag", "wrong"):
		pole = c * 0.06 * SS
		d.rectangle([m - c * 0.08 * SS, m - c * 0.3 * SS, m - c * 0.08 * SS + pole, m + c * 0.28 * SS], fill=(40, 40, 40))
		d.polygon([(m - c * 0.04 * SS, m - c * 0.32 * SS), (m + c * 0.3 * SS, m - c * 0.17 * SS), (m - c * 0.04 * SS, m - c * 0.02 * SS)], fill=(235, 50, 40))
		d.rectangle([m - c * 0.24 * SS, m + c * 0.24 * SS, m + c * 0.14 * SS, m + c * 0.31 * SS], fill=(40, 40, 40))
	if kind in ("mine", "boom"):
		rr = c * 0.2 * SS
		col = (30, 30, 34)
		for k in range(8):
			a = k * math.pi / 4
			d.line([(m + math.cos(a) * rr * 0.5, m + math.sin(a) * rr * 0.5), (m + math.cos(a) * rr * 1.45, m + math.sin(a) * rr * 1.45)], fill=col, width=int(c * 0.06 * SS))
		d.ellipse([m - rr, m - rr, m + rr, m + rr], fill=col)
		d.ellipse([m - rr * 0.55, m - rr * 0.55, m - rr * 0.1, m - rr * 0.1], fill=(230, 230, 230))
	if kind == "wrong":
		w = int(c * 0.07 * SS)
		d.line([(c * 0.2 * SS, c * 0.2 * SS), (c * 0.8 * SS, c * 0.8 * SS)], fill=(220, 30, 30), width=w)
		d.line([(c * 0.8 * SS, c * 0.2 * SS), (c * 0.2 * SS, c * 0.8 * SS)], fill=(220, 30, 30), width=w)
	return img


def cursor(c):
	img = Image.new("RGBA", (c * SS, c * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([SS, SS, (c - 1) * SS, (c - 1) * SS], radius=c * 0.15 * SS, outline=(255, 200, 30), width=max(3, int(c * 0.08)) * SS)
	return img


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "sweeper")
	os.makedirs(outdir, exist_ok=True)
	kinds = ["hidden", "flag", "mine", "boom", "wrong"] + ["open%d" % n for n in range(9)]
	for c in SIZES:
		for k in kinds:
			square(c, k).resize((c * 2, c * 2), Image.BOX).save(os.path.join(outdir, "c%d_%s.png" % (c, k)))
		cursor(c).resize((c * 2, c * 2), Image.BOX).save(os.path.join(outdir, "c%d_cursor.png" % c))
	print("minefield graphics written")


if __name__ == "__main__":
	main()
