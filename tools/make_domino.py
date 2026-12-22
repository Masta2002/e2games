#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Domino graphics, src/E2games/images/domino.svgz: table tiles
# lying along the line (h_a_b: a on the left) and across it (v_a_b: a at the
# top), tiles in your hand, backs and selection frames.
# Usage: python3 tools/make_domino.py
from svgsheet import Sheet, circle, rect, use

U = 30                        # table unit, src/E2games/domino.py: a tile is 2 x 1 units
HW, HH = 36, 72               # a tile in your hand
BW, BH = 20, 40               # the backs of the computer players' tiles
SPOTS = {1: [(1, 1)], 2: [(0, 0), (2, 2)], 3: [(0, 0), (1, 1), (2, 2)],
	4: [(0, 0), (2, 0), (0, 2), (2, 2)], 5: [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)],
	6: [(0, 0), (0, 1), (0, 2), (2, 0), (2, 1), (2, 2)]}


def blank(w, h):
	"""A tile without spots."""
	s = min(w, h)                                 # the side of one half
	line = max(1.0, s * 0.05)
	if w > h:
		middle = rect(w / 2.0 - line / 2, s * 0.14, line, s * 0.68, fill="#786e5f")
	else:
		middle = rect(s * 0.14, h / 2.0 - line / 2, s * 0.72, line, fill="#786e5f")
	return rect(0, 0, w, h, s * 0.16, "#463c2d") + rect(0.8, 0.8, w - 1.6, h - 2.4, s * 0.144, "#fcf8ec") + middle


def spots(places):
	"""The spots of one half of U x U."""
	return "".join(circle(U * (0.24 + 0.26 * gx), U * (0.23 + 0.255 * gy), U * 0.095, "#282828") for gx, gy in places)


def half(value, x=0, y=0, size=1):
	return use("spots%s" % value, x, y, size) if value else ""


def frame(w, h):
	return rect(2.5, 2.5, w - 5, h - 5, 5.5, stroke="#ffc828", line=3)


def main():
	sheet = Sheet()
	sheet.part("lying", blank(2 * U, U))
	sheet.part("standing", blank(U, 2 * U))
	sheet.part("hand", blank(HW, HH))
	for value in SPOTS:
		sheet.part("spots%d" % value, spots(SPOTS[value]))
	sheet.part("spots6h", spots([(gy, gx) for gx, gy in SPOTS[6]]))      # only the six looks different on a lying tile
	lying = [0, 1, 2, 3, 4, 5, "6h"]
	for a in range(7):
		for b in range(7):
			sheet.picture("h_%d_%d" % (a, b), 2 * U, U, use("lying"), half(lying[a]), half(lying[b], U))
	for a in range(7):
		for b in range(7):
			sheet.picture("v_%d_%d" % (a, b), U, 2 * U, use("standing"), half(a), half(b, 0, U))
	for a in range(7):
		for b in range(a, 7):
			size = float(HW) / U
			sheet.picture("hand_%d_%d" % (a, b), HW, HH, use("hand"), half(a, 0, 0, size), half(b, 0, HW, size))
	sheet.picture("back", BW, BH, rect(0, 0, BW, BH, 3.6, "#141e28"), rect(1, 1, BW - 2, BH - 2, 3.24, "#962828"),
		circle(BW / 2.0, BH / 2.0, 3.6, "#e6be5a"))
	for name, w, h in (("frame_h", 2 * U, U), ("frame_v", U, 2 * U), ("frame_hand", HW, HH)):
		sheet.picture(name, w + 8, h + 8, frame(w + 8, h + 8))
	sheet.save("domino")


if __name__ == "__main__":
	main()
