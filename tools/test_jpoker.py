#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import jpoker_engine as je


def cards(text):
	ranks = {"A": 1, "T": 10, "J": 11, "Q": 12, "K": 13}
	return [(0, 0) if c == "**" else (ranks.get(c[0]) or int(c[0]), "shdc".index(c[1])) for c in text.split()]


for text, kind in (("As Ks Qs Js Ts", "royal"), ("As Ks ** Js Ts", "jokerroyal"), ("9s Ks Qs Js Ts", "straightflush"),
		("As 2s 3s 4s **", "straightflush"), ("7s 7h 7d 7c **", "five"), ("7s 7h 7d 7c 2s", "four"), ("7s 7h 7d ** 2s", "four"),
		("7s 7h 2d 2c **", "fullhouse"), ("7s 7h 7d 2c 2s", "fullhouse"), ("2s 9s Ks 4s **", "flush"), ("As 2h 3s 4s 5s", "straight"),
		("Ah Ks ** Js Ts", "straight"), ("Ks Ah 2s 3s 4s", None), ("7s 7h ** 3c 2s", "three"), ("7s 7h 3d 3c 2s", "twopair"),
		("7s 7h 4d 3c 2s", None), ("7s 9h 4d ** 2s", None)):
	assert je.rate(cards(text)) == kind, (text, je.rate(cards(text)))
for text, held in (("As Ks Qs Js 2h", {0, 1, 2, 3}), ("7s 7h 4d 3c 2s", {0, 1}), ("7s 7h ** 3c 2s", {0, 1, 2}), ("2s 9s Ks 4s Ah", {0, 1, 2, 3}),
		("7s 7h 3d 3c 2s", {0, 1, 2, 3}), ("5s 6h 7d 8c Ks", {0, 1, 2, 3}), ("** 2h 9d Jc 6s", {0}), ("7s 7h 7d ** 2s", {0, 1, 2, 3})):
	assert je.advice(cards(text)) == held, (text, je.advice(cards(text)))

g = je.Game(rng=random.Random(2))
assert g.deal() and g.chips == 199 and not g.deal()
g.toggle(0)
keep = g.cards[0]
g.held = {0}
g.draw()
assert g.cards[0] == keep and len(set(g.cards)) == 5
g.state, g.win = je.WON, 8
assert g.collect(half=True) and g.win == 4 and g.state == je.WON
before = g.chips
r = g.guess(True)
assert g.win == (8 if r else 0) and (g.state == je.DOUBLE) == r
# a win above the limit is not doubled any more, half of it can be
g.state, g.win = je.WON, 2 * je.MAX_DOUBLE
assert not g.canDouble() and g.guess(True) is None and g.win == 2 * je.MAX_DOUBLE and g.state == je.WON
assert g.collect(half=True) and g.canDouble() and g.guess(True) is not None
# the card of a doubling that was won is gone when the win is taken
g.state, g.win, g.last = je.DOUBLE, 16, (9, 0)
assert g.collect() and g.state == je.BET and g.last is None and g.win == 0

# what comes back in the long run when the machine chooses the cards
g = je.Game(chips=10 ** 9, rng=random.Random(4))
n = 60000
for k in range(n):
	g.deal(hold=True)
	g.draw()
	g.collect()
back = 1 + (g.chips - 10 ** 9) / float(n)
assert 0.80 < back < 1.10, back
print("joker poker engine ok, pays back %.2f" % back)
