# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Halma on the star board (121 holes, ten pegs each): rules and
# computer player for two sides.
import random

# row -> (first column, holes); neighbours in a row are two columns apart
ROWS = ((12, 1), (11, 2), (10, 3), (9, 4), (0, 13), (1, 12), (2, 11), (3, 10), (4, 9), (3, 10), (2, 11), (1, 12), (0, 13), (9, 4), (10, 3),
	(11, 2), (12, 1))
HOLES = [(r, first + 2 * k) for r, (first, n) in enumerate(ROWS) for k in range(n)]
INDEX = {hole: i for i, hole in enumerate(HOLES)}
STEPS = ((0, 2), (0, -2), (1, 1), (1, -1), (-1, 1), (-1, -1))
NEAR = [[INDEX.get((r + dr, c + dc)) for dr, dc in STEPS] for r, c in HOLES]
TOP = [i for i, (r, c) in enumerate(HOLES) if r < 4]
BOTTOM = [i for i, (r, c) in enumerate(HOLES) if r > 12]
WHITE, BLACK = 1, -1          # white starts below and goes up


def far(a, b):
	"""Steps between two holes on an empty board."""
	(r1, c1), (r2, c2) = HOLES[a], HOLES[b]
	down, across = abs(r1 - r2), abs(c1 - c2)
	return down + max(0, across - down) // 2


FAR = [[far(a, b) for b in range(len(HOLES))] for a in range(len(HOLES))]
GOAL = {WHITE: TOP, BLACK: BOTTOM}
TIP = {WHITE: 0, BLACK: len(HOLES) - 1}


class Game:
	def __init__(self, rng=None):
		self.rng = rng or random.Random()
		self.board = [0] * len(HOLES)
		for i in TOP:
			self.board[i] = BLACK
		for i in BOTTOM:
			self.board[i] = WHITE
		self.side = WHITE
		self.last = None                             # the holes the last peg went through
		self.count = 0
		self.past = []

	def targets(self, start):
		"""{hole: way there} a peg can go to."""
		board = self.board
		found = {n: (start, n) for n in NEAR[start] if n is not None and not board[n]}
		todo, jumps = [start], {start: (start,)}
		for at in todo:                              # grows while it runs: the shortest way comes first
			for d in range(6):
				over = NEAR[at][d]
				if over is None or not board[over] or over == start:
					continue
				to = NEAR[over][d]
				if to is None or board[to] or to in jumps:
					continue
				jumps[to] = jumps[at] + (to,)
				todo.append(to)
		del jumps[start]
		found.update(jumps)
		return found

	def moves(self):
		return [way for a in range(len(HOLES)) if self.board[a] == self.side for way in self.targets(a).values()]

	def play(self, way):
		self.past.append((way, self.last))
		self.board[way[0]] = 0
		self.board[way[-1]] = self.side
		self.last = way
		self.side = -self.side
		self.count += 1

	def undo(self):
		if not self.past:
			return False
		way, self.last = self.past.pop()
		self.side = -self.side
		self.board[way[-1]] = 0
		self.board[way[0]] = self.side
		self.count -= 1
		return True

	def home(self, side):
		"""How many own pegs have arrived."""
		return sum(1 for i in GOAL[side] if self.board[i] == side)

	def winner(self):
		"""The side whose goal is full with at least one own peg in it: pegs that the
		other side leaves behind do not help it."""
		for side in (-self.side, self.side):
			goal = GOAL[side]
			own = self.home(side)
			if own and all(self.board[i] for i in goal) and own >= 10 - sum(1 for i in goal if self.board[i] == -side):
				return side
		return None

	# ---- computer player ------------------------------------------------------------
	def rate(self, side):
		"""How far a side still has to go (less is better)."""
		board, goal, tip = self.board, GOAL[side], TIP[side]
		pegs = [i for i in range(len(HOLES)) if board[i] == side and i not in goal]
		free = [i for i in goal if board[i] != side]
		total = sum(FAR[i][tip] for i in range(len(HOLES)) if board[i] == side)
		for i in pegs:
			total += abs(HOLES[i][1] - 12) * 0.08     # keep to the middle
			total += min(FAR[i][f] for f in free) * 0.2
		if pegs:                                     # do not leave a peg behind
			total += 0.5 * max(FAR[i][tip] for i in pegs)
		return total

	def bestMove(self, level=1):
		side = self.side
		scored = []
		for way in self.moves():
			self.play(way)
			value = self.rate(side) + self.rng.random() * (0.05 if level else 2.5)
			if self.winner() == side:
				value = -1000
			self.undo()
			scored.append((value, way))
		if not scored:
			return None
		scored.sort(key=lambda s: s[0])
		if level < 2 or scored[0][0] <= -1000:
			return scored[0][1]
		# hard: also look at the best own move after this one
		best = None
		for value, way in scored[:8]:
			self.play(way)
			self.side = side
			after = []
			for way2 in self.moves():
				self.board[way2[0]], self.board[way2[-1]] = 0, side
				after.append(self.rate(side))
				self.board[way2[-1]], self.board[way2[0]] = 0, side
			self.side = -side
			self.undo()
			value = value * 0.5 + min(after)
			if best is None or value < best[0]:
				best = (value, way)
		return best[1]
