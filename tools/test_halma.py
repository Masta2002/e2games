#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import halma_engine as he

assert len(he.HOLES) == 121 and len(he.TOP) == len(he.BOTTOM) == 10 and he.FAR[0][120] == 16
for a in range(121):
	for d, b in enumerate(he.NEAR[a]):
		assert b is None or (a in he.NEAR[b] and he.FAR[a][b] == 1)
g = he.Game(random.Random(1))
assert len(g.moves()) == 14 and g.winner() is None
start = list(g.board)
way = [w for w in g.moves() if len(w) == 2 and he.FAR[w[0]][w[1]] == 2][0]
g.play(way)
assert g.side == he.BLACK and g.undo() and g.board == start
# a chain of jumps
g.board = [0] * 121
a = he.INDEX[(8, 4)]
for c in (6, 10, 14):
	g.board[he.INDEX[(8, c)]] = -1
g.board[a] = 1
assert g.targets(a)[he.INDEX[(8, 16)]] == tuple(he.INDEX[(8, c)] for c in (4, 8, 12, 16))
# the goal is full although one peg of the other side stayed there
for i in range(121):
	g.board[i] = 0
for i in he.TOP:
	g.board[i] = 1
g.board[0] = -1
assert g.winner() == he.WHITE

slowest, lengths, wins = 0, [], [0, 0]
for seed in range(6):
	g = he.Game(random.Random(seed))
	levels = {he.WHITE: 2, he.BLACK: 0} if seed % 2 else {he.WHITE: 0, he.BLACK: 2}
	while g.winner() is None:
		t = time.time()
		g.play(g.bestMove(levels[g.side]))
		slowest = max(slowest, time.time() - t)
		assert g.count < 400, "no end"
	lengths.append(g.count)
	wins[levels[g.winner()] == 2] += 1
assert wins[1] >= 5, wins
for level in (0, 1, 2):
	g = he.Game(random.Random(level))
	while g.winner() is None:
		g.play(g.bestMove(level))
		assert g.count < 400, "no end"
print("halma engine ok, hard won", wins[1], "of 6, moves", lengths, "slowest %.2f s" % slowest)
