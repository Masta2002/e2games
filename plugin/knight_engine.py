# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Graveyard Knight: a knight in armour fights his way through a
# graveyard, a haunted forest and a castle.  Original rules, levels and
# characters.  Pure Python, no Enigma2 imports.
#
# The playfield shows one room at a time; walking out at the right edge
# goes to the next room.  The knight throws lances (or daggers, or axes),
# jumps and climbs ladders.  A hit takes his armour; a second hit, or a fall
# into a pit, costs a life.  The last room of each level has a demon guarding
# the key to the next one.
import math
import random

FIELD_W, FIELD_H = 900, 640
GROUND = 560

KNIGHT_W, KNIGHT_H, CROUCH_H = 28, 62, 40
GRAVITY = 1900.0
JUMP_V = 720.0
JUMP_VX = 175.0
WALK = 150.0
CLIMB = 115.0
THROW_TIME = 0.2
HURT_TIME = 1.6               # no new hit for this long after losing the armour
DIE_TIME = 1.8
CLEAR_TIME = 3.0
BANNER_TIME = 2.2
LIVES = 3
EXTRA_LIFE = 5000             # a new life every this many points
ARMOUR_EVERY = 1000           # every this many points the next enemy leaves armour
MAX_ENEMIES = 6
STEP = 1.0 / 120             # physics step

# weapon: speed, how many may fly at once, cool-down, size
WEAPONS = {
	"lance": (520.0, 2, 0.30, (56, 10)),
	"dagger": (720.0, 3, 0.18, (34, 10)),
	"axe": (330.0, 2, 0.40, (30, 30)),
}

# the size of every picture on the playfield (the screen resizes widgets)
SIZES = {}
for _d in "rl":
	for _a in "at":                       # in armour / in his tunic
		for _f in ("stand", "walk0", "walk1", "walk2", "walk3", "jump", "throw", "crouch", "cthrow", "climb0", "climb1", "hurt", "dead"):
			SIZES["k%s_%s_%s" % (_a, _f, _d)] = (64, 80)
	for _f in ("rise0", "rise1", "rise2", "walk0", "walk1"):
		SIZES["zombie_%s_%s" % (_f, _d)] = (48, 76)
	for _f in ("0", "1"):
		SIZES["bat%s_%s" % (_f, _d)] = (52, 34)
		SIZES["ghost%s_%s" % (_f, _d)] = (52, 56)
		SIZES["demon%s_%s" % (_f, _d)] = (124, 112)
	SIZES["demonhit_%s" % _d] = (124, 112)
	SIZES["lance_%s" % _d] = (56, 10)
	SIZES["dagger_%s" % _d] = (34, 10)
for _f in range(4):
	SIZES["axe%d" % _f] = (30, 30)
for _f in ("0", "1"):
	SIZES["pillar%s" % _f] = (44, 76)
	SIZES["fire%s" % _f] = (24, 24)
for _f in range(3):
	SIZES["puff%d" % _f] = (56, 56)
for _n in ("item_dagger", "item_axe", "item_lance", "item_armor", "item_bag", "item_key"):
	SIZES[_n] = (36, 36)


def room(ground=((0, 900, GROUND),), platforms=(), ladders=(), graves=(), pillars=(), zombies=0.0, bats=0.0, ghosts=0.0, boss=False):
	"""A room: ground (x0, x1, top), one-way platforms (x0, x1, y), ladders
	(x, top, bottom), graves (x, width, height) standing on the ground,
	fire pillars (x) on the ground, and how often enemies come (seconds,
	0 = never)."""
	return {"ground": ground, "platforms": platforms, "ladders": ladders, "graves": graves, "pillars": pillars,
		"zombies": zombies, "bats": bats, "ghosts": ghosts, "boss": boss}


