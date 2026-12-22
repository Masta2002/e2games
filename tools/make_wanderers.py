#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Little Wanderers graphics (see vector.py): the wanderers (little
# folk in pointed red hats) in all their jobs, job icons, the pointer, and a
# picture of every level drawn from its cells in src/E2games/wanderers_engine.py.
# The levels are PNG files: thousands of small squares would make larger SVG files.
# Original design.  Usage: python3 tools/make_wanderers.py
import math
import os
import random
import sys

import vector
from PIL import Image as RealImage
from PIL import ImageDraw as RealDraw
from vector import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "src", "E2games")
sys.path.insert(0, PLUGIN)
import wanderers_engine as we  # noqa: E402

OUT = 2                       # wqhd pictures are twice the 1280x720 size
SS = 4
K = OUT * SS
OUTLINE = (20, 16, 24)
HAT, HAT_D = (220, 44, 40), (150, 26, 30)
SKIN = (246, 204, 164)
COAT, COAT_D = (48, 110, 210), (30, 70, 150)
BOOT = (90, 58, 36)
BEARD = (240, 240, 236)


def canvas(w, h):
	img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
	return img, ImageDraw.Draw(img)


def done(img, w, h):
	return img.resize((w * OUT, h * OUT), Image.LANCZOS)


def P(v):
	return v * K


def pts(seq):
	return [(P(x), P(y)) for x, y in seq]


def line(d, a, b, w, col):
	d.line(pts([a, b]), fill=OUTLINE, width=int(P(w + 1.2)))
	d.line(pts([a, b]), fill=col, width=int(P(w)))
	for p in (a, b):
		r = w / 2.0
		d.ellipse([P(p[0] - r), P(p[1] - r), P(p[0] + r), P(p[1] + r)], fill=col)


def disc(d, x, y, r, col, ow=0.7):
	d.ellipse([P(x - r - ow), P(y - r - ow), P(x + r + ow), P(y + r + ow)], fill=OUTLINE)
	d.ellipse([P(x - r), P(y - r), P(x + r), P(y + r)], fill=col)


def at(o, length, deg):
	a = math.radians(deg)
	return (o[0] + math.cos(a) * length, o[1] + math.sin(a) * length)


