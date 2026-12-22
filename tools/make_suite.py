#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the pictures of the games made on src/E2games/gamescreen.py: Memory, Black
# Jack, Joker Poker, Five Dice, eSame, Checkers, Nine Men's Morris, Halma, Ludo,
# Sokoban, Tank Wars and Quiz (needs Pillow).  Everything is drawn here from
# simple shapes - original artwork.
# Usage: python3 tools/make_suite.py [GAME ...]
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_cards  # noqa: E402

PLUGIN = os.path.join(HERE, "..", "src", "E2games")
sys.path.insert(0, PLUGIN)
S = 2                         # the pictures are for a 2560x1440 screen
SS = 8                        # drawn larger, then made smaller
BG, PANEL, LINE, BLUE, GOLD = (16, 26, 51), (24, 36, 68), (47, 66, 116), (124, 199, 255), (255, 210, 60)
RED, GREEN = (222, 62, 58), (62, 176, 92)
WOOD, WOOD_DARK = (170, 112, 62), (92, 56, 30)


class Pic:
	"""A picture of w x h, measured on a 1280x720 screen."""

	def __init__(self, w, h, ss=SS):
		self.w, self.h, self.k = w, h, ss
		self.img = Image.new("RGBA", (int(w * ss), int(h * ss)), (0, 0, 0, 0))
		self.d = ImageDraw.Draw(self.img)

	def q(self, values):
		return [int(round(v * self.k)) for v in values]

	def rect(self, x, y, w, h, fill=None, r=0, line=None, width=1.0):
		self.d.rounded_rectangle(self.q((x, y, x + w, y + h)), radius=int(r * self.k), fill=fill, outline=line, width=max(1, int(width * self.k)) if line else 0)

	def disc(self, x, y, r, fill=None, line=None, width=1.0):
		self.d.ellipse(self.q((x - r, y - r, x + r, y + r)), fill=fill, outline=line, width=max(1, int(width * self.k)) if line else 0)

	def line(self, points, fill, width):
		self.d.line(self.q([v for p in points for v in p]), fill=fill, width=max(1, int(width * self.k)), joint="curve")

	def poly(self, points, fill):
		self.d.polygon(self.q([v for p in points for v in p]), fill=fill)

	def text(self, x, y, text, size, fill, anchor="mm"):
		self.d.text(self.q((x, y)), text, font=ImageFont.truetype(make_cards.FONT, int(size * self.k)), fill=fill, anchor=anchor)

	def shade(self, x, y, w, h, top, bottom, r=0):
		"""A box with a colour that changes from top to bottom."""
		a = self.q((x, y, x + w, y + h))
		grad = Image.new("RGB", (1, 256))
		for i in range(256):
			grad.putpixel((0, i), tuple(int(top[c] + (bottom[c] - top[c]) * i / 255.0) for c in range(3)))
		grad = grad.resize((a[2] - a[0], a[3] - a[1]))
		mask = Image.new("L", grad.size, 0)
		ImageDraw.Draw(mask).rounded_rectangle((0, 0, grad.size[0] - 1, grad.size[1] - 1), radius=int(r * self.k), fill=255)
		self.img.paste(grad, (a[0], a[1]), mask)
		self.d = ImageDraw.Draw(self.img)

	def save(self, game, name):
		folder = os.path.join(PLUGIN, "images", "wqhd", game)
		os.makedirs(folder, exist_ok=True)
		self.img.resize((int(round(self.w * S)), int(round(self.h * S))), Image.LANCZOS).save(os.path.join(folder, name + ".png"), optimize=True)


def light(c, n):
	return tuple(max(0, min(255, v + n)) for v in c[:3])


def frame(w, h, colour=GOLD, r=10, width=4):
	p = Pic(w, h)
	p.rect(1, 1, w - 2, h - 2, r=r, line=colour, width=width)
	return p


