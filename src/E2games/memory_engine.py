# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Memory: the rules and the computer player, without any screen code.
import random

SIZES = ((4, 4), (6, 4), (8, 5), (8, 6))          # columns, rows
# how likely the computer remembers a card it has seen: easy, normal, hard
MEMORY = (0.35, 0.7, 1.0)


class Game:
	def __init__(self, size=1, players=1, computer=False, level=1, pictures=24, rng=None):
		self.rng = rng or random.Random()
		self.cols, self.rows = SIZES[size]
		self.size = size
		self.players = 2 if computer else players
		self.computer = computer                     # player 2 is the computer
		self.level = level
		pairs = self.cols * self.rows // 2
		kinds = self.rng.sample(range(max(pictures, pairs)), pairs)
		self.cards = kinds * 2
		self.rng.shuffle(self.cards)
		self.taken = [None] * len(self.cards)        # player who took the card
		self.open = []
		self.turn = 0
		self.moves = 0
		self.score = [0] * self.players
		self.known = {}                              # place -> kind, what the computer remembers

	def over(self):
		return all(t is not None for t in self.taken)

	def turnUp(self, place):
		"""Turn one card face up; False when that is not possible."""
		if self.taken[place] is not None or place in self.open or len(self.open) >= 2:
			return False
		self.open.append(place)
		if self.computer and self.rng.random() < MEMORY[self.level]:
			self.known[place] = self.cards[place]
		return True

	def match(self):
		return len(self.open) == 2 and self.cards[self.open[0]] == self.cards[self.open[1]]

	def settle(self):
		"""After two cards: take the pair or turn both down; True for a pair."""
		if len(self.open) < 2:
			return False
		self.moves += 1
		pair = self.match()
		if pair:
			for place in self.open:
				self.taken[place] = self.turn
				self.known.pop(place, None)
			self.score[self.turn] += 1
		else:
			self.turn = (self.turn + 1) % self.players
		self.open = []
		return pair

	def computerCard(self):
		"""The card the computer turns up next."""
		free = [p for p in range(len(self.cards)) if self.taken[p] is None and p not in self.open]
		if self.open:
			kind = self.cards[self.open[0]]
			for p in free:
				if self.known.get(p) == kind:
					return p
		else:
			seen = {}
			for p in free:
				kind = self.known.get(p)
				if kind is not None:
					if kind in seen:
						return p
					seen[kind] = p
		new = [p for p in free if p not in self.known]
		return self.rng.choice(new or free)

	def winner(self):
		"""Player with the most pairs, None for a draw."""
		best = max(self.score)
		return self.score.index(best) if self.score.count(best) == 1 else None