G = GROUND
LEVELS = [
	{"theme": "graveyard", "boss_hp": 8, "rooms": [
		room(graves=((300, 40, 52), (640, 44, 60)), zombies=3.2),
		room(ground=((0, 380, G), (480, 900, G)), platforms=((560, 760, 420),), ladders=((600, 420, G),), graves=((180, 40, 52), (840, 40, 52)), zombies=2.8),
		room(ground=((0, 300, G), (300, 600, G - 70), (600, 900, G)), graves=((140, 40, 52), (720, 44, 58)), pillars=(450,), zombies=2.8),
		room(ground=((0, 250, G), (350, 560, G), (660, 900, G)), platforms=((240, 360, 450), (550, 670, 450)), graves=((440, 40, 52),), zombies=3.0, bats=5.0),
		room(platforms=((130, 330, 430), (470, 650, 330), (720, 880, 430)), ladders=((240, 430, G), (800, 430, G)), graves=((400, 40, 52),), zombies=3.0, ghosts=6.0),
		room(graves=((840, 40, 52),), boss=True),
	]},
	{"theme": "forest", "boss_hp": 10, "rooms": [
		room(graves=((420, 40, 52),), zombies=3.0, bats=4.0),
		room(ground=((0, 300, G), (300, 620, G - 60), (720, 900, G)), platforms=((610, 730, 440),), pillars=(460,), bats=3.5),
		room(ground=((0, 220, G), (330, 560, G), (680, 900, G)), platforms=((210, 340, 470), (560, 690, 400), (380, 520, 330)), ladders=((450, 330, G),), bats=4.0, ghosts=6.0),
		room(platforms=((100, 280, 440), (380, 560, 340), (650, 850, 440)), ladders=((190, 440, G), (750, 440, G)), graves=((330, 40, 52), (600, 44, 58)), pillars=(470,), zombies=3.0),
		room(ground=((0, 180, G), (300, 420, G - 50), (520, 660, G - 90), (780, 900, G)), platforms=((170, 310, 470), (650, 790, 420)), bats=3.0, ghosts=5.0),
		room(boss=True),
	]},
	{"theme": "castle", "boss_hp": 14, "rooms": [
		room(platforms=((200, 420, 420),), ladders=((300, 420, G),), pillars=(560, 760), ghosts=5.0),
		room(ground=((0, 260, G), (380, 520, G), (640, 900, G)), platforms=((250, 390, 450), (510, 650, 450), (300, 600, 320)), ladders=((450, 320, G),), pillars=(780,), bats=3.0, ghosts=5.0),
		room(ground=((0, 300, G), (300, 600, G - 80), (600, 900, G - 160)), platforms=((60, 240, 400),), ladders=((150, 400, G),), pillars=(200, 470), ghosts=4.5),
		room(ground=((0, 900, G - 160),), platforms=((120, 360, 260), (540, 780, 260)), ladders=((240, 260, G - 160), (660, 260, G - 160)), pillars=(450,), zombies=3.0, bats=3.5),
		room(ground=((0, 160, G - 160), (280, 400, G), (520, 640, G), (760, 900, G)), platforms=((150, 290, 420), (390, 530, 420), (630, 770, 420)), bats=2.8, ghosts=4.0),
		room(boss=True),
	]},
]
CHECKPOINT = 3                # after reaching this room you start from it


def ground_at(rm, x):
	for x0, x1, top in rm["ground"]:
		if x0 <= x < x1:
			return top
	return None


def solids(rm):
	"""Rectangles that block from every side: ground and graves."""
	out = [(x0, top, x1, FIELD_H + 200) for x0, x1, top in rm["ground"]]
	for x, w, h in rm["graves"]:
		top = ground_at(rm, x) or GROUND
		out.append((x - w / 2.0, top - h, x + w / 2.0, top))
	return out


class Shot(object):
	"""A thrown weapon or a fireball."""
	__slots__ = ("kind", "x", "y", "vx", "vy", "life", "spin", "id")

	def __init__(self, kind, x, y, vx, vy, ident):
		self.kind, self.x, self.y, self.vx, self.vy = kind, x, y, vx, vy
		self.life = 0.0
		self.spin = 0.0
		self.id = ident

	def size(self):
		return WEAPONS[self.kind][3] if self.kind in WEAPONS else (18, 18)

	def picture(self):
		if self.kind == "axe":
			return "axe%d" % (int(self.spin * 12) % 4)
		if self.kind == "fire":
			return "fire%d" % (int(self.life * 10) % 2)
		return "%s_%s" % (self.kind, "r" if self.vx > 0 else "l")


