# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - "Arrow Escape": clear the board of arrows.  An arrow can leave
# when nothing lies in front of its head all the way to the edge; then it
# slides out head first.  Choosing an arrow that is blocked costs a heart.
# Original rules code and puzzle generator.  Pure Python, no Enigma2 imports.
#
# Puzzles are made backwards: every new arrow gets a clear way out past the
# arrows already there, so taking them away newest first always works.

import random

DIRS = {"r": (1, 0), "l": (-1, 0), "d": (0, 1), "u": (0, -1)}
HEARTS = 3
MIN_SIZE, MAX_SIZE = 5, 12


def size_for(level):
	return min(MAX_SIZE, MIN_SIZE + (level - 1) // 2)


def direction(a, b):
	d = (b[0] - a[0], b[1] - a[1])
	for k, v in DIRS.items():
		if v == d:
			return k
	raise ValueError("cells do not touch")


class Arrow(object):
	"""cells from the tail to the head; the head points the way of its last step."""

	def __init__(self, cells):
		self.cells = [tuple(c) for c in cells]

	def head(self):
		return self.cells[-1]

	def heading(self):
		return direction(self.cells[-2], self.cells[-1])


def ray(n, cell, heading):
	"""Cells in front of a head, up to the edge."""
	dx, dy = DIRS[heading]
	x, y = cell[0] + dx, cell[1] + dy
	out = []
	while 0 <= x < n and 0 <= y < n:
		out.append((x, y))
		x += dx
		y += dy
	return out


def make_puzzle(n, seed, fill=0.9):
	"""Arrows for an n x n board, in the order they were made (the last one
	is free at once)."""
	rng = random.Random(seed)
	taken = set()
	arrows = []
	cells = [(x, y) for y in range(n) for x in range(n)]
	longest = max(3, n + 2)
	free = list(cells)
	misses = 0
	# stop when the board is full enough, or when new arrows keep failing
	# (the last few empty cells rarely take one; a slow receiver should not wait)
	while len(taken) < fill * n * n and misses < 25 * n:
		start = rng.choice(free)
		length = rng.randint(2, longest)
		path = [start]
		used = set(path)
		heading = rng.choice("rldu")
		for k in range(length - 1):
			# go on mostly straight, sometimes turn
			options = [heading] * 3 + [h for h in "rldu" if h != heading]
			rng.shuffle(options)
			step = None
			for h in options:
				dx, dy = DIRS[h]
				nxt = (path[-1][0] + dx, path[-1][1] + dy)
				if 0 <= nxt[0] < n and 0 <= nxt[1] < n and nxt not in taken and nxt not in used:
					step = (h, nxt)
					break
			if step is None:
				break
			heading = step[0]
			path.append(step[1])
			used.add(step[1])
		if len(path) < 2:
			misses += 1
			continue
		head = path[-1]
		out = ray(n, head, direction(path[-2], head))
		if any(c in taken or c in used for c in out):
			misses += 1
			continue
		arrows.append(Arrow(path))
		taken.update(path)
		free = [c for c in free if c not in used]
		misses = 0
	return arrows


class Game(object):
	PLAY, CLEARED, OVER = "play", "cleared", "over"

	def __init__(self, level=1):
		self.best = 0
		self.new_level(level)

	def new_level(self, level):
		self.level = level
		self.n = size_for(level)
		self.arrows = make_puzzle(self.n, 7919 * level + 13)
		self.hearts = HEARTS
		self.cursor = self.arrows[len(self.arrows) // 2].head() if self.arrows else (0, 0)
		self.state = self.PLAY
		self.moves = 0
		self.hints = 0

	def restart(self):
		self.new_level(self.level)

	def at(self, cell):
		"""The arrow lying on a cell (or None)."""
		for a in self.arrows:
			if cell in a.cells:
				return a
		return None

	def blocker(self, arrow):
		"""The first arrow in front of this one's head (or None: it can go)."""
		for c in ray(self.n, arrow.head(), arrow.heading()):
			other = self.at(c)
			if other is not None and other is not arrow:
				return other
		return None

	def free_arrows(self):
		return [a for a in self.arrows if self.blocker(a) is None]

	def choose(self, cell=None):
		"""Choose the arrow under the cursor.  Returns ("out", arrow),
		("blocked", blocking arrow) or None."""
		if self.state != self.PLAY:
			return None
		arrow = self.at(cell if cell is not None else self.cursor)
		if arrow is None:
			return None
		block = self.blocker(arrow)
		if block is None:
			self.arrows.remove(arrow)
			self.moves += 1
			if not self.arrows:
				self.state = self.CLEARED
				self.best = max(self.best, self.level)
			return ("out", arrow)
		self.hearts -= 1
		if self.hearts <= 0:
			self.state = self.OVER
		return ("blocked", block)

	def hint(self):
		free = self.free_arrows()
		if not free:
			return None
		self.hints += 1
		return free[0]

	def move(self, dx, dy):
		x = min(max(self.cursor[0] + dx, 0), self.n - 1)
		y = min(max(self.cursor[1] + dy, 0), self.n - 1)
		self.cursor = (x, y)

	def next_level(self):
		self.new_level(self.level + 1)
