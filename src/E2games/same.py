# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - eSame screen.
from . import _
from . import same_engine as engine
from . import theme
from .gamescreen import GameScreen

CELL = 56
X, Y = 40, 24
COLS, ROWS = engine.COLS, engine.ROWS


class E2Same(GameScreen):
	NAME = "same"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.col, self.row = 0, 0
		self.box("field", X - 6, Y - 6, COLS * CELL + 12, ROWS * CELL + 12, theme.PANEL, 0)
		for c in range(COLS):
			for r in range(ROWS):
				self.pix("s%d_%d" % (c, r), X + c * CELL, Y + (ROWS - 1 - r) * CELL, CELL, CELL, 3)
		self.pix("cursor", X, Y, CELL, CELL, 5)

	def newGame(self):
		return engine.Game(self.settings.get("colours", 4))

	def finished(self):
		return self.game.over()

	def helpLines(self):
		return [_("Arrows: move"), _("OK: take the group away"), _("EXIT: save and back to menu"), "",
			_("Take away groups of equal stones. The bigger the group, the more points: 2 stones bring 2, 10 stones 90. An empty board brings 1000 more.")]

	def colourKeys(self):
		return {"red": (_("undo"), self.keyUndo), "green": (_("number of colours (new game)"), self.nextColours),
			"yellow": (_("new game"), self.restart)}

	def nextColours(self):
		self.settings["colours"] = {3: 4, 4: 5, 5: 3}[self.settings.get("colours", 4)]
		self.restart()

	def restart(self):
		self.game = self.newGame()
		self.col, self.row = 0, 0
		self.draw()

	def keyUndo(self):
		if self.game.undo():
			self.onStones()
			self.draw()

	def onStones(self):
		"""The board has changed: the cursor stays on a stone."""
		g = self.game
		self.col = min(self.col, max(0, len(g.columns) - 1))
		self.row = min(self.row, max(0, (len(g.columns[self.col]) if g.columns else 1) - 1))

	def keyMove(self, dx, dy):
		self.col = (self.col + dx) % max(1, len(self.game.columns))
		self.row = (self.row - dy) % ROWS
		height = len(self.game.columns[self.col]) if self.game.columns else 1
		if self.row >= height:                     # stay on the stones
			self.row = 0 if dy < 0 else height - 1
		self.draw()

	def keyOk(self):
		g = self.game
		if g.over():
			return self.restart()
		if g.take(self.col, self.row):
			self.onStones()
			best = self.settings.setdefault("best", {})
			if g.score > best.get(str(g.colours), 0):
				best[str(g.colours)] = g.score
				if g.over():
					self.keep()
			self.draw()

	def draw(self):
		g = self.game
		group = g.group(self.col, self.row)
		for c in range(COLS):
			for r in range(ROWS):
				s = g.at(c, r)
				self.place("s%d_%d" % (c, r), None if s is None else ("m%d" if (c, r) in group else "s%d") % s)
		self.place("cursor", "cursor" if g.columns else None, X + self.col * CELL, Y + (ROWS - 1 - self.row) * CELL)
		best = self.settings.get("best", {}).get(str(g.colours), 0)
		self.side(_("%d colours") % g.colours, [_("Score: %d") % g.score, _("High score: %d") % best, _("Stones left: %d") % g.left()],
			_("%d stones: %d points") % (len(group), g.worth(len(group))) if group else "")
		text = ""
		if g.over():
			text = (_("Everything cleared!") if not g.left() else _("No more groups")) + "\n" + _("Score: %d") % g.score + "\n" + _("Press OK for a new game")
		self.message(text)
