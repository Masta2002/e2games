#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import same_engine as se

g = se.Game(3, random.Random(1))
g.columns = [[0, 1], [0, 1], [2]]
assert g.group(0, 0) == {(0, 0), (1, 0)} and g.group(2, 0) == set() and g.take(2, 0) == 0
assert g.take(0, 0) == 2 and g.columns == [[1], [1], [2]] and g.score == 2 and not g.over()
assert g.take(1, 0) == 2 and g.columns == [[2]] and g.over() and g.left() == 1
assert g.undo() and g.undo() and not g.undo() and g.columns == [[0, 1], [0, 1], [2]] and g.score == 0
g.columns = [[1, 1]]
g.take(0, 0)
assert g.score == 2 + se.CLEAR_BONUS and g.over() and g.left() == 0
for seed in range(60):
	g = se.Game(3 + seed % 3, random.Random(seed))
	rng = random.Random(seed)
	while not g.over():
		before = g.left()
		c = rng.randrange(len(g.columns))
		n = g.take(c, rng.randrange(len(g.columns[c])))
		assert g.left() == before - n and all(g.columns)
print("same engine ok")
