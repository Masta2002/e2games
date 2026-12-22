# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the common part of the board games for two sides (Checkers, Nine
# Men's Morris, Halma): opponent, colour, undo and the computer's turns.
# The engine has WHITE, BLACK, Game.side, past, undo(), play(move),
# bestMove(level) and winner().
from . import _
from .gamescreen import GameScreen

TWO_PLAYERS = 3               # the "level" for a game without the computer


def nearest(points, now, dx, dy):
	"""The point next to `now` in the direction of an arrow key: one straight
	ahead when there is one, else the nearest one a little aside."""
	best = None
	x0, y0 = points[now]
	for i, (x, y) in enumerate(points):
		along = (x - x0) * dx + (y - y0) * dy
		aside = abs((x - x0) * dy) + abs((y - y0) * dx)
		if along > 0 and aside <= along * 2:
			cost = (aside > 0, along + aside * 1.5)
			if best is None or cost < best[0]:
				best = (cost, i)
	return now if best is None else best[1]


class BoardScreen(GameScreen):
	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.chosen = None
		self.over = None
		self.buildBoard()

	def buildBoard(self):
		raise NotImplementedError

	def newGame(self):
		return self.ENGINE.Game()

	def level(self):
		return self.settings.get("level", 1)

	def mySide(self):
		return self.ENGINE.BLACK if self.settings.get("black") else self.ENGINE.WHITE

	def turned(self):
		"""Black plays from below when the player has black."""
		return self.level() != TWO_PLAYERS and self.mySide() == self.ENGINE.BLACK

	def computersTurn(self):
		return self.over is None and self.level() != TWO_PLAYERS and self.game.side != self.mySide()

	def finished(self):
		return self.game.winner() is not None

	def colourKeys(self):
		return {"red": (_("take back a move"), self.keyUndo), "green": (_("opponent (new game)"), self.nextLevel),
			"yellow": (_("new game"), self.restart), "blue": (_("white or black (new game)"), self.nextSide)}

	# ---- keys -----------------------------------------------------------------
	def nextLevel(self):
		self.settings["level"] = (self.level() + 1) % (TWO_PLAYERS + 1)
		self.restart()

	def nextSide(self):
		self.settings["black"] = not self.settings.get("black", False)
		self.restart()

	def restart(self):
		self.stepTimer.stop()
		self.game = self.newGame()
		self.chosen = None
		self.changed()

	def keyUndo(self):
		if self.computersTurn():
			return
		self.stepTimer.stop()
		self.chosen = None
		if self.game.undo() and self.level() != TWO_PLAYERS:
			while self.game.side != self.mySide() and self.game.undo():
				pass
		self.changed()

	def started(self):
		self.changed()

	def move(self, move):
		"""The player's move."""
		self.chosen = None
		self.game.play(move)
		self.changed()

	def changed(self):
		"""After every move: is the game over, is it the computer's turn?"""
		self.over = self.game.winner()
		if self.computersTurn():
			self.later(150)
		self.draw()

	def step(self):
		if self.computersTurn():
			move = self.game.bestMove(self.level())
			if move is not None:
				self.game.play(move)
			self.changed()

	# ---- drawing ----------------------------------------------------------------
	def sideName(self, side):
		return _("White") if side == self.ENGINE.WHITE else _("Black")

	def boardInfo(self):
		return []

	def hint(self):
		return ""

	def drawSide(self):
		level = self.level()
		if level == TWO_PLAYERS:
			sub = _("Two players")
		else:
			sub = _("Against the computer") + ": " + (_("easy"), _("normal"), _("hard"))[level]
		text = status = ""
		if self.over is not None:
			if self.over == 0:
				text = _("A draw!")
			elif level == TWO_PLAYERS:
				text = _("%s wins!") % self.sideName(self.over)
			else:
				text = _("You win!") if self.over == self.mySide() else _("The computer wins!")
			text += "\n" + _("Press OK for a new game")
		elif self.computersTurn():
			status = _("The computer is thinking...")
		else:
			status = (_("Turn: %s") % self.sideName(self.game.side) if level == TWO_PLAYERS else _("Your move")) + "\n" + self.hint()
		self.side(sub, self.boardInfo(), status)
		self.message(text)