def ballPic(size, colour, ring=False, crown=False, r=None):
	"""A round playing piece seen from above."""
	p = Pic(size, size)
	m, r = size / 2.0, r or size * 0.42
	p.disc(m, m + size * 0.04, r, (0, 0, 0, 90))
	p.disc(m, m, r, light(colour, -60))
	p.disc(m, m - size * 0.015, r * 0.94, colour)
	if ring:
		p.disc(m, m, r * 0.72, line=light(colour, -45), width=size * 0.03)
		p.disc(m, m, r * 0.5, light(colour, 14))
	else:
		p.disc(m - r * 0.3, m - r * 0.35, r * 0.28, light(colour, 90))
	if crown:
		a = r * 0.62
		p.poly([(m - a, m + a * 0.6), (m - a, m - a * 0.45), (m - a * 0.45, m), (m, m - a * 0.75), (m + a * 0.45, m), (m + a, m - a * 0.45), (m + a, m + a * 0.6)], GOLD)
	return p


def spot(size, colour, r=0.17):
	p = Pic(size, size)
	p.disc(size / 2.0, size / 2.0, size * r, colour, (255, 255, 255, 190), size * 0.03)
	return p


def ring(size, colour, r=0.44, width=0.06):
	p = Pic(size, size)
	p.disc(size / 2.0, size / 2.0, size * r, line=colour, width=size * width)
	return p


def wood(p, x, y, w, h, colour, seed=1, r=0):
	"""A wooden plate with a grain."""
	p.shade(x, y, w, h, light(colour, 14), light(colour, -12), r)
	rng = random.Random(seed)
	for k in range(int(h / 5)):
		yy = y + rng.uniform(4, h - 4)
		p.line([(x + 4 + w * i / 12.0, yy + math.sin(i * 0.8 + k) * 1.6) for i in range(12)], light(colour, rng.choice((-14, -8, 9))), 0.7)


def die(size, number, name, game):
	p = Pic(size, size)
	p.rect(2, 4, size - 4, size - 5, (0, 0, 0, 90), r=size * 0.18)
	p.shade(2, 1, size - 4, size - 5, (255, 255, 255), (214, 218, 230), r=size * 0.18)
	a, b, c = size * 0.26, size * 0.485, size * 0.71
	for x, y in {0: (), 1: ((b, b),), 2: ((a, a), (c, c)), 3: ((a, a), (b, b), (c, c)), 4: ((a, a), (a, c), (c, a), (c, c)),
			5: ((a, a), (a, c), (c, a), (c, c), (b, b)), 6: ((a, a), (a, b), (a, c), (c, a), (c, b), (c, c))}[number]:
		p.disc(x, y, size * 0.085, (28, 34, 60))
	p.save(game, name)


def memory():
	p = Pic(150, 150)
	p.shade(1, 1, 148, 148, (58, 92, 168), (30, 50, 104), r=18)
	p.rect(1, 1, 148, 148, r=18, line=(150, 180, 240), width=3)
	p.rect(14, 14, 122, 122, r=12, line=(110, 144, 214), width=2)
	p.text(75, 77, "?", 78, (190, 212, 255))
	p.save("memory", "back")
	p = Pic(150, 150)
	p.rect(8, 8, 134, 134, r=16, line=(38, 54, 96), width=3)
	p.save("memory", "gone")
	frame(158, 158, r=22, width=6).save("memory", "cursor")


def blackjack():
	p = Pic(40, 30)
	p.poly([(4, 4), (36, 4), (20, 26)], GOLD)
	p.save("blackjack", "arrow")


