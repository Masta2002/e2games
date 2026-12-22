#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Domino graphics (needs Pillow): table tiles lying along the
# line (h_a_b: a on the left) and across it (v_a_b: a at the top), tiles in
# your hand, backs and selection frames.
# Usage: python3 tools/make_domino.py
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "src", "E2games")

SS = 4
U = 30                        # table unit, src/E2games/domino.py: a tile is 2 x 1 units
HW, HH = 36, 72               # a tile in your hand
BW, BH = 20, 40               # the backs of the computer players' tiles
SPOTS = {0: [], 1: [(1, 1)], 2: [(0, 0), (2, 2)], 3: [(0, 0), (1, 1), (2, 2)],
	4: [(0, 0), (2, 0), (0, 2), (2, 2)], 5: [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)],
	6: [(0, 0), (0, 1), (0, 2), (2, 0), (2, 1), (2, 2)]}
PIP_COLOURS = {1: (40, 40, 40), 2: (40, 40, 40), 3: (40, 40, 40), 4: (40, 40, 40), 5: (40, 40, 40), 6: (40, 40, 40)}


def tile(a, b, w, h):
	"""A tile of w x h (virtual pixels): a on the left / at the top."""
	img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	r = min(w, h) * 0.16 * SS
	d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=r, fill=(70, 60, 45))
	d.rounded_rectangle([SS * 0.8, SS * 0.8, w * SS - 1 - SS * 0.8, h * SS - 1 - SS * 1.6], radius=r * 0.9, fill=(252, 248, 236))
	across = w > h
	s = h if across else w                        # the side of one half
	line = max(1.0, s * 0.05) * SS
	if across:
		d.rectangle([w / 2.0 * SS - line / 2, s * 0.14 * SS, w / 2.0 * SS + line / 2, s * 0.82 * SS], fill=(120, 110, 95))
	else:
		d.rectangle([s * 0.14 * SS, h / 2.0 * SS - line / 2, s * 0.86 * SS, h / 2.0 * SS + line / 2], fill=(120, 110, 95))
	pr = s * 0.095 * SS
	for k, value in enumerate((a, b)):
		ox, oy = (k * s, 0) if across else (0, k * s)
		for gx, gy in SPOTS[value]:
			if across:
				gx, gy = gy, gx                       # the same picture turned with the tile
			cx = (ox + s * (0.24 + 0.26 * gx)) * SS
			cy = (oy + s * (0.23 + 0.255 * gy)) * SS
			d.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=PIP_COLOURS.get(value, (40, 40, 40)))
	return img


def back(w, h):
	img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	r = min(w, h) * 0.18 * SS
	d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=r, fill=(20, 30, 40))
	d.rounded_rectangle([SS, SS, w * SS - 1 - SS, h * SS - 1 - SS], radius=r * 0.9, fill=(150, 40, 40))
	d.ellipse([(w / 2.0 - w * 0.18) * SS, (h / 2.0 - w * 0.18) * SS, (w / 2.0 + w * 0.18) * SS, (h / 2.0 + w * 0.18) * SS], fill=(230, 190, 90))
	return img


def frame(w, h, colour=(255, 200, 40)):
	img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([SS, SS, (w - 1) * SS, (h - 1) * SS], radius=7 * SS, outline=colour, width=3 * SS)
	return img


def save(img, w, h, path):
	img.resize((w * 2, h * 2), Image.BOX).save(path)   # wqhd: src/E2games/imageload.py makes the others


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "domino")
	os.makedirs(outdir, exist_ok=True)
	for a in range(7):
		for b in range(7):
			save(tile(a, b, 2 * U, U), 2 * U, U, os.path.join(outdir, "h_%d_%d.png" % (a, b)))
			save(tile(a, b, U, 2 * U), U, 2 * U, os.path.join(outdir, "v_%d_%d.png" % (a, b)))
			if a <= b:
				save(tile(a, b, HW, HH), HW, HH, os.path.join(outdir, "hand_%d_%d.png" % (a, b)))
	save(back(BW, BH), BW, BH, os.path.join(outdir, "back.png"))
	save(frame(2 * U + 8, U + 8), 2 * U + 8, U + 8, os.path.join(outdir, "frame_h.png"))
	save(frame(U + 8, 2 * U + 8), U + 8, 2 * U + 8, os.path.join(outdir, "frame_v.png"))
	save(frame(HW + 8, HH + 8), HW + 8, HH + 8, os.path.join(outdir, "frame_hand.png"))
	print("domino graphics written")


if __name__ == "__main__":
	main()
