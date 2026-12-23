#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the pictures of Mau-Mau, Roulette, Barricade, Reversi, Brick Breaker, Rummy, Spider,
# Nonogram, Schafkopf, Skat, Word Tiles and Word Guess, and what the card
# tables share (see vector.py and make_suite.py).  Original artwork.
# Usage: python3 tools/make_more.py [GAME ...]
import math
import sys

import vector
from make_suite import GOLD, LINE, RED, WOOD_DARK, Pic, ballPic, frame, light, ring, spot, wood

import barricade_engine  # noqa: E402  (make_suite adds its folder)
import bricks_engine  # noqa: E402
import roulette_engine  # noqa: E402
import wordtiles_engine  # noqa: E402

WHITE, INK, DARK = (252, 252, 246), (20, 20, 28), (200, 20, 30)
SIGNS = {"s": ("\u2660", INK), "h": ("\u2665", DARK), "d": ("\u2666", DARK), "c": ("\u2663", INK)}
RANKS = {1: "A", 11: "J", 12: "Q", 13: "K"}


def table():
	frame(98, 134, r=10, width=4.5).save("table", "cursor")
	frame(98, 134, (124, 199, 255), r=10, width=4.5).save("table", "held")
	ring(68, GOLD, 0.46, 0.07).save("table", "round")
	ring(48, GOLD, 0.45, 0.1).save("table", "chipcursor")
	for key, (sign, colour) in SIGNS.items():
		p = Pic(56, 56)
		p.disc(28, 28, 25, WHITE)
		p.text(28, 28, sign, 38, colour)
		p.save("table", "suit_" + key)
		for rank in range(1, 14):                      # small cards: rank and suit in the strip that stays free
			for joker in (False, True):
				p = Pic(34, 54)
				p.rect(0.5, 0.5, 33, 53, (255, 232, 150) if joker else WHITE, r=4, line=(90, 90, 90), width=1)
				text = RANKS.get(rank, str(rank))
				p.text(14, 16, text, 17 if len(text) < 2 else 15, colour)
				p.text(14, 38, sign, 21, colour)
				p.save("table", "%s%d%s" % ("j" if joker else "m", rank, key))
	p = Pic(100, 140)
	p.shade(0.5, 0.5, 99, 139, (255, 250, 226), (250, 226, 150), r=8)
	p.rect(0.5, 0.5, 99, 139, r=8, line=(90, 90, 90), width=1.5)
	for x, a, b, c in ((26, 20, 64, RED), (50, 36, 64, (120, 70, 190)), (74, 36, 80, (40, 110, 210))):
		p.poly([(a, 84), (x, 46), (b, 84)], c)
		p.disc(x, 44, 6, GOLD, (150, 110, 10), 1)
	p.rect(20, 82, 60, 9, GOLD, r=4)
	p.disc(50, 108, 18, (250, 214, 178), (120, 80, 50), 1.5)
	for x in (43, 57):
		p.disc(x, 104, 2.6, (40, 40, 60))
	p.line([(42, 114), (46, 118), (54, 118), (58, 114)], RED, 2.4)
	p.text(7, 15, "JO", 21, (90, 40, 130), "lm")
	p.save("table", "joker")


