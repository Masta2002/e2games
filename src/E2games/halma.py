# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Halma screen.
from . import _
from . import halma_engine as engine
from .boardscreen import BoardScreen

PEG = 46
SPOTS = [(64 + c * 33, 48 + r * 39) for r, c in engine.HOLES]          # the middle of each hole


class E2Halma(BoardScreen):
	NAME = "halma"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def buildBoard(self):
		self.cursor = 100
		self.column = engine.HOLES[self.cursor][1]    # where the cursor goes up and down
		self.pix("board", 10, 4, 900, 712, 1)
		for i in range(20):
			self.pix("peg%d" % i, 0, 0, PEG, PEG, 4)
		for i in range(40):
			self.pix("to%d" % i, 0, 0, PEG, PEG, 3)
		for i in range(2):
			self.pix("last%d" % i, 0, 0, PEG, PEG, 5)
		self.pix("cursor", 0, 0, 58, 58, 6)

	def helpLines(self):
		return [_("Arrows: move the cursor"), _("OK: choose a peg, then where it goes"), _("EXIT: save and back to menu"), "",
			_("Bring all ten pegs into the opposite point of the star. A peg goes one step, or jumps over other pegs, as often as it can in one turn.")]

	def spot(self, hole):
		if self.turned():
			hole = len(SPOTS) - 1 - hole
		return SPOTS[hole]

	def sideName(self, side):
		return _("Red") if side == engine.WHITE else _("Blue")

	def colourKeys(self):
		keys = BoardScreen.colourKeys(self)
		keys["blue"] = (_("red or blue (new game)"), self.nextSide)
		return keys

	def keyMove(self, dx, dy):
		if self.turned():
			dx, dy = -dx, -dy
		row, column = engine.HOLES[self.cursor]
		if dx:
			if (row, column + 2 * dx) in engine.INDEX:
				self.column = column + 2 * dx
				self.cursor = engine.INDEX[(row, self.column)]
		elif 0 <= row + dy < len(engine.ROWS):
			# the rows are shifted against each other: up and down the cursor
			# stays as near as it can to the column it started from
			first, count = engine.ROWS[row + dy]
			columns = [first + 2 * k for k in range(count)]
			self.cursor = engine.INDEX[(row + dy, min(columns, key=lambda c: (abs(c - self.column), c)))]
		self.draw()

	def keyOk(self):
		g = self.game
		if self.over is not None:
			return self.restart()
		if self.computersTurn():
			return None
		if self.chosen is not None:
			way = g.targets(self.chosen).get(self.cursor)
			if way:
				return self.move(way)
		self.chosen = self.cursor if g.board[self.cursor] == g.side and self.cursor != self.chosen else None
		self.draw()

	def boardInfo(self):
		g = self.game
		return [_("%s: %d of 10 there") % (self.sideName(s), g.home(s)) for s in (engine.WHITE, engine.BLACK)] + [_("Moves: %d") % ((g.count + 1) // 2)]

	def hint(self):
		return _("Choose where it goes") if self.chosen is not None else _("Choose a peg")

	def put(self, name, key, hole=None, size=PEG):
		if key is None or hole is None:
			return self.place(name, None)
		x, y = self.spot(hole)
		self.place(name, key, x - size // 2, y - size // 2)

	def draw(self):
		g = self.game
		self.place("board", "board")
		pegs = [h for h in range(len(SPOTS)) if g.board[h]]
		for i in range(20):
			self.put("peg%d" % i, "red" if g.board[pegs[i]] == engine.WHITE else "blue", pegs[i])
		targets = sorted(g.targets(self.chosen)) if self.chosen is not None else []
		for i in range(40):
			self.put("to%d" % i, "target" if i < len(targets) else None, targets[i] if i < len(targets) else None)
		if self.chosen is not None:
			ends = [self.chosen, None]
		else:
			ends = [g.last[0], g.last[-1]] if g.last else [None, None]
		for i in range(2):
			self.put("last%d" % i, "last" if ends[i] is not None else None, ends[i])
		self.put("cursor", "cursor", self.cursor, 58)
		self.drawSide()
