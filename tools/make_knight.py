#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Graveyard Knight graphics (needs Pillow): the knight, his
# enemies, weapons, items and a background picture for every room (drawn
# from the room data in src/E2games/knight_engine.py).  Original design.
# Usage: python3 tools/make_knight.py
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "src", "E2games")
sys.path.insert(0, PLUGIN)
import knight_engine as ke  # noqa: E402

OUT = 2                       # wqhd pictures are twice the 1280x720 size
SS = 3                        # drawn this much bigger, then made smaller
K = OUT * SS

OUTLINE = (26, 24, 34)
STEEL, STEEL_D, STEEL_L = (178, 188, 204), (110, 120, 140), (232, 238, 246)
PLUME = (214, 40, 46)
SKIN = (236, 192, 152)
TUNIC, TUNIC_D = (196, 52, 52), (130, 30, 34)
HOSE = (92, 70, 52)
BOOT = (70, 50, 38)


def canvas(w, h):
	img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
	return img, ImageDraw.Draw(img)


def done(img, w, h):
	return img.resize((w * OUT, h * OUT), Image.LANCZOS)


def P(v):
	return v * K


def pts(seq):
	return [(P(x), P(y)) for x, y in seq]


def limb(d, a, b, width, fill, outline=OUTLINE):
	"""A thick rounded line from a to b (in sprite units)."""
	for wdt, col in ((width + 2.2, outline), (width, fill)):
		d.line(pts([a, b]), fill=col, width=int(P(wdt)))
		for p in (a, b):
			r = wdt / 2.0
			d.ellipse([P(p[0] - r), P(p[1] - r), P(p[0] + r), P(p[1] + r)], fill=col)


def ellipse(d, cx, cy, rx, ry, fill, outline=OUTLINE, ow=1.1):
	d.ellipse([P(cx - rx - ow), P(cy - ry - ow), P(cx + rx + ow), P(cy + ry + ow)], fill=outline)
	d.ellipse([P(cx - rx), P(cy - ry), P(cx + rx), P(cy + ry)], fill=fill)


def poly(d, seq, fill, outline=OUTLINE):
	d.polygon(pts(seq), fill=fill, outline=outline)


def at(origin, length, degrees):
	a = math.radians(degrees)
	return (origin[0] + math.cos(a) * length, origin[1] + math.sin(a) * length)


# ---- the knight ------------------------------------------------------------
# angles in degrees, 90 = straight down, 0 = forward (right)
POSES = {
	"stand": dict(hip=(32, 50), lean=0, legs=((96, 92), (86, 90)), arms=((100, 80), (80, 60))),
	"walk0": dict(hip=(32, 50), lean=4, legs=((65, 100), (115, 100)), arms=((120, 95), (60, 40))),
	"walk1": dict(hip=(32, 49), lean=4, legs=((85, 110), (100, 75)), arms=((100, 80), (80, 60))),
	"walk2": dict(hip=(32, 50), lean=4, legs=((115, 100), (65, 100)), arms=((60, 40), (120, 95))),
	"walk3": dict(hip=(32, 49), lean=4, legs=((100, 75), (85, 110)), arms=((80, 60), (100, 80))),
	"jump": dict(hip=(32, 44), lean=-4, legs=((40, 120), (110, 70)), arms=((-60, -20), (140, 110))),
	"throw": dict(hip=(32, 50), lean=6, legs=((70, 95), (110, 95)), arms=((-10, -5), (130, 110))),
	"crouch": dict(hip=(30, 64), lean=10, legs=((10, 100), (40, 120)), arms=((70, 20), (80, 40))),
	"cthrow": dict(hip=(30, 64), lean=14, legs=((10, 100), (40, 120)), arms=((-5, 0), (100, 60))),
	"climb0": dict(hip=(32, 50), lean=0, legs=((80, 95), (110, 60)), arms=((-80, -100), (-100, -60)), back=True),
	"climb1": dict(hip=(32, 50), lean=0, legs=((110, 60), (80, 95)), arms=((-100, -60), (-80, -100)), back=True),
	"hurt": dict(hip=(32, 46), lean=-20, legs=((60, 110), (120, 80)), arms=((-120, -150), (-60, -30))),
}


