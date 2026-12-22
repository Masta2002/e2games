# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Hex Stacks: put stacks of coloured hexagon tiles on a board of
# hexagons.  Neighbouring stacks with the same colour on top slide together,
# and ten or more tiles of one colour on top of a stack are cleared.  Clear
# enough tiles to finish the level; the game ends when the board is full.
# Original rules.  Pure Python, no Enigma2 imports.
import random

CLEAR = 10                    # this many tiles of one colour on top are cleared
OFFERS = 3
MAX_COLOURS = 8

# boards: rows of "o" (a cell) and "." (none); odd rows are shifted half a
# cell to the right ("odd-r" layout of pointy-top hexagons)
BOARDS = [
	["..ooo..", ".oooo..", ".ooooo.", ".oooo..", "..ooo.."],
	[".oooo..", "ooooo..", "oooooo.", "ooooo..", ".oooo.."],
	["oo.oo..", "ooooo..", "oooooo.", "ooooo..", "oo.oo.."],
	[".ooooo.", "oooooo.", "ooo.ooo", "oooooo.", ".ooooo."],
	["ooooo..", "oooooo.", "oooooo.", "oooooo.", "ooooo.."],
]


def level_setup(level):
	"""(board, colours, target tiles) of a level (1 ...)."""
	board = BOARDS[min(len(BOARDS) - 1, (level - 1) // 2)]
	colours = min(MAX_COLOURS, 3 + (level - 1) // 2)
	target = 40 + 20 * (level - 1)
	return board, colours, target


def cells_of(board):
	return [(r, c) for r, row in enumerate(board) for c, ch in enumerate(row) if ch == "o"]


def neighbours(cell):
	r, c = cell
	if r % 2:
		d = ((0, -1), (0, 1), (-1, 0), (-1, 1), (1, 0), (1, 1))
	else:
		d = ((0, -1), (0, 1), (-1, -1), (-1, 0), (1, -1), (1, 0))
	return [(r + dr, c + dc) for dr, dc in d]


def top_run(stack):
	"""(colour, how many) of the tiles of one colour on top of a stack."""
	if not stack:
		return None, 0
	colour = stack[-1]
	n = 0
	for t in reversed(stack):
		if t != colour:
			break
		n += 1
	return colour, n


class Game(object):
	PLAY, CLEARED, OVER = "play", "cleared", "over"

	def __init__(self, level=1, seed=None):
		self.best = 0
		self.new_level(level, seed)

	def new_level(self, level, seed=None):
		self.level = level
		self.rng = random.Random(seed)
		self.board, self.colours, self.target = level_setup(level)
		self.cells = cells_of(self.board)
		self.stacks = dict((c, []) for c in self.cells)
		self.cleared = 0
		self.offers = [self.new_stack() for i in range(OFFERS)]
		self.chosen = 0
		self.cursor = self.cells[len(self.cells) // 2]
		self.state = self.PLAY
		# a few stacks on the board to start with
		for cell in self.rng.sample(self.cells, min(3 + level // 3, len(self.cells) // 4)):
			self.stacks[cell] = self.new_stack(2, 4)
		self.settle(list(self.cells))
		self.cleared = 0

	def new_stack(self, low=2, high=6):
		"""A stack of 2-6 tiles in one to three colours (the top one last)."""
		n = self.rng.randint(low, high)
		groups = self.rng.choice((1, 1, 2, 2, 2, 3)) if n > 2 else self.rng.choice((1, 2))
		colours = self.rng.sample(range(self.colours), min(groups, self.colours))
		cuts = sorted(self.rng.sample(range(1, n), len(colours) - 1)) if len(colours) > 1 else []
		stack = []
		start = 0
		for colour, end in zip(colours, cuts + [n]):
			stack += [colour] * (end - start)
			start = end
		return stack

	# ---- the player's moves ------------------------------------------------
	def choose(self, i):
		if 0 <= i < len(self.offers) and self.offers[i]:
			self.chosen = i

	def choose_next(self, step):
		for k in range(1, OFFERS + 1):
			i = (self.chosen + step * k) % OFFERS
			if self.offers[i]:
				self.chosen = i
				return

	def move(self, dr, dc):
		"""Move the cursor: dc = left / right in the row, dr = up / down."""
		r, c = self.cursor
		if dc:
			row = [x for (y, x) in self.cells if y == r]
			nxt = [x for x in row if (x - c) * dc > 0]
			if nxt:
				c = min(nxt, key=lambda x: abs(x - c))
			else:
				c = min(row) if dc > 0 else max(row)     # round to the other end
			self.cursor = (r, c)
			return
		rows = sorted(set(y for y, x in self.cells))
		i = rows.index(r)
		target = rows[(i + dr) % len(rows)]
		# the cell in that row nearest to where the cursor is on screen
		x0 = c + (0.5 if r % 2 else 0.0)
		best = min((x for (y, x) in self.cells if y == target), key=lambda x: abs(x + (0.5 if target % 2 else 0.0) - x0))
		self.cursor = (target, best)

	def can_place(self, cell=None):
		cell = self.cursor if cell is None else cell
		return self.state == self.PLAY and cell in self.stacks and not self.stacks[cell] and bool(self.offers[self.chosen])

	def place(self, cell=None):
		"""Put the chosen stack on an empty cell.  Returns the steps that
		followed: [(what, data, stacks after)], what "move" (from, to,
		colour, count) or "clear" (cell, colour, count)."""
		cell = self.cursor if cell is None else cell
		if not self.can_place(cell):
			return None
		self.stacks[cell] = list(self.offers[self.chosen])
		self.offers[self.chosen] = []
		steps = self.settle([cell])
		if not any(self.offers):
			self.offers = [self.new_stack() for i in range(OFFERS)]
		self.choose_next(1) if not self.offers[self.chosen] else None
		if self.cleared >= self.target:
			self.state = self.CLEARED
			self.best = max(self.best, self.level)
		elif all(self.stacks[c] for c in self.cells):
			self.state = self.OVER
		return steps

	def settle(self, todo):
		"""Slide stacks together and clear full ones until nothing changes."""
		steps = []
		guard = 0
		while todo and guard < 500:
			guard += 1
			cell = todo.pop(0)
			stack = self.stacks.get(cell)
			if not stack:
				continue
			colour, n = top_run(stack)
			same = [x for x in neighbours(cell) if self.stacks.get(x) and self.stacks[x][-1] == colour]
			if same:
				group = [cell] + same
				# the tiles go to a stack that is only this colour (the biggest),
				# or else to the stack just placed / looked at
				pure = [x for x in group if top_run(self.stacks[x])[1] == len(self.stacks[x])]
				target = max(pure, key=lambda x: len(self.stacks[x])) if pure else cell
				for src in group:
					if src == target:
						continue
					c, k = top_run(self.stacks[src])
					del self.stacks[src][-k:]
					self.stacks[target] += [c] * k
					steps.append(("move", (src, target, c, k), self.snapshot()))
					if self.stacks[src]:
						todo.append(src)
				todo.insert(0, target)
				continue
			if n >= CLEAR:
				del stack[-n:]
				self.cleared += n
				steps.append(("clear", (cell, colour, n), self.snapshot()))
				todo.append(cell)
				todo.extend(x for x in neighbours(cell) if self.stacks.get(x))
		return steps

	def snapshot(self):
		return dict((c, list(s)) for c, s in self.stacks.items() if s)

	def next_level(self):
		self.new_level(self.level + 1)

	def restart(self):
		self.new_level(self.level)
