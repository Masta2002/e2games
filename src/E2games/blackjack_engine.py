# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Black Jack: the rules, without any screen code.  Six packs, the
# dealer stands on 17, Black Jack pays 3 to 2, one split, play money only.
import random

BET, PLAY, DEALER, DONE = range(4)
START_CHIPS = 1000
BETS = (10, 20, 50, 100, 200, 500)
PACKS = 6


def value(cards):
	"""(points, soft): soft when an ace counts 11."""
	points = sum(min(rank, 10) for rank, suit in cards)
	if any(rank == 1 for rank, suit in cards) and points + 10 <= 21:
		return points + 10, True
	return points, False


def blackjack(cards):
	return len(cards) == 2 and value(cards)[0] == 21


class Game:
	def __init__(self, chips=START_CHIPS, rng=None):
		self.rng = rng or random.Random()
		self.chips = chips
		self.bet = BETS[1]
		self.shoe = []
		self.dealer = []
		self.hands = []                              # [cards] of the player
		self.bets = []
		self.results = []                            # won chips of each hand (0 = lost)
		self.active = 0
		self.state = BET
		self.rounds = 0

	def shuffle(self):
		self.shoe = [(rank, suit) for suit in range(4) for rank in range(1, 14)] * PACKS
		self.rng.shuffle(self.shoe)

	def card(self):
		if not self.shoe:
			self.shuffle()
		return self.shoe.pop()

	def changeBet(self, step):
		if self.state not in (BET, DONE):
			return
		i = BETS.index(self.bet) + step
		if 0 <= i < len(BETS):
			self.bet = BETS[i]

	def deal(self):
		"""Start a round; the bet is lowered to what is left."""
		if self.state not in (BET, DONE):
			return False
		if self.chips < BETS[0]:
			self.chips = START_CHIPS                 # broke: new chips from the house
		while self.bet > self.chips:
			self.bet = BETS[BETS.index(self.bet) - 1]
		if len(self.shoe) < 60:
			self.shuffle()
		self.chips -= self.bet
		self.bets, self.results, self.active = [self.bet], [], 0
		self.hands, self.dealer = [[self.card(), self.card()]], [self.card(), self.card()]
		self.rounds += 1
		self.state = PLAY
		if blackjack(self.hands[0]) or blackjack(self.dealer):
			self.settle()
		return True

	def hand(self):
		return self.hands[self.active]

	def canDouble(self):
		return self.state == PLAY and len(self.hand()) == 2 and self.chips >= self.bets[self.active]

	def canSplit(self):
		return (self.canDouble() and len(self.hands) == 1
			and min(self.hand()[0][0], 10) == min(self.hand()[1][0], 10))

	def hit(self):
		if self.state != PLAY:
			return False
		self.hand().append(self.card())
		if value(self.hand())[0] >= 21:
			self.nextHand()
		return True

	def stand(self):
		if self.state != PLAY:
			return False
		self.nextHand()
		return True

	def double(self):
		if not self.canDouble():
			return False
		self.chips -= self.bets[self.active]
		self.bets[self.active] *= 2
		self.hand().append(self.card())
		self.nextHand()
		return True

	def split(self):
		if not self.canSplit():
			return False
		self.chips -= self.bets[0]
		one, two = self.hands[0]
		self.hands = [[one, self.card()], [two, self.card()]]
		self.bets = [self.bets[0]] * 2
		if value(self.hands[0])[0] == 21:
			self.nextHand()
		return True

	def nextHand(self):
		self.active += 1
		if self.active < len(self.hands):
			if value(self.hand())[0] == 21:
				self.nextHand()
			return
		self.active = len(self.hands) - 1
		if all(value(h)[0] > 21 for h in self.hands):
			self.settle()
		else:
			self.state = DEALER

	def dealerStep(self):
		"""One card for the dealer; at 17 the round is settled."""
		if self.state != DEALER:
			return False
		if value(self.dealer)[0] < 17:
			self.dealer.append(self.card())
		else:
			self.settle()
		return True

	def settle(self):
		bank = value(self.dealer)[0]
		self.results = []
		natural = len(self.hands) == 1 and blackjack(self.hands[0])
		for cards, bet in zip(self.hands, self.bets):
			points = value(cards)[0]
			if natural and not blackjack(self.dealer):
				pay = bet * 5 // 2
			elif blackjack(self.dealer) and not natural:
				pay = 0
			elif points > 21:
				pay = 0
			elif bank > 21 or points > bank:
				pay = bet * 2
			elif points == bank:
				pay = bet
			else:
				pay = 0
			self.results.append(pay)
			self.chips += pay
		self.state = DONE

	def advice(self):
		"""What basic strategy says: "hit", "stand", "double" or "split"."""
		cards = self.hand()
		points, soft = value(cards)
		up = min(self.dealer[0][0], 10)
		up = 11 if up == 1 else up
		if self.canSplit():
			r = min(cards[0][0], 10)
			if r in (1, 8) or (r in (2, 3, 7) and up <= 7) or (r == 6 and up <= 6) or (r == 9 and up not in (7, 10, 11)):
				return "split"
		if soft:
			if points >= 19 or (points == 18 and up <= 8):
				return "stand"
			if self.canDouble() and points in (17, 18) and 4 <= up <= 6:
				return "double"
			return "hit"
		if self.canDouble() and (points == 11 and up <= 10 or points == 10 and up <= 9 or points == 9 and 3 <= up <= 6):
			return "double"
		if points >= 17 or (points >= 13 and up <= 6) or (points == 12 and 4 <= up <= 6):
			return "stand"
		return "hit"