def figure(hip=(10, 20), lean=0, legs=(95, 85), arms=(100, 80), front=False, squash=1.0, tool=None, tool_angle=0, umbrella=False, hat_off=0):
	"""A wanderer facing right; angles in degrees (90 = down, 0 = forward)."""
	img, d = canvas(20, 28)
	if umbrella:
		d.pieslice([P(1), P(-1), P(19), P(11)], 180, 360, fill=(250, 210, 60), outline=OUTLINE, width=int(P(0.6)))
		for x in (5.5, 10, 14.5):
			d.line(pts([(10, 0.2), (x, 5)]), fill=(200, 150, 30), width=int(P(0.5)))
		d.line(pts([(10, 5), (10, 11)]), fill=OUTLINE, width=int(P(0.8)))
	neck = at(hip, 8 * squash, -90 + lean)
	# legs
	for i, a in enumerate(legs):
		foot = at(hip, 7 * squash, a)
		col = COAT_D if i == 1 else COAT
		line(d, hip, foot, 2.6, col)
		d.ellipse([P(foot[0] - 1.6), P(foot[1] - 1.0), P(foot[0] + 2.2), P(foot[1] + 1.4)], fill=BOOT, outline=OUTLINE)
	# body
	d.polygon(pts([(hip[0] - 3.4, hip[1] + 1), (hip[0] + 3.4, hip[1] + 1), (neck[0] + 3, neck[1] + 1), (neck[0] - 3, neck[1] + 1)]), fill=COAT, outline=OUTLINE)
	d.line(pts([(hip[0] - 3.4, hip[1] - 1), (hip[0] + 3.4, hip[1] - 1)]), fill=(70, 46, 28), width=int(P(1.1)))
	# head, beard, hat
	head = at(neck, 3.2, -90 + lean)
	disc(d, head[0], head[1], 3.3, SKIN)
	if not front:
		d.pieslice([P(head[0] - 1), P(head[1] - 1), P(head[0] + 4.2), P(head[1] + 4.6)], 0, 180, fill=BEARD)
		d.ellipse([P(head[0] + 1.2), P(head[1] - 1.2), P(head[0] + 2.2), P(head[1] - 0.2)], fill=OUTLINE)
	else:
		d.pieslice([P(head[0] - 3), P(head[1] - 1), P(head[0] + 3), P(head[1] + 4.6)], 0, 180, fill=BEARD)
		for ex in (-1.3, 1.3):
			d.ellipse([P(head[0] + ex - 0.5), P(head[1] - 1.3), P(head[0] + ex + 0.5), P(head[1] - 0.3)], fill=OUTLINE)
	tip = at(head, 8.5, -100 + lean - hat_off)
	d.polygon(pts([(head[0] - 3.8, head[1] - 1.2), (head[0] + 3.8, head[1] - 1.2), tip]), fill=HAT, outline=OUTLINE)
	d.line(pts([(head[0] - 3.6, head[1] - 1.4), (head[0] + 3.6, head[1] - 1.4)]), fill=HAT_D, width=int(P(1.2)))
	# arms
	shoulder = at(hip, 6.5 * squash, -90 + lean)
	hands = []
	for i, a in enumerate(arms):
		hand = at(shoulder, 6, a)
		line(d, shoulder, hand, 2.0, COAT if i == 1 else COAT_D)
		disc(d, hand[0], hand[1], 1.1, SKIN, ow=0.4)
		hands.append(hand)
	if tool:
		h = hands[1]
		end = at(h, 7, tool_angle)
		d.line(pts([h, end]), fill=(130, 90, 50), width=int(P(1.1)))
		if tool == "pick":
			a = at(end, 3, tool_angle + 90)
			b = at(end, 3, tool_angle - 90)
			d.line(pts([a, b]), fill=(160, 170, 185), width=int(P(1.3)))
		elif tool == "shovel":
			blade = [at(end, 2.2, tool_angle + 90), at(end, 2.2, tool_angle - 90), at(at(end, 3.5, tool_angle), 1.4, tool_angle - 90), at(at(end, 3.5, tool_angle), 1.4, tool_angle + 90)]
			d.polygon(pts(blade), fill=(170, 176, 190), outline=OUTLINE)
		elif tool == "brick":
			d.rectangle([P(end[0] - 2), P(end[1] - 1), P(end[0] + 2), P(end[1] + 1)], fill=(200, 160, 100), outline=OUTLINE)
	return done(img, 20, 28)


