#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import dice_engine as de

for field, dice, want in ((de.ONES, [1, 1, 2, 3, 1], 3), (de.SIXES, [6, 6, 6, 6, 1], 24), (de.THREE, [2, 2, 2, 5, 6], 17), (de.THREE, [2, 2, 3, 5, 6], 0),
		(de.FOUR, [2, 2, 2, 2, 6], 14), (de.FULL, [2, 2, 3, 3, 3], 25), (de.FULL, [2, 2, 3, 3, 4], 0), (de.FULL, [5] * 5, 25),
		(de.SMALL, [1, 2, 3, 4, 6], 30), (de.SMALL, [1, 2, 3, 5, 6], 0), (de.SMALL, [3, 4, 4, 5, 6], 30), (de.LARGE, [2, 3, 4, 5, 6], 40),
		(de.LARGE, [1, 2, 3, 4, 6], 0), (de.FIVE, [4] * 5, 50), (de.CHANCE, [1, 2, 3, 4, 6], 16)):
	assert de.points(field, dice) == want, (field, dice)

g = de.Game(2, 0, rng=random.Random(1))
assert not g.write(0) and g.roll()
g.toggle(0)
first = g.dice[0]
assert g.roll() and g.dice[0] == first and g.roll() and not g.roll()
assert g.write(de.CHANCE) and g.turn == 1 and g.rolls == 0 and g.table[0][de.CHANCE] and not g.write(3)
g.table[0][:6] = [3, 6, 9, 12, 15, 18]
assert g.bonus(0) == 35

result = []
slowest = 0
for level in (0, 1):
	total = 0
	for seed in range(30):
		g = de.Game(0, 1, level, rng=random.Random(seed))
		while not g.over():
			g.roll()
			while True:
				t = time.time()
				todo = g.choose()
				slowest = max(slowest, time.time() - t)
				if isinstance(todo, list):
					g.held = todo
					assert g.roll()
				else:
					assert g.write(todo)
					break
		total += g.total(0)
	result.append(total // 30)
assert result[1] > 190 and result[0] < result[1] - 15, result
print("dice engine ok, computer's average", result, "slowest step %.2f s" % slowest)
