# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Code Breaker: find the hidden row of colours.
# Original rules code.  Pure Python, no Enigma2 imports.
#
# After each guess you learn how many pegs have the right colour in the
# right place (black) and how many more have a right colour in the wrong
# place (white).
import random

# pegs, colours, colours may repeat, guesses
LEVELS = ((4, 6, False, 10), (4, 6, True, 10), (5, 8, True, 12))


def score(guess, secret):
	black = sum(1 for g, s in zip(guess, secret) if g == s)
	common = sum(min(guess.count(c), secret.count(c)) for c in set(guess))
	return black, common - black


class Game(object):
	PLAY, WON, LOST = "play", "won", "lost"

	def __init__(self, level=1, rng=None):
		self.rng = rng or random.Random()
		self.new_game(level)

	def new_game(self, level=None):
		if level is not None:
			self.level = level % len(LEVELS)
		self.pegs, self.colours, self.repeats, self.rows = LEVELS[self.level]
		if self.repeats:
			self.secret = [self.rng.randrange(self.colours) for i in range(self.pegs)]
		else:
			self.secret = self.rng.sample(range(self.colours), self.pegs)
		self.guesses = []            # (guess, black, white)
		self.current = [None] * self.pegs
		self.known = set()           # places shown as hints
		self.slot = 0
		self.state = self.PLAY

	def set(self, colour, slot=None):
		if self.state != self.PLAY:
			return
		slot = self.slot if slot is None else slot
		if slot in self.known:
			return
		self.current[slot] = colour

	def step(self, delta):
		"""Change the colour of the chosen place (empty -> first colour)."""
		c = self.current[self.slot]
		self.set(0 if c is None else (c + delta) % self.colours)

	def move(self, delta):
		self.slot = (self.slot + delta) % self.pegs

	def complete(self):
		return None not in self.current

	def submit(self):
		if self.state != self.PLAY or not self.complete():
			return None
		guess = list(self.current)
		black, white = score(guess, self.secret)
		self.guesses.append((guess, black, white))
		if black == self.pegs:
			self.state = self.WON
		elif len(self.guesses) >= self.rows:
			self.state = self.LOST
		# the next row starts as a copy of this one: change what you like
		self.slot = 0
		return black, white

	def hint(self):
		"""Show one place of the code; it stays filled in from then on."""
		if self.state != self.PLAY:
			return None
		places = [i for i in range(self.pegs) if i not in self.known]
		if len(places) <= 1:
			return None
		i = self.rng.choice(places)
		self.known.add(i)
		self.current[i] = self.secret[i]
		return i
