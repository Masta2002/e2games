# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Black Jack screen.
from . import _
from . import blackjack_engine as engine
from . import theme
from .cardtools import cardName
from .gamescreen import GameScreen

MAX_CARDS = 11
STEP = 108


class E2BlackJack(GameScreen):
	NAME = "blackjack"
	ENGINE = engine
	GAME_CLASS = engine.Game
	BG = theme.TABLE

	def build(self):
		self.game = self.savedGame() or engine.Game()
		self.hint = ""
		self.label("dealerText", 30, 30, 860, 34, 24, theme.SOFT, "center")
		self.label("rules", 30, 240, 860, 34, 20, theme.GOLD, "center")
		self.pix("active", 0, 0, 40, 30, 4)
		for i in range(MAX_CARDS):
			self.pix("d%d" % i, 0, 80, 100, 140, 5 + i)
		for h in range(2):
			for i in range(MAX_CARDS):
				self.pix("p%d_%d" % (h, i), 0, 430, 100, 140, 5 + i)
			self.label("handText%d" % h, 30, 585, 420, 70, 24, theme.TEXT, "center", valign="top")
		self.messageArea = (190, 296, 540, 110)

	def finished(self):
		return False

	def helpLines(self):
		return [_("OK: deal / take a card"), _("LEFT / RIGHT: bet"), _("UP: a tip"), _("EXIT: save and back to menu"), "",
			_("Get closer to 21 than the dealer, but not over it. Pictures count 10, an ace 1 or 11. The chips are play money.")]

	def colourKeys(self):
		return {"red": (_("stand"), self.keyStand), "green": (_("take a card"), self.keyHit),
			"yellow": (_("double the bet"), self.keyDouble), "blue": (_("split a pair"), self.keySplit)}

	def started(self):
		if self.game.state == engine.DEALER:
			self.later(700)

	# ---- keys --------------------------------------------------------------
	def after(self):
		self.hint = ""
		if self.game.state == engine.DEALER:
			self.later(700)
		self.draw()

	def keyOk(self):
		if self.game.state == engine.PLAY:
			self.game.hit()
		elif self.game.state != engine.DEALER:
			self.game.deal()
		else:
			return
		self.after()

	def keyHit(self):
		if self.game.hit():
			self.after()

	def keyStand(self):
		if self.game.stand():
			self.after()

	def keyDouble(self):
		if self.game.double():
			self.after()

	def keySplit(self):
		if self.game.split():
			self.after()

	def keyMove(self, dx, dy):
		if dx:
			self.game.changeBet(dx)
		elif dy < 0 and self.game.state == engine.PLAY:
			self.hint = {"hit": _("Tip: take a card"), "stand": _("Tip: stand"), "double": _("Tip: double the bet"),
				"split": _("Tip: split the pair")}[self.game.advice()]
		self.draw()

	def step(self):
		self.game.dealerStep()
		if self.game.state == engine.DEALER:
			self.later(700)
		self.draw()

	# ---- drawing -------------------------------------------------------------
	def row(self, prefix, cards, middle, width, y, hidden=False):
		step = min(STEP, (width - 100) // max(1, len(cards) - 1))
		x = middle - (100 + step * (len(cards) - 1)) // 2
		for i in range(MAX_CARDS):
			name = "%s%d" % (prefix, i)
			if i < len(cards):
				back = hidden and i == 1
				self.place(name, "cards/back" if back else "cards/" + cardName(cards[i]), x + i * step, y)
			else:
				self.place(name, None)

	def draw(self):
		g = self.game
		hidden = g.state == engine.PLAY
		self.row("d", g.dealer, 460, 800, 80, hidden)
		points = ""
		if g.dealer:
			points = ": %d" % engine.value(g.dealer[:1] if hidden else g.dealer)[0]
		self.setText("dealerText", _("Dealer") + points)
		self.setText("rules", _("Black Jack pays 3 to 2 - the dealer stands on 17"))
		arrow = None
		for h in range(2):
			cards = g.hands[h] if h < len(g.hands) else []
			middle = 460 if len(g.hands) < 2 else (240, 680)[h]
			self.row("p%d_" % h, cards, middle, 400, 430)
			text = ""
			if cards:
				total, soft = engine.value(cards)
				text = "%d   " % total + _("Bet: %d") % g.bets[h]
				if g.state == engine.DONE:
					text += "\n" + self.result(h, total)
				elif g.state == engine.PLAY and h == g.active and len(g.hands) > 1:
					arrow = middle
				self.moveBox("handText%d" % h, middle - 210, 585)
			self.setText("handText%d" % h, text)
		self.place("active", "arrow" if arrow else None, (arrow or 0) - 20, 392)
		text = ""
		if g.state == engine.DONE:
			won = sum(g.results) - sum(g.bets)
			text = _("You win %d chips") % won if won > 0 else _("You lose %d chips") % -won if won < 0 else _("Nobody wins")
			text += "\n" + _("Press OK for the next round")
		elif g.state == engine.BET:
			text = _("Choose your bet, then press OK")
		self.message(text)
		status = self.hint or {engine.PLAY: _("Your turn"), engine.DEALER: _("The dealer draws")}.get(g.state, "")
		self.side(_("Bet: %d") % g.bet, [_("Chips: %d") % g.chips, _("Rounds: %d") % g.rounds], status)

	def result(self, h, total):
		g = self.game
		if len(g.hands) == 1 and engine.blackjack(g.hands[0]):
			return _("Black Jack!")
		if total > 21:
			return _("Over 21")
		if g.results[h] > g.bets[h]:
			return _("Won")
		return _("Draw") if g.results[h] == g.bets[h] else _("Lost")