def poses():
	f = {}
	walk = [(60, 120), (80, 100), (120, 60), (100, 80)]
	swing = [(120, 60), (100, 80), (60, 120), (80, 100)]
	for i in range(4):
		f["walk%d" % i] = figure(hip=(10, 20.5 - (i % 2) * 0.5), lean=4, legs=walk[i], arms=swing[i])
	f["fall0"] = figure(hip=(10, 19), legs=(70, 110), arms=(-60, -120))
	f["fall1"] = figure(hip=(10, 19), legs=(80, 100), arms=(-70, -110))
	f["float0"] = figure(hip=(10, 21), legs=(85, 95), arms=(-90, -80), umbrella=True)
	f["float1"] = figure(hip=(10, 21.5), legs=(90, 100), arms=(-95, -85), umbrella=True)
	f["climb0"] = figure(hip=(9, 20), lean=8, legs=(70, 110), arms=(-40, -60))
	f["climb1"] = figure(hip=(9, 19), lean=8, legs=(100, 80), arms=(-70, -30))
	f["build0"] = figure(hip=(9, 22), lean=10, legs=(20, 100), arms=(30, 60), squash=0.9, tool="brick", tool_angle=10)
	f["build1"] = figure(hip=(9, 22), lean=14, legs=(20, 100), arms=(50, 70), squash=0.9, tool="brick", tool_angle=40)
	f["bash0"] = figure(hip=(9, 20.5), lean=10, legs=(60, 115), arms=(-10, 10))
	f["bash1"] = figure(hip=(10, 20.5), lean=14, legs=(70, 110), arms=(10, -15))
	f["mine0"] = figure(hip=(9, 20.5), lean=8, legs=(70, 110), arms=(-60, -40), tool="pick", tool_angle=-60)
	f["mine1"] = figure(hip=(10, 21), lean=16, legs=(70, 110), arms=(40, 30), tool="pick", tool_angle=50)
	f["dig0"] = figure(hip=(10, 21), lean=6, legs=(80, 100), arms=(60, 80), tool="shovel", tool_angle=80)
	f["dig1"] = figure(hip=(10, 20), lean=0, legs=(85, 95), arms=(20, 40), tool="shovel", tool_angle=40)
	f["exit0"] = figure(hip=(10, 20), legs=(80, 100), arms=(-120, -60), front=True)
	f["exit1"] = figure(hip=(10, 19), legs=(70, 110), arms=(-100, -80), front=True, hat_off=10)
	f["block0"] = figure(hip=(10, 20.5), legs=(80, 100), arms=(180, 0), front=True)
	f["block1"] = figure(hip=(10, 20.5), legs=(80, 100), arms=(170, 10), front=True)
	f["shrug"] = figure(hip=(10, 20.5), legs=(85, 95), arms=(-150, -30), front=True)
	f["drown0"] = figure(hip=(10, 26), legs=(85, 95), arms=(-120, -60), front=True)
	f["drown1"] = figure(hip=(10, 27), legs=(85, 95), arms=(-100, -80), front=True)
	# flattened after a long fall
	for i in range(2):
		img = figure(hip=(10, 20), legs=(10, 170), arms=(0, 180), front=True)
		h = img.height
		flat = img.resize((img.width, int(h * (0.35 - 0.1 * i))), Image.LANCZOS)
		out = Image.new("RGBA", img.size, (0, 0, 0, 0))
		out.paste(flat, (0, h - flat.height), flat)
		f["splat%d" % i] = out
	return f


def boom(stage):
	img, d = canvas(20, 28)
	rng = random.Random(stage)
	r = (4, 7, 9)[stage]
	alpha = (255, 220, 150)[stage]
	for k in range(10):
		a = k / 10.0 * 2 * math.pi
		x, y = 10 + math.cos(a) * r * 0.6, 18 + math.sin(a) * r * 0.6
		rr = r * (0.35 + 0.2 * rng.random())
		d.ellipse([P(x - rr), P(y - rr), P(x + rr), P(y + rr)], fill=(255, 200, 80, alpha) if stage < 2 else (210, 210, 220, alpha))
	if stage < 2:
		d.ellipse([P(10 - r * 0.4), P(18 - r * 0.4), P(10 + r * 0.4), P(18 + r * 0.4)], fill=(255, 250, 220, alpha))
	return done(img, 20, 28)


