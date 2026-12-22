# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Joker Poker: a poker machine with 53 cards for play money.
import random
from collections import Counter

BET, HOLD, WON, DOUBLE = range(4)
START_CHIPS = 200
BETS = (1, 2, 5, 10)
MAX_DOUBLE = 20000            # a higher win can only be taken
# hand, pays (times the bet); the joker stands for any card
PAYS = (("royal", 500), ("five", 200), ("jokerroyal", 100), ("straightflush", 50), ("four", 20), ("fullhouse", 10),
	("flush", 6), ("straight", 5), ("three", 2), ("twopair", 1))


def straightNeed(ranks):
	"""Whether different ranks (ace = 1) fit into a straight; True also for ace high."""
	high = [14 if r == 1 else r for r in ranks]
	return max(ranks) - min(ranks) <= 4 or max(high) - min(high) <= 4


def rate(cards):
	"""The name of the best hand, or None."""
	plain = [c for c in cards if c[0]]
	joker = len(plain) < len(cards)
	counts = sorted(Counter(r for r, s in plain).values(), reverse=True)
	best = counts[0] + (1 if joker else 0)
	flush = len({s for r, s in plain}) == 1
	straight = counts[0] == 1 and straightNeed([r for r, s in plain])
	if flush and straight:
		if all(r == 1 or r >= 10 for r, s in plain):
			return "jokerroyal" if joker else "royal"
		return "straightflush"
	if best == 5:
		return "five"
	if best == 4:
		return "four"
	if (joker and counts == [2, 2]) or counts == [3, 2]:
		return "fullhouse"
	if flush:
		return "flush"
	if straight:
		return "straight"
	if best == 3:
		return "three"
	if counts[:2] == [2, 2]:
		return "twopair"
	return None


def advice(cards):
	"""The places of the cards worth holding."""
	everything = set(range(5))
	kind = rate(cards)
	if kind in ("royal", "five", "jokerroyal", "straightflush", "fullhouse"):
		return everything
	jokers = [i for i in range(5) if cards[i][0] == 0]
	plain = [i for i in range(5) if cards[i][0]]
	count = Counter(cards[i][0] for i in plain)

	def group(size, keep=1):
		ranks = [r for r in count if count[r] == size][:keep]
		return {i for i in plain if cards[i][0] in ranks}

	if kind == "four":
		return (group(4) or group(3)) | set(jokers)
	need = 4 - len(jokers)
	# four cards of a straight flush
	for suit in range(4):
		same = [i for i in plain if cards[i][1] == suit]
		if len(same) >= need:
			for skip in [None] + same:
				some = [i for i in same if i != skip]
				if len(some) == need and straightNeed([cards[i][0] for i in some]) and kind not in ("flush", "straight"):
					return set(some) | set(jokers)
	if kind in ("flush", "straight"):
		return everything
	if kind == "three":
		return (group(3) or group(2)) | set(jokers)
	if kind == "twopair":
		return group(2, 2)
	for suit in range(4):
		same = [i for i in plain if cards[i][1] == suit]
		if len(same) >= need:
			return set(same) | set(jokers)
	if group(2) and not jokers:
		return group(2)
	# four of a straight
	ranks = sorted(count)
	for skip in [None] + ranks:
		some = [r for r in ranks if r != skip]
		if len(some) == need and straightNeed(some):
			return {plain[[cards[i][0] for i in plain].index(r)] for r in some} | set(jokers)
	return set(jokers)


class Game:
	def __init__(self, chips=START_CHIPS, rng=None):
		self.rng = rng or random.Random()
		self.chips = chips
		self.bet = BETS[0]
		self.cards = []
		self.pack = []
		self.held = set()
		self.kind = None
		self.win = 0
		self.last = None                             # the card drawn when doubling
		self.state = BET
		self.rounds = 0
		self.best = 0

	def changeBet(self, step):
		i = BETS.index(self.bet) + step
		if self.state == BET and 0 <= i < len(BETS):
			self.bet = BETS[i]

	def deal(self, hold=False):
		if self.state != BET:
			return False
		if self.chips < BETS[0]:
			self.chips = START_CHIPS
		while self.bet > self.chips:
			self.bet = BETS[BETS.index(self.bet) - 1]
		self.chips -= self.bet
		self.rounds += 1
		self.pack = [(r, s) for s in range(4) for r in range(1, 14)] + [(0, 0)]
		self.rng.shuffle(self.pack)
		self.cards = [self.pack.pop() for i in range(5)]
		self.kind = rate(self.cards)
		self.held = advice(self.cards) if hold else set()
		self.win, self.last = 0, None
		self.state = HOLD
		return True

	def toggle(self, i):
		if self.state == HOLD:
			self.held ^= {i}

	def draw(self):
		if self.state != HOLD:
			return False
		self.cards = [c if i in self.held else self.pack.pop() for i, c in enumerate(self.cards)]
		self.kind = rate(self.cards)
		self.win = dict(PAYS).get(self.kind, 0) * self.bet
		self.state = WON if self.win else BET
		return True

	def canDouble(self):
		return self.state in (WON, DOUBLE) and self.win <= MAX_DOUBLE

	def guess(self, high):
		"""Double or nothing: is the next card high (8 to king) or low (ace to 6)?
		A seven loses."""
		if not self.canDouble():
			return None
		self.last = (self.rng.randint(1, 13), self.rng.randint(0, 3))
		right = self.last[0] > 7 if high else self.last[0] < 7
		self.win = self.win * 2 if right else 0
		self.state = DOUBLE if right else BET
		return right

	def collect(self, half=False):
		"""Take the win, or half of it and go on with the rest."""
		if self.state not in (WON, DOUBLE):
			return False
		take = self.win // 2 if half else self.win
		if half and not take:
			return False
		self.chips += take
		self.best = max(self.best, take)
		self.win -= take
		if not half:
			self.state = BET
			self.last = None                         # it shows the hand again, not a lost card
		return True
