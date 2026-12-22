# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Checkers: rules and computer player.  8 x 8, twelve men each, one
# must capture, men move and capture forwards.  Kings either move any distance
# (as in Germany and most of Europe) or one step (English draughts).
import random
import time

EMPTY = 0                     # white: 1 man, 2 king; black: -1, -2
WHITE, BLACK = 1, -1
DRAW_AFTER = 60               # moves of both without a capture or a man's move
LEVELS = ((2, 0.4), (5, 0.8), (20, 1.5))         # search depth, seconds

STEPS = ((-1, -1), (-1, 1), (1, -1), (1, 1))
# neighbours[square][direction] = squares in that direction up to the edge
RAYS = [[[(r + dr * k) * 8 + c + dc * k for k in range(1, 8) if 0 <= r + dr * k < 8 and 0 <= c + dc * k < 8] for dr, dc in STEPS]
	for r in range(8) for c in range(8)]


def startBoard():
	board = [EMPTY] * 64
	for i in range(64):
		r, c = divmod(i, 8)
		if (r + c) % 2:
			board[i] = BLACK if r < 3 else WHITE if r > 4 else EMPTY
	return board


def captures(board, square, piece, flying, taken=()):
	"""All ways [(path, taken)] to go on capturing from a square."""
	found = []
	side = 1 if piece > 0 else -1
	for d in range(4):
		if abs(piece) == 1 and (d < 2) != (side == WHITE):
			continue                             # white goes up, black goes down
		ray = RAYS[square][d]
		k = 0
		if flying and abs(piece) == 2:
			while k < len(ray) and board[ray[k]] == EMPTY:
				k += 1
		if k + 1 >= len(ray) or board[ray[k]] * side >= 0 or ray[k] in taken:
			continue
		victim = ray[k]
		for to in ray[k + 1:]:
			if board[to] != EMPTY:
				break
			row = to // 8
			more = []
			if not (abs(piece) == 1 and row == (0 if side == WHITE else 7)):
				more = captures(board, to, piece, flying, taken + (victim,))
			if more:
				found += [((to,) + path, (victim,) + rest) for path, rest in more]
			else:
				found.append(((to,), (victim,)))
			if not (flying and abs(piece) == 2):
				break
	return found


def moves(board, side, flying=True):
	"""All moves: (squares gone through with the first one, captured squares)."""
	take, step = [], []
	for square in range(64):
		piece = board[square]
		if piece * side <= 0:
			continue
		board[square] = EMPTY                     # a king may cross its own first square
		for path, taken in captures(board, square, piece, flying):
			take.append(((square,) + path, taken))
		board[square] = piece
		if take:
			continue
		for d in range(4):
			if abs(piece) == 1 and (d < 2) != (side == WHITE):
				continue
			for to in RAYS[square][d]:
				if board[to] != EMPTY:
					break
				step.append(((square, to), ()))
				if not (flying and abs(piece) == 2):
					break
	return take or step


def play(board, move):
	"""The board after a move."""
	path, taken = move
	board = list(board)
	piece = board[path[0]]
	board[path[0]] = EMPTY
	for square in taken:
		board[square] = EMPTY
	if piece == WHITE and path[-1] < 8 or piece == BLACK and path[-1] > 55:
		piece *= 2
	board[path[-1]] = piece
	return board


def rate(board, flying):
	"""Points from white's view."""
	king = 330 if flying else 160
	total = 0
	for i in range(64):
		piece = board[i]
		if piece == EMPTY:
			continue
		row, col = divmod(i, 8)
		if piece == WHITE:
			total += 100 + (7 - row) * 3 + (4 if 1 < col < 6 else 0) + (8 if row == 7 else 0)
		elif piece == BLACK:
			total -= 100 + row * 3 + (4 if 1 < col < 6 else 0) + (8 if row == 0 else 0)
		else:
			total += (king + (6 if 1 < col < 6 and 1 < row < 6 else 0)) * (1 if piece > 0 else -1)
	return total


class TimeUp(Exception):
	pass


class Game:
	def __init__(self, flying=True, rng=None):
		self.rng = rng or random.Random()
		self.flying = flying
		self.board = startBoard()
		self.side = WHITE
		self.quiet = 0
		self.past = []
		self.last = None

	def moves(self):
		return moves(self.board, self.side, self.flying)

	def play(self, move):
		self.past.append((self.board, self.side, self.quiet, self.last))
		man = abs(self.board[move[0][0]]) == 1
		self.quiet = 0 if man or move[1] else self.quiet + 1
		self.board = play(self.board, move)
		self.last = move
		self.side = -self.side

	def undo(self):
		if not self.past:
			return False
		self.board, self.side, self.quiet, self.last = self.past.pop()
		return True

	def winner(self):
		"""WHITE, BLACK, 0 for a draw, None while the game goes on."""
		if not self.moves():
			return -self.side
		return 0 if self.quiet >= DRAW_AFTER else None

	def count(self, side):
		return sum(1 for p in self.board if p * side > 0)

	# ---- computer player ------------------------------------------------------------
	def search(self, board, side, depth, alpha, beta):
		self.nodes += 1
		if self.nodes % 256 == 0 and time.monotonic() > self.deadline:
			raise TimeUp()
		todo = moves(board, side, self.flying)
		if not todo:
			return -100000 - depth
		if depth <= 0 and not todo[0][1]:
			return rate(board, self.flying) * side
		todo.sort(key=lambda m: -len(m[1]))
		for move in todo:
			value = -self.search(play(board, move), -side, depth - 1, -beta, -alpha)
			if value > alpha:
				alpha = value
				if alpha >= beta:
					break
		return alpha

	def bestMove(self, level=1):
		"""The computer's move."""
		todo = self.moves()
		if len(todo) < 2:
			return todo[0] if todo else None
		self.rng.shuffle(todo)
		depth, seconds = LEVELS[level]
		self.nodes, self.deadline = 0, time.monotonic() + seconds
		best = todo[0]
		for d in range(1, depth + 1):
			alpha, found = -10 ** 9, None
			try:
				for move in todo:
					value = -self.search(play(self.board, move), -self.side, d - 1, -10 ** 9, -alpha)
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
