#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import tanks_engine as te

for seed in range(50):
	g = te.Game(rng=random.Random(seed))
	assert len(g.ground) == te.COLUMNS and min(g.ground) >= 60 and g.x[1] - g.x[0] > 300

g = te.Game(rng=random.Random(1))
g.ground = [100] * te.COLUMNS
g.x, g.wind = [100, 700], 0
assert g.fire() and not g.fire()
g.state = te.AIM
g.explode(400, 100)
assert min(g.ground) < 70 and g.health == [100, 100] and g.ground[0] == 100
g.endTurn()
assert g.state == te.AIM and g.turn == 1
g.explode(700, 110)
assert g.health[1] == 55 and g.health[0] == 100
g.health[1] = 10
g.explode(700, 110)
g.endTurn()
assert g.state == te.OVER and g.roundWinner == 0 and g.wins == [1, 0]
g.newRound()
assert g.turn == 1 and g.health == [100, 100]


def match(levels, seed):
	g = te.Game(True, 1, random.Random(seed))
	n = slowest = 0
	while g.winner() is None:
		if g.state == te.AIM:
			g.level = levels[g.turn]
			t = time.time()
			g.aim()
			slowest = max(slowest, time.time() - t)
			g.fire()
			n += 1
			assert n < 1500, "no end"
		elif g.state == te.FLY:
			g.tick(0.1)
		elif g.state == te.BANG:
			g.endTurn()
		else:
			g.newRound()
	return g.winner(), n, slowest


def firstShots(level):
	"""How many of 100 first shots of the computer hit."""
	hits = 0
	for seed in range(300):
		g = te.Game(True, level, random.Random(seed))
		g.turn = 1
		g.aim()
		g.fire()
		while g.state == te.FLY:
			g.tick(0.1)
		hits += g.health[0] < 100
	return hits / 3.0


rates = [firstShots(level) for level in range(3)]
assert 20 < rates[0] < 40 and 47 < rates[1] < 67 and 62 < rates[2] < 79, rates

wins, slowest, shots = 0, 0, 0
for seed in range(10):
	w, n, s = match((2, 0) if seed % 2 else (0, 2), seed)
	wins += w == (0 if seed % 2 else 1)
	slowest = max(slowest, s)
	shots += n
assert wins >= 8, wins
print("tanks engine ok, first shots that hit: %.0f, %.0f, %.0f %%, hard won" % tuple(rates), wins, "of 10, shots", shots, "slowest aim %.2f s" % slowest)
