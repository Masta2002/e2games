# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Box Pusher: push all boxes onto the marked places.  A level is a text:
# # wall, . place, $ box, * box on a place, @ player, + player on a place.
STEPS = {(0, -1), (0, 1), (-1, 0), (1, 0)}


class Game:
	def __init__(self, number, text):
		self.number = number
		rows = text.split("\n")
		self.rows, self.cols = len(rows), max(len(r) for r in rows)
		self.walls, self.goals, self.boxes = set(), set(), set()
		for y, row in enumerate(rows):
			for x, ch in enumerate(row):
				if ch == "#":
					self.walls.add((x, y))
				if ch in ".*+":
					self.goals.add((x, y))
				if ch in "$*":
					self.boxes.add((x, y))
				if ch in "@+":
					self.man = (x, y)
		self.start = (self.man, tuple(sorted(self.boxes)))
		self.moves = self.pushes = 0
		self.look = (0, 1)
		self.past = []

	def floor(self):
		"""The places inside the walls."""
		found, todo = {self.start[0]}, [self.start[0]]
		while todo:
			x, y = todo.pop()
			for dx, dy in STEPS:
				p = (x + dx, y + dy)
				if p not in found and p not in self.walls and 0 <= p[0] < self.cols and 0 <= p[1] < self.rows:
					found.add(p)
					todo.append(p)
		return found

	def step(self, dx, dy):
		"""Go one step, pushing a box if there is one; False when blocked."""
		if self.solved():
			return False
		self.look = (dx, dy)
		x, y = self.man
		to, behind = (x + dx, y + dy), (x + 2 * dx, y + 2 * dy)
		if to in self.walls:
			return False
		pushed = to in self.boxes
		if pushed:
			if behind in self.walls or behind in self.boxes:
				return False
			self.boxes.remove(to)
			self.boxes.add(behind)
			self.pushes += 1
		self.past.append((self.man, to if pushed else None, behind))
		self.man = to
		self.moves += 1
		return True

	def undo(self):
		if not self.past:
			return False
		man, box, behind = self.past.pop()
		if box:
			self.boxes.remove(behind)
			self.boxes.add(box)
			self.pushes -= 1
		self.look = (self.man[0] - man[0], self.man[1] - man[1])
		self.man = man
		self.moves -= 1
		return True

	def restart(self):
		self.man, self.boxes = self.start[0], set(self.start[1])
		self.moves = self.pushes = 0
		self.past = []

	def solved(self):
		return self.boxes == self.goals

	def stuck(self):
		"""True when a box stands in a corner that is not a marked place."""
		for x, y in self.boxes - self.goals:
			if ((x - 1, y) in self.walls or (x + 1, y) in self.walls) and ((x, y - 1) in self.walls or (x, y + 1) in self.walls):
				return True
		return False