def roulette():
	red, black, green = (190, 30, 40), (28, 28, 36), (20, 130, 70)

	def colour(n):
		return green if not n else red if n in roulette_engine.RED else black
	size, m = 330, 165
	p = Pic(size, size, 4)
	p.disc(m, m, 164, WOOD_DARK)
	p.disc(m, m, 158, (150, 96, 52))
	p.disc(m, m, 151, (212, 172, 92))
	step = 2 * math.pi / 37
	for i, n in enumerate(roulette_engine.WHEEL):
		a = i * step
		outer = [(m + math.sin(a + step * f) * 148, m - math.cos(a + step * f) * 148) for f in (-0.5, -0.25, 0, 0.25, 0.5)]
		p.poly(outer + [(m + math.sin(a + step * f) * 104, m - math.cos(a + step * f) * 104) for f in (0.5, 0, -0.5)], colour(n))
	for i in range(37):
		a = (i + 0.5) * step
		p.line([(m + math.sin(a) * 104, m - math.cos(a) * 104), (m + math.sin(a) * 148, m - math.cos(a) * 148)], (212, 172, 92), 1.2)
	for i, n in enumerate(roulette_engine.WHEEL):
		p.text(m + math.sin(i * step) * 139, m - math.cos(i * step) * 139, str(n), 11, (255, 255, 255))
	p.disc(m, m, 112, line=(212, 172, 92), width=2)
	p.disc(m, m, 104, (112, 66, 36))
	p.disc(m, m, 70, (150, 96, 52))
	for k in range(4):
		a = math.pi / 4 + k * math.pi / 2
		p.line([(m, m), (m + math.sin(a) * 52, m - math.cos(a) * 52)], (230, 196, 116), 6)
		p.disc(m + math.sin(a) * 52, m - math.cos(a) * 52, 7, (244, 214, 140))
	p.disc(m, m, 17, (244, 214, 140), (150, 110, 50), 2)
	p.save("roulette", "wheel")
	p = Pic(18, 18)
	p.disc(9, 9.6, 8, (0, 0, 0, 90))
	p.disc(9, 9, 7.6, (255, 255, 255), (170, 170, 180), 1)
	p.save("roulette", "ball")
	w, h = 60, 62
	p = Pic(14 * w, 5 * h, 4)
	line = (236, 236, 220)

	def field(x, y, fw, fh, fill, text, size_=24):
		p.rect(x, y, fw, fh, fill, line=line, width=2)
		p.text(x + fw / 2.0, y + fh / 2.0, text, size_, (255, 255, 255))
	field(1, 1, w - 1, 3 * h - 1, green, "0", 34)
	for c in range(12):
		for r in range(3):
			n = roulette_engine.number(c, r)
			field((c + 1) * w, 1 + r * h, w, h - (r == 0), colour(n), str(n))
	for r in range(3):
		field(13 * w, 1 + r * h, w - 1, h - (r == 0), (13, 74, 50), "2:1", 19)
	for k, text in enumerate(("1 - 12", "13 - 24", "25 - 36")):
		field((1 + 4 * k) * w, 3 * h, 4 * w, h * 0.96, (13, 74, 50), text)
	top = 3.96 * h
	for k, text in enumerate(("1 - 18", "2 4 6", None, None, "1 3 5", "19 - 36")):
		x = (1 + 2 * k) * w
		p.rect(x, top, 2 * w, 5 * h - top - 1, (13, 74, 50), line=line, width=2)
		if text:
			p.text(x + w, 4.5 * h, text, 20, (255, 255, 255))
		else:
			p.poly([(x + 16, 4.5 * h), (x + w, 4.12 * h), (x + 2 * w - 16, 4.5 * h), (x + w, 4.88 * h)], red if k == 2 else black)
	p.save("roulette", "table")
	for i, c in enumerate(((190, 60, 60), (50, 110, 200), (40, 150, 80), (40, 40, 50), (130, 70, 180))):
		p = Pic(40, 40)
		p.disc(20, 21, 18.5, (0, 0, 0, 110))
		p.disc(20, 20, 18, c)
		for k in range(8):
			a = k * math.pi / 4
			p.line([(20 + math.sin(a) * 14, 20 - math.cos(a) * 14), (20 + math.sin(a) * 17.6, 20 - math.cos(a) * 17.6)], (255, 255, 255), 4.5)
		p.disc(20, 20, 13, light(c, -28), light(c, 60), 1)
		p.save("roulette", "chip%d" % i)
	ring(40, GOLD, 0.44, 0.12).save("roulette", "win")