def jpoker():
	k, s = make_cards.SS, 3.0
	folder = os.path.join(PLUGIN, "images", "wqhd", "jpoker")
	os.makedirs(folder, exist_ok=True)
	for suit in range(4):
		for rank in range(1, 14):
			make_cards.save(make_cards.face(rank, suit, k), s, folder, "c%02d%s.png" % (rank, make_cards.SUIT_KEYS[suit]))
	make_cards.save(make_cards.back(k), s, folder, "back.png")
	p = Pic(100, 140)
	p.shade(0.5, 0.5, 99, 139, (255, 250, 226), (250, 226, 150), r=8)
	p.rect(0.5, 0.5, 99, 139, r=8, line=(90, 90, 90), width=1.5)
	for x, c in ((26, RED), (50, (120, 70, 190)), (74, (40, 110, 210))):     # a jester's cap
		p.poly([(20 if x == 26 else 36, 74), (x, 34), (64 if x != 74 else 80, 74)], c)
		p.disc(x, 32, 6, GOLD, (150, 110, 10), 1)
	p.rect(20, 72, 60, 9, GOLD, r=4)
	p.disc(50, 98, 18, (250, 214, 178), (120, 80, 50), 1.5)
	for x in (43, 57):
		p.disc(x, 94, 2.6, (40, 40, 60))
	p.d.arc(p.q((40, 90, 60, 110)), 20, 160, fill=RED, width=int(2.4 * SS))
	p.text(50, 128, "JOKER", 13, (90, 40, 130))
	p.text(9, 14, "J", 17, (90, 40, 130), "lm")
	make_cards.save(p.img, s, folder, "joker.png")
	frame(162, 222, r=16, width=5).save("jpoker", "cursor")


def dice():
	for n in range(7):
		die(96, n, "die%d" % n if n else "blank", "dice")
	p = Pic(108, 108)
	p.rect(1, 1, 106, 106, GREEN, r=22)
	p.save("dice", "held")
	frame(116, 116, r=24, width=5).save("dice", "cursor")


def same():
	colours = [(226, 66, 62), (70, 150, 240), (72, 186, 92), (248, 204, 60), (170, 92, 220)]
	for marked in (False, True):
		for i, c in enumerate(colours):
			p = Pic(56, 56)
			if marked:
				p.rect(0, 0, 56, 56, (255, 255, 255, 70), r=8)
			p.disc(28, 29, 24, light(c, -70))
			p.disc(28, 28, 23, light(c, 34 if marked else 0))
			p.disc(20, 19, 6.5, light(c, 95))
			ink = light(c, -80)
			if i == 0:                               # a sign for everyone who does not see the colours well
				p.rect(21, 25.5, 14, 5, ink)
			elif i == 1:
				p.disc(28, 28, 6.5, ink)
			elif i == 2:
				p.poly([(28, 20), (36, 34), (20, 34)], ink)
			elif i == 3:
				p.rect(21.5, 21.5, 13, 13, ink)
			else:
				p.poly([(28, 19), (37, 28), (28, 37), (19, 28)], ink)
			p.save("same", ("m%d" if marked else "s%d") % i)
	frame(56, 56, (255, 255, 255), r=10, width=3.5).save("same", "cursor")


def checkers():
	cell, edge = 82, 20
	size = 8 * cell + 2 * edge
	p = Pic(size, size, 4)
	wood(p, 0, 0, size, size, WOOD_DARK, 2, r=10)
	for r in range(8):
		for c in range(8):
			p.rect(edge + c * cell, edge + r * cell, cell, cell, (128, 82, 48) if (r + c) % 2 else (238, 214, 172))
	p.save("checkers", "board")
	for name, colour in (("white", (244, 238, 224)), ("black", (62, 50, 52))):
		ballPic(cell, colour, True).save("checkers", name)
		ballPic(cell, colour, True, True).save("checkers", name + "king")
	p = Pic(cell, cell)
	p.rect(0, 0, cell, cell, (124, 199, 255, 80))
	p.save("checkers", "last")
	p = Pic(cell, cell)
	p.rect(1.5, 1.5, cell - 3, cell - 3, (95, 224, 138, 70), r=4, line=(95, 224, 138, 230), width=2.5)
	p.save("checkers", "can")
	spot(cell, (95, 224, 138)).save("checkers", "target")
	frame(cell, cell, r=6, width=5).save("checkers", "cursor")


