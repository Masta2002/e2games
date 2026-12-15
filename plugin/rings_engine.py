# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Turning Rings: rings inside rings, each with a circle of coloured
# beads.  Turn the rings until every spoke from the middle outwards is one
# colour.  Some rings are linked: turning one turns another too, the same
# way or the other way.  Original rules.  Pure Python, no Enigma2 imports.
import random

MAX_RINGS = 5


def level_setup(level):
	"""(rings, beads a ring, colours, links, scramble moves) for a level (1 ...)."""
	rings = min(MAX_RINGS, 3 + (level - 1) // 4)
	segments = (6, 8, 8, 10, 12, 12)[min(5, (level - 1) // 3)]
	colours = min(6, 3 + (level - 1) // 3, segments)
	links = min(rings - 1, max(0, (level - 2) // 2))
	moves = min(26, 4 + level * 2)
	return rings, segments, colours, links, moves


class Game(object):
	PLAY, SOLVED = "play", "solved"

	def __init__(self, level=1, seed=None):
		self.best = 0
		self.new_level(level, seed)

	def new_level(self, level, seed=None):
		self.level = level
		self.seed = seed if seed is not None else random.randrange(1 << 30)
		rng = random.Random(self.seed)
		self.rings, self.segments, self.colours, nlinks, nmoves = level_setup(level)
		n = self.segments
		# the colours round the circle: every colour at least once, not all alike
		while True:
			pattern = [i % self.colours for i in range(n)]
			rng.shuffle(pattern)
			if len(set(pattern)) == self.colours and any(pattern[(i + 1) % n] != pattern[i] for i in range(n)):
				break
		self.pattern = pattern
		# links: ring a turns ring b as well (sign 1 = the same way, -1 = the other way)
		self.links = []
		pairs = [(i, i + 1) for i in range(self.rings - 1)]
		rng.shuffle(pairs)
		for a, b in pairs[:nlinks]:
			if rng.random() < 0.5:
				a, b = b, a
			self.links.append((a, b, rng.choice((1, -1))))
		# scramble from the solved rings with moves the player can undo
		self.offsets = [0] * self.rings
		self.start = None
		for attempt in range(50):
			self.offsets = [0] * self.rings
			self.scramble = []
			last = None
			for k in range(nmoves):
				ring = rng.randrange(self.rings)
				step = rng.choice((1, -1))
				if last == (ring, -step):
					step = -step
				self.turn(ring, step, record=False)
				self.scramble.append((ring, step))
				last = (ring, step)
			if not self.solved():
				break
		self.start = list(self.offsets)
		self.par = nmoves
		self.history = []
		self.moves = 0
		self.ring = self.rings - 1
		self.state = self.PLAY

	def restart(self):
		self.offsets = list(self.start)
		self.history = []
		self.moves = 0
		self.state = self.PLAY

	def next_level(self):
		self.new_level(self.level + 1)

	# ---- the rings -----------------------------------------------------------
	def colour(self, ring, position):
		"""The colour of the bead at a place (0 = at the top) of a ring."""
		return self.pattern[(position - self.offsets[ring]) % self.segments]

	def driven(self, ring, step):
		"""Every ring that turns when `ring` turns by step, with its own step."""
		turns = {ring: step}
		todo = [ring]
		while todo:
			a = todo.pop()
			for x, b, sign in self.links:
				if x == a and b not in turns:
					turns[b] = turns[a] * sign
					todo.append(b)
		return turns

	def turn(self, ring, step, record=True):
		"""Turn a ring one bead (step 1 = clockwise) with the rings it drives."""
		if record and self.state != self.PLAY:
			return None
		turns = self.driven(ring, step)
		for r, s in turns.items():
			self.offsets[r] = (self.offsets[r] + s) % self.segments
		if record:
			self.history.append((ring, step))
			self.moves += 1
			if self.solved():
				self.state = self.SOLVED
				self.best = max(self.best, self.level)
		return turns

	def undo(self):
		if self.state != self.PLAY or not self.history:
			return None
		ring, step = self.history.pop()
		turns = self.driven(ring, -step)
		for r, s in turns.items():
			self.offsets[r] = (self.offsets[r] + s) % self.segments
		self.moves += 1
		return turns

	def solved(self):
		for p in range(self.segments):
			c = self.colour(0, p)
			for r in range(1, self.rings):
				if self.colour(r, p) != c:
					return False
		return True

	def choose(self, step):
		self.ring = (self.ring + step) % self.rings