def icon(skill):
	img, d = canvas(40, 40)
	d.rounded_rectangle([P(1), P(1), P(39), P(39)], radius=P(7), fill=(40, 46, 70), outline=(110, 120, 160), width=int(P(1)))
	if skill == "climber":
		d.rectangle([P(24), P(6), P(32), P(34)], fill=(140, 100, 70))
		line(d, (12, 30), (22, 22), 3, COAT)
		line(d, (22, 22), (24, 12), 2.4, SKIN)
		disc(d, 16, 14, 4, SKIN)
	elif skill == "floater":
		d.pieslice([P(6), P(6), P(34), P(30)], 180, 360, fill=(250, 210, 60), outline=OUTLINE, width=int(P(1)))
		d.line(pts([(20, 18), (20, 32)]), fill=OUTLINE, width=int(P(1.6)))
		d.arc([P(20), P(28), P(26), P(34)], 0, 180, fill=OUTLINE, width=int(P(1.6)))
	elif skill == "bomber":
		disc(d, 18, 24, 9, (40, 40, 48))
		d.line(pts([(23, 16), (28, 9)]), fill=(200, 170, 120), width=int(P(1.6)))
		disc(d, 29, 8, 2.5, (255, 160, 40), ow=0)
		d.ellipse([P(13), P(19), P(17), P(23)], fill=(110, 110, 130))
	elif skill == "blocker":
		disc(d, 20, 12, 5, SKIN)
		line(d, (20, 20), (20, 32), 5, COAT)
		line(d, (6, 20), (34, 20), 3, COAT_D)
	elif skill == "builder":
		for i in range(4):
			d.rectangle([P(6 + i * 7), P(30 - i * 5), P(16 + i * 7), P(34 - i * 5)], fill=(200, 160, 100), outline=OUTLINE)
	elif skill == "basher":
		d.rectangle([P(24), P(6), P(36), P(34)], fill=(130, 96, 66))
		disc(d, 16, 20, 6, SKIN)
		for k in range(3):
			d.line(pts([(26, 12 + k * 8), (30, 14 + k * 8)]), fill=(250, 220, 120), width=int(P(1.4)))
	elif skill == "miner":
		d.line(pts([(10, 32), (26, 12)]), fill=(140, 100, 60), width=int(P(2.4)))
		d.arc([P(16), P(4), P(36), P(22)], 200, 340, fill=(170, 180, 195), width=int(P(3)))
	elif skill == "digger":
		d.line(pts([(20, 4), (20, 24)]), fill=(140, 100, 60), width=int(P(2.4)))
		d.polygon(pts([(14, 22), (26, 22), (24, 34), (16, 34)]), fill=(170, 176, 190), outline=OUTLINE)
	return done(img, 40, 40)


def pointer(on):
	img, d = canvas(32, 32)
	col = (255, 230, 60) if not on else (120, 255, 120)
	if on:
		d.rectangle([P(4), P(4), P(28), P(28)], outline=col, width=int(P(1.6)))
	for a, b in (((16, 2), (16, 11)), ((16, 21), (16, 30)), ((2, 16), (11, 16)), ((21, 16), (30, 16))):
		d.line(pts([a, b]), fill=(0, 0, 0), width=int(P(3.2)))
		d.line(pts([a, b]), fill=col, width=int(P(1.6)))
	return done(img, 32, 32)