def mill():
	import mill_engine as me
	p = Pic(720, 720, 4)
	wood(p, 4, 4, 712, 712, (206, 164, 108), 5, r=20)
	p.rect(4, 4, 712, 712, r=20, line=WOOD_DARK, width=8)
	at = [(60 + x * 100, 60 + y * 100) for x, y in me.PLACES]
	for a in range(24):
		for b in me.NEAR[a]:
			p.line([at[a], at[b]], (70, 42, 22), 6)
	for x, y in at:
		p.disc(x, y, 13, (70, 42, 22))
		p.disc(x, y, 7, (130, 88, 50))
	p.save("mill", "board")
	ballPic(72, (246, 242, 230), True).save("mill", "white")
	ballPic(72, (54, 52, 66), True).save("mill", "black")
	ring(72, (40, 130, 230)).save("mill", "last")
	spot(72, (40, 170, 84), 0.2).save("mill", "target")
	p = ring(72, (230, 50, 50), width=0.08)
	p.line([(24, 24), (48, 48)], (230, 50, 50), 6)
	p.line([(48, 24), (24, 48)], (230, 50, 50), 6)
	p.save("mill", "prey")
	ring(84, (255, 196, 20), 0.47, 0.07).save("mill", "cursor")


def halma():
	import halma_engine as he
	p = Pic(900, 712, 4)

	mx, my = 450, 356

	def at(r, c):
		return mx + (c - 12) * 33, my + (r - 8) * 39

	def star(grow, move=0):                          # round the holes at the corners
		corners = [at(r, c) for r, c in ((0, 12), (4, 16), (4, 24), (8, 20), (12, 24), (12, 16), (16, 12), (12, 8), (12, 0), (8, 4), (4, 0), (4, 8))]
		return [(mx + (x - mx) * grow + move, my + (y - my) * grow + move) for x, y in corners]
	p.poly(star(1.13, 3), (0, 0, 0, 80))
	p.poly(star(1.13), WOOD_DARK)
	p.poly(star(1.10), (206, 164, 108))
	for hole in range(121):
		x, y = at(*he.HOLES[hole])
		tint = (150, 104, 60)
		if hole in he.TOP:
			tint = (92, 118, 170)
		elif hole in he.BOTTOM:
			tint = (178, 84, 70)
		p.disc(x, y, 19, light(tint, -40))
		p.disc(x, y + 1.5, 17, tint)
	p.save("halma", "board")
	ballPic(46, (226, 58, 54)).save("halma", "red")
	ballPic(46, (62, 128, 236)).save("halma", "blue")
	spot(46, (60, 200, 100), 0.24).save("halma", "target")
	ring(46, (255, 255, 255), 0.45, 0.08).save("halma", "last")
	ring(58, (255, 196, 20), 0.46, 0.09).save("halma", "cursor")


