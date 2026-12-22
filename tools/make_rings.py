#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Turning Rings graphics (needs Pillow): beads in six colours
# (each with its own mark, so the colours can be told apart without colour),
# the boards with their grooves, the beads of the chosen ring and the link
# signs.  Original design.  Usage: python3 tools/make_rings.py
import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "src", "E2games")
OUT = 2
SS = 3
K = OUT * SS
BOARD = 640                   # src/E2games/rings.py
BEAD = 34
INNER, OUTER = 76, 270
COLOURS = [(230, 60, 60), (250, 200, 40), (60, 180, 80), (50, 120, 230), (170, 90, 220), (250, 140, 40)]


def radii(rings):
	return [INNER + k * (OUTER - INNER) / float(rings - 1) for k in range(rings)]


def shade(c, f):
	return tuple(max(0, min(255, int(v * f))) for v in c)


def bead(i, chosen=False):
	s = BEAD * K
	img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	c = COLOURS[i]
	if chosen:
		# a golden ring round the beads of the chosen ring
		d.ellipse([0, 0, s - 1, s - 1], fill=(255, 220, 80))
		d.ellipse([s * 0.08, s * 0.08, s * 0.92, s * 0.92], fill=(0, 0, 0, 0))
		inner = Image.new("RGBA", (s, s), (0, 0, 0, 0))
		di = ImageDraw.Draw(inner)
		di.ellipse([s * 0.12, s * 0.12, s * 0.88, s * 0.88], fill=c)
		img.alpha_composite(inner)
		d = ImageDraw.Draw(img)
		d.ellipse([s * 0.24, s * 0.2, s * 0.48, s * 0.4], fill=shade(c, 1.45))
		_mark(d, i, s * 0.5, s * 0.15, s)
		return img.resize((BEAD * OUT, BEAD * OUT), Image.LANCZOS)
	d.ellipse([s * 0.06, s * 0.1, s * 0.98, s * 0.98], fill=(0, 0, 0, 110))
	d.ellipse([s * 0.03, s * 0.03, s * 0.93, s * 0.93], fill=shade(c, 0.6))
	d.ellipse([s * 0.06, s * 0.05, s * 0.88, s * 0.87], fill=c)
	d.ellipse([s * 0.2, s * 0.14, s * 0.48, s * 0.38], fill=shade(c, 1.45))
	_mark(d, i, s * 0.48, s * 0.17, s)
	return img.resize((BEAD * OUT, BEAD * OUT), Image.LANCZOS)


def _mark(d, i, m, r, s):
	"""A mark of its own on every colour."""
	mark = (255, 255, 255, 200)
	if i == 0:
		d.ellipse([m - r, m - r, m + r, m + r], outline=mark, width=int(s * 0.06))
	elif i == 1:
		d.rectangle([m - r, m - r, m + r, m + r], outline=mark, width=int(s * 0.06))
	elif i == 2:
		d.polygon([(m, m - r * 1.15), (m + r * 1.1, m + r * 0.8), (m - r * 1.1, m + r * 0.8)], outline=mark, width=int(s * 0.06))
	elif i == 3:
		d.polygon([(m, m - r * 1.2), (m + r * 1.2, m), (m, m + r * 1.2), (m - r * 1.2, m)], outline=mark, width=int(s * 0.06))
	elif i == 4:
		d.line([(m - r, m - r), (m + r, m + r)], fill=mark, width=int(s * 0.07))
		d.line([(m - r, m + r), (m + r, m - r)], fill=mark, width=int(s * 0.07))
	else:
		d.line([(m - r * 1.1, m), (m + r * 1.1, m)], fill=mark, width=int(s * 0.07))
		d.line([(m, m - r * 1.1), (m, m + r * 1.1)], fill=mark, width=int(s * 0.07))


def board(rings):
	s = BOARD * K
	img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	c = s / 2.0
	R = (OUTER + 36) * K
	d.ellipse([c - R, c - R, c + R, c + R], fill=(52, 38, 30), outline=(120, 90, 60), width=int(K * 4))
	d.ellipse([c - R + K * 10, c - R + K * 10, c + R - K * 10, c + R - K * 10], fill=(70, 52, 40))
	for r in radii(rings):
		rr = r * K
		d.ellipse([c - rr - K * 14, c - rr - K * 14, c + rr + K * 14, c + rr + K * 14], outline=(36, 26, 20), width=int(K * 28))
		d.ellipse([c - rr - K * 14, c - rr - K * 14, c + rr + K * 14, c + rr + K * 14], outline=(100, 76, 56), width=int(K * 2))
	# the middle
	m = (INNER - 34) * K
	d.ellipse([c - m, c - m, c + m, c + m], fill=(120, 90, 60), outline=(170, 130, 80), width=int(K * 3))
	for k in range(8):
		a = math.radians(k * 45)
		d.line([(c, c), (c + math.cos(a) * m * 0.8, c + math.sin(a) * m * 0.8)], fill=(170, 130, 80), width=int(K * 2))
	d.ellipse([c - m * 0.3, c - m * 0.3, c + m * 0.3, c + m * 0.3], fill=(200, 160, 100))
	return img.resize((BOARD * OUT, BOARD * OUT), Image.LANCZOS)


def link(same, outward):
	"""A sign between two rings: which way the driven ring turns, and which
	ring drives (the arrow points from the driver to the driven ring)."""
	s = 40 * K
	img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.ellipse([K, K, s - K, s - K], fill=(30, 24, 40, 230), outline=(240, 220, 160), width=int(K * 1.5))
	c = s / 2.0
	col = (120, 230, 140) if same else (255, 140, 90)
	# the direction: up = outward (the driver is the inner ring)
	tip = c - 12 * K if outward else c + 12 * K
	tail = c + 10 * K if outward else c - 10 * K
	d.line([(c, tail), (c, tip)], fill=(240, 220, 160), width=int(K * 2.5))
	d.polygon([(c, tip - (3 if outward else -3) * K), (c - 5 * K, tip + (5 if outward else -5) * K), (c + 5 * K, tip + (5 if outward else -5) * K)], fill=(240, 220, 160))
	# same way: two little arcs the same way; the other way: crossed
	if same:
		d.arc([c - 15 * K, c - 9 * K, c - 5 * K, c + 9 * K], 100, 260, fill=col, width=int(K * 2.5))
		d.arc([c + 5 * K, c - 9 * K, c + 15 * K, c + 9 * K], 100, 260, fill=col, width=int(K * 2.5))
	else:
		d.arc([c - 15 * K, c - 9 * K, c - 5 * K, c + 9 * K], 100, 260, fill=col, width=int(K * 2.5))
		d.arc([c + 5 * K, c - 9 * K, c + 15 * K, c + 9 * K], -80, 80, fill=col, width=int(K * 2.5))
	return img.resize((40 * OUT, 40 * OUT), Image.LANCZOS)


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "rings")
	os.makedirs(outdir, exist_ok=True)
	for i in range(len(COLOURS)):
		bead(i).save(os.path.join(outdir, "bead%d.png" % i))
		bead(i, True).save(os.path.join(outdir, "bead%d_on.png" % i))
	for rings in (3, 4, 5):
		board(rings).save(os.path.join(outdir, "board%d.png" % rings))
	for same in (True, False):
		for outward in (True, False):
			link(same, outward).save(os.path.join(outdir, "link_%s_%s.png" % ("same" if same else "other", "out" if outward else "in")))
	print("turning rings graphics written")


if __name__ == "__main__":
	main()