def knight(pose, armor):
	img, d = canvas(64, 80)
	p = POSES[pose]
	hip = p["hip"]
	lean = p["lean"]
	torso = 22
	neck = at(hip, torso, -90 + lean)
	thigh, shin = 15, 15
	leg_col = STEEL if armor else HOSE
	arm_col = STEEL if armor else SKIN
	back_leg, front_leg = p["legs"][1], p["legs"][0]
	back_arm, front_arm = p["arms"][1], p["arms"][0]
	shoulder = at(hip, torso - 4, -90 + lean)

	def leg(angles, shade):
		knee = at(hip, thigh, angles[0])
		foot = at(knee, shin, angles[1])
		col = tuple(int(c * shade) for c in leg_col)
		limb(d, hip, knee, 8, col)
		limb(d, knee, foot, 7, col)
		boot = BOOT if not armor else tuple(int(c * shade) for c in STEEL_D)
		poly(d, [(foot[0] - 4, foot[1] - 3), (foot[0] + 7, foot[1] - 2), (foot[0] + 8, foot[1] + 2), (foot[0] - 4, foot[1] + 2)], boot)
		if armor:
			ellipse(d, knee[0], knee[1], 3.2, 3.2, tuple(int(c * shade) for c in STEEL_L), ow=0.8)

	def arm(angles, shade):
		elbow = at(shoulder, 12, angles[0])
		hand = at(elbow, 11, angles[1])
		col = tuple(int(c * shade) for c in arm_col)
		limb(d, shoulder, elbow, 7, col if armor else tuple(int(c * shade) for c in TUNIC))
		limb(d, elbow, hand, 6, col)
		ellipse(d, hand[0], hand[1], 3, 3, (90, 70, 60) if armor else SKIN, ow=0.8)
		return hand

	leg(back_leg, 0.75)
	arm(back_arm, 0.75)
	# the body
	body_col = STEEL if armor else TUNIC
	bx, by = hip
	nx, ny = neck
	poly(d, [(bx - 8, by + 3), (bx + 8, by + 3), (nx + 9, ny + 2), (nx - 8, ny + 2)], body_col)
	if armor:
		poly(d, [(bx - 7, by - 4), (bx + 7, by - 4), (bx + 8, by + 3), (bx - 8, by + 3)], STEEL_D)
		d.line(pts([(nx + 3, ny + 4), (bx + 4, by - 6)]), fill=STEEL_L, width=int(P(2)))
	else:
		d.rectangle([P(bx - 8), P(by - 5), P(bx + 8), P(by - 2)], fill=(80, 54, 30))
		poly(d, [(bx - 9, by + 3), (bx + 9, by + 3), (bx + 10, by + 8), (bx - 10, by + 8)], TUNIC_D)
	leg(front_leg, 1.0)
	# the head
	hx, hy = at(neck, 7, -90 + lean * 1.5)
	if armor:
		ellipse(d, hx, hy, 8.5, 9.0, STEEL)
		if not p.get("back"):
			d.rectangle([P(hx + 1), P(hy - 2), P(hx + 9), P(hy + 0.5)], fill=OUTLINE)
		d.rectangle([P(hx - 9), P(hy + 6), P(hx + 9), P(hy + 9)], fill=STEEL_D)
		plume = [(hx - 2, hy - 8), (hx - 6, hy - 16), (hx - 14, hy - 13), (hx - 16, hy - 5), (hx - 8, hy - 6)]
		poly(d, plume, PLUME)
	else:
		ellipse(d, hx, hy, 7.5, 8.0, SKIN)
		d.chord([P(hx - 8), P(hy - 9), P(hx + 8), P(hy + 4)], 180, 360, fill=(110, 66, 36))
		if not p.get("back"):
			d.ellipse([P(hx + 3), P(hy - 1), P(hx + 5), P(hy + 1)], fill=OUTLINE)
	arm(front_arm, 1.0)
	return done(img, 64, 80)


