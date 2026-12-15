# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Minefield: open every safe square, mark the mines.
# Original rules code.  Pure Python, no Enigma2 imports.
import random

LEVELS = ((9, 9, 10), (16, 16, 40), (24, 14, 66))      # width, height, mines


class Game(object):
	READY, PLAY, WON, LOST = "ready", "play", "won", "lost"

	def __init__(self, level=0, rng=None):
		self.rng = rng or random.Random()
		self.new_game(level)

	def new_game(self, level=None):
		if level is not None:
			self.level = level % len(LEVELS)
		self.w, self.h, self.mines_total = LEVELS[self.level]
		self.mines = set()
		self.opened = set()
		self.flags = set()
		self.hit = None
		self.seconds = 0
		self.cursor = (self.w // 2, self.h // 2)
		self.state = self.READY

	# ---- questions -------------------------------------------------------
	def inside(self, cell):
		return 0 <= cell[0] < self.w and 0 <= cell[1] < self.h

	def around(self, cell):
		x, y = cell
		return [(x + dx, y + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
			if (dx or dy) and 0 <= x + dx < self.w and 0 <= y + dy < self.h]

	def count(self, cell):
		return sum(1 for c in self.around(cell) if c in self.mines)

	def mines_left(self):
		return self.mines_total - len(self.flags)

	def over(self):
		return self.state in (self.WON, self.LOST)

	# ---- moves -----------------------------------------------------------
	def move(self, dx, dy):
		x, y = self.cursor
		self.cursor = ((x + dx) % self.w, (y + dy) % self.h)

	def lay_mines(self, safe):
		"""Mines anywhere but on the first square opened and around it."""
		keep = set([safe] + self.around(safe))
		cells = [(x, y) for y in range(self.h) for x in range(self.w) if (x, y) not in keep]
		self.mines = set(self.rng.sample(cells, self.mines_total))
		self.state = self.PLAY

	def open(self, cell=None):
		"""Open a square (an opened number with all its mines marked opens
		the squares around it).  Returns the squares opened."""
		cell = self.cursor if cell is None else cell
		if self.over() or cell in self.flags:
			return []
		if self.state == self.READY:
			self.lay_mines(cell)
		if cell in self.opened:
			n = self.count(cell)
			near = self.around(cell)
			if n == 0 or sum(1 for c in near if c in self.flags) != n:
				return []
			todo = [c for c in near if c not in self.opened and c not in self.flags]
		else:
			todo = [cell]
		done = []
		for c in todo:
			if c in self.mines:
				self.hit = c
				self.state = self.LOST
				return done
		while todo:
			c = todo.pop()
			if c in self.opened or c in self.flags:
				continue
			self.opened.add(c)
			done.append(c)
			if self.count(c) == 0:
				todo.extend(n for n in self.around(c) if n not in self.opened)
		if len(self.opened) == self.w * self.h - self.mines_total:
			self.state = self.WON
			self.flags = set(self.mines)
		return done

	def flag(self, cell=None):
		cell = self.cursor if cell is None else cell
		if self.over() or cell in self.opened:
			return False
		if cell in self.flags:
			self.flags.discard(cell)
		else:
			self.flags.add(cell)
		return True

	def tick(self, seconds=1):
		if self.state == self.PLAY:
			self.seconds = min(self.seconds + seconds, 999 * 60)
