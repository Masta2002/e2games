#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Arrow Escape graphics (see vector.py): boards, arrow heads and
# cursors for 5 x 5 to 12 x 12 squares, and the hearts.
# Usage: python3 tools/make_arrows.py
import vector
from vector import Image, ImageDraw

BOARD = 640                   # src/E2games/arrows.py
S = 16                        # drawn larger, then made smaller for a 2560x1440 screen
COLOURS = {"n": (52, 70, 94), "h": (255, 140, 26), "x": (229, 57, 53)}      # normal, chosen, blocked
TURNS = {"r": 0, "u": 90, "l": 180, "d": 270}


def canvas(w, h):
	img = Image.new("RGBA", (w * S, h * S))
	return img, ImageDraw.Draw(img)


def save(img, name):
	img.resize((img.width * 2 // S, img.height * 2 // S)).save("/images/wqhd/arrows/%s.png" % name)


def board(n, c):
	img, d = canvas(c * n, c * n)
	d.rounded_rectangle([0, 0, c * n * S, c * n * S], radius=14 * S, fill=(238, 242, 247))
	r = c * S * 0.04
	for y in range(n):
		for x in range(n):
			mx, my = (x + 0.5) * c * S, (y + 0.5) * c * S
			d.ellipse([mx - r, my - r, mx + r, my + r], fill=(196, 204, 216))
	return img


def head(c, colour):
	"""The tip of an arrow to the right."""
	img, d = canvas(c, c)
	d.polygon([(c * S * x, c * S * y) for x, y in ((0.477, 0.26), (0.965, 0.5), (0.477, 0.74))], fill=colour)
	return img


def cursor(c):
	img, d = canvas(c, c)
	d.rounded_rectangle([2 * S, 2 * S, (c - 2) * S, (c - 2) * S], radius=8 * S, outline=(40, 140, 255), width=3 * S)
	return img


def heart(colour):
	img, d = canvas(30, 28)
	for x in (9, 21):
		d.ellipse([(x - 7) * S, 2 * S, (x + 7) * S, 16 * S], fill=colour)
	d.polygon([(3 * S, 11 * S), (15 * S, 26.2 * S), (27 * S, 11 * S)], fill=colour)
	return img


def main():
	for n in range(5, 13):
		c = BOARD // n
		save(board(n, c), "board%d" % n)
		save(cursor(c), "cursor%d" % n)
		for colour, value in COLOURS.items():
			for way, angle in TURNS.items():
				save(head(c, value).rotate(angle), "head%d_%s%s" % (n, way, colour))
	save(heart((240, 70, 80)), "heart")
	save(heart((90, 96, 110)), "heart_empty")


if __name__ == "__main__":
	main()
	vector.write()
