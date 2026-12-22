#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import memory_engine as me

for size, (c, r) in enumerate(me.SIZES):
	g = me.Game(size, rng=random.Random(size))
	assert len(g.cards) == c * r and all(g.cards.count(k) == 2 for k in g.cards)
g = me.Game(0, players=2, rng=random.Random(1))
a = 0
b = g.cards.index(g.cards[0], 1)
other = [p for p in range(16) if p not in (a, b)]
assert g.turnUp(a) and not g.turnUp(a) and g.turnUp(b) and not g.turnUp(other[0])
assert g.settle() and g.score == [1, 0] and g.turn == 0 and not g.turnUp(a)
x = other[0]
y = [p for p in other if g.cards[p] != g.cards[x]][0]
assert g.turnUp(x) and g.turnUp(y) and not g.settle() and g.turn == 1 and g.moves == 2

# the computer against a player who only guesses; better memory needs fewer moves
used = []
for level in range(3):
	moves = wins = 0
	for seed in range(40):
		g = me.Game(1, computer=True, level=level, rng=random.Random(seed))
		rng = random.Random(seed + 100)
		while not g.over():
			for k in range(2):
				if g.turn == 1:
					assert g.turnUp(g.computerCard())
				else:
					assert g.turnUp(rng.choice([p for p in range(24) if g.taken[p] is None and p not in g.open]))
			g.settle()
		assert sum(g.score) == 12
		wins += g.winner() == 1
	used.append(wins)
assert used[2] >= 36 and used[0] <= used[2], used
print("memory engine ok, computer won", used, "of 40")
