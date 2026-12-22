# SPDX-License-Identifier: GPL-3.0-or-later
# Turning Rings: every level starts unsolved and can be solved (the scramble
# turned back), links turn the linked rings, undo and restart.
import os
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import rings_engine as re_

start = time.time()
for level in range(1, 31):
	for seed in range(20):
		g = re_.Game(level, seed)
		rings, segs, cols, links, moves = re_.level_setup(level)
		assert g.rings == rings and g.segments == segs and len(set(g.pattern)) == cols and len(g.links) == links
		assert g.state == g.PLAY and not g.solved()
		for ring, step in reversed(g.scramble):
			g.turn(ring, -step)
		assert g.state == g.SOLVED and g.moves <= len(g.scramble) and g.best == level
		assert g.turn(0, 1) is None                   # solved: no more turns
	# links: a driven ring turns with its driver
	g = re_.Game(level, 99)
	for a, b, sign in g.links:
		before = list(g.offsets)
		turns = g.turn(a, 1)
		assert turns[b] == sign * turns[a] and g.offsets[b] == (before[b] + sign * turns[a]) % g.segments
		g.undo()
		assert g.offsets == before
g = re_.Game(5, 3)
first = list(g.offsets)
g.turn(1, 1)
g.turn(2, -1)
assert g.offsets != first
g.restart()
assert g.offsets == first and g.moves == 0 and not g.history
g.choose(1)
assert g.ring == 0
g.next_level()
assert g.level == 6
print("turning rings engine ok (%.1f s)" % (time.time() - start))