def panel():
	w, h = 520, 240
	img = Image.new("RGBA", (w * OUT, h * OUT), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([0, 0, w * OUT - 1, h * OUT - 1], radius=24 * OUT, fill=(14, 20, 40, 230), outline=(110, 170, 240), width=3 * OUT)
	return img


# ---- levels -----------------------------------------------------------------
THEMES = {
	"earth": dict(dirt=((120, 82, 48), (98, 64, 36)), top=(84, 160, 60), stone=(150, 120, 90)),
	"crystal": dict(dirt=((70, 96, 150), (52, 72, 120)), top=(150, 210, 240), stone=(110, 140, 200)),
	"lava": dict(dirt=((120, 60, 54), (92, 44, 40)), top=(230, 120, 40), stone=(160, 90, 70)),
}
C = we.CELL * OUT              # one cell in wqhd pixels


def level_picture(number):
	lv = we.LEVELS[number]
	th = THEMES[lv["theme"]]
	cells = we.shapes_terrain(lv["shapes"])
	W, H = we.COLS * C, we.ROWS * C
	img = RealImage.new("RGB", (W, H), (0, 0, 0))
	d = RealDraw.Draw(img)
	rng = random.Random(number)

	def kind(x, y):
		if x < 0 or x >= we.COLS or y < 0 or y >= we.ROWS:
			return we.AIR
		return cells[y * we.COLS + x]

	for y in range(we.ROWS):
		for x in range(we.COLS):
			k = cells[y * we.COLS + x]
			if k == we.AIR:
				continue
			x0, y0 = x * C, y * C
			if k == we.STEEL:
				base = (120, 126, 140)
				# plates of 6 x 6 cells with a light edge and rivets
				px, py = x % 6, y % 6
				col = base
				if px == 0 or py == 0:
					col = (160, 166, 180)
				elif px == 5 or py == 5:
					col = (80, 84, 96)
				d.rectangle([x0, y0, x0 + C - 1, y0 + C - 1], fill=col)
				if (px, py) in ((1, 1), (4, 1), (1, 4), (4, 4)):
					d.ellipse([x0 + 2, y0 + 2, x0 + C - 3, y0 + C - 3], fill=(200, 204, 214))
				continue
			col = th["dirt"][(x * 7 + y * 13 + rng.randint(0, 3)) % 2 if rng.random() < 0.5 else 0]
			d.rectangle([x0, y0, x0 + C - 1, y0 + C - 1], fill=col)
			if kind(x, y - 1) == we.AIR:
				d.rectangle([x0, y0, x0 + C - 1, y0 + C // 2], fill=th["top"])
	# stones in the dirt
	for i in range(400):
		x, y = rng.randrange(we.COLS), rng.randrange(we.ROWS)
		if kind(x, y) == we.DIRT and kind(x, y - 2) == we.DIRT and kind(x + 1, y) == we.DIRT:
			r = rng.uniform(2.0, 4.5)
			cx, cy = x * C + C / 2.0, y * C + C / 2.0
			d.ellipse([cx - r * OUT, cy - r * 0.7 * OUT, cx + r * OUT, cy + r * 0.7 * OUT], fill=th["stone"])
	# water
	for x0, y0, x1, y1 in lv["water"]:
		d.rectangle([x0 * C, y0 * C, x1 * C - 1, y1 * C - 1], fill=(30, 80, 170))
		for k in range(int((x1 - x0) * C / 24)):
			wx = x0 * C + k * 24
			d.arc([wx, y0 * C - 4, wx + 24, y0 * C + 8], 200, 340, fill=(140, 200, 255), width=OUT * 2)
	# the hatch they come out of
	ex, ey = lv["entrance"]
	hx, hy = ex * we.CELL, ey * we.CELL
	d.rectangle([(hx - 26) * OUT, (hy - 34) * OUT, (hx + 26) * OUT, (hy - 22) * OUT], fill=(120, 80, 46), outline=(60, 36, 20), width=OUT * 2)
	d.rectangle([(hx - 22) * OUT, (hy - 22) * OUT, (hx + 22) * OUT, (hy - 4) * OUT], fill=(30, 20, 14), outline=(120, 80, 46), width=OUT * 3)
	for k in (-12, 0, 12):
		d.line([((hx + k) * OUT, (hy - 22) * OUT), ((hx + k) * OUT, (hy - 4) * OUT)], fill=(80, 54, 30), width=OUT * 2)
	# the door home
	dx, dy = lv["exit"]
	bx, by = dx * we.CELL + we.CELL // 2, (dy + 1) * we.CELL
	d.polygon([((bx - 26) * OUT, (by - 40) * OUT), (bx * OUT, (by - 60) * OUT), ((bx + 26) * OUT, (by - 40) * OUT)], fill=(170, 50, 40), outline=(80, 20, 16))
	d.rectangle([(bx - 22) * OUT, (by - 40) * OUT, (bx + 22) * OUT, by * OUT - 1], fill=(220, 200, 160), outline=(100, 80, 60), width=OUT * 2)
	d.rounded_rectangle([(bx - 10) * OUT, (by - 30) * OUT, (bx + 10) * OUT, by * OUT - 1], radius=8 * OUT, fill=(255, 210, 100))
	d.rectangle([(bx - 20) * OUT, (by - 34) * OUT, (bx - 14) * OUT, (by - 26) * OUT], fill=(255, 230, 140))
	return img


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "wanderers")
	for name, img in poses().items():
		img.save(os.path.join(outdir, name + "_r.png"))
		ImageOps.mirror(img).save(os.path.join(outdir, name + "_l.png"))
	for s in range(3):
		boom(s).save(os.path.join(outdir, "boom%d.png" % s))
	for skill in we.SKILLS:
		icon(skill).save(os.path.join(outdir, "skill_%s.png" % skill))
	pointer(False).save(os.path.join(outdir, "pointer.png"))
	pointer(True).save(os.path.join(outdir, "pointer_on.png"))
	panel().save(os.path.join(outdir, "panel.png"))
	for n in range(len(we.LEVELS)):
		level_picture(n).save(os.path.join(outdir, "level%d.png" % n))
	print("little wanderers graphics written")


if __name__ == "__main__":
	main()
	vector.write()
