#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import blackjack_engine as be

assert be.value([(1, 0), (13, 0)]) == (21, True) and be.value([(1, 0), (1, 1), (9, 0)]) == (21, True)
assert be.value([(1, 0), (13, 0), (5, 0)]) == (16, False) and be.blackjack([(1, 0), (10, 0)])


def game(*cards):
	"""A round with the given cards: player, player, dealer, dealer, next ones."""
	g = be.Game(rng=random.Random(1))
	g.shuffle()
	g.shoe += [(r, 0) for r in reversed(cards)]
	assert g.deal()
	return g


g = game(1, 13, 9, 8)
assert g.state == be.DONE and g.chips == 1000 + 30                # 3 to 2
g = game(1, 13, 1, 12)
assert g.state == be.DONE and g.chips == 1000
g = game(10, 6, 1, 12)
assert g.state == be.DONE and g.chips == 980
g = game(10, 6, 10, 7, 10)
g.hit()
assert g.state == be.DONE and g.results == [0]
g = game(5, 6, 10, 6, 10, 10)
assert g.double() and g.state == be.DEALER and g.bets == [40]
while g.state == be.DEALER:
	g.dealerStep()
assert g.chips == 1040 and len(g.dealer) == 3
g = game(8, 8, 10, 7, 3, 10, 9)
assert g.canSplit() and g.advice() == "split" and g.split() and len(g.hands) == 2 and not g.canSplit()
assert g.hands == [[(8, 0), (3, 0)], [(8, 0), (10, 0)]]
g.hit()
assert g.hands[0][-1] == (9, 0) and g.stand() and g.active == 1 and g.stand()
while g.state == be.DEALER:
	g.dealerStep()
assert g.results == [40, 40] and g.chips == 1040

# basic strategy must lose only a little in the long run
g = be.Game(chips=10 ** 9, rng=random.Random(5))
n = 60000
for k in range(n):
	g.deal()
	while g.state == be.PLAY:
		assert getattr(g, g.advice())()
	while g.state == be.DEALER:
		g.dealerStep()
edge = (g.chips - 10 ** 9) / float(n * g.bet)
assert -0.03 < edge < 0.02, edge
g.chips = 5
g.deal()
assert g.chips >= 0
print("blackjack engine ok, player's edge %.3f" % edge)
