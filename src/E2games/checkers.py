# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Checkers screen.
from . import _
from . import checkers_engine as engine
from .boardscreen import BoardScreen

CELL, X, Y = 82, 132, 32
MAX_TARGETS = 14


class E2Checkers(BoardScreen):
	NAME = "checkers"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def buildBoard(self):
		self.cursor = 44
		self.pix("board", X - 20, Y - 20, 8 * CELL + 40, 8 * CELL + 40, 1)
		for i in range(2):
			self.pix("last%d" % i, 0, 0, CELL, CELL, 2)
		for i in range(12):
			self.pix("can%d" % i, 0, 0, CELL, CELL, 3)
		for i in range(24):
			self.pix("man%d" % i, 0, 0, CELL, CELL, 4)
		for i in range(MAX_TARGETS):
			self.pix("to%d" % i, 0, 0, CELL, CELL, 5)
		self.pix("cursor", 0, 0, CELL, CELL, 6)

	def newGame(self):
		return engine.Game(self.settings.get("flying", True))

	def helpLines(self):
		return [_("Arrows: move the cursor"), _("OK: choose a man, then where it goes"), _("0: kings fly or go one step (new game)"),
			_("EXIT: save and back to menu"), "",
			_("Capturing is a must, and one man can capture several times in a row. Who has no move left loses.")]

	NUMBERS = True

	def keyNumber(self, n):
		if n == 0:
			self.settings["flying"] = not self.game.flying
			self.restart()

	def keyMove(self, dx, dy):
		if self.turned():
			dx, dy = -dx, -dy
		r, c = divmod(self.cursor, 8)
		self.cursor = (r + dy) % 8 * 8 + (c + dx) % 8
		self.draw()

	def keyOk(self):
		if self.over is not None:
			return self.restart()
		if self.computersTurn():
			return None
		moves = self.game.moves()
		if self.chosen is not None:
			fit = [m for m in moves if m[0][0] == self.chosen and m[0][-1] == self.cursor]
			if fit:
				return self.move(max(fit, key=lambda m: len(m[1])))
		self.chosen = self.cursor if self.cursor != self.chosen and any(m[0][0] == self.cursor for m in moves) else None
		self.draw()

	def boardInfo(self):
		g = self.game
		return ["%s: %d" % (self.sideName(s), g.count(s)) for s in (engine.WHITE, engine.BLACK)] + [
			_("Kings: any distance") if g.flying else _("Kings: one step")]

	def hint(self):
		if self.chosen is not None:
			return _("Choose where it goes")
		return _("You must capture") if self.game.moves()[0][1] else ""

	def spot(self, square):
		if self.turned():
			square = 63 - square
		return X + square % 8 * CELL, Y + square // 8 * CELL

	def draw(self):
		g = self.game
		self.place("board", "board")
		for i in range(2):
			if g.last:
				self.place("last%d" % i, "last", *self.spot(g.last[0][-i]))
			else:
				self.place("last%d" % i, None)
		mine = self.over is None and not self.computersTurn()
		moves = g.moves() if mine else []
		can = sorted({m[0][0] for m in moves}) if self.chosen is None else [self.chosen]
		targets = sorted({m[0][-1] for m in moves if m[0][0] == self.chosen})
		for i in range(12):
			if i < len(can):
				self.place("can%d" % i, "can", *self.spot(can[i]))
			else:
				self.place("can%d" % i, None)
		for i in range(MAX_TARGETS):
			if i < len(targets):
				self.place("to%d" % i, "target", *self.spot(targets[i]))
			else:
				self.place("to%d" % i, None)
		men = [s for s in range(64) if g.board[s]]
		for i in range(24):
			if i < len(men):
				self.place("man%d" % i, {1: "white", 2: "whiteking", -1: "black", -2: "blackking"}[g.board[men[i]]], *self.spot(men[i]))
			else:
				self.place("man%d" % i, None)
		self.place("cursor", "cursor", *self.spot(self.cursor))
		self.drawSide()
