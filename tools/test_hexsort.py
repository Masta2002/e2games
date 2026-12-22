# SPDX-License-Identifier: GPL-3.0-or-later
# Hex Stacks: tiles are never lost or made, after every move no two
# neighbouring stacks have the same colour on top and no stack has ten of a
# colour on top; levels, clearing and the end of the game.
import os
import random
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import hexsort_engine as he

start = time.time()
for b in he.BOARDS:
	cells = he.cells_of(b)
	# every board is one piece
	seen, todo = {cells[0]}, [cells[0]]
	while todo:
		for n in he.neighbours(todo.pop()):
			if n in cells and n not in seen:
				seen.add(n)
				todo.append(n)
	assert len(seen) == len(cells)
assert sorted(he.neighbours((2, 3))) == sorted([(2, 2), (2, 4), (1, 2), (1, 3), (3, 2), (3, 3)])
assert sorted(he.neighbours((1, 3))) == sorted([(1, 2), (1, 4), (0, 3), (0, 4), (2, 3), (2, 4)])
games = cleared_levels = 0
for seed in range(150):
	level = 1 + seed % 9
	g = he.Game(level, seed)
	rng = random.Random(seed)
	tiles = sum(len(s) for s in g.stacks.values())
	moves = 0
	while g.state == g.PLAY and moves < 400:
		g.choose(rng.choice([i for i in range(he.OFFERS) if g.offers[i]]))
		empty = [c for c in g.cells if not g.stacks[c]]
		placed = len(g.offers[g.chosen])
		before = g.cleared
		steps = g.place(rng.choice(empty))
		assert steps is not None
		tiles += placed
		moves += 1
		on_board = sum(len(s) for s in g.stacks.values())
		assert on_board + g.cleared == tiles
		for c in g.cells:
			s = g.stacks[c]
			if s:
				assert he.top_run(s)[1] < he.CLEAR
				for n in he.neighbours(c):
					assert not (g.stacks.get(n) and g.stacks[n][-1] == s[-1]), (c, n)
		for what, data, snap in steps:
			assert what in ("move", "clear")
	games += 1
	if g.state == g.CLEARED:
		cleared_levels += 1
		assert g.cleared >= g.target and g.best == level
		g.next_level()
		assert g.level == level + 1 and g.cleared == 0 and g.state == g.PLAY
	else:
		assert g.state == g.OVER and all(g.stacks[c] for c in g.cells)
		assert g.place(g.cells[0]) is None
# a clear: nine red on a cell, one red put next to it
g = he.Game(1, 1)
for c in g.cells:
	g.stacks[c] = []
a, b = (2, 2), (2, 3)
g.stacks[a] = [1, 0, 0, 0, 0, 0, 0, 0, 0, 0]
g.offers[0] = [2, 0]
g.chosen = 0
steps = g.place(b)
assert [w for w, d, s in steps] == ["move", "clear"] and g.stacks[a] == [1] and g.stacks[b] == [2] and g.cleared == 10
# the cursor goes round the board
g.cursor = (2, 1)
g.move(0, -1)
assert g.cursor == (2, 5)
g.move(-1, 0)
assert g.cursor[0] == 1
print("hex stacks engine ok (%d games, %d levels cleared, %.1f s)" % (games, cleared_levels, time.time() - start))
