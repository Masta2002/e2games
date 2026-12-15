# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Little Wanderers: lead a band of little wanderers from the hatch
# to the door.  They walk on and on; give some of them a job (climb, float,
# block, build, bash, mine, dig, or blow up) so that enough get home.
# Original rules, levels and characters.  Pure Python, no Enigma2 imports.
#
# The ground is a grid of cells (CELL pixels); every job that digs or builds
# changes the cells, and the screen shows the change as a list of "patches"
# (rectangles of hole or brick) drawn over the level picture.

CELL = 4
COLS, ROWS = 225, 160         # the playfield: 900 x 640 pixels
TPS = 12                      # ticks a second
AIR, DIRT, STEEL, BRICK = 0, 1, 2, 3

BODY = 6                      # a wanderer's height in cells
STEP_UP = 3                   # the highest step a walker takes
STEP_DOWN = 3
FALL_DEATH = 40               # a fall longer than this (cells) is fatal
FLOAT_AFTER = 8               # a floater opens the umbrella after this fall
BRICKS = 12
BRICK_TICKS = 6
BOMB_TICKS = 5 * TPS
EXIT_TICKS = 8
DIE_TICKS = 10
SKILLS = ("climber", "floater", "bomber", "blocker", "builder", "basher", "miner", "digger")

# the picture size of every wanderer pose (the screen draws 20 x 28 pixels)
SPRITE_W, SPRITE_H = 20, 28


def shapes_terrain(shapes):
	"""Cells of a level from its shapes: ("rect", x0, y0, x1, y1, kind) with
	x1, y1 not included, or ("poly", [(x, y), ...], kind)."""
	cells = bytearray(COLS * ROWS)
	for shape in shapes:
		if shape[0] == "rect":
			x0, y0, x1, y1, kind = shape[1:]
			for y in range(max(0, y0), min(ROWS, y1)):
				for x in range(max(0, x0), min(COLS, x1)):
					cells[y * COLS + x] = kind
		elif shape[0] == "poly":
			points, kind = shape[1], shape[2]
			ys = [p[1] for p in points]
			for y in range(max(0, min(ys)), min(ROWS, max(ys))):
				cy = y + 0.5
				xs = []
				for i in range(len(points)):
					(ax, ay), (bx, by) = points[i], points[(i + 1) % len(points)]
					if (ay <= cy) != (by <= cy):
						xs.append(ax + (cy - ay) * (bx - ax) / float(by - ay))
				xs.sort()
				for k in range(0, len(xs) - 1, 2):
					for x in range(max(0, int(round(xs[k]))), min(COLS, int(round(xs[k + 1])))):
						cells[y * COLS + x] = kind
	return cells


def level(name, shapes, entrance, exit, count, need, rate, minutes, skills, water=(), theme="earth"):
	"""entrance: (x, y) where they drop; exit: (x, y) the foot cell at the
	door; rate: ticks between wanderers; skills: counts by name."""
	return {"name": name, "shapes": shapes, "entrance": entrance, "exit": exit, "count": count, "need": need,
		"rate": rate, "minutes": minutes, "skills": skills, "water": water, "theme": theme}


def R(x0, y0, x1, y1, kind=DIRT):
	return ("rect", x0, y0, x1, y1, kind)


def P(points, kind=DIRT):
	return ("poly", points, kind)


