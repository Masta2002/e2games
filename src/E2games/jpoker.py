# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Joker Poker screen.
from . import _
from . import jpoker_engine as engine
from . import theme
from .cardtools import cardName
from .gamescreen import GameScreen

CARD_X, CARD_Y, CARD_STEP = 35, 400, 172
ROW_H = 34


class E2JokerPoker(GameScreen):
	NAME = "jpoker"
	ENGINE = engine
	GAME_CLASS = engine.Game
	BG = theme.TABLE
	NUMBERS = True

	def build(self):
		self.game = self.savedGame() or engine.Game()
		self.cursor = 0
		self.box("mark", 150, 24, 620, ROW_H, theme.LINE, 1)
		for i, (kind, pays) in enumerate(engine.PAYS):
			colour = theme.TEXT if i % 2 else theme.SOFT
			self.label("kind%d" % i, 165, 24 + i * ROW_H, 420, ROW_H, 23, colour)
			self.label("pay%d" % i, 600, 24 + i * ROW_H, 155, ROW_H, 23, colour, "right")
		self.pix("cursor", 0, 0, 162, 222, 3)
		for i in range(5):
			self.pix("card%d" % i, CARD_X + i * CARD_STEP, CARD_Y, 150, 210, 4)
			self.label("held%d" % i, CARD_X + i * CARD_STEP, 618, 150, 34, 24, theme.GOLD, "center")
			self.label("num%d" % i, CARD_X + i * CARD_STEP, 654, 150, 28, 18, theme.SOFT, "center")
		self.messageArea = (190, 180, 540, 100)

	def kindName(self, kind):
		return {"royal": _("Royal flush without joker"), "five": _("Five of a kind"), "jokerroyal": _("Royal flush with joker"),
			"straightflush": _("Straight flush"), "four": _("Four of a kind"), "fullhouse": _("Full house"), "flush": _("Flush"),
			"straight": _("Any straight"), "three": _("Three of a kind"), "twopair": _("Two pairs")}[kind]

	def helpLines(self):
		return [_("OK: deal / draw / take the win"), _("1-5 or UP / DOWN: hold a card"), _("LEFT / RIGHT: choose a card or the bet"),
			_("EXIT: save and back to menu"), "",
			_("After a win you can double: is the next card low (ace to 6) or high (8 to king)? A seven loses. The chips are play money.")]

	def colourKeys(self):
		return {"red": (_("low: ace to 6"), lambda: self.guess(False)), "green": (_("high: 8 to king"), lambda: self.guess(True)),
			"yellow": (_("take half of the win"), self.half), "blue": (_("hold automatically on / off"), self.auto)}

	# ---- keys ----------------------------------------------------------------
	def auto(self):
		self.settings["auto"] = not self.settings.get("auto", False)
		if self.game.state == engine.HOLD and self.settings["auto"]:
			self.game.held = engine.advice(self.game.cards)
		self.draw()

	def guess(self, high):
		self.game.guess(high)
		self.draw()

	def half(self):
		self.game.collect(half=True)
		self.draw()

	def keyOk(self):
		g = self.game
		if g.state == engine.BET:
			g.deal(self.settings.get("auto", False))
		elif g.state == engine.HOLD:
			g.draw()
		else:
			g.collect()
		self.draw()

	def keyNumber(self, n):
		if 1 <= n <= 5:
			self.cursor = n - 1
			self.game.toggle(n - 1)
			self.draw()

	def keyMove(self, dx, dy):
		if self.game.state == engine.BET:
			self.game.changeBet(dx or -dy)
		elif self.game.state == engine.HOLD:
			if dx:
				self.cursor = (self.cursor + dx) % 5
			else:
				self.game.toggle(self.cursor)
		self.draw()

	# ---- drawing ---------------------------------------------------------------
	def draw(self):
		g = self.game
		shown = None
		for i, (kind, pays) in enumerate(engine.PAYS):
			self.setText("kind%d" % i, self.kindName(kind))
			self.setText("pay%d" % i, "%d" % (pays * g.bet))
			if kind == g.kind:
				shown = i
		self.setShown("mark", shown is not None)
		if shown is not None:
			self.moveBox("mark", 150, 24 + shown * ROW_H)
		doubling = g.last is not None and g.state != engine.HOLD
		for i in range(5):
			if doubling:
				name = cardName(g.last) if i == 2 else "back"
			else:
				name = cardName(g.cards[i]) if g.cards else "back"
			if name != "joker":
				name = "cards/%s:150x210" % name
			self.place("card%d" % i, name, CARD_X + i * CARD_STEP, CARD_Y)
			self.setText("held%d" % i, _("HELD") if g.state == engine.HOLD and i in g.held else "")
			self.setText("num%d" % i, "%d" % (i + 1) if g.state == engine.HOLD else "")
		self.place("cursor", "cursor" if g.state == engine.HOLD else None, CARD_X + self.cursor * CARD_STEP - 6, CARD_Y - 6)
		if g.state == engine.BET:
			status = _("OK: new cards")
			if doubling:
				status = _("Lost") + " - " + status
		elif g.state == engine.HOLD:
			status = _("Choose the cards to hold, then OK")
		elif g.canDouble():
			status = _("Win: %d - take it or double?") % g.win
		else:
			status = _("Win: %d - only up to %d can be doubled") % (g.win, engine.MAX_DOUBLE)
		self.side(_("Bet: %d") % g.bet, [_("Chips: %d") % g.chips, _("Biggest win: %d") % g.best,
			_("Hold automatically: %s") % (_("on") if self.settings.get("auto") else _("off"))], status)
