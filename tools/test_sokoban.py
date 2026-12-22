#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Checks the rules, and that every level can really be solved with the number of
# pushes written next to it.
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import sokoban_engine as se
from sokoban_levels import LEVELS

g = se.Game(0, "######\n#@$ .#\n######")
assert g.cols == 6 and not g.step(-1, 0) and g.step(1, 0) and g.man == (2, 1) and g.pushes == 1 and not g.solved()
assert g.step(1, 0) and g.solved() and not g.step(-1, 0)
assert g.undo() and g.undo() and not g.undo() and g.man == (1, 1) and g.boxes == {(2, 1)} and g.moves == g.pushes == 0
g = se.Game(0, "#####\n#@$$#\n#.. #\n#####")
assert not g.step(1, 0) and g.stuck()


def solve(g):
	"""Fewest pushes, by looking at every position from the start."""
	floor = g.floor()

	def area(boxes, man):
		found, todo = {man}, [man]
		while todo:
			x, y = todo.pop()
			for dx, dy in se.STEPS:
				p = (x + dx, y + dy)
				if p in floor and p not in boxes and p not in found:
					found.add(p)
					todo.append(p)
		return found
	first = frozenset(g.boxes)
	seen, layer, depth = {(first, min(area(first, g.man)))}, [(first, g.man)], 0
	while layer:
		after = []
		for boxes, man in layer:
			if boxes == g.goals:
				return depth
			free = area(boxes, man)
			for x, y in boxes:
				for dx, dy in se.STEPS:
					to = (x + dx, y + dy)
					if (x - dx, y - dy) in free and to in floor and to not in boxes:
						new = boxes - {(x, y)} | {to}
						state = (new, min(area(new, (x, y))))
						if state not in seen:
							seen.add(state)
							after.append((new, (x, y)))
		layer = after
		depth += 1
	return None


def check(item):
	number, (pushes, text) = item
	g = se.Game(number, text)
	assert len(g.boxes) == len(g.goals) and not g.solved() and g.cols <= 12 and g.rows <= 10, number
	assert g.boxes | g.goals <= g.floor(), number
	assert solve(g) == pushes, number
	rng = random.Random(number)
	for k in range(300):
		g.step(*rng.choice(sorted(se.STEPS)))
	while g.undo():
		pass
	assert (g.man, tuple(sorted(g.boxes))) == g.start
	return True


if __name__ == "__main__":
	from multiprocessing import Pool
	assert len({text for pushes, text in LEVELS}) == len(LEVELS) >= 40
	with Pool() as pool:
		assert all(pool.map(check, list(enumerate(LEVELS)), 1))
	print("sokoban engine ok, %d levels solved" % len(LEVELS))
