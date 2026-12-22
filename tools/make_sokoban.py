#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Makes the levels of the Sokoban game (src/E2games/sokoban_levels.py).  Each room is
# made at random; then the boxes are pulled away from their places in every
# possible way, and the position that needs the most pushes becomes the level.
# So every level can be solved, and the fewest pushes are known.
# Usage: python3 tools/make_sokoban.py
import os
import random
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = ((0, -1), (0, 1), (-1, 0), (1, 0))
# boxes, inner columns, inner rows, floor places, levels
PLAN = ((1, 5, 4, 14, 2), (2, 6, 5, 18, 8), (3, 7, 6, 24, 14), (4, 8, 6, 25, 16))
TRIES = 400


def room(rng, w, h, size):
	"""A connected room of about `size` places, cut out in small pieces."""
	shapes = [((0, 0), (1, 0)), ((0, 0), (0, 1)), ((0, 0), (1, 0), (0, 1)), ((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 0), (2, 0)),
		((0, 0), (0, 1), (0, 2)), ((0, 0), (1, 0), (0, 1), (1, 1))]
	floor = {(w // 2, h // 2)}
	for k in range(400):
		if len(floor) >= size:
			break
		x, y = rng.choice(sorted(floor))
		dx, dy = rng.choice(STEPS)
		piece = [(x + dx + a, y + dy + b) for a, b in rng.choice(shapes)]
		if all(0 <= a < w and 0 <= b < h for a, b in piece):
			floor |= set(piece)
	return floor


def reach(floor, boxes, start):
	found, todo = {start}, [start]
	while todo:
		x, y = todo.pop()
		for dx, dy in STEPS:
			p = (x + dx, y + dy)
			if p in floor and p not in boxes and p not in found:
				found.add(p)
				todo.append(p)
	return found


def hardest(floor, goals, limit=150000):
	"""The position that is the most pushes away: (pushes, boxes, player)."""
	first = frozenset(goals)
	seen, layer = {}, []
	for p in sorted(floor - first):
		area = min(reach(floor, first, p))
		if (first, area) not in seen:
			seen[(first, area)] = 0
			layer.append((first, area))
	depth, last = 0, None
	while layer:
		last = [(depth, boxes, man) for boxes, man in layer]
		after = []
		for boxes, man in layer:
			area = reach(floor, boxes, man)
			for x, y in boxes:
				for dx, dy in STEPS:
					near, far = (x + dx, y + dy), (x + 2 * dx, y + 2 * dy)
					if near in area and far in floor and far not in boxes:
						new = boxes - {(x, y)} | {near}
						state = (new, min(reach(floor, new, far)))
						if state not in seen:
							seen[state] = depth + 1
							after.append(state)
		if len(seen) > limit:
			return None
		layer = after
		depth += 1
	# a level where few boxes start on their places
	return max(last, key=lambda s: len(s[1] - first))


def text(floor, goals, boxes, man):
	xs, ys = [x for x, y in floor], [y for x, y in floor]
	rows = []
	for y in range(min(ys) - 1, max(ys) + 2):
		row = ""
		for x in range(min(xs) - 1, max(xs) + 2):
			p = (x, y)
			if p not in floor:
				near = any((x + a, y + b) in floor for a in (-1, 0, 1) for b in (-1, 0, 1))
				row += "#" if near else " "
			elif p in boxes:
				row += "*" if p in goals else "$"
			elif p == man:
				row += "+" if p in goals else "@"
			else:
				row += "." if p in goals else " "
		rows.append(row.rstrip())
	return "\n".join(rows)


def attempt(job):
	n, w, h, size, seed = job
	rng = random.Random(seed * 1000 + n)
	floor = room(rng, w, h, size)
	best = None
	for k in range(2):
		if len(floor) < size - 2:
			return None
		goals = set(rng.sample(sorted(floor), n))
		got = hardest(floor, goals)
		if got and not (got[1] & goals) and (best is None or got[0] > best[0]):
			best = (got[0], n, text(floor, goals, got[1], got[2]))
	return best


def main():
	levels = []
	with Pool() as pool:
		for n, w, h, size, count in PLAN:
			found = [r for r in pool.map(attempt, [(n, w, h, size, seed) for seed in range(TRIES)], 1) if r]
			found.sort()
			# not only the hardest ones: spread over the best fifth
			found = found[len(found) * 4 // 5:]
			levels += [found[i * (len(found) - 1) // max(1, count - 1)] for i in range(count)]
	levels = sorted(set(levels), key=lambda v: (v[0] + v[1] * 4))
	with open(os.path.join(HERE, "..", "src", "E2games", "sokoban_levels.py"), "w", encoding="utf-8", newline="\n") as f:
		f.write("# -*- coding: utf-8 -*-\n# SPDX-License-Identifier: GPL-3.0-or-later\n# Made by tools/make_sokoban.py: (fewest pushes, level)\nLEVELS = (\n")
		for pushes, n, level in levels:
			f.write("\t(%d, %r),\n" % (pushes, level))
		f.write(")\n")
	print(len(levels), "levels, pushes:", [v[0] for v in levels])


if __name__ == "__main__":
	main()
