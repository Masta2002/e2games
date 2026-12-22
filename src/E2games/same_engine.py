# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - eSame: take away groups of equal stones; the rest falls down and
# closes up to the left.
import random

COLS, ROWS = 15, 12
CLEAR_BONUS = 1000


class Game:
	def __init__(self, colours=4, rng=None):
		self.rng = rng or random.Random()
		self.colours = colours
		# columns from left to right, each from the bottom up
		self.columns = [[self.rng.randrange(colours) for r in range(ROWS)] for c in range(COLS)]
		self.score = 0
		self.past = []

	def at(self, col, row):
		"""The colour at a place (row 0 is the lowest), None when it is empty."""
		if 0 <= col < len(self.columns) and 0 <= row < len(self.columns[col]):
			return self.columns[col][row]
		return None

	def group(self, col, row):
		"""All places of the group a stone belongs to; empty for a single stone."""
		colour = self.at(col, row)
		if colour is None:
			return set()
		found, todo = {(col, row)}, [(col, row)]
		while todo:
			c, r = todo.pop()
			for p in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
				if p not in found and self.at(*p) == colour:
					found.add(p)
					todo.append(p)
		return found if len(found) > 1 else set()

	@staticmethod
	def worth(n):
		return n * (n - 1)

	def take(self, col, row):
		"""Take a group away; how many stones, 0 for a single stone."""
		group = self.group(col, row)
		if not group:
			return 0
		self.past.append(([list(c) for c in self.columns], self.score))
		del self.past[:-20]
		self.columns = [[s for r, s in enumerate(stones) if (c, r) not in group] for c, stones in enumerate(self.columns)]
		self.columns = [stones for stones in self.columns if stones]
		self.score += self.worth(len(group))
		if not self.columns:
			self.score += CLEAR_BONUS
		return len(group)

	def undo(self):
		if not self.past:
			return False
		self.columns, self.score = self.past.pop()
		return True

	def left(self):
		return sum(len(c) for c in self.columns)

	def over(self):
		for c, stones in enumerate(self.columns):
			for r, s in enumerate(stones):
				if self.at(c + 1, r) == s or self.at(c, r + 1) == s:
					return False
		return True