class Enemy(object):
	__slots__ = ("kind", "x", "y", "vx", "vy", "hp", "t", "state", "base", "id", "face", "cool", "hit")

	def __init__(self, kind, x, y, ident, hp=1):
		self.kind, self.x, self.y, self.id, self.hp = kind, x, y, ident, hp
		self.vx = self.vy = 0.0
		self.t = 0.0
		self.state = "go"
		self.base = y
		self.face = "l"
		self.cool = 2.0
		self.hit = 0.0

	def box(self):
		"""Hit box (x0, y0, x1, y1); x is the middle, y the bottom."""
		w, h = {"zombie": (30, 62), "bat": (38, 22), "ghost": (36, 44), "pillar": (34, 70), "demon": (80, 80)}[self.kind]
		if self.kind == "zombie" and self.state == "rise":
			h = h * min(1.0, self.t / 0.9)
		if self.kind in ("bat", "ghost", "demon"):
			return (self.x - w / 2.0, self.y - h / 2.0, self.x + w / 2.0, self.y + h / 2.0)
		return (self.x - w / 2.0, self.y - h, self.x + w / 2.0, self.y)

	def hittable(self):
		return not (self.kind == "zombie" and self.state == "rise" and self.t < 0.45)

	def picture(self):
		if self.kind == "zombie":
			if self.state == "rise":
				return "zombie_rise%d_%s" % (min(2, int(self.t / 0.3)), self.face)
			if self.state == "sink":
				return "zombie_rise%d_%s" % (max(0, 2 - int(self.t / 0.3)), self.face)
			return "zombie_walk%d_%s" % (int(self.t * 4) % 2, self.face)
		if self.kind == "pillar":
			return "pillar%d" % (1 if self.cool < 0.5 else 0)
		if self.kind == "demon":
			if self.hit > 0:
				return "demonhit_%s" % self.face
			return "demon%d_%s" % (int(self.t * 6) % 2, self.face)
		return "%s%d_%s" % (self.kind, int(self.t * 6) % 2, self.face)

	def draw_pos(self):
		"""Top-left corner of the picture."""
		w, h = SIZES[self.picture()]
		if self.kind in ("bat", "ghost", "demon"):
			return self.x - w / 2.0, self.y - h / 2.0
		return self.x - w / 2.0, self.y - h


class Item(object):
	__slots__ = ("kind", "x", "y", "vy", "life", "id")

	def __init__(self, kind, x, y, ident):
		self.kind, self.x, self.y, self.id = kind, x, y, ident
		self.vy = -200.0
		self.life = 9.0 if kind != "key" else 1e9


class Puff(object):
	__slots__ = ("x", "y", "t", "id")

	def __init__(self, x, y, ident):
		self.x, self.y, self.t, self.id = x, y, 0.0, ident