LEVELS = [
	level("Dig down", [R(0, 136, 225, 160), R(30, 104, 160, 112), R(26, 80, 30, 112), R(160, 80, 164, 112)],
		entrance=(60, 78), exit=(190, 135), count=10, need=5, rate=24, minutes=4, skills={"digger": 2}),
	level("Mind the gap", [R(0, 120, 100, 160), R(128, 120, 225, 160), R(0, 60, 4, 120)],
		entrance=(30, 94), exit=(200, 119), count=10, need=6, rate=22, minutes=4, skills={"builder": 4}, water=((100, 150, 128, 160),)),
	level("A wall in the way", [R(0, 128, 225, 160), R(110, 70, 124, 128), R(0, 70, 4, 128)],
		entrance=(30, 102), exit=(190, 127), count=12, need=8, rate=20, minutes=4, skills={"basher": 3}),
	level("Up and over", [R(0, 128, 225, 160), R(100, 70, 112, 128), R(0, 70, 4, 128), R(221, 70, 225, 128)],
		entrance=(30, 102), exit=(200, 127), count=10, need=8, rate=24, minutes=5, skills={"climber": 10, "floater": 10}),
	level("Down the hill", [R(0, 140, 225, 160), P([(0, 80), (90, 80), (90, 140), (0, 140)]), R(0, 40, 4, 80), R(86, 40, 90, 80)],
		entrance=(40, 54), exit=(160, 139), count=12, need=8, rate=22, minutes=5, skills={"miner": 3, "digger": 1}),
	level("Stop right there", [R(0, 120, 120, 160), R(0, 60, 4, 120), R(150, 120, 225, 160)],
		entrance=(80, 94), exit=(20, 119), count=15, need=10, rate=18, minutes=4, skills={"blocker": 2}, water=((120, 150, 150, 160),)),
	level("Steel and bricks", [R(0, 128, 225, 160), R(100, 106, 112, 128, STEEL), R(0, 60, 4, 128)],
		entrance=(30, 102), exit=(190, 127), count=12, need=8, rate=20, minutes=5, skills={"builder": 6}, theme="crystal"),
	level("Bomb the ledge", [R(0, 140, 225, 160), R(0, 104, 150, 108), R(150, 74, 154, 108, STEEL), R(0, 60, 4, 108)],
		entrance=(40, 78), exit=(190, 139), count=12, need=9, rate=20, minutes=4, skills={"bomber": 2}, theme="crystal"),
	level("Through and down", [R(0, 100, 140, 160), R(80, 40, 96, 100), R(140, 140, 225, 160), R(0, 40, 4, 100)],
		entrance=(30, 74), exit=(200, 139), count=15, need=11, rate=18, minutes=5, skills={"basher": 2, "miner": 2, "floater": 4}, theme="crystal"),
	level("The long way home", [R(0, 130, 70, 160), R(94, 130, 225, 160), R(150, 70, 160, 130), R(0, 50, 4, 130), R(221, 50, 225, 130)],
		entrance=(20, 104), exit=(200, 129), count=20, need=14, rate=16, minutes=6,
		skills={"builder": 2, "basher": 2}, water=((70, 150, 94, 160),), theme="lava"),
	level("Steel steps", [R(0, 140, 225, 160), R(60, 110, 225, 118, STEEL), R(0, 50, 4, 140), R(221, 50, 225, 140), R(140, 118, 150, 140)],
		entrance=(160, 84), exit=(200, 139), count=15, need=10, rate=18, minutes=5, skills={"basher": 2, "blocker": 1}, theme="lava"),
	level("All together", [R(0, 120, 60, 160), R(60, 140, 225, 160), R(100, 80, 104, 140), R(130, 60, 180, 70), R(176, 70, 180, 140, STEEL), R(0, 40, 4, 120)],
		entrance=(20, 94), exit=(150, 139), count=20, need=14, rate=16, minutes=6,
		skills={"climber": 4, "floater": 4, "bomber": 2, "blocker": 2, "builder": 4, "basher": 2, "miner": 2, "digger": 2}, theme="lava"),
]


