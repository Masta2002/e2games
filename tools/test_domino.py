# SPDX-License-Identifier: GPL-3.0-or-later
# Plays many dominoes matches between computer players and checks the rules
# and the line on the table.
import os
import random
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import domino_engine as de

assert len(de.TILES) == 28 and de.pips(de.TILES) == 168


def check_line(g):
	for x, y in zip(g.line, g.line[1:]):
		assert x[1] == y[0], g.line
	# the tiles on the table: inside it and never on top of each other
	lay = de.layout(g.line, g.root)
	for i, (x, y, w, h, key) in enumerate(lay):
		assert -de.HALF_W <= x and x + w <= de.HALF_W and -5.5 <= y and y + h <= 5.5, lay[i]
		for X, Y, W, H, k in lay[:i]:
			assert not (x < X + W and X < x + w and y < Y + H and Y < y + h), (lay[i], (X, Y, W, H))
	tiles = [tuple(sorted(t)) for t in g.line] + [t for h in g.hands for t in h] + list(g.boneyard)
	assert sorted(tiles) == sorted(de.TILES)


start = time.time()
rounds = blocked = 0
for seed in range(300):
	players = 2 + seed % 3
	g = de.Game(players, seed % 2, random.Random(seed))
	per = 7 if players == 2 else 5
	assert all(len(h) == per for h in g.hands) and len(g.boneyard) == 28 - per * players
	assert g.forced is not None and g.forced in g.hands[g.turn]
	steps = 0
	while g.state != g.MATCH:
		if g.state == g.ROUND:
			rounds += 1
			blocked += g.blocked
			g.next_round()
			assert g.state == g.PLAY and g.forced is None and not g.line
			continue
		before = sum(len(h) for h in g.hands)
		what = g.computer_turn()
		check_line(g)
		if what == "play":
			assert sum(len(h) for h in g.hands) == before - 1
		elif what == "draw":
			assert sum(len(h) for h in g.hands) == before + 1
		steps += 1
		assert steps < 20000
	assert max(g.score) >= de.TARGET and g.score[g.winner] == max(g.score) and g.wins[g.winner] == 1

# both ends: a tile that fits both can go either way
g = de.Game(2, 1, random.Random(1))
g.forced = None
g.line = [(3, 5)]
g.hands[g.turn] = [(3, 5), (0, 1)]
assert g.sides((3, 5)) == ["L", "R"] and g.sides((0, 1)) == []
g.play(0, "L")
assert g.line == [(5, 3), (3, 5)] and g.last[2] == "L"
# nothing fits: draw, and a pass only with an empty boneyard
g.hands[g.turn] = [(0, 1)]
g.boneyard = [(6, 6), (2, 5)]
assert g.must_draw() and not g.pass_turn()
assert g.draw() == (2, 5) and not g.must_draw() and g.playable() == [1]
print("domino engine ok (%d rounds, %d blocked, %.1f s)" % (rounds, blocked, time.time() - start))