def ludo():
	cell, edge = 62, 9
	size = 11 * cell + 2 * edge
	colours = [(220, 58, 54), (58, 122, 226), (58, 168, 84), (240, 190, 40)]
	# places as in src/E2games/ludo.py
	arm = [(0, 4), (1, 4), (2, 4), (3, 4), (4, 4), (4, 3), (4, 2), (4, 1), (4, 0), (5, 0)]
	goal = [(1, 5), (2, 5), (3, 5), (4, 5)]
	base = [(0, 0), (1, 0), (0, 1), (1, 1)]
	p = Pic(size, size, 4)
	p.rect(0, 0, size, size, WOOD_DARK, r=16)
	p.rect(6, 6, size - 12, size - 12, (246, 232, 196), r=12)

	def middle(x, y):
		return edge + (x + 0.5) * cell, edge + (y + 0.5) * cell
	for q, colour in enumerate(colours):
		x, y = middle(*base[0])
		x2, y2 = middle(*base[3])
		p.rect(min(x, x2) - 31, min(y, y2) - 31, 2 * cell, 2 * cell, light(colour, 60) + (255,), r=18)
		p.line([middle(a, b) for a, b in arm], (120, 96, 60), 3)
		arm2 = [(10 - b, a) for a, b in arm]
		p.line([middle(*arm[-1]), middle(*arm2[0])], (120, 96, 60), 3)
		for k, place in enumerate(arm):
			p.disc(*middle(*place), r=25, fill=colour if k == 0 else (255, 255, 255), line=(80, 62, 40), width=2.5)
		for place in goal + base:
			p.disc(*middle(*place), r=25, fill=light(colour, 25), line=(80, 62, 40), width=2.5)
		arm = arm2
		goal = [(10 - b, a) for a, b in goal]
		base = [(10 - b, a) for a, b in base]
	p.save("ludo", "board")
	for name, colour in zip(("red", "blue", "green", "yellow"), colours):
		q = Pic(54, 54)
		q.disc(27, 31, 19, (0, 0, 0, 90))
		q.disc(27, 28, 19, light(colour, -90))
		q.disc(27, 26.5, 17, light(colour, -20))
		q.disc(27, 22, 11.5, light(colour, -70))
		q.disc(27, 21, 10.5, light(colour, 20))
		q.disc(23.5, 17.5, 3.2, light(colour, 120))
		q.save("ludo", name)
	ring(54, (30, 200, 90), 0.45, 0.1).save("ludo", "target")
	ring(54, (110, 110, 130), 0.42, 0.05).save("ludo", "last")
	ring(66, (255, 150, 0), 0.47, 0.08).save("ludo", "cursor")
	for n in range(7):
		die(64, n, "die%d" % n if n else "blank", "ludo")


def sokoban():
	size = 90
	p = Pic(size, size)
	p.rect(0, 0, size, size, (70, 84, 122))
	for y in range(3):
		for x in range(-1, 2):
			dx = x * 45 + (22 if y % 2 else 0)
			p.shade(dx + 1.5, y * 30 + 1.5, 42, 27, (128, 146, 196), (92, 108, 156), r=3)
	p.save("sokoban", "wall")

	def floor():
		q = Pic(size, size)
		q.rect(0, 0, size, size, (34, 46, 82))
		q.rect(1, 1, size - 2, size - 2, (40, 54, 94), r=3)
		return q
	floor().save("sokoban", "floor")
	p = floor()
	p.disc(45, 45, 21, line=GOLD, width=5)
	p.disc(45, 45, 8, GOLD)
	p.save("sokoban", "goal")
	for name, colour in (("box", (196, 134, 70)), ("done", (86, 176, 96))):
		p = Pic(size, size)
		p.shade(6, 6, 78, 78, light(colour, 26), light(colour, -20), r=6)
		p.line([(16, 16), (74, 74)], light(colour, -46), 9)
		p.line([(74, 16), (16, 74)], light(colour, -46), 9)
		p.rect(6, 6, 78, 78, r=6, line=light(colour, -66), width=9)
		p.save("sokoban", name)
	for name, dx, dy in (("up", 0, -1), ("down", 0, 1), ("left", -1, 0), ("right", 1, 0)):
		p = Pic(size, size)
		p.disc(45, 50, 31, (0, 0, 0, 80))
		for side in (-1, 1):                         # shoes and hands in the way he looks
			p.disc(45 + dy * 15 * side + dx * 25, 45 + dx * 15 * side + dy * 25, 8, (244, 200, 160))
		p.disc(45, 45, 27, (52, 110, 200))
		p.disc(45, 45, 27, line=(28, 62, 124), width=2.5)
		p.disc(45 + dx * 5, 45 + dy * 5, 17, (246, 206, 168))
		p.disc(45 - dx * 4, 45 - dy * 4, 17.5, (226, 70, 56))
		p.poly([(45 + dx * 13 + dy * 15, 45 + dy * 13 + dx * 15), (45 + dx * 13 - dy * 15, 45 + dy * 13 - dx * 15),
			(45 + dx * 23 - dy * 10, 45 + dy * 23 - dx * 10), (45 + dx * 23 + dy * 10, 45 + dy * 23 + dx * 10)], (170, 44, 36))
		p.save("sokoban", name)