def barricade():
	be, cell, row = barricade_engine, 48, 41
	colours = {"red": (220, 58, 54), "green": (58, 168, 84), "yellow": (240, 190, 40), "blue": (58, 122, 226)}
	p = Pic(17 * cell, 688, 4)
	p.rect(0, 0, 17 * cell, 688, WOOD_DARK, r=16)
	p.rect(5, 5, 17 * cell - 10, 678, (240, 222, 182), r=12)
	at = [(24 + x * cell, 20 + y * row) for x, y in be.FIELDS]
	for i, near in enumerate(be.NEAR):
		for n in near:
			if n > i:
				p.line([at[i], at[n]], (120, 96, 60), 5)
	for k, colour in enumerate(colours.values()):
		x = 24 + (2 + 4 * k) * cell
		p.rect(x - 76, 590, 152, 94, light(colour, 40), r=16, line=light(colour, -40), width=2)
		p.line([(x, 553), (x, 590)], light(colour, -20), 7)
		for hx, hy in ((-48, 612), (0, 612), (48, 612), (-24, 656), (24, 656)):
			p.disc(x + hx, hy, 18, light(colour, 90), light(colour, -50), 1.5)
	first = dict(zip(be.FIRST, colours.values()))
	for i, (x, y) in enumerate(at):
		fill = GOLD if i == be.GOAL else light(first[i], 50) if i in first else (255, 255, 255)
		p.disc(x, y, 18 if i else 19, fill, (80, 62, 40), 2.2)
	p.text(at[0][0], at[0][1], "\u2605", 26, (150, 90, 10))
	p.save("barricade", "board")
	for name, colour in colours.items():
		q = Pic(40, 40)
		q.disc(20, 23, 14.5, (0, 0, 0, 90))
		q.disc(20, 21, 14.5, light(colour, -90))
		q.disc(20, 20, 13, light(colour, -20))
		q.disc(20, 16.5, 9, light(colour, -70))
		q.disc(20, 15.7, 8.2, light(colour, 20))
		q.disc(17.5, 13, 2.6, light(colour, 120))
		q.save("barricade", name)
	q = Pic(40, 40)
	q.disc(20, 22, 16.5, (0, 0, 0, 100))
	q.disc(20, 20, 16.5, (40, 40, 50))
	q.disc(20, 20, 14.5, (250, 250, 250))
	q.rect(7, 16, 26, 8, (220, 50, 46), r=2)
	q.save("barricade", "wall")
	ring(40, (120, 120, 140), 0.47, 0.06).save("barricade", "last")
	ring(50, (255, 150, 0), 0.45, 0.1).save("barricade", "from")
	p = ring(50, (20, 170, 80), 0.45, 0.1)
	p.disc(25, 25, 5, (20, 170, 80))
	p.save("barricade", "to")


def reversi():
	cell, edge = 82, 20
	size = 8 * cell + 2 * edge
	p = Pic(size, size, 4)
	wood(p, 0, 0, size, size, WOOD_DARK, 4, r=10)
	p.rect(edge - 2, edge - 2, 8 * cell + 4, 8 * cell + 4, (8, 50, 32))
	for r in range(8):
		for c in range(8):
			p.rect(edge + c * cell + 1, edge + r * cell + 1, cell - 2, cell - 2, (28, 128, 78) if (r + c) % 2 else (32, 138, 84))
	for x in (2, 6):
		for y in (2, 6):
			p.disc(edge + x * cell, edge + y * cell, 5, (8, 50, 32))
	p.save("reversi", "board")
	for name, colour in (("black", (40, 40, 50)), ("white", (244, 244, 238))):
		ballPic(cell, colour, True).save("reversi", name)
	spot(cell, (255, 210, 60), 0.12).save("reversi", "can")
	p = Pic(cell, cell)
	p.disc(cell / 2.0, cell / 2.0, 7, (230, 60, 50))
	p.save("reversi", "last")
	frame(cell, cell, r=6, width=5).save("reversi", "cursor")


