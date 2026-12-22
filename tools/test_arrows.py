# SPDX-License-Identifier: GPL-3.0-or-later
# Arrow Escape: every puzzle can be cleared by sending free arrows out, the
# arrows never overlap, and blocked choices cost hearts.
import os
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import arrows_engine as ae

start = time.time()
fills = []
for level in range(1, 21):
	g = ae.Game(level)
	n = g.n
	assert ae.MIN_SIZE <= n <= ae.MAX_SIZE and n == ae.size_for(level)
	cells = [c for a in g.arrows for c in a.cells]
	assert len(cells) == len(set(cells)), "arrows overlap"
	assert all(0 <= x < n and 0 <= y < n for x, y in cells)
	assert all(len(a.cells) >= 2 for a in g.arrows)
	fills.append(len(cells) / float(n * n))
	while g.state == g.PLAY:
		free = g.free_arrows()
		assert free, "level %d can not be cleared" % level
		assert g.choose(free[0].head())[0] == "out"
	assert g.state == g.CLEARED and g.hearts == ae.HEARTS and g.best == level
g = ae.Game(3)
blocked = [a for a in g.arrows if g.blocker(a) is not None][0]
for k in range(ae.HEARTS):
	assert g.choose(blocked.cells[0])[0] == "blocked"
assert g.state == g.OVER and g.choose(blocked.cells[0]) is None
g.restart()
assert g.state == g.PLAY and g.hearts == ae.HEARTS
h = g.hint()
assert h is not None and g.blocker(h) is None and g.hints == 1
g.move(-99, -99)
assert g.cursor == (0, 0)
g.next_level()
assert g.level == 4
print("arrow escape engine ok (fill %d%%-%d%%, 20 levels in %.1f s)" % (min(fills) * 100, max(fills) * 100, time.time() - start))
