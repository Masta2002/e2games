# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Nine Men's Morris: rules and computer player.
import random
import time

WHITE, BLACK = 1, -1
MEN = 9
DRAW_AFTER = 60               # moves of both without a mill after the men are placed
LEVELS = ((1, 0.4), (3, 0.8), (12, 1.5))         # search depth, seconds

# column and row (0-6) of the 24 points: three squares, each clockwise from the
# upper left corner
PLACES = tuple((3 + dx * n, 3 + dy * n) for n in (3, 2, 1)
	for dx, dy in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)))
NEAR = []
for _i in range(24):
	_ring, _k = divmod(_i, 8)
	_near = [_ring * 8 + (_k + 1) % 8, _ring * 8 + (_k - 1) % 8]
	if _k % 2:
		_near += [_i + 8] if _ring < 2 else []
		_near += [_i - 8] if _ring > 0 else []
	NEAR.append(tuple(_near))
MILLS = [tuple(r * 8 + (k + j) % 8 for j in range(3)) for r in range(3) for k in (0, 2, 4, 6)] + [(k, k + 8, k + 16) for k in (1, 3, 5, 7)]
MILLS_AT = [[m for m in MILLS if i in m] for i in range(24)]


def inMill(board, place, side):
	return any(all(board[p] == side for p in mill) for mill in MILLS_AT[place])


class TimeUp(Exception):
	pass


class Game:
	def __init__(self, rng=None):
		self.rng = rng or random.Random()
		self.board = [0] * 24
		self.hand = {WHITE: MEN, BLACK: MEN}         # men still to be placed
		self.side = WHITE
		self.quiet = 0
		self.last = None
		self.past = []

	def men(self, side):
		return self.board.count(side) + self.hand[side]

	def flying(self, side):
		return not self.hand[side] and self.board.count(side) == 3

	def steps(self):
		"""All (from, to) of the side to move; from is None while placing."""
		board, side = self.board, self.side
		free = [p for p in range(24) if not board[p]]
		if self.hand[side]:
			return [(None, p) for p in free]
		if self.flying(side):
			return [(a, b) for a in range(24) if board[a] == side for b in free]
		return [(a, b) for a in range(24) if board[a] == side for b in NEAR[a] if not board[b]]

	def closes(self, start, to):
		"""Whether a step makes a mill."""
		board, side = self.board, self.side
		return any(all(p == to or (board[p] == side and p != start) for p in mill) for mill in MILLS_AT[to])

	def prey(self):
		"""The men that may be taken: those in mills only when there are no others."""
		board, other = self.board, -self.side
		men = [p for p in range(24) if board[p] == other]
		return [p for p in men if not inMill(board, p, other)] or men

	def moves(self):
		found = []
		for a, b in self.steps():
			if self.closes(a, b):
				found += [(a, b, p) for p in self.prey()]
			else:
				found.append((a, b, None))
		return found

	def do(self, move):
		a, b, taken = move
		if a is None:
			self.hand[self.side] -= 1
		else:
			self.board[a] = 0
		self.board[b] = self.side
		if taken is not None:
			self.board[taken] = 0
		self.side = -self.side

	def undoStep(self, move):
		a, b, taken = move
		self.side = -self.side
		if taken is not None:
			self.board[taken] = -self.side
		self.board[b] = 0
		if a is None:
			self.hand[self.side] += 1
		else:
			self.board[a] = self.side

	def play(self, move):
		self.past.append((move, self.quiet, self.last))
		self.quiet = 0 if move[2] is not None or move[0] is None else self.quiet + 1
		self.do(move)
		self.last = move

	def undo(self):
		if not self.past:
			return False
		move, self.quiet, self.last = self.past.pop()
		self.undoStep(move)
		return True

	def winner(self):
		"""WHITE, BLACK, 0 for a draw, None while the game goes on."""
		if self.men(self.side) < 3 or not self.steps():
			return -self.side
		return 0 if self.quiet >= DRAW_AFTER else None

	# ---- computer player ------------------------------------------------------------
	def rate(self):
		"""Points from the view of the side to move."""
		board, total = self.board, 0
		for side in (WHITE, BLACK):
			men = self.men(side)
			value = men * 100
			for mill in MILLS:
				own = other = 0
				for p in mill:
					if board[p] == side:
						own += 1
					elif board[p]:
						other += 1
				if own == 3:
					value += 25
				elif own == 2 and not other:
					value += 18
			if men > 3:
				value += 4 * sum(1 for p in range(24) if board[p] == side for n in NEAR[p] if not board[n])
			total += value if side == self.side else -value
		return total

	def search(self, depth, alpha, beta):
		self.nodes += 1
		if self.nodes % 128 == 0 and time.monotonic() > self.deadline:
			raise TimeUp()
		if self.men(self.side) < 3:
			return -100000 - depth
		if depth <= 0:
			return self.rate()
		todo = self.moves()
		if not todo:
			return -100000 - depth
		todo.sort(key=lambda m: m[2] is None)
		for move in todo:
			self.do(move)
			try:
				value = -self.search(depth - 1, -beta, -alpha)
			finally:
				self.undoStep(move)
			if value > alpha:
				alpha = value
				if alpha >= beta:
					break
		return alpha

	def bestMove(self, level=1):
		todo = self.moves()
		if len(todo) < 2:
			return todo[0] if todo else None
		self.rng.shuffle(todo)
		if level == 0 and self.rng.random() < 0.25:
			return todo[0]
		depth, seconds = LEVELS[level]
		self.nodes, self.deadline = 0, time.monotonic() + seconds
		best = todo[0]
		for d in range(1, depth + 1):
			alpha, found = -10 ** 9, None
			try:
				for move in todo:
					self.do(move)
					try:
						value = -self.search(d - 1, -10 ** 9, -alpha)
					finally:
						self.undoStep(move)
					if value > alpha:
						alpha, found = value, move
			except TimeUp:
				break
			best = found
			todo.remove(best)
			todo.insert(0, best)
			if abs(alpha) > 50000:
				break
		return best
