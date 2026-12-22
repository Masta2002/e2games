# SPDX-License-Identifier: GPL-3.0-or-later
# Code Breaker rules: the score of a guess, levels, hints, winning and losing;
# a player who keeps to the answers so far always finds the code in time on
# the first two levels.
import itertools
import os
import random
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import codebreak_engine as ce

assert ce.score([0, 1, 2, 3], [0, 1, 2, 3]) == (4, 0)
assert ce.score([0, 1, 2, 3], [3, 2, 1, 0]) == (0, 4)
assert ce.score([0, 0, 1, 1], [0, 1, 0, 2]) == (1, 2)
assert ce.score([1, 1, 1, 1], [1, 2, 3, 4]) == (1, 0)
assert ce.score([5, 5, 2, 2], [2, 5, 5, 5]) == (1, 2)

start = time.time()
for level in range(3):
	pegs, colours, repeats, rows = ce.LEVELS[level]
	for seed in range(30):
		g = ce.Game(level, random.Random(seed))
		assert len(g.secret) == pegs and all(0 <= c < colours for c in g.secret)
		if not repeats:
			assert len(set(g.secret)) == pegs
		assert g.submit() is None                     # not filled in yet
		if level == 2:
			# play to the end with a fixed guess: lost after the last row
			for i in range(pegs):
				g.set(0 if g.secret[0] != 0 else 1, i)
			while g.state == g.PLAY:
				g.submit()
			assert g.state == g.LOST and len(g.guesses) == rows
			continue
		pool = [list(p) for p in (itertools.product(range(colours), repeat=pegs) if repeats else itertools.permutations(range(colours), pegs))]
		rng = random.Random(seed)
		while g.state == g.PLAY:
			guess = rng.choice(pool)
			for i, c in enumerate(guess):
				g.set(c, i)
			b, w = g.submit()
			pool = [p for p in pool if ce.score(guess, p) == (b, w)]
		assert g.state == g.WON and g.guesses[-1][1] == pegs, (level, seed, len(g.guesses))

g = ce.Game(1, random.Random(4))
i = g.hint()
assert g.current[i] == g.secret[i] and i in g.known
g.slot = i
g.step(1)
assert g.current[i] == g.secret[i]     # a hint stays
g.move(1)
g.step(1)
assert g.current[g.slot] == 0
for k in range(2):
	g.hint()
assert g.hint() is None                                        # one place is always left to find
print("code breaker engine ok (%.1f s)" % (time.time() - start))