def knight_dead(armor):
	"""Lying on the ground: the standing knight turned over."""
	stand = knight("stand", armor)
	lying = stand.rotate(90, expand=True, resample=Image.BICUBIC)
	img = Image.new("RGBA", (64 * OUT, 80 * OUT), (0, 0, 0, 0))
	lying = lying.resize((int(lying.width * 0.8), int(lying.height * 0.8)), Image.LANCZOS)
	img.paste(lying, ((img.width - lying.width) // 2, img.height - lying.height + 6 * OUT), lying)
	return img


# ---- enemies --------------------------------------------------------------
ZOMBIE, ZOMBIE_D, RAGS = (126, 160, 112), (84, 112, 76), (98, 74, 120)


def zombie(frame):
	img, d = canvas(48, 76)
	hip = (24, 46)
	step = (frame % 2) * 14
	knee1, knee2 = at(hip, 14, 100 - step), at(hip, 14, 80 + step)
	limb(d, hip, knee2, 7, ZOMBIE_D)
	limb(d, knee2, at(knee2, 15, 95), 6, ZOMBIE_D)
	neck = (28, 26)
	poly(d, [(hip[0] - 8, hip[1] + 4), (hip[0] + 8, hip[1] + 4), (neck[0] + 8, neck[1]), (neck[0] - 7, neck[1] + 2)], RAGS)
	poly(d, [(hip[0] - 8, hip[1] + 4), (hip[0] - 3, hip[1] + 10), (hip[0] + 2, hip[1] + 5), (hip[0] + 6, hip[1] + 11), (hip[0] + 8, hip[1] + 4)], RAGS)
	limb(d, hip, knee1, 7, ZOMBIE)
	limb(d, knee1, at(knee1, 15, 85), 6, ZOMBIE)
	sh = (28, 30)
	limb(d, sh, at(sh, 18, 5 + step / 2), 5.5, ZOMBIE_D)
	ellipse(d, 34, 18, 7.5, 8.5, ZOMBIE)
	d.ellipse([P(36), P(14), P(40), P(18)], fill=(250, 230, 80))
	d.line(pts([(35, 23), (40, 23)]), fill=OUTLINE, width=int(P(1.2)))
	limb(d, (26, 31), at((26, 31), 19, 0 - step / 3), 5.5, ZOMBIE)
	return done(img, 48, 76)


def zombie_rise(stage):
	"""Coming up out of the ground: part of the zombie and a heap of earth."""
	full = zombie(0)
	img = Image.new("RGBA", full.size, (0, 0, 0, 0))
	show = (0.3, 0.6, 0.85)[stage]
	h = full.height
	cut = int(h * show)
	part = full.crop((0, 0, full.width, cut))
	img.paste(part, (0, h - cut), part)
	d = ImageDraw.Draw(img)
	s = OUT
	d.ellipse([2 * s, h - 12 * s, (48 - 2) * s, h + 8 * s], fill=(78, 58, 42), outline=OUTLINE, width=s)
	for k in range(5):
		x = (8 + k * 8) * s
		d.ellipse([x, h - 10 * s, x + 4 * s, h - 7 * s], fill=(110, 84, 60))
	return img


def bat(frame):
	img, d = canvas(52, 34)
	body = (60, 40, 74)
	up = frame == 0
	for side in (-1, 1):
		tip_y = 4 if up else 30
		wing = [(26, 16), (26 + side * 10, 8 if up else 22), (26 + side * 24, tip_y), (26 + side * 20, 18), (26 + side * 14, 14 if up else 24)]
		poly(d, wing, (88, 60, 108))
	ellipse(d, 26, 18, 7, 7, body)
	poly(d, [(21, 13), (22, 6), (25, 12)], body)
	poly(d, [(31, 13), (30, 6), (27, 12)], body)
	d.ellipse([P(27), P(15), P(30), P(18)], fill=(255, 70, 60))
	d.ellipse([P(31), P(15), P(33), P(18)], fill=(255, 70, 60))
	return done(img, 52, 34)


def ghost(frame):
	img, d = canvas(52, 56)
	col = (226, 236, 250)
	shape = [(10, 26)]
	for k in range(0, 33, 2):
		a = k / 32.0 * math.pi
		shape.append((26 - math.cos(a) * 16, 26 - math.sin(a) * 20))
	shape.append((42, 26))
	wave = 3 if frame else -3
	for k in range(9):
		x = 42 - k * 4
		shape.append((x, 50 + (wave if k % 2 else -wave)))
	shape.append((8, 48))
	ghost_img = Image.new("RGBA", img.size, (0, 0, 0, 0))
	gd = ImageDraw.Draw(ghost_img)
	gd.polygon(pts(shape), fill=col + (220,), outline=(120, 140, 170))
	img.alpha_composite(ghost_img)
	d.ellipse([P(28), P(16), P(34), P(25)], fill=OUTLINE)
	d.ellipse([P(36), P(16), P(41), P(25)], fill=OUTLINE)
	d.ellipse([P(31), P(30), P(38), P(37)], fill=(60, 60, 80))
	for k, (x, y) in enumerate(((6, 34), (46, 30))):
		limb(d, (x + (4 if k == 0 else -4), y - 2), (x, y + (2 if frame else -2)), 4, col, outline=(120, 140, 170))
	return done(img, 52, 56)


DEMON, DEMON_D = (200, 46, 40), (130, 24, 28)


def demon(frame, hit=False):
	img, d = canvas(124, 112)
	wing = (96, 30, 50)
	up = frame == 0
	for side in (-1, 1):
		base = (62 + side * 10, 46)
		tip = (62 + side * 58, 10 if up else 78)
		mid = (62 + side * 44, 30 if up else 60)
		poly(d, [base, (62 + side * 24, 18 if up else 52), tip, mid, (62 + side * 40, 48 if up else 66), (62 + side * 24, 60)], wing)
	# body, legs, arms
	limb(d, (54, 74), (48, 96), 9, DEMON_D)
	limb(d, (70, 74), (78, 96), 9, DEMON_D)
	ellipse(d, 62, 62, 17, 20, DEMON)
	ellipse(d, 64, 66, 9, 11, (232, 120, 90), ow=0)
	limb(d, (78, 54), (96, 66), 7, DEMON)
	limb(d, (46, 54), (30, 68), 7, DEMON_D)
	for cx in (96, 30):
		for k in range(3):
			d.line(pts([(cx, 66 + 2), (cx - 4 + k * 4, 74)]), fill=(240, 230, 200), width=int(P(1.5)))
	# head with horns
	ellipse(d, 66, 32, 14, 13, DEMON)
	poly(d, [(56, 24), (48, 6), (60, 20)], (240, 226, 190))
	poly(d, [(76, 24), (86, 6), (72, 20)], (240, 226, 190))
	d.ellipse([P(66), P(26), P(73), P(32)], fill=(255, 220, 40))
	d.ellipse([P(76), P(26), P(81), P(32)], fill=(255, 220, 40))
	d.line(pts([(66, 40), (72, 38), (78, 40)]), fill=OUTLINE, width=int(P(1.6)))
	# the tail
	d.line(pts([(50, 78), (36, 92), (28, 86)]), fill=DEMON_D, width=int(P(3)))
	poly(d, [(28, 86), (22, 80), (24, 90)], DEMON_D)
	out = done(img, 124, 112)
	if hit:
		white = Image.new("RGBA", out.size, (255, 255, 255, 0))
		mask = out.split()[3].point(lambda a: int(a * 0.7))
		white.putalpha(mask)
		out = Image.alpha_composite(out, white)
	return out


def pillar(glow):
	img, d = canvas(44, 76)
	stone, stone_d = (120, 116, 128), (80, 78, 92)
	poly(d, [(6, 76), (38, 76), (34, 70), (10, 70)], stone_d)
	poly(d, [(10, 70), (34, 70), (32, 26), (12, 26)], stone)
	for y in (40, 54):
		d.line(pts([(11, y), (33, y)]), fill=stone_d, width=int(P(1.2)))
	poly(d, [(6, 26), (38, 26), (36, 20), (8, 20)], stone_d)
	# the skull on top
	ellipse(d, 22, 12, 11, 10, (226, 220, 200))
	d.rectangle([P(15), P(17), P(29), P(24)], fill=(226, 220, 200), outline=OUTLINE)
	eye = (255, 160, 40) if glow else (40, 30, 40)
	d.ellipse([P(15), P(8), P(20), P(14)], fill=eye)
	d.ellipse([P(24), P(8), P(29), P(14)], fill=eye)
	d.rectangle([P(18), P(19), P(26), P(22)], fill=(255, 120, 30) if glow else OUTLINE)
	return done(img, 44, 76)


def fire(frame):
	img, d = canvas(24, 24)
	r = 10 if frame else 9
	for rr, col in ((r, (230, 70, 20)), (r * 0.7, (255, 160, 40)), (r * 0.35, (255, 240, 170))):
		d.ellipse([P(12 - rr), P(12 - rr), P(12 + rr), P(12 + rr)], fill=col)
	return done(img, 24, 24)


def lance():
	img, d = canvas(56, 10)
	d.rectangle([P(2), P(4), P(42), P(6.5)], fill=(150, 104, 60), outline=OUTLINE)
	poly(d, [(40, 1.5), (55, 5.2), (40, 9)], STEEL)
	poly(d, [(2, 3), (8, 5.2), (2, 7.5)], (200, 40, 40))
	return done(img, 56, 10)


def dagger():
	img, d = canvas(34, 10)
	d.rectangle([P(2), P(3.5), P(9), P(6.5)], fill=(110, 70, 40), outline=OUTLINE)
	d.rectangle([P(9), P(1), P(11), P(9)], fill=(220, 180, 60), outline=OUTLINE)
	poly(d, [(11, 2.5), (33, 5), (11, 7.5)], STEEL_L)
	return done(img, 34, 10)


def axe(frame):
	img, d = canvas(30, 30)
	d.line(pts([(6, 24), (22, 8)]), fill=(150, 104, 60), width=int(P(3)))
	poly(d, [(16, 6), (26, 2), (28, 14), (22, 12)], STEEL)
	img = done(img, 30, 30)
	return img.rotate(-90 * frame, resample=Image.BICUBIC)


def puff(stage):
	img, d = canvas(56, 56)
	rng = random.Random(stage)
	r = (10, 17, 24)[stage]
	alpha = (255, 210, 140)[stage]
	for k in range(9):
		a = k / 9.0 * 2 * math.pi
		x, y = 28 + math.cos(a) * r * 0.6, 28 + math.sin(a) * r * 0.6
		rr = r * (0.35 + 0.15 * rng.random())
		d.ellipse([P(x - rr), P(y - rr), P(x + rr), P(y + rr)], fill=(250, 230, 160, alpha) if stage == 0 else (220, 220, 230, alpha))
	if stage < 2:
		d.ellipse([P(28 - r * 0.4), P(28 - r * 0.4), P(28 + r * 0.4), P(28 + r * 0.4)], fill=(255, 250, 220, alpha))
	return done(img, 56, 56)


def item(kind):
	img, d = canvas(36, 36)
	d.ellipse([P(2), P(2), P(34), P(34)], fill=(40, 30, 60, 170))
	if kind == "lance":
		d.line(pts([(7, 29), (25, 11)]), fill=(150, 104, 60), width=int(P(3)))
		poly(d, [(23, 9), (31, 5), (27, 13)], STEEL)
	elif kind == "dagger":
		d.line(pts([(9, 27), (14, 22)]), fill=(110, 70, 40), width=int(P(3)))
		d.line(pts([(11, 19), (17, 25)]), fill=(220, 180, 60), width=int(P(2.5)))
		poly(d, [(14, 20), (29, 7), (17, 23)], STEEL_L)
	elif kind == "axe":
		d.line(pts([(9, 29), (23, 9)]), fill=(150, 104, 60), width=int(P(3)))
		poly(d, [(18, 7), (30, 4), (30, 18), (22, 13)], STEEL)
	elif kind == "armor":
		poly(d, [(9, 9), (27, 9), (29, 15), (26, 30), (10, 30), (7, 15)], STEEL)
		d.line(pts([(18, 11), (18, 28)]), fill=STEEL_D, width=int(P(1.5)))
		poly(d, [(9, 9), (14, 6), (22, 6), (27, 9), (18, 12)], STEEL_L)
	elif kind == "bag":
		ellipse(d, 18, 22, 10, 9, (176, 132, 70))
		poly(d, [(13, 13), (23, 13), (21, 9), (15, 9)], (176, 132, 70))
		d.line(pts([(13, 13), (23, 13)]), fill=(120, 80, 40), width=int(P(2)))
		ellipse(d, 18, 23, 4, 4, (255, 214, 60), ow=0.8)
	elif kind == "key":
		ellipse(d, 11, 18, 6, 6, (255, 210, 60))
		d.ellipse([P(9), P(16), P(13), P(20)], fill=(40, 30, 60))
		d.rectangle([P(16), P(16.5), P(31), P(19.5)], fill=(255, 210, 60), outline=OUTLINE)
		d.rectangle([P(25), P(19), P(28), P(25)], fill=(255, 210, 60), outline=OUTLINE)
	return done(img, 36, 36)


def life_icon():
	img, d = canvas(26, 24)
	ellipse(d, 13, 13, 9, 9, STEEL)
	d.rectangle([P(13), P(11), P(22), P(13.5)], fill=OUTLINE)
	poly(d, [(11, 5), (7, 0), (2, 3), (3, 9)], PLUME)
	return done(img, 26, 24)


def panel():
	w, h = 520, 240
	img = Image.new("RGBA", (w * OUT, h * OUT), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.rounded_rectangle([0, 0, w * OUT - 1, h * OUT - 1], radius=24 * OUT, fill=(14, 10, 26, 225), outline=(150, 120, 200), width=3 * OUT)
	return img


# ---- the rooms ---------------------------------------------------------------
THEMES = {
	"graveyard": dict(sky=((14, 18, 46), (60, 50, 96)), far=(32, 34, 62), near=(22, 24, 44), soil=(66, 52, 44), top=(70, 120, 60),
		edge=(40, 30, 26), ledge=(108, 104, 112), moon=True),
	"forest": dict(sky=((70, 30, 50), (220, 120, 70)), far=(80, 40, 60), near=(40, 24, 40), soil=(80, 56, 38), top=(92, 110, 40),
		edge=(50, 32, 22), ledge=(110, 76, 46), moon=False),
	"castle": dict(sky=((10, 10, 24), (40, 30, 60)), far=(46, 40, 64), near=(30, 26, 44), soil=(96, 92, 106), top=(130, 126, 140),
		edge=(50, 46, 60), ledge=(120, 116, 132), moon=True),
}
R = OUT * 2                    # rooms: drawn twice as big, then made smaller


def Q(v):
	return int(round(v * R))


def room_picture(level, number):
	data = ke.LEVELS[level]
	rm = data["rooms"][number]
	th = THEMES[data["theme"]]
	W, H = ke.FIELD_W, ke.FIELD_H
	rng = random.Random(level * 100 + number)
	img = Image.new("RGBA", (Q(W), Q(H)), (0, 0, 0, 255))
	d = ImageDraw.Draw(img)
	top, bottom = th["sky"]
	for y in range(Q(H)):
		t = y / float(Q(H))
		d.line([(0, y), (Q(W), y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
	if th["moon"]:
		mx, my = 120 + (number * 137) % 640, 90
		glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
		gd = ImageDraw.Draw(glow)
		gd.ellipse([Q(mx - 70), Q(my - 70), Q(mx + 70), Q(my + 70)], fill=(255, 250, 220, 40))
		glow = glow.filter(ImageFilter.GaussianBlur(Q(20)))
		img.alpha_composite(glow)
		d.ellipse([Q(mx - 34), Q(my - 34), Q(mx + 34), Q(my + 34)], fill=(244, 240, 214))
		d.ellipse([Q(mx - 14), Q(my - 10), Q(mx + 2), Q(my + 6)], fill=(224, 218, 190))
		for k in range(40):
			sx, sy = rng.uniform(0, W), rng.uniform(0, 260)
			d.ellipse([Q(sx), Q(sy), Q(sx + 1.6), Q(sy + 1.6)], fill=(230, 230, 255))
	else:
		sx = 200 + (number * 97) % 500
		d.ellipse([Q(sx - 60), Q(330), Q(sx + 60), Q(450)], fill=(250, 180, 90))
	# far scenery
	if data["theme"] == "castle":
		for k in range(6):
			x = k * 170 + rng.uniform(-20, 20)
			tw, th_ = rng.uniform(60, 90), rng.uniform(220, 330)
			d.rectangle([Q(x), Q(H - th_), Q(x + tw), Q(H)], fill=th["far"])
			for b in range(int(tw // 16)):
				d.rectangle([Q(x + b * 16), Q(H - th_ - 12), Q(x + b * 16 + 9), Q(H - th_)], fill=th["far"])
			for w in range(3):
				wy = H - th_ + 40 + w * 60
				d.rectangle([Q(x + tw / 2 - 5), Q(wy), Q(x + tw / 2 + 5), Q(wy + 18)], fill=(240, 190, 80))
	else:
		hills = [(x, 400 + 50 * math.sin(x / 130.0 + number) + 30 * math.sin(x / 47.0 + level)) for x in range(0, W + 20, 20)]
		d.polygon([(Q(x), Q(y)) for x, y in hills] + [(Q(W), Q(H)), (0, Q(H))], fill=th["far"])
		for k in range(7):
			x = rng.uniform(0, W)
			base = 470
			h = rng.uniform(90, 170)
			tree(d, x, base, h, th["near"], rng, dead=data["theme"] == "graveyard")
	# the ground
	for x0, x1, gtop in rm["ground"]:
		d.rectangle([Q(x0), Q(gtop), Q(x1), Q(H)], fill=th["soil"])
		if data["theme"] == "castle":
			for row, y in enumerate(range(int(gtop) + 14, H, 26)):
				d.line([(Q(x0), Q(y)), (Q(x1), Q(y))], fill=th["edge"], width=Q(2))
				off = 0 if row % 2 else 26
				for bx in range(int(x0) + off, int(x1), 52):
					d.line([(Q(bx), Q(y)), (Q(bx), Q(y + 26))], fill=th["edge"], width=Q(2))
		else:
			for k in range(int((x1 - x0) * (H - gtop) / 900)):
				sx, sy = rng.uniform(x0 + 4, x1 - 4), rng.uniform(gtop + 18, H)
				r = rng.uniform(2, 5)
				d.ellipse([Q(sx - r), Q(sy - r * 0.7), Q(sx + r), Q(sy + r * 0.7)], fill=th["edge"])
		d.rectangle([Q(x0), Q(gtop), Q(x1), Q(gtop + 12)], fill=th["top"])
		d.line([(Q(x0), Q(gtop + 12)), (Q(x1), Q(gtop + 12))], fill=th["edge"], width=Q(2))
		if data["theme"] != "castle":
			for gx in range(int(x0) + 3, int(x1) - 3, 7):
				gh = rng.uniform(3, 8)
				d.line([(Q(gx), Q(gtop + 2)), (Q(gx + rng.uniform(-2, 2)), Q(gtop - gh))], fill=th["top"], width=Q(2))
		d.line([(Q(x0), Q(gtop)), (Q(x0), Q(H))], fill=th["edge"], width=Q(3))
		d.line([(Q(x1), Q(gtop)), (Q(x1), Q(H))], fill=th["edge"], width=Q(3))
	# platforms
	for x0, x1, y in rm["platforms"]:
		if data["theme"] == "forest":
			d.rounded_rectangle([Q(x0), Q(y), Q(x1), Q(y + 16)], radius=Q(8), fill=th["ledge"], outline=th["edge"], width=Q(2))
			for k in range(int(x0) + 20, int(x1) - 10, 40):
				d.arc([Q(k), Q(y + 3), Q(k + 12), Q(y + 13)], 0, 360, fill=th["edge"], width=Q(1.5))
		else:
			d.rectangle([Q(x0), Q(y), Q(x1), Q(y + 18)], fill=th["ledge"], outline=th["edge"], width=Q(2))
			for bx in range(int(x0), int(x1), 30):
				d.line([(Q(bx), Q(y)), (Q(bx), Q(y + 18))], fill=th["edge"], width=Q(1.5))
			d.line([(Q(x0), Q(y + 3)), (Q(x1), Q(y + 3))], fill=tuple(min(255, c + 40) for c in th["ledge"]), width=Q(2))
	# ladders
	for lx, ltop, lbottom in rm["ladders"]:
		wood = (150, 110, 64)
		for side in (-12, 12):
			d.rectangle([Q(lx + side - 2), Q(ltop - 4), Q(lx + side + 2), Q(lbottom)], fill=wood, outline=(60, 40, 24))
		for y in range(int(ltop) + 10, int(lbottom), 18):
			d.rectangle([Q(lx - 12), Q(y), Q(lx + 12), Q(y + 4)], fill=wood, outline=(60, 40, 24))
	# graves
	for gx, gw, gh in rm["graves"]:
		gtop = ke.ground_at(rm, gx) or ke.GROUND
		stone, dark = (140, 140, 152), (84, 84, 98)
		x0, x1, y0 = gx - gw / 2.0, gx + gw / 2.0, gtop - gh
		if int(gx) % 3 == 0:
			# a cross
			d.rectangle([Q(gx - 6), Q(y0), Q(gx + 6), Q(gtop)], fill=stone, outline=dark, width=Q(2))
			d.rectangle([Q(x0), Q(y0 + 12), Q(x1), Q(y0 + 24)], fill=stone, outline=dark, width=Q(2))
		else:
			d.rounded_rectangle([Q(x0), Q(y0), Q(x1), Q(gtop + 2)], radius=Q(gw / 2.0), fill=stone, outline=dark, width=Q(2))
			d.line([(Q(gx - 8), Q(y0 + 18)), (Q(gx + 8), Q(y0 + 18))], fill=dark, width=Q(2))
			d.line([(Q(gx), Q(y0 + 11)), (Q(gx), Q(y0 + 30))], fill=dark, width=Q(2))
	return img.resize((W * OUT, H * OUT), Image.LANCZOS).convert("RGB")


def tree(d, x, base, h, col, rng, dead):
	d.polygon([(Q(x - 6), Q(base)), (Q(x + 6), Q(base)), (Q(x + 3), Q(base - h)), (Q(x - 3), Q(base - h))], fill=col)
	for k in range(5):
		by = base - h * (0.45 + 0.1 * k)
		side = 1 if k % 2 else -1
		length = h * (0.35 - 0.05 * k)
		ex, ey = x + side * length, by - length * 0.6
		d.line([(Q(x), Q(by)), (Q(ex), Q(ey))], fill=col, width=Q(max(2, 6 - k)))
		if dead:
			d.line([(Q(ex), Q(ey)), (Q(ex + side * 10), Q(ey - 12))], fill=col, width=Q(2))
		else:
			d.ellipse([Q(ex - 22), Q(ey - 16), Q(ex + 22), Q(ey + 14)], fill=col)
	if not dead:
		d.ellipse([Q(x - 34), Q(base - h - 30), Q(x + 34), Q(base - h + 26)], fill=col)


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "knight")
	os.makedirs(outdir, exist_ok=True)

	def save(img, name, mirror=True):
		img.save(os.path.join(outdir, name + "_r.png" if mirror else name + ".png"))
		if mirror:
			ImageOps.mirror(img).save(os.path.join(outdir, name + "_l.png"))

	for armor in (True, False):
		a = "a" if armor else "t"
		for pose in POSES:
			save(knight(pose, armor), "k%s_%s" % (a, pose))
		save(knight_dead(armor), "k%s_dead" % a)
	for f in range(2):
		save(zombie(f), "zombie_walk%d" % f)
		save(bat(f), "bat%d" % f)
		save(ghost(f), "ghost%d" % f)
		save(demon(f), "demon%d" % f)
		save(pillar(f == 1), "pillar%d" % f, mirror=False)
		save(fire(f), "fire%d" % f, mirror=False)
	save(demon(0, hit=True), "demonhit")
	for s in range(3):
		save(zombie_rise(s), "zombie_rise%d" % s)
		save(puff(s), "puff%d" % s, mirror=False)
	save(lance(), "lance")
	save(dagger(), "dagger")
	for f in range(4):
		save(axe(f), "axe%d" % f, mirror=False)
	for kind in ("dagger", "axe", "lance", "armor", "bag", "key"):
		save(item(kind), "item_" + kind, mirror=False)
	save(life_icon(), "life", mirror=False)
	save(panel(), "panel", mirror=False)
	for level, data in enumerate(ke.LEVELS):
		for number in range(len(data["rooms"])):
			room_picture(level, number).save(os.path.join(outdir, "room%d_%d.png" % (level, number)))
	print("graveyard knight graphics written")


if __name__ == "__main__":
	main()
