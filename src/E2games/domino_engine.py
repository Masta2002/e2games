# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - dominoes ("draw" game) against one to three computer players.
# Original rules code.  Pure Python, no Enigma2 imports.
#
# A double-six set of 28 tiles.  Each player gets 7 tiles (5 with three or
# four players); the rest is the boneyard.  Play a tile that matches an end
# of the line; with nothing to play, draw from the boneyard, and when it is
# empty, pass.  The first to play all tiles wins the round and scores the
# pips left in the other hands; a blocked round goes to the lightest hand.
# The first to TARGET points wins the match.

import random

TARGET = 100
LEVELS = ("easy", "normal")
TILES = [(a, b) for a in range(7) for b in range(a, 7)]


def pips(hand):
	return sum(a + b for a, b in hand)


class Game(object):
	PLAY, ROUND, MATCH = "play", "round", "match"

	def __init__(self, players=2, level=1, rng=None):
		self.players = max(2, min(4, players))
		self.level = level % len(LEVELS)
		self.rng = rng or random.Random()
		self.wins = [0] * self.players
		self.new_match()

	def new_match(self, players=None):
		if players is not None:
			self.players = max(2, min(4, players))
			self.wins = [0] * self.players
		self.score = [0] * self.players
		self.round = 0
		self.starter = None
		self.winner = None
		self.new_round()

	def new_round(self):
		tiles = list(TILES)
		self.rng.shuffle(tiles)
		per = 7 if self.players == 2 else 5
		self.hands = [sorted(tiles[i * per:(i + 1) * per]) for i in range(self.players)]
		self.boneyard = tiles[self.players * per:]
		self.line = []              # tiles as (left, right) in the order they lie
		self.root = 0               # the place in line of the first tile played
		self.passes = 0
		self.lacks = [set() for p in range(self.players)]   # numbers a player was seen not to have
		self.last = None
		self.round += 1
		self.round_winner = None
		self.round_points = 0
		self.blocked = False
		self.forced = None
		if self.starter is None:
			# the first round: the highest double starts, and must be played
			best = None
			for p, hand in enumerate(self.hands):
				for t in hand:
					key = (t[0] == t[1], t[0] + t[1])
					if best is None or key > best[0]:
						best = (key, p, t)
			self.turn = best[1]
			self.forced = best[2]
		else:
			self.turn = self.starter
		self.state = self.PLAY

	# ---- questions -----------------------------------------------------
	def ends(self):
		if not self.line:
			return None
		return self.line[0][0], self.line[-1][1]

	def sides(self, tile):
		"""Where a tile can go: a list of "L" / "R" (both for the first tile)."""
		if self.forced is not None:
			return ["R"] if tile == self.forced else []
		ends = self.ends()
		if ends is None:
			return ["R"]
		out = []
		if ends[0] in tile:
			out.append("L")
		if ends[1] in tile:
			out.append("R")
		if len(out) == 2 and ends[0] == ends[1]:
			out = ["R"]               # the same either way
		return out

	def playable(self, player=None):
		p = self.turn if player is None else player
		return [i for i, t in enumerate(self.hands[p]) if self.sides(t)]

	def must_draw(self):
		return not self.playable() and bool(self.boneyard)

	def must_pass(self):
		return not self.playable() and not self.boneyard

	# ---- moves -----------------------------------------------------------
	def play(self, index, side="R"):
		if self.state != self.PLAY:
			return False
		hand = self.hands[self.turn]
		tile = hand[index]
		sides = self.sides(tile)
		if not sides:
			return False
		if side not in sides:
			side = sides[0]
		self.line, self.root, k = with_tile(self.line, self.root, tile, side)
		del hand[index]
		self.forced = None
		self.passes = 0
		self.last = (self.turn, tile, side)
		if not hand:
			self.end_round(self.turn)
		else:
			self.next_turn()
		return True

	def draw(self):
		"""Take a tile from the boneyard (only when nothing fits)."""
		if self.state != self.PLAY or not self.must_draw():
			return None
		ends = self.ends()
		if ends:
			self.lacks[self.turn].update(ends)
		tile = self.boneyard.pop()
		self.hands[self.turn].append(tile)
		self.hands[self.turn].sort()
		return tile

	def pass_turn(self):
		if self.state != self.PLAY or not self.must_pass():
			return False
		ends = self.ends()
		if ends:
			self.lacks[self.turn].update(ends)
		self.passes += 1
		self.last = (self.turn, None, None)
		if self.passes >= self.players:
			# nobody can play: the lightest hand wins
			counts = [pips(h) for h in self.hands]
			low = min(counts)
			best = [p for p in range(self.players) if counts[p] == low]
			self.blocked = True
			self.end_round(best[0] if len(best) == 1 else None)
		else:
			self.next_turn()
		return True

	def next_turn(self):
		self.turn = (self.turn + 1) % self.players

	def end_round(self, winner):
		self.state = self.ROUND
		self.round_winner = winner
		if winner is None:
			self.round_points = 0
			return
		points = sum(pips(h) for p, h in enumerate(self.hands) if p != winner)
		if self.blocked:
			points -= pips(self.hands[winner])
		self.round_points = max(0, points)
		self.score[winner] += self.round_points
		self.starter = winner
		if self.score[winner] >= TARGET:
			self.state = self.MATCH
			self.winner = winner
			self.wins[winner] += 1

	def next_round(self):
		if self.state == self.ROUND:
			if self.starter is None:
				self.starter = 0
			self.new_round()

	# ---- the computer ------------------------------------------------------
	def computer_move(self):
		"""(index, side) for the player in turn, or None (draw / pass)."""
		p = self.turn
		hand = self.hands[p]
		options = [(i, s) for i in self.playable(p) for s in self.sides(hand[i])]
		if not options:
			return None
		if self.level == 0:
			return self.rng.choice(options)
		nxt = (p + 1) % self.players
		best = None
		for i, s in options:
			a, b = hand[i]
			rest = hand[:i] + hand[i + 1:]
			ends = list(self.ends() or (a, b))
			if self.line:
				if s == "L":
					ends[0] = b if a == ends[0] else a
				else:
					ends[1] = b if a == ends[1] else a
			value = a + b + (6 if a == b else 0)
			# keep numbers to answer with, and leave ends the next player lacks
			value += 2 * sum(1 for e in ends for t in rest if e in t)
			value += 5 * sum(1 for e in ends if e in self.lacks[nxt])
			value += self.rng.random()
			if best is None or value > best[0]:
				best = (value, i, s)
		return best[1], best[2]

	def computer_turn(self):
		"""Play one step for a computer player; returns what happened."""
		move = self.computer_move()
		if move is not None:
			self.play(*move)
			return "play"
		if self.must_draw():
			self.draw()
			return "draw"
		self.pass_turn()
		return "pass"