class Wanderer(object):
	__slots__ = ("id", "x", "y", "dir", "state", "t", "fall", "climber", "floater", "bomb", "patch", "bricks")

	def __init__(self, ident, x, y):
		self.id = ident
		self.x, self.y = x, y
		self.dir = 1
		self.state = "fall"
		self.t = 0
		self.fall = 0
		self.climber = False
		self.floater = False
		self.bomb = -1
		self.patch = -1
		self.bricks = 0

	def alive(self):
		return self.state not in ("gone", "home")

	def picture(self):
		"""The picture name: <pose><frame>_<r|l>."""
		d = "r" if self.dir > 0 else "l"
		s = self.state
		if s == "walk":
			return "walk%d_%s" % (self.t % 4, d)
		if s == "fall":
			return "fall%d_%s" % (self.t // 2 % 2, d)
		if s == "float":
			return ("float%d_%s" % (self.t // 3 % 2, d)) if self.fall >= FLOAT_AFTER else "fall0_" + d
		if s in ("climb", "build", "bash", "mine", "dig", "exit", "splat", "drown"):
			return "%s%d_%s" % (s, self.t // 3 % 2, d)
		if s == "block":
			return "block%d_r" % (self.t // 6 % 2)
		if s == "shrug":
			return "shrug_" + d
		if s == "boom":
			return "boom%d" % min(2, self.t // 3)
		return "walk0_" + d


class Game(object):
	TITLE, PLAY, DONE = "title", "play", "done"

	def __init__(self, reached=0, best=None):
		self.reached = max(0, min(len(LEVELS) - 1, reached))
		self.best = dict(best or {})          # level number (str) -> best saved
		self.start_level = self.reached
		self.state = self.TITLE
		self.number = self.start_level
		self.load(self.number)

	# ---- levels -----------------------------------------------------------
	def choose_level(self, step):
		if self.state == self.TITLE:
			self.start_level = (self.start_level + step) % (self.reached + 1)
			self.number = self.start_level
			self.load(self.number)

	def load(self, number):
		self.number = number
		lv = LEVELS[number]
		self.lv = lv
		self.cells = shapes_terrain(lv["shapes"])
		self.water = list(lv["water"])
		self.wanderers = []
		self.patches = []          # [kind, x0, y0, x1, y1] in cells, x1 / y1 not included
		self.changed = set()       # patch numbers that changed since the screen looked
		self.skills = dict((s, lv["skills"].get(s, 0)) for s in SKILLS)
		self.skill = next((s for s in SKILLS if self.skills[s]), SKILLS[0])
		self.released = 0
		self.saved = 0
		self.dead = 0
		self.ticks = 0
		self.time_left = lv["minutes"] * 60 * TPS
		self.release_in = TPS * 2
		self.nuking = False
		self.nuke_next = 0
		self.next_id = 0
		self.acc = 0.0
		self.result = None

	def start(self):
		self.load(self.number)
		self.state = self.PLAY

	def restart(self):
		self.start()

	def next_level(self):
		if self.number + 1 < len(LEVELS):
			self.number += 1
			self.start()
			return True
		return False

	def out(self):
		"""Wanderers on the playfield."""
		return sum(1 for w in self.wanderers if w.alive())

	# ---- cells ------------------------------------------------------------
	def solid(self, x, y):
		if x < 0 or x >= COLS:
			return True               # the sides of the playfield are walls
		if y < 0 or y >= ROWS:
			return False
		return self.cells[y * COLS + x] != AIR

	def kind(self, x, y):
		if x < 0 or x >= COLS:
			return STEEL
		if y < 0 or y >= ROWS:
			return AIR
		return self.cells[y * COLS + x]

	def remove(self, x0, y0, x1, y1):
		"""Make the cells in a rectangle air, all but steel; True if any changed."""
		changed = False
		for y in range(max(0, y0), min(ROWS, y1)):
			row = y * COLS
			for x in range(max(0, x0), min(COLS, x1)):
				k = self.cells[row + x]
				if k == DIRT or k == BRICK:
					self.cells[row + x] = AIR
					changed = True
		return changed

	def steel_in(self, x0, y0, x1, y1):
		for y in range(max(0, y0), min(ROWS, y1)):
			for x in range(x0, x1):
				if self.kind(x, y) == STEEL and 0 <= x < COLS:
					return True
		return False

	def any_solid(self, x0, y0, x1, y1):
		for y in range(max(0, y0), min(ROWS, y1)):
			for x in range(max(0, x0), min(COLS, x1)):
				if self.cells[y * COLS + x] != AIR:
					return True
		return False

	def add_patch(self, kind, x0, y0, x1, y1):
		self.patches.append([kind, x0, y0, x1, y1])
		self.changed.add(len(self.patches) - 1)
		return len(self.patches) - 1

	def grow_patch(self, n, x0, y0, x1, y1):
		p = self.patches[n]
		p[1], p[2], p[3], p[4] = min(p[1], x0), min(p[2], y0), max(p[3], x1), max(p[4], y1)
		self.changed.add(n)

	def in_water(self, x, y):
		return any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in self.water)

	# ---- the player's moves ------------------------------------------------
	def at(self, px, py, skill=None):
		"""The wanderer under a point of the playfield (pixels), preferring
		one the skill can be given to."""
		best = None
		for w in self.wanderers:
			if not w.alive() or w.state in ("exit", "splat", "drown", "boom"):
				continue
			cx, cy = w.x * CELL + CELL / 2.0, (w.y - BODY / 2.0 + 1) * CELL
			d = max(abs(px - cx) / 1.4, abs(py - cy))
			if d > 16:
				continue
			score = d - (40 if skill is not None and self.can_take(w, skill) else 0)
			if best is None or score < best[0]:
				best = (score, w)
		return best[1] if best else None

	def can_take(self, w, skill):
		if skill == "climber":
			return not w.climber
		if skill == "floater":
			return not w.floater
		if skill == "bomber":
			return w.bomb < 0
		if skill == "blocker":
			return w.state in ("walk", "build", "shrug", "bash", "mine", "dig")
		return w.state in ("walk", "build", "shrug", "bash", "mine", "dig") and not (w.state == skill_state(skill))

	def assign(self, px, py, skill=None):
		"""Give the chosen skill to the wanderer at px, py (pixels)."""
		skill = skill or self.skill
		if self.state != self.PLAY or self.skills.get(skill, 0) <= 0:
			return None
		w = self.at(px, py, skill)
		if w is None or not self.can_take(w, skill):
			return None
		self.skills[skill] -= 1
		if skill == "climber":
			w.climber = True
		elif skill == "floater":
			w.floater = True
			if w.state == "fall":
				w.state = "float"
		elif skill == "bomber":
			w.bomb = BOMB_TICKS
		else:
			self.set_state(w, skill_state(skill))
		return w

	def choose_skill(self, step):
		i = SKILLS.index(self.skill)
		self.skill = SKILLS[(i + step) % len(SKILLS)]

	def nuke(self):
		if self.state == self.PLAY and not self.nuking:
			self.nuking = True
			self.release_in = 10 ** 9            # no more come out
			self.released = self.lv["count"]

	def set_state(self, w, state):
		w.state = state
		w.t = 0
		w.patch = -1
		if state == "build":
			w.bricks = 0

	# ---- time ----------------------------------------------------------------
	def update(self, dt, speed=1):
		if self.state != self.PLAY:
			return
		self.acc += dt * speed
		n = 0
		while self.acc >= 1.0 / TPS and self.state == self.PLAY and n < 12:
			self.acc -= 1.0 / TPS
			self.tick()
			n += 1

	def tick(self):
		self.ticks += 1
		self.time_left -= 1
		lv = self.lv
		if self.released < lv["count"]:
			self.release_in -= 1
			if self.release_in <= 0:
				self.release_in = lv["rate"]
				self.next_id += 1
				self.wanderers.append(Wanderer(self.next_id, lv["entrance"][0], lv["entrance"][1]))
				self.released += 1
		if self.nuking:
			self.nuke_next -= 1
			if self.nuke_next <= 0:
				for w in self.wanderers:
					if w.alive() and w.bomb < 0 and w.state not in ("exit", "splat", "drown", "boom"):
						w.bomb = TPS
						break
				self.nuke_next = 1
		for w in self.wanderers:
			if w.alive():
				self.move(w)
		# the end: time is up, or all are out and only blockers are left
		if self.time_left <= 0 or (self.released >= lv["count"] and all(w.state == "block" and w.bomb < 0 for w in self.wanderers if w.alive())):
			self.finish()

	def finish(self):
		self.state = self.DONE
		need = self.lv["need"]
		self.result = self.saved >= need
		key = str(self.number)
		self.best[key] = max(self.best.get(key, 0), self.saved)
		if self.result and self.number + 1 < len(LEVELS):
			self.reached = max(self.reached, self.number + 1)

	# ---- one wanderer, one tick ----------------------------------------------------
	def blocked_by(self, w, nx):
		for b in self.wanderers:
			if b is not w and b.state == "block" and abs(nx - b.x) <= 1 and abs(w.y - b.y) <= BODY - 1:
				return True
		return False

	def move(self, w):
		w.t += 1
		if w.bomb >= 0 and w.state not in ("boom", "exit", "splat", "drown"):
			w.bomb -= 1
			if w.bomb < 0:
				self.explode(w)
				return
		s = w.state
		if s in ("splat", "drown", "boom"):
			if w.t >= DIE_TICKS:
				w.state = "gone"
				self.dead += 1
			return
		if s == "exit":
			if w.t >= EXIT_TICKS:
				w.state = "home"
				self.saved += 1
			return
		if w.y >= ROWS + 2:
			w.state = "gone"
			self.dead += 1
			return
		if self.in_water(w.x, w.y):
			self.set_state(w, "drown")
			return
		if s in ("walk", "shrug", "build", "bash", "mine", "dig", "block") and self.at_exit(w):
			self.set_state(w, "exit")
			return
		getattr(self, "do_" + s)(w)

	def at_exit(self, w):
		ex, ey = self.lv["exit"]
		return abs(w.x - ex) <= 2 and abs(w.y - ey) <= 3

	def start_fall(self, w):
		w.state = "float" if w.floater else "fall"
		w.t = 0
		w.fall = 0
		w.patch = -1

	def do_fall(self, w):
		for i in range(2):
			if self.solid(w.x, w.y + 1):
				if w.fall > FALL_DEATH:
					self.set_state(w, "splat")
				else:
					self.set_state(w, "walk")
				return
			w.y += 1
			w.fall += 1
			if self.in_water(w.x, w.y):
				return
			if w.floater and w.fall >= FLOAT_AFTER:
				w.state = "float"
				return

	def do_float(self, w):
		steps = 2 if w.fall < FLOAT_AFTER else 1
		for i in range(steps):
			if self.solid(w.x, w.y + 1):
				self.set_state(w, "walk")
				return
			w.y += 1
			w.fall += 1

	def do_walk(self, w):
		nx = w.x + w.dir
		if self.blocked_by(w, nx):
			w.dir = -w.dir
			return
		if self.solid(nx, w.y):
			for k in range(1, STEP_UP + 1):
				if not self.solid(nx, w.y - k):
					w.x, w.y = nx, w.y - k
					return
			# a wall
			if w.climber:
				self.set_state(w, "climb")
			else:
				w.dir = -w.dir
			return
		w.x = nx
		if self.solid(w.x, w.y + 1):
			return
		for k in range(1, STEP_DOWN + 1):
			if self.solid(w.x, w.y + 1 + k):
				w.y += k
				return
		self.start_fall(w)

	def do_shrug(self, w):
		if w.t >= 6:
			self.set_state(w, "walk")

	def do_block(self, w):
		if not self.solid(w.x, w.y + 1):
			self.start_fall(w)

	def do_climb(self, w):
		if w.t % 2:
			return
		if self.solid(w.x, w.y - BODY):
			# a ceiling: let go and fall back
			w.dir = -w.dir
			w.x += w.dir
			self.start_fall(w)
			return
		w.y -= 1
		if not self.solid(w.x + w.dir, w.y):
			# over the top
			w.x += w.dir
			self.set_state(w, "walk")

	def do_build(self, w):
		if not self.solid(w.x, w.y + 1):
			self.start_fall(w)
			return
		if w.t % BRICK_TICKS:
			return
		d = w.dir
		x0, x1 = (w.x + 1, w.x + 5) if d > 0 else (w.x - 4, w.x)
		for x in range(x0, x1):
			if 0 <= x < COLS and 0 <= w.y < ROWS and self.cells[w.y * COLS + x] == AIR:
				self.cells[w.y * COLS + x] = BRICK
		self.add_patch("brick", x0, w.y, x1, w.y + 1)
		w.bricks += 1
		nx, ny = w.x + 2 * d, w.y - 1
		if self.solid(w.x + d, ny) or self.solid(nx, ny) or self.solid(nx, ny - BODY + 1):
			# hit a wall or a ceiling: stop and turn
			w.dir = -d
			self.set_state(w, "walk")
			return
		w.x, w.y = nx, ny
		if w.bricks >= BRICKS:
			self.set_state(w, "shrug")

	def do_bash(self, w):
		if not self.solid(w.x, w.y + 1):
			self.start_fall(w)
			return
		if w.t % 2:
			return
		d = w.dir
		x0, x1 = (w.x + 1, w.x + 3) if d > 0 else (w.x - 2, w.x)
		y0, y1 = w.y - BODY + 1, w.y + 1
		if self.steel_in(x0, y0, x1, y1):
			w.dir = -d
			self.set_state(w, "walk")
			return
		ahead = (w.x + 1, w.x + 13) if d > 0 else (w.x - 12, w.x)
		if not self.any_solid(ahead[0], y0, ahead[1], y1 - 1):
			self.set_state(w, "walk")
			return
		self.remove(x0, y0, x1, y1)
		if w.patch < 0:
			w.patch = self.add_patch("hole", x0, y0, x1, y1)
		else:
			self.grow_patch(w.patch, x0, y0, x1, y1)
		w.x += d

	def do_mine(self, w):
		if w.t % 3:
			return
		d = w.dir
		x0, x1 = (w.x, w.x + 3) if d > 0 else (w.x - 2, w.x + 1)
		y0, y1 = w.y - BODY + 2, w.y + 2
		if self.steel_in(x0, y0, x1, y1):
			w.dir = -d
			self.set_state(w, "walk")
			return
		if not self.any_solid(x0, w.y + 1, x1, w.y + 2) and not self.solid(w.x, w.y + 1):
			self.start_fall(w)
			return
		self.remove(x0, y0, x1, y1)
		self.add_patch("hole", x0, y0, x1, y1)
		w.x += d
		w.y += 1
		if not self.solid(w.x, w.y + 1) and not self.solid(w.x, w.y + 2):
			self.start_fall(w)

	def do_dig(self, w):
		if w.t % 2:
			return
		x0, x1 = w.x - 2, w.x + 3
		row = w.y + 1
		if self.steel_in(x0, row, x1, row + 1):
			self.set_state(w, "walk")
			return
		if not self.any_solid(x0, row, x1, row + 1):
			self.start_fall(w)
			return
		self.remove(x0, row, x1, row + 1)
		if w.patch < 0:
			w.patch = self.add_patch("hole", x0, row, x1, row + 1)
		else:
			self.grow_patch(w.patch, x0, row, x1, row + 1)
		w.y += 1

	def explode(self, w):
		cy = w.y - 1
		for x0, y0, x1, y1 in ((w.x - 5, cy - 2, w.x + 6, cy + 3), (w.x - 4, cy - 3, w.x + 5, cy + 4), (w.x - 2, cy - 5, w.x + 3, cy + 6)):
			if self.remove(x0, y0, x1, y1):
				self.add_patch("hole", x0, y0, x1, y1)
		self.set_state(w, "boom")

	# ---- for the screen ------------------------------------------------------------
	def visible(self):
		"""(id, picture, x, y) of every wanderer, x / y the picture's top-left (pixels)."""
		out = []
		for w in self.wanderers:
			if not w.alive():
				continue
			x = w.x * CELL + CELL // 2 - SPRITE_W // 2
			y = (w.y + 1) * CELL - SPRITE_H
			out.append((w.id, w.picture(), x, y))
		return out

	def bombs(self):
		"""(id, seconds, x, y) of every count-down over a wanderer's head."""
		out = []
		for w in self.wanderers:
			if w.alive() and w.bomb >= 0 and w.state not in ("boom",):
				out.append((w.id, max(1, (w.bomb + TPS - 1) // TPS), w.x * CELL + CELL // 2 - 8, (w.y + 1) * CELL - SPRITE_H - 18))
		return out

	def take_changes(self):
		ch = self.changed
		self.changed = set()
		return ch


def skill_state(skill):
	return {"blocker": "block", "builder": "build", "basher": "bash", "miner": "mine", "digger": "dig"}.get(skill)
