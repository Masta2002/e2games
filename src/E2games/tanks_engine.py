# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Tank Wars: two tanks on hilly ground shoot at each other in turn.
# Angle, power and wind decide where the shell comes down.
import math
import random

COLUMNS, WIDE = 86, 10        # the ground is made of columns
WIDTH, HEIGHT = COLUMNS * WIDE, 720
GRAVITY = 170.0               # per second and second
SPEED = 4.3                   # speed of the shell for each step of power
WIND = 3.0                    # push of each step of wind
DT = 0.02
TANK_W, TANK_H = 40, 22
BARREL = 26
AIM, FLY, BANG, OVER = range(4)
SHELLS = ((34, 45), (62, 60))      # radius of the crater, damage: normal, big
BIG_SHELLS = 2                # big shells for each tank and round
WINS = 3                      # rounds to win
SPREAD = (9.0, 4.0, 2.7)      # how far the computer misses at first: 3, 6 and 7 of 10 first shots hit


class Game:
	def __init__(self, computer=True, level=1, rng=None):
		self.rng = rng or random.Random()
		self.computer = computer
		self.level = level
		self.wins = [0, 0]
		self.starts = 0
		self.newRound()

	def newRound(self):
		self.makeGround()
		self.x = [self.rng.randint(7, 20) * WIDE, (COLUMNS - self.rng.randint(8, 21)) * WIDE]
		for x in self.x:                             # a flat place for each tank
			c = x // WIDE
			height = self.ground[c]
			for k in range(c - 3, c + 3):
				self.ground[k] = height
		self.health = [100, 100]
		self.angle = [60, 120]                       # 0 is right, 90 up, 180 left
		self.power = [60, 60]
		self.big = [BIG_SHELLS, BIG_SHELLS]
		self.kind = [0, 0]
		self.shots = [0, 0]
		self.wind = self.rng.randint(-8, 8)
		self.turn = self.starts
		self.starts = 1 - self.starts
		self.shell = None
		self.bang = None                             # (x, y, radius) of the last explosion
		self.roundWinner = None
		self.state = AIM

	def makeGround(self):
		"""Hills: a few waves on top of each other."""
		waves = [(self.rng.uniform(20, 90), self.rng.uniform(0.02, 0.09), self.rng.uniform(0, 6.3)) for k in range(4)]
		base = self.rng.uniform(170, 230)
		self.ground = []
		for c in range(COLUMNS):
			h = base + sum(a * math.sin(c * f + p) for a, f, p in waves)
			self.ground.append(int(max(60, min(400, h))))

	def heightAt(self, x):
		return self.ground[int(max(0, min(COLUMNS - 1, x // WIDE)))]

	def tankY(self, i):
		c = self.x[i] // WIDE
		return max(self.ground[c - 1:c + 1])

	def muzzle(self, i, angle=None):
		a = math.radians(self.angle[i] if angle is None else angle)
		return self.x[i] + math.cos(a) * BARREL, self.tankY(i) + TANK_H - 4 + math.sin(a) * BARREL

	# ---- aiming -------------------------------------------------------------------
	def turnBarrel(self, step):
		if self.state == AIM:
			self.angle[self.turn] = max(0, min(180, self.angle[self.turn] + step))

	def changePower(self, step):
		if self.state == AIM:
			self.power[self.turn] = max(5, min(100, self.power[self.turn] + step))

	def changeShell(self):
		if self.state == AIM:
			self.kind[self.turn] = 1 if not self.kind[self.turn] and self.big[self.turn] else 0

	def fire(self):
		if self.state != AIM:
			return False
		i = self.turn
		if self.kind[i]:
			self.big[i] -= 1
		self.shots[i] += 1
		self.shell = self.launch(i, self.angle[i], self.power[i])
		self.state = FLY
		return True

	def launch(self, i, angle, power):
		x, y = self.muzzle(i, angle)
		a = math.radians(angle)
		return [x, y, math.cos(a) * power * SPEED, math.sin(a) * power * SPEED]

	def advance(self, shell):
		"""Move a shell on; "fly", "out" or "hit"."""
		shell[2] += self.wind * WIND * DT
		shell[3] -= GRAVITY * DT
		shell[0] += shell[2] * DT
		shell[1] += shell[3] * DT
		x, y = shell[0], shell[1]
		if x < -60 or x > WIDTH + 60 or y < 0:
			return "out"
		for i in (0, 1):
			ty = self.tankY(i)
			if abs(x - self.x[i]) <= TANK_W / 2.0 and ty <= y <= ty + TANK_H and self.health[i] > 0:
				return "hit"
		if 0 <= x < WIDTH and y <= self.heightAt(x):
			return "hit"
		return "fly"

	# ---- flying and exploding ----------------------------------------------------------
	def tick(self, seconds):
		"""Let the shell fly on; True when something has changed on the ground."""
		if self.state != FLY:
			return False
		for k in range(max(1, int(round(seconds / DT)))):
			what = self.advance(self.shell)
			if what == "out":
				self.shell = None
				self.bang = None
				self.endTurn()
				return True
			if what == "hit":
				self.explode(self.shell[0], self.shell[1])
				return True
		return False

	def explode(self, x, y):
		radius, damage = SHELLS[self.kind[self.turn]]
		self.bang = (x, y, radius)
		self.shell = None
		for i in (0, 1):
			d = math.hypot(self.x[i] - x, self.tankY(i) + TANK_H / 2.0 - y) - TANK_W / 2.0
			if d < radius:
				self.health[i] = max(0, self.health[i] - int(round(damage * (1 - max(0.0, d) / radius * 0.8))))
		for c in range(COLUMNS):
			dx = c * WIDE + WIDE / 2.0 - x
			if abs(dx) < radius:
				half = math.sqrt(radius * radius - dx * dx)
				top, bottom = y + half, y - half
				if self.ground[c] > bottom:          # earth above the hole falls down
					self.ground[c] = int(max(20, bottom + max(0.0, self.ground[c] - top)))
		self.state = BANG

	def endTurn(self):
		"""After the explosion was shown."""
		self.bang = None
		if not all(self.health):
			alive = [i for i in (0, 1) if self.health[i]]
			self.roundWinner = alive[0] if alive else -1
			if alive:
				self.wins[alive[0]] += 1
			self.state = OVER
			return
		self.turn = 1 - self.turn
		if self.kind[self.turn] and not self.big[self.turn]:
			self.kind[self.turn] = 0
		self.wind = max(-10, min(10, self.wind + self.rng.randint(-2, 2)))
		self.state = AIM

	def winner(self):
		"""The player who has won the match, or None."""
		for i in (0, 1):
			if self.wins[i] >= WINS:
				return i
		return None

	def isComputer(self):
		return self.computer and self.turn == 1

	# ---- computer player -------------------------------------------------------------
	def lands(self, i, angle, power):
		"""How far from the other tank a shot comes down (negative: too short)."""
		shell = self.launch(i, angle, power)
		for k in range(900):
			what = self.advance(shell)
			if what != "fly":
				break
		other = 1 - i
		side = 1 if self.x[other] > self.x[i] else -1
		away = abs(shell[1] - self.tankY(other) - TANK_H / 2.0) * 0.5 if what == "hit" else 0
		return (shell[0] - self.x[other]) * side, away

	def aim(self):
		"""Set angle, power and shell for the computer's shot."""
		i = self.turn
		right = self.x[1 - i] > self.x[i]
		best = None
		for a in (45, 55, 65, 75, 35):
			angle = a if right else 180 - a
			low, high = 10.0, 100.0
			for k in range(9):                       # the range grows with the power
				power = (low + high) / 2
				miss, away = self.lands(i, angle, power)
				if best is None or abs(miss) + away < best[0]:
					best = (abs(miss) + away, angle, power)
				if miss < 0:
					low = power
				else:
					high = power
			if best[0] < 12:
				break
		spread = SPREAD[self.level] / (1 + 0.35 * self.shots[i])
		self.angle[i] = best[1]
		self.power[i] = int(round(max(5, min(100, best[2] + self.rng.gauss(0, spread)))))
		self.kind[i] = 1 if self.big[i] and self.shots[i] >= 1 else 0