def tanks():
	p = Pic(860, 720, 2)
	p.shade(0, 0, 860, 720, (24, 34, 78), (236, 150, 96))
	p.disc(640, 250, 46, (255, 226, 160))
	rng = random.Random(4)
	for x, y in [(rng.randint(10, 850), rng.randint(80, 230)) for k in range(40)]:
		p.disc(x, y, 1.2, (255, 255, 255, 170))
	for base, colour, seed in ((470, (150, 92, 104), 1.0), (530, (112, 70, 96), 2.4)):
		p.poly([(0, 720)] + [(x, base + 34 * math.sin(x / 90.0 + seed) + 18 * math.sin(x / 37.0 + seed * 3)) for x in range(0, 861, 10)] + [(860, 720)], colour)
	p.save("tanks", "sky")
	p = Pic(10, 420, 4)
	p.shade(0, 0, 10, 420, (122, 84, 52), (52, 34, 24))
	p.shade(0, 0, 10, 12, (110, 196, 82), (58, 128, 52))
	p.save("tanks", "ground")
	for name, c in (("red", (222, 70, 62)), ("blue", (74, 150, 250)), ("wreck", (74, 74, 82))):
		p = Pic(44, 26)
		p.rect(12, 1, 20, 12, light(c, -10), r=6)
		p.rect(3, 10, 38, 9, c, r=4)
		p.rect(0, 15, 44, 11, (40, 44, 58), r=5.5)
		for x in (6, 14, 22, 30, 38):
			p.disc(x, 20.5, 3.3, (140, 148, 170))
		p.save("tanks", name)
	for angle in range(0, 181, 5):
		p = Pic(56, 56)
		a = math.radians(angle)
		p.line([(28, 28), (28 + math.cos(a) * 26, 28 - math.sin(a) * 26)], (30, 34, 48), 7)
		p.line([(28, 28), (28 + math.cos(a) * 25, 28 - math.sin(a) * 25)], (200, 206, 224), 3.5)
		p.save("tanks", "barrel%d" % angle)
	p = Pic(12, 12)
	p.disc(6, 6, 5.5, (30, 30, 40), (255, 240, 200), 1.6)
	p.save("tanks", "shell")
	p = Pic(6, 6)
	p.disc(3, 3, 2.2, (255, 255, 255, 190))
	p.save("tanks", "dot")
	p = Pic(140, 140)
	for r, c in ((68, (250, 90, 30, 200)), (52, (255, 160, 40, 235)), (34, (255, 226, 110, 255)), (16, (255, 255, 235, 255))):
		p.poly([(70 + math.cos(math.radians(k * 15)) * r * (1 if k % 2 else 0.8), 70 + math.sin(math.radians(k * 15)) * r * (1 if k % 2 else 0.8)) for k in range(24)], c)
	p.img = p.img.filter(ImageFilter.GaussianBlur(6))
	p.save("tanks", "bang")


def quiz():
	for name, top, line in (("plain", (34, 52, 98), LINE), ("chosen", (52, 92, 170), BLUE), ("right", (38, 140, 74), (130, 236, 164)),
			("wrong", (160, 48, 48), (250, 140, 130)), ("gone", (20, 30, 56), (30, 44, 80))):
		p = Pic(840, 84, 4)
		p.shade(1, 1, 838, 82, light(top, 12), light(top, -12), r=20)
		p.rect(1, 1, 838, 82, r=20, line=line, width=3)
		p.save("quiz", name)


GAMES = {"memory": memory, "blackjack": blackjack, "jpoker": jpoker, "dice": dice, "same": same, "checkers": checkers, "mill": mill,
	"halma": halma, "ludo": ludo, "sokoban": sokoban, "tanks": tanks, "quiz": quiz}


def main():
	for name in sys.argv[1:] or GAMES:
		GAMES[name]()
		print(name)


if __name__ == "__main__":
	main()
