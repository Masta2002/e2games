# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Quiz: questions from a text file, twelve in a round, from easy to
# hard, with two helps.
import os
import random

GROUPS = ("geo", "nat", "his", "kul", "spo", "tec", "all")
ROUND = (1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3)       # the level of each question
POINTS = {1: 100, 2: 200, 3: 300}
SECONDS = 30
ASK, SHOW, OVER = range(3)


def read(path):
	"""The questions of a file; a line that does not fit is left out."""
	found = []
	try:
		with open(path, "rb") as f:
			lines = f.read().decode("utf-8", "replace").splitlines()
	except OSError:
		return found
	for line in lines:
		parts = [part.strip() for part in line.split("|")]
		if len(parts) == 7 and parts[0] in GROUPS and parts[1] in ("1", "2", "3") and all(parts[2:]):
			found.append((parts[0], int(parts[1]), parts[2], parts[3], tuple(parts[4:])))
	return found


def load(folder, language):
	"""The questions in a language (English when there are none):
	[(group, level, question, right, (wrong, wrong, wrong))]"""
	return read(os.path.join(folder, "quiz_%s.txt" % language)) or read(os.path.join(folder, "quiz_en.txt"))


class Game:
	def __init__(self, questions, group=None, seen=(), rng=None):
		"""seen: questions of the last rounds, asked again only when needed."""
		self.rng = rng or random.Random()
		if not [q for q in questions if q[0] == group]:
			group = None                             # the file has no question of this group
		self.group = group
		self.round = []
		pool = [q for q in questions if group in (None, q[0])]
		self.rng.shuffle(pool)
		pool.sort(key=lambda q: q[2] in seen)        # new ones first
		for level in ROUND:
			fit = [q for q in pool if q not in self.round]
			if not fit:
				break
			self.round.append(min(fit, key=lambda q: abs(q[1] - level)))
		self.round.sort(key=lambda q: q[1])
		self.number = 0
		self.score = 0
		self.right = 0
		self.half = True                             # the helps are still there
		self.skip = True
		self.state = ASK
		self.ask()

	def ask(self):
		q = self.round[self.number]
		self.answers = [q[3]] + list(q[4])
		self.rng.shuffle(self.answers)
		self.gone = []
		self.given = None
		self.left = SECONDS

	def question(self):
		return self.round[self.number]

	def correct(self):
		return self.answers.index(self.question()[3])

	def answer(self, i):
		"""Give answer i (None: the time is over); True when it is right."""
		if self.state != ASK or i in self.gone:
			return None
		self.given = i
		good = i == self.correct()
		if good:
			self.right += 1
			self.score += POINTS[self.question()[1]] + self.left * 2
		self.state = SHOW
		return good

	def second(self):
		"""One second has gone by."""
		if self.state == ASK:
			self.left -= 1
			if self.left <= 0:
				self.answer(None)

	def next(self):
		if self.state != SHOW:
			return
		if self.number + 1 >= len(self.round):
			self.state = OVER
		else:
			self.number += 1
			self.state = ASK
			self.ask()

	def useHalf(self):
		"""Take two wrong answers away."""
		if self.state != ASK or not self.half:
			return False
		self.half = False
		self.gone = self.rng.sample([i for i in range(4) if i != self.correct()], 2)
		return True

	def useSkip(self, questions):
		"""Another question of the same level."""
		if self.state != ASK or not self.skip:
			return False
		now = self.question()
		fit = [q for q in questions if q not in self.round and self.group in (None, q[0])]
		if not fit:
			return False
		self.skip = False
		self.rng.shuffle(fit)
		self.round[self.number] = min(fit, key=lambda q: abs(q[1] - now[1]))
		self.ask()
		return True