def overlap(a, b):
	return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Game(object):
	TITLE, PLAY, DYING, CLEARED, OVER, WON = "title", "play", "dying", "cleared", "over", "won"

	def __init__(self, highscore=0, reached=0, rng=None):
		self.rng = rng or random.Random()
		self.highscore = highscore
		self.reached = max(0, min(len(LEVELS) - 1, reached))   # the highest level reached
		self.new_highscore = False
		self.next_id = 1
		self.to_title()

	def to_title(self):
		self.state = self.TITLE
		self.score = 0
		self.lives = LIVES
		self.start_level = self.reached
		self.level = self.start_level
		self.extra_at = EXTRA_LIFE
		self.armour_at = ARMOUR_EVERY
		self.armour_due = False
		self.weapon = "lance"
		self.checkpoint = 0
		self.armor = True
		self.start_room(0, 60)

	def choose_level(self, step):
		"""On the title: the level to start from (any level reached so far)."""
		if self.state == self.TITLE:
			self.start_level = (self.start_level + step) % (self.reached + 1)
			self.level = self.start_level
			self.start_room(0, 60)

	def new_game(self):
		self.score = 0
		self.lives = LIVES
		self.new_highscore = False
		self.extra_at = EXTRA_LIFE
		self.armour_at = ARMOUR_EVERY
		self.armour_due = False
		self.weapon = "lance"
		self.level = self.start_level
		self.checkpoint = 0
		self.armor = True
		self.state = self.PLAY
		self.start_room(0, 60)
		self.banner = BANNER_TIME

	def ident(self):
		self.next_id += 1
		return self.next_id

	# ---- rooms -------------------------------------------------------------
	def rooms(self):
		return LEVELS[self.level]["rooms"]

	def room(self):
		return self.rooms()[self.room_no]

	def start_room(self, number, x, y=None):
		self.room_no = number
		rm = self.room()
		self.solid = solids(rm)
		self.x = float(x)
		self.y = float(y if y is not None else (ground_at(rm, x) or GROUND))
		self.vx = self.vy = 0.0
		self.on_ground = True
		self.climbing = False
		self.crouch = False
		self.throwing = 0.0
		self.cool = 0.0
		self.hurt = 0.0
		self.timer = 0.0
		self.walk_t = 0.0
		self.clock = 0.0
		self.face = "r"
		self.shots = []
		self.fires = []
		self.items = []
		self.puffs = []
		self.enemies = []
		self.spawn = {"zombies": 1.5, "bats": 2.0, "ghosts": 3.0}
		self.controls = (0, False, False)
		self.banner = 0.0
		for px in rm["pillars"]:
			top = ground_at(rm, px) or GROUND
			e = Enemy("pillar", px, top, self.ident(), hp=3)
			e.cool = 1.5 + self.rng.random()
			self.enemies.append(e)
		self.boss = None
		if rm["boss"]:
			hp = LEVELS[self.level]["boss_hp"]
			self.boss = Enemy("demon", 760.0, 200.0, self.ident(), hp=hp)
			self.boss.state = "hover"
			self.boss.cool = 2.0
			self.enemies.append(self.boss)
			self.boss_hp = hp

	def theme(self):
		return LEVELS[self.level]["theme"]

	def background(self):
		return "room%d_%d" % (self.level, self.room_no)

	# ---- controls ------------------------------------------------------------
	def set_controls(self, walk, up, down):
		"""walk: -1, 0 or 1; up / down held."""
		self.controls = (walk, up, down)

	def ladder_near(self, below=False):
		for lx, top, bottom in self.room()["ladders"]:
			if abs(self.x - lx) < 18:
				if below and abs(self.y - top) < 6:
					return (lx, top, bottom)
				if not below and top < self.y <= bottom + 2:
					return (lx, top, bottom)
		return None

	def jump(self, direction=None):
		"""Jump; direction -1 / 0 / 1, or None for the way you walk."""
		if self.state != self.PLAY or self.throwing > 0:
			return False
		if self.climbing:
			return False
		if not self.on_ground:
			return False
		if direction is None:
			direction = self.controls[0]
		self.vy = -JUMP_V
		self.vx = JUMP_VX * direction
		if direction:
			self.face = "r" if direction > 0 else "l"
		self.on_ground = False
		self.crouch = False
		return True

	def climb(self):
		"""UP: take hold of a ladder (returns False when there is none)."""
		if self.state != self.PLAY or not self.on_ground or self.climbing:
			return False
		ladder = self.ladder_near()
		if ladder is None:
			return False
		self.climbing = True
		self.x = float(ladder[0])
		return True

	def throw(self):
		if self.state != self.PLAY or self.climbing or self.cool > 0:
			return False
		speed, most, cool, size = WEAPONS[self.weapon]
		if sum(1 for s in self.shots if s.kind == self.weapon) >= most:
			return False
		d = 1 if self.face == "r" else -1
		y = self.y - (24 if self.crouch else 44)
		vy = -420.0 if self.weapon == "axe" else 0.0
		self.shots.append(Shot(self.weapon, self.x + d * 20, y, speed * d, vy, self.ident()))
		self.cool = cool
		self.throwing = THROW_TIME
		if self.on_ground:
			self.vx = 0.0
		return True

	# ---- main loop ------------------------------------------------------------
	def update(self, dt):
		self.banner = max(0.0, self.banner - dt)
		if self.state == self.TITLE or self.state in (self.OVER, self.WON):
			self.clock += dt
			return
		steps = max(1, int(math.ceil(dt / STEP)))
		h = dt / steps
		for i in range(steps):
			self.step(h)
			if self.state not in (self.PLAY, self.DYING, self.CLEARED):
				break

	def step(self, dt):
		self.clock += dt
		for p in self.puffs:
			p.t += dt
		self.puffs = [p for p in self.puffs if p.t < 0.36]
		if self.state == self.DYING:
			self.timer -= dt
			if self.timer <= 0:
				self.lost_life()
			return
		if self.state == self.CLEARED:
			self.timer -= dt
			if self.timer <= 0:
				self.next_level()
			return
		self.move_knight(dt)
		if self.state != self.PLAY:
			return
		self.move_shots(dt)
		self.move_enemies(dt)
		self.move_items(dt)
		self.spawn_enemies(dt)
		self.check_hits()

	def game_ended(self):
		if self.score > self.highscore:
			self.highscore = self.score
			self.new_highscore = True

	def lost_life(self):
		self.lives -= 1
		if self.lives <= 0:
			self.state = self.OVER
			self.game_ended()
			return
		self.armor = True
		self.state = self.PLAY
		self.start_room(self.checkpoint, 60)
		self.banner = BANNER_TIME

	def next_level(self):
		if self.level + 1 >= len(LEVELS):
			self.state = self.WON
			self.game_ended()
			return
		self.level += 1
		self.reached = max(self.reached, self.level)
		self.checkpoint = 0
		self.state = self.PLAY
		self.armor = True
		self.start_room(0, 60)
		self.banner = BANNER_TIME

	def add_score(self, points):
		self.score += points
		while self.score >= self.extra_at:
			self.lives += 1
			self.extra_at += EXTRA_LIFE
		while self.score >= self.armour_at:
			self.armour_due = True
			self.armour_at += ARMOUR_EVERY

	# ---- the knight --------------------------------------------------------------
	def height(self):
		return CROUCH_H if self.crouch else KNIGHT_H

	def box(self):
		return (self.x - KNIGHT_W / 2.0, self.y - self.height(), self.x + KNIGHT_W / 2.0, self.y)

	def move_knight(self, dt):
		walk, up, down = self.controls
		self.cool = max(0.0, self.cool - dt)
		self.throwing = max(0.0, self.throwing - dt)
		self.hurt = max(0.0, self.hurt - dt)
		rm = self.room()
		if self.climbing:
			ladder = None
			for lx, top, bottom in rm["ladders"]:
				if lx == self.x and top - 2 <= self.y <= bottom + 2:
					ladder = (lx, top, bottom)
			if ladder is None:
				self.climbing = False
			else:
				dy = (-CLIMB if up else 0.0) + (CLIMB if down else 0.0)
				self.y += dy * dt
				if dy:
					self.walk_t += dt
				if self.y <= ladder[1]:
					self.y = float(ladder[1])
					self.climbing = False
					self.on_ground = True
				elif self.y >= ladder[2]:
					self.y = float(ladder[2])
					self.climbing = False
					self.on_ground = True
				return
		if self.on_ground:
			if down and self.ladder_near(below=True) is not None and not self.throwing:
				ladder = self.ladder_near(below=True)
				self.climbing = True
				self.x = float(ladder[0])
				self.y += 3
				return
			self.crouch = bool(down) and not walk
			if self.throwing or self.crouch or self.hurt > HURT_TIME - 0.4:
				self.vx = 0.0 if self.hurt <= HURT_TIME - 0.4 else self.vx
			else:
				self.vx = WALK * walk
				if walk:
					self.face = "r" if walk > 0 else "l"
					self.walk_t += dt
		else:
			self.crouch = False
			self.vy += GRAVITY * dt
		# move across, then up or down, against the solid blocks
		old_x, old_y = self.x, self.y
		self.x += self.vx * dt
		box = self.box()
		for s in self.solid:
			if overlap(box, s) and old_y > s[1] + 0.5:
				self.x = s[0] - KNIGHT_W / 2.0 - 0.01 if self.vx > 0 or old_x < s[0] else s[2] + KNIGHT_W / 2.0 + 0.01
				box = self.box()
		self.y += self.vy * dt
		landed = False
		if self.vy >= 0:
			for s in self.solid:
				if s[0] < self.x + KNIGHT_W / 2.0 and self.x - KNIGHT_W / 2.0 < s[2] and old_y <= s[1] + 0.5 <= self.y + 0.5:
					self.y = float(s[1])
					landed = True
			for x0, x1, top in rm["platforms"]:
				if x0 <= self.x <= x1 and old_y <= top + 0.5 <= self.y + 0.5:
					self.y = float(top)
					landed = True
		else:
			box = self.box()
			for s in self.solid:
				if overlap(box, s) and old_y - self.height() >= s[3] - 0.5:
					self.y = s[3] + self.height()
					self.vy = 0.0
		if landed:
			if not self.on_ground:
				self.vx = 0.0
			self.vy = 0.0
			self.on_ground = True
		elif self.on_ground:
			# walked off an edge?
			support = any(s[0] < self.x + KNIGHT_W / 2.0 - 4 and self.x - KNIGHT_W / 2.0 + 4 < s[2] and abs(s[1] - self.y) < 1 for s in self.solid)
			support = support or any(x0 <= self.x <= x1 and abs(top - self.y) < 1 for x0, x1, top in rm["platforms"])
			if not support:
				self.on_ground = False
				self.vy = 0.0
		# the room's edges
		if self.x < KNIGHT_W / 2.0:
			if self.room_no > 0 and not rm["boss"]:
				self.change_room(self.room_no - 1, FIELD_W - 20)
				return
			self.x = KNIGHT_W / 2.0
		if self.x > FIELD_W - KNIGHT_W / 2.0:
			if not rm["boss"] and self.room_no + 1 < len(self.rooms()):
				self.change_room(self.room_no + 1, 20)
				return
			self.x = FIELD_W - KNIGHT_W / 2.0
		if self.y > FIELD_H + 60:
			self.die()

	def change_room(self, number, x):
		keep = (self.vx, self.vy, self.on_ground, self.face, self.y, self.climbing)
		self.start_room(number, x, keep[4])
		self.vx, self.vy, self.on_ground, self.face = keep[0], keep[1], keep[2], keep[3]
		if number >= CHECKPOINT:
			self.checkpoint = max(self.checkpoint, CHECKPOINT)

	def die(self):
		self.state = self.DYING
		self.timer = DIE_TIME
		self.vx = 0.0
		self.climbing = False

	def knight_hit(self, from_x):
		if self.hurt > 0 or self.state != self.PLAY:
			return
		if self.armor:
			self.armor = False
			self.hurt = HURT_TIME
			self.puffs.append(Puff(self.x, self.y - 36, self.ident()))
			if not self.climbing:
				self.vx = 160.0 if self.x >= from_x else -160.0
				self.vy = -380.0
				self.on_ground = False
		else:
			self.die()

	def knight_picture(self):
		a = "a" if self.armor else "t"
		d = self.face
		if self.state == self.DYING:
			return "k%s_dead_%s" % (a, d)
		if self.climbing:
			return "k%s_climb%d_%s" % (a, int(self.walk_t * 6) % 2, d)
		if self.hurt > HURT_TIME - 0.4 and not self.on_ground:
			return "k%s_hurt_%s" % (a, d)
		if not self.on_ground:
			return "k%s_%s_%s" % (a, "throw" if self.throwing else "jump", d)
		if self.crouch:
			return "k%s_%s_%s" % (a, "cthrow" if self.throwing else "crouch", d)
		if self.throwing:
			return "k%s_throw_%s" % (a, d)
		if self.vx:
			return "k%s_walk%d_%s" % (a, int(self.walk_t * 8) % 4, d)
		return "k%s_stand_%s" % (a, d)

	def knight_visible(self):
		# blinks while it can not be hit
		if self.state == self.DYING:
			return True
		return not (0 < self.hurt < HURT_TIME - 0.4 and int(self.hurt * 12) % 2)

	def knight_pos(self):
		w, h = SIZES[self.knight_picture()]
		return self.x - w / 2.0, self.y - h + 2

	# ---- weapons and enemies ---------------------------------------------------
	def blocked(self, x, y):
		return any(s[0] <= x <= s[2] and s[1] <= y <= s[3] for s in self.solid)

	def move_shots(self, dt):
		keep = []
		for s in self.shots:
			s.life += dt
			s.spin += dt
			if s.kind == "axe":
				s.vy += GRAVITY * 0.55 * dt
			s.x += s.vx * dt
			s.y += s.vy * dt
			if -40 < s.x < FIELD_W + 40 and s.y < FIELD_H and not self.blocked(s.x, s.y):
				keep.append(s)
			elif self.blocked(s.x, s.y):
				self.puffs.append(Puff(s.x, s.y, self.ident()))
		self.shots = keep
		keep = []
		for f in self.fires:
			f.life += dt
			f.x += f.vx * dt
			f.y += f.vy * dt
			if -30 < f.x < FIELD_W + 30 and -30 < f.y < FIELD_H + 30 and f.life < 6:
				keep.append(f)
		self.fires = keep

	def spawn_enemies(self, dt):
		rm = self.room()
		if sum(1 for e in self.enemies if e.kind != "pillar") >= MAX_ENEMIES or rm["boss"]:
			return
		for kind in ("zombies", "bats", "ghosts"):
			rate = rm[kind]
			if not rate:
				continue
			self.spawn[kind] -= dt
			if self.spawn[kind] > 0:
				continue
			self.spawn[kind] = rate * (0.7 + 0.6 * self.rng.random())
			if kind == "zombies":
				for k in range(6):
					x = self.x + self.rng.choice((-1, 1)) * self.rng.uniform(110, 320)
					top = ground_at(rm, x)
					if 30 < x < FIELD_W - 30 and top is not None and not any(abs(x - gx) < gw for gx, gw, gh in rm["graves"]):
						e = Enemy("zombie", x, top, self.ident())
						e.state = "rise"
						e.face = "r" if self.x > x else "l"
						self.enemies.append(e)
						break
			elif kind == "bats":
				side = self.rng.choice((-1, 1)) if self.x > 200 and self.x < FIELD_W - 200 else (1 if self.x < FIELD_W / 2 else -1)
				x = -20.0 if side < 0 else FIELD_W + 20.0
				y = max(80.0, min(self.y - 40 + self.rng.uniform(-70, 40), FIELD_H - 120))
				e = Enemy("bat", x, y, self.ident())
				e.vx = 150.0 if side < 0 else -150.0
				e.face = "r" if e.vx > 0 else "l"
				self.enemies.append(e)
			else:
				x = self.rng.choice((-30.0, FIELD_W + 30.0))
				e = Enemy("ghost", x, self.rng.uniform(80, 300), self.ident(), hp=2)
				self.enemies.append(e)

	def move_enemies(self, dt):
		rm = self.room()
		keep = []
		for e in self.enemies:
			e.t += dt
			e.hit = max(0.0, e.hit - dt)
			gone = False
			if e.kind == "zombie":
				if e.state == "rise":
					if e.t >= 0.9:
						e.state, e.t = "walk", 0.0
						e.vx = (55.0 + 15 * self.rng.random()) * (1 if e.face == "r" else -1)
				elif e.state == "walk":
					nx = e.x + e.vx * dt
					top = ground_at(rm, nx + (14 if e.vx > 0 else -14))
					if top is None or abs(top - e.y) > 1 or self.blocked(nx + (16 if e.vx > 0 else -16), e.y - 20):
						e.vx = -e.vx
						e.face = "r" if e.vx > 0 else "l"
					else:
						e.x = nx
					if e.t > 7.0:
						e.state, e.t = "sink", 0.0
				else:
					gone = e.t > 0.9
				gone = gone or e.x < -40 or e.x > FIELD_W + 40
			elif e.kind == "bat":
				e.x += e.vx * dt
				e.y = e.base + 36 * math.sin(e.t * 4.0)
				gone = e.x < -60 or e.x > FIELD_W + 60
			elif e.kind == "ghost":
				tx, ty = self.x, self.y - 40
				dx, dy = tx - e.x, ty - e.y
				d = math.hypot(dx, dy) or 1.0
				speed = 75.0
				e.vx += (dx / d * speed - e.vx) * min(1.0, dt * 1.5)
				e.vy += (dy / d * speed - e.vy) * min(1.0, dt * 1.5)
				e.x += e.vx * dt
				e.y += e.vy * dt + math.sin(e.t * 3) * 0.4
				e.face = "r" if e.vx > 0 else "l"
				gone = e.t > 14.0
			elif e.kind == "pillar":
				e.cool -= dt
				if e.cool <= 0:
					e.cool = 2.6 + self.rng.random()
					self.fire_at(e.x, e.y - 62, 190.0)
			elif e.kind == "demon":
				self.move_demon(e, dt)
			if not gone:
				keep.append(e)
		self.enemies = keep

	def fire_at(self, x, y, speed):
		dx, dy = self.x - x, (self.y - 36) - y
		d = math.hypot(dx, dy) or 1.0
		self.fires.append(Shot("fire", x, y, dx / d * speed, dy / d * speed, self.ident()))

	def move_demon(self, e, dt):
		e.cool -= dt
		e.face = "r" if self.x > e.x else "l"
		if e.state == "hover":
			tx = 160.0 if self.x > FIELD_W / 2 else FIELD_W - 160.0
			ty = 170.0 + 30 * math.sin(e.t * 2)
			e.x += (tx - e.x) * min(1.0, dt * 1.2)
			e.y += (ty - e.y) * min(1.0, dt * 2.0)
			if e.cool <= 0:
				if self.rng.random() < 0.5:
					self.fire_at(e.x, e.y + 20, 230.0)
					e.cool = 1.2
				else:
					e.state = "swoop"
					e.t = 0.0
					e.base = e.x
					e.vx = 330.0 if self.x > e.x else -330.0
		elif e.state == "swoop":
			# down to the knight and up again on the other side
			e.x += e.vx * dt
			low = min(self.y - 40, GROUND - 50)
			e.y = 170 + (low - 170) * math.sin(min(math.pi, e.t * 2.0))
			if e.t * 2.0 >= math.pi or e.x < 60 or e.x > FIELD_W - 60:
				e.state = "hover"
				e.cool = 1.4 + self.rng.random()

	def move_items(self, dt):
		rm = self.room()
		keep = []
		for it in self.items:
			it.life -= dt
			top = ground_at(rm, it.x)
			plat = [y for x0, x1, y in rm["platforms"] if x0 <= it.x <= x1 and y >= it.y - 1]
			floor = min([top] + plat) if top is not None else (min(plat) if plat else None)
			it.vy += GRAVITY * 0.6 * dt
			it.y += it.vy * dt
			if floor is not None and it.y >= floor and it.vy > 0:
				it.y = float(floor)
				it.vy = 0.0
			if it.life > 0 and it.y < FIELD_H + 40:
				keep.append(it)
		self.items = keep

	def enemy_killed(self, e):
		points = {"zombie": 100, "bat": 100, "ghost": 200, "pillar": 300, "demon": 2000}[e.kind]
		self.add_score(points)
		bx = e.box()
		self.puffs.append(Puff((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2, self.ident()))
		if e.kind == "demon":
			self.items.append(Item("key", e.x, e.y, self.ident()))
			self.boss = None
			self.fires = []
			self.enemies = [x for x in self.enemies if x is not e]
			return
		kind = None
		if self.armour_due:
			# every ARMOUR_EVERY points an enemy leaves a new armour
			kind = "armor"
			self.armour_due = False
		elif not self.armor and e.kind == "zombie" and self.rng.random() < 0.3:
			kind = "armor"
		elif self.rng.random() < 0.14:
			kind = self.rng.choice(("bag", "bag", "dagger", "axe", "lance"))
			if kind == self.weapon:
				kind = "bag"
		if kind is not None:
			self.items.append(Item(kind, (bx[0] + bx[2]) / 2, bx[3] - 10, self.ident()))

	def check_hits(self):
		# weapons against enemies
		for s in list(self.shots):
			w, h = s.size()
			sb = (s.x - w / 2.0, s.y - h / 2.0, s.x + w / 2.0, s.y + h / 2.0)
			for e in self.enemies:
				if e.hittable() and overlap(sb, e.box()):
					if s in self.shots:
						self.shots.remove(s)
					e.hp -= 1
					e.hit = 0.15
					if e.hp <= 0:
						self.enemy_killed(e)
						self.enemies = [x for x in self.enemies if x is not e]
					else:
						self.puffs.append(Puff(s.x, s.y, self.ident()))
					break
		# fireballs can be shot down
		for s in list(self.shots):
			for f in list(self.fires):
				if abs(s.x - f.x) < 20 and abs(s.y - f.y) < 16:
					self.fires.remove(f)
					if s in self.shots:
						self.shots.remove(s)
					self.puffs.append(Puff(f.x, f.y, self.ident()))
					break
		kb = self.box()
		for e in self.enemies:
			if e.hittable() and overlap(kb, e.box()):
				self.knight_hit(e.x)
				break
		for f in list(self.fires):
			if overlap(kb, (f.x - 9, f.y - 9, f.x + 9, f.y + 9)):
				self.fires.remove(f)
				self.knight_hit(f.x)
				break
		for it in list(self.items):
			if overlap(kb, (it.x - 16, it.y - 32, it.x + 16, it.y)):
				self.items.remove(it)
				self.collect(it)

	def collect(self, it):
		if it.kind == "bag":
			self.add_score(500)
		elif it.kind == "armor":
			self.armor = True
			self.add_score(200)
		elif it.kind == "key":
			self.add_score(1000)
			self.state = self.CLEARED
			self.timer = CLEAR_TIME
			if self.level + 1 < len(LEVELS):
				self.reached = max(self.reached, self.level + 1)
		else:
			self.weapon = it.kind
			self.add_score(100)

	# ---- for the screen ---------------------------------------------------------
	def visible(self):
		"""(id, picture, x, y) of everything moving, x / y the top-left corner."""
		out = []
		for e in self.enemies:
			x, y = e.draw_pos()
			out.append((e.id, e.picture(), x, y))
		for s in self.shots + self.fires:
			w, h = SIZES[s.picture()]
			out.append((s.id, s.picture(), s.x - w / 2.0, s.y - h / 2.0))
		for it in self.items:
			if it.life > 2 or int(it.life * 8) % 2:
				out.append((it.id, "item_" + it.kind, it.x - 18, it.y - 36))
		for p in self.puffs:
			out.append((p.id, "puff%d" % min(2, int(p.t / 0.12)), p.x - 28, p.y - 28))
		return out