def bricks():
	w, h = bricks_engine.BRICK_W, bricks_engine.BRICK_H
	colours = {"1": (226, 66, 62), "2": (240, 140, 40), "3": (244, 204, 56), "4": (72, 186, 92), "5": (70, 150, 240), "6": (170, 92, 220), "S": (170, 180, 200), "X": (74, 80, 104)}
	for key, c in colours.items():
		for hurt in ((False, True) if key == "S" else (False,)):
			p = Pic(w, h)
			p.shade(1, 1, w - 2, h - 2, light(c, 34), light(c, -30), r=4)
			p.line([(5, 4), (w - 5, 4)], light(c, 90), 1.6)
			if key == "X":
				for x in (8, w - 8):
					p.disc(x, h / 2.0, 2.4, light(c, 60))
			if hurt:
				p.line([(14, 2), (22, 10), (18, 15), (28, 24)], (50, 56, 74), 1.8)
				p.line([(44, 24), (38, 15), (46, 8), (42, 2)], (50, 56, 74), 1.8)
			p.save("bricks", "hurt" if hurt else "brick" + key)
	for i, width in enumerate(bricks_engine.BATS):
		p = Pic(width, bricks_engine.BAT_H)
		p.shade(0, 0, width, 18, (210, 220, 240), (120, 134, 170), r=9)
		p.shade(0, 0, 20, 18, (250, 120, 100), (180, 40, 40), r=9)
		p.shade(width - 20, 0, 20, 18, (250, 120, 100), (180, 40, 40), r=9)
		p.save("bricks", "bat%d" % i)
	p = Pic(18, 18)
	p.disc(9, 9, 8.6, (180, 190, 214))
	p.disc(9, 8.6, 7.6, (246, 248, 255))
	p.save("bricks", "ball")
	for name, text, c in (("wide", "E", (60, 130, 230)), ("slow", "S", (230, 150, 40)), ("balls", "3", (60, 170, 90)), ("life", "+", (220, 60, 70))):
		p = Pic(44, 22)
		p.shade(0, 0, 44, 22, light(c, 40), light(c, -30), r=11)
		p.rect(0.7, 0.7, 42.6, 20.6, r=10.5, line=(255, 255, 255), width=1.4)
		p.text(22, 11, text, 16, (255, 255, 255))
		p.save("bricks", name)


def nonogram():
	def cell(fill):
		p = Pic(48, 48)
		p.rect(0.7, 0.7, 46.6, 46.6, fill)
		return p
	cell((222, 228, 242)).save("nonogram", "empty")
	p = cell((222, 228, 242))
	p.rect(3, 3, 42, 42, (34, 52, 110), r=4)
	p.save("nonogram", "full")
	cell((40, 74, 168)).save("nonogram", "picture")
	p = cell((222, 228, 242))
	p.line([(16, 16), (32, 32)], (150, 160, 190), 4)
	p.line([(32, 16), (16, 32)], (150, 160, 190), 4)
	p.save("nonogram", "cross")
	frame(48, 48, (255, 150, 0), r=5, width=5).save("nonogram", "cursor")


def wordguess():
	marks = {"no": (76, 86, 116), "near": (206, 160, 30), "right": (46, 150, 80)}
	for name, c in marks.items():
		p = Pic(66, 66)
		p.shade(0, 0, 66, 66, light(c, 10), light(c, -10), r=8)
		p.save("wordguess", name)
		p = Pic(66, 62)
		p.shade(0, 0, 66, 62, light(c, -20 if name == "no" else 10), light(c, -40 if name == "no" else -10), r=8)
		p.save("wordguess", "key" + name)
	for name, c in (("free", LINE), ("typed", (124, 199, 255))):
		p = Pic(66, 66)
		p.rect(1, 1, 64, 64, (24, 36, 68), r=8, line=c, width=2.5)
		p.save("wordguess", name)
	p = Pic(66, 62)
	p.shade(0, 0, 66, 62, (106, 126, 178), (84, 102, 152), r=8)
	p.save("wordguess", "key")
	frame(74, 70, r=11, width=4.5).save("wordguess", "cursor")


