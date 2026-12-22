#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import mill_engine as me

assert len(set(me.PLACES)) == 24 and len(me.MILLS) == 16 and sum(len(n) for n in me.NEAR) == 64
for a in range(24):
	for b in me.NEAR[a]:
		assert a in me.NEAR[b]
		assert me.PLACES[a][0] == me.PLACES[b][0] or me.PLACES[a][1] == me.PLACES[b][1]
for mill in me.MILLS:
	assert len({me.PLACES[p][0] for p in mill}) == 1 or len({me.PLACES[p][1] for p in mill}) == 1

g = me.Game(random.Random(1))
for move in ((None, 0, None), (None, 8, None), (None, 1, None), (None, 9, None)):
	assert move in g.moves()
	g.play(move)
assert (None, 2, 8) in g.moves() and (None, 2, None) not in g.moves()
g.play((None, 2, 8))
assert g.men(me.BLACK) == 8 and g.hand[me.WHITE] == 6
assert g.undo() and g.board[8] == me.BLACK and g.board[2] == 0 and g.hand[me.WHITE] == 7
# men in a mill are safe while there are others
g = me.Game()
g.hand = {1: 0, -1: 0}
g.board = [0] * 24
for p in (0, 1, 3, 12, 13):
	g.board[p] = 1
for p in (8, 9, 10, 20):
	g.board[p] = -1
assert g.prey() == [20] and (3, 2) in g.steps() and g.closes(3, 2) and (3, 2, 20) in g.moves()
g.play((3, 2, 20))
assert g.flying(-1) and (8, 23) in g.steps()

wins = 0
for seed in range(8):
	rng = random.Random(seed)
	g = me.Game(random.Random(seed))
	mine = me.WHITE if seed % 2 else me.BLACK
	while g.winner() is None:
		g.play(g.bestMove(1) if g.side == mine and len(g.past) < 200 else rng.choice(g.moves()))
	wins += g.winner() == mine
assert wins >= 7, wins
print("mill engine ok, computer won", wins, "of 8")
