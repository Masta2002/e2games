# SPDX-License-Identifier: GPL-3.0-or-later
# Minefield rules: a safe first square, flood opening, marking, opening around
# a number, winning and losing; a simple solver plays many games.
import os
import random
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import sweeper_engine as se

start = time.time()
wins = losses = 0
for seed in range(300):
	level = seed % 3
	g = se.Game(level, random.Random(seed))
	w, h, m = se.LEVELS[level]
	assert g.state == g.READY and not g.mines
	first = (seed % w, (seed // 3) % h)
	done = g.open(first)
	assert len(g.mines) == m and first not in g.mines and not any(c in g.mines for c in g.around(first))
	assert first in done and g.count(first) == 0 and len(done) > 1
	# a solver with the two simple rules; it guesses when stuck
	rng = random.Random(seed)
	while g.state == g.PLAY:
		moved = False
		for c in list(g.opened):
			n = g.count(c)
			hidden = [x for x in g.around(c) if x not in g.opened]
			flagged = [x for x in hidden if x in g.flags]
			if n and len(hidden) == n and len(flagged) < n:
				for x in hidden:
					if x not in g.flags:
						assert x in g.mines
						g.flag(x)
				moved = True
			elif n and len(flagged) == n and len(hidden) > n:
				before = len(g.opened)
				g.open(c)
				assert g.state != g.LOST and len(g.opened) > before
				moved = True
		if not moved and g.state == g.PLAY:
			hidden = [(x, y) for y in range(h) for x in range(w) if (x, y) not in g.opened and (x, y) not in g.flags]
			g.open(rng.choice(hidden))
	if g.state == g.WON:
		wins += 1
		assert g.flags == g.mines and len(g.opened) == w * h - m and g.mines_left() == 0
	else:
		losses += 1
		assert g.hit in g.mines
		assert g.open((0, 0)) == [] and not g.flag((0, 0))

g = se.Game(0, random.Random(1))
g.open((4, 4))
c = [x for x in [(x, y) for y in range(9) for x in range(9)] if x not in g.opened][0]
assert g.flag(c) and c in g.flags and g.mines_left() == 9
assert g.open(c) == []                # a marked square is not opened
assert g.flag(c) and c not in g.flags
g.tick(5)
assert g.seconds == 5
g.new_game(2)
assert (g.w, g.h) == (24, 14) and g.state == g.READY and g.seconds == 0
print("minefield engine ok (%d won, %d lost, %.1f s)" % (wins, losses, time.time() - start))