def wordtiles():
	cell = 41
	size = wordtiles_engine.SIZE * cell
	colours = {".": (206, 214, 196), "l": (150, 196, 226), "L": (60, 132, 200), "2": (238, 164, 152), "3": (206, 62, 58)}
	p = Pic(size, size, 4)
	p.rect(0, 0, size, size, (92, 104, 96))
	for s, bonus in enumerate(wordtiles_engine.BONUS):
		y, x = divmod(s, wordtiles_engine.SIZE)
		p.rect(x * cell + 1, y * cell + 1, cell - 2, cell - 2, colours[bonus], r=3)
		if s == wordtiles_engine.MIDDLE:
			p.text((x + 0.5) * cell, (y + 0.5) * cell, "\u2605", 27, (150, 60, 54))
		elif bonus != ".":
			p.text((x + 0.5) * cell, (y + 0.5) * cell, "x3" if bonus in "L3" else "x2", 16, (255, 255, 255) if bonus in "L3" else (60, 66, 90))
	p.save("wordtiles", "board")

	def tile(n, colour, letter=None):
		p = Pic(n, n)
		p.rect(0.5, 1.5, n - 1, n - 1.5, light(colour, -90), r=n * 0.12)
		p.shade(1, 1, n - 2, n - 4, light(colour, 12), light(colour, -8), r=n * 0.1)
		if letter:
			p.text(n / 2.0, n / 2.0 - 1, letter, n * 0.62, (32, 36, 44))
		return p
	tile(cell, (244, 226, 180)).save("wordtiles", "tile")
	tile(cell, (252, 206, 110)).save("wordtiles", "last")
	tile(cell, (176, 226, 150)).save("wordtiles", "new")
	tile(60, (244, 226, 180)).save("wordtiles", "rack")
	tile(60, (240, 150, 130)).save("wordtiles", "rackgo")
	for letter in "word":
		tile(60, (244, 226, 180), letter.upper()).save("wordtiles", "icon" + letter)
	for name, points in (("across", ((30, 14), (39, 20.5), (30, 27))), ("down", ((14, 30), (20.5, 39), (27, 30)))):
		p = frame(cell, cell, (255, 130, 0), r=4, width=4)
		p.poly(points, (255, 130, 0))
		p.save("wordtiles", name)


def suit(p, s, x, y, n):
	"""A sign of the Bavarian cards, n high: acorn, leaf, heart, bell."""
	if s == "h":
		p.text(x, y, "\u2665", n * 1.15, (208, 30, 40))
	elif s == "l":
		c = (46, 140, 62)
		p.text(x, y - n * 0.06, "\u2660", n * 1.05, c)
		p.line([(x, y - n * 0.2), (x, y + n * 0.46)], light(c, -50), n * 0.07)
	elif s == "a":
		p.line([(x, y - n * 0.5), (x, y - n * 0.3)], (96, 62, 30), n * 0.09)
		p.poly([(x - n * 0.27, y - n * 0.06), (x + n * 0.27, y - n * 0.06), (x + n * 0.24, y + n * 0.2), (x + n * 0.1, y + n * 0.4), (x, y + n * 0.5),
			(x - n * 0.1, y + n * 0.4), (x - n * 0.24, y + n * 0.2)], (206, 146, 56))
		p.rect(x - n * 0.34, y - n * 0.34, n * 0.68, n * 0.3, (80, 124, 50), r=n * 0.13)
	else:
		p.disc(x, y, n * 0.42, (240, 184, 40), (130, 84, 10), max(0.8, n * 0.05))
		p.line([(x - n * 0.4, y), (x + n * 0.4, y)], (190, 60, 40), n * 0.1)
		p.disc(x, y + n * 0.2, n * 0.07, (90, 50, 10))


def schafkopf():
	names = ("7", "8", "9", "U", "O", "K", "10", "A")
	inks = {"a": (110, 70, 20), "l": (30, 110, 46), "h": (200, 20, 30), "s": (176, 112, 0)}
	for s, ink in inks.items():
		for r, text in enumerate(names):
			p = Pic(100, 140)
			p.rect(0.75, 0.75, 98.5, 138.5, WHITE, r=7.25, line=(90, 90, 90), width=1.5)
			p.text(7, 16, text, 25, ink, "lm")
			suit(p, s, 20 if len(text) < 2 else 24, 41, 22)
			if text in "UOK":
				p.rect(38, 24, 54, 104, light(ink, 120) if s != "h" else (255, 224, 214), r=5, line=ink, width=1.5)
				suit(p, s, 65, 100 if text == "U" else 52, 34)
				p.text(65, 58 if text == "U" else 98, text, 40, ink)
			else:
				suit(p, s, 62, 82, 62 if text == "A" else 48)
			p.save("schafkopf", "%s%d" % (s, r))


GAMES = {"table": table, "roulette": roulette, "barricade": barricade, "reversi": reversi, "bricks": bricks, "nonogram": nonogram,
	"wordguess": wordguess, "wordtiles": wordtiles, "schafkopf": schafkopf}


def main():
	for name in sys.argv[1:] or GAMES:
		GAMES[name]()
		print(name)


if __name__ == "__main__":
	main()
	vector.write()