# ---- the line on the table -------------------------------------------------
HALF_W = 15                   # the table is 30 units wide; a tile is 2 x 1 units


def layout(line, root, half=HALF_W):
	"""Where the tiles of the line lie: a list (same order as line) of
	(x, y, w, h, key) in table units from the middle of the table; key is
	"h_a_b" (a on the left) or "v_a_b" (a at the top).  The first tile played
	stays in the middle; the right arm runs right and turns down at the edge,
	the left arm runs left and turns up.  Doubles lie across the line."""
	if not line:
		return []
	a, b = line[root]
	if a == b:
		first = (-0.5, -1.0, 1, 2, "v_%d_%d" % (a, b))
	else:
		first = (-1.0, -0.5, 2, 1, "h_%d_%d" % (a, b))
	right = _arm(line[root + 1:], first[0] + first[2], 1, a == b, half)
	left = _arm([(y, x) for x, y in reversed(line[:root])], first[0], -1, a == b, half)
	return list(reversed(left)) + [first] + right


def with_tile(line, root, tile, side):
	"""The line and root after tile is played on side, and the tile's place."""
	a, b = tile
	if not line:
		return [(a, b)], 0, 0
	if side == "L":
		end = line[0][0]
		return [(a, b) if b == end else (b, a)] + list(line), root + 1, 0
	end = line[-1][1]
	return list(line) + [(a, b) if a == end else (b, a)], root, len(line)


def _arm(tiles, edge, dx, cross, half):
	"""Lay tiles (each (inner, outer) pips) from edge in direction dx; the arm
	turns away from the middle row (down for dx > 0, up for dx < 0)."""
	out = []
	dy = dx
	yc = 0.0
	for p, q in tiles:
		double = p == q
		need = 1 if double else 2
		if abs(edge + dx * need) <= half + 1e-9:
			x0 = min(edge, edge + dx * need)
			if double:
				out.append((x0, yc - 1.0, 1, 2, "v_%d_%d" % (p, q)))
			else:
				out.append((x0, yc - 0.5, 2, 1, "h_%d_%d" % ((p, q) if dx > 0 else (q, p))))
			edge += dx * need
			cross = double
			continue
		# the corner: along the line, under (or over) the last end
		col = min(edge, edge - dx)
		start = yc + dy * (1.0 if cross else 0.5)
		y0 = min(start, start + dy * 2)
		out.append((col, y0, 1, 2, "v_%d_%d" % ((p, q) if dy > 0 else (q, p))))
		yc = start + dy * 1.5
		edge = edge - dx
		dx = -dx
		cross = False
	return out
