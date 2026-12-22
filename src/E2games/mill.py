# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Nine Men's Morris screen.
from . import _
from . import mill_engine as engine
from .boardscreen import BoardScreen, nearest

MAN = 72
SPOTS = [(160 + x * 100, 60 + y * 100) for x, y in engine.PLACES]      # the middle of each point


class E2Mill(BoardScreen):
	NAME = "mill"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def buildBoard(self):
		self.cursor = 8
		self.taking = None                           # a step that closed a mill: which man goes?
		self.pix("board", 100, 0, 720, 720, 1)
		for i in range(24):
			self.pix("man%d" % i, SPOTS[i][0] - MAN // 2, SPOTS[i][1] - MAN // 2, MAN, MAN, 3)
			self.pix("to%d" % i, SPOTS[i][0] - MAN // 2, SPOTS[i][1] - MAN // 2, MAN, MAN, 4)
		self.pix("cursor", 0, 0, MAN + 12, MAN + 12, 5)

	def helpLines(self):
		return [_("Arrows: move the cursor"), _("OK: place, choose or take a man"), _("EXIT: save and back to menu"), "",
			_("First place nine men each, then move them along the lines. Three in a row are a mill and take a man away. With three men left you may jump. Who has two men or no move loses.")]

	def restart(self):
		self.taking = None
		BoardScreen.restart(self)

	def keyUndo(self):
		if self.taking:
			self.taking = None
			return self.draw()
		BoardScreen.keyUndo(self)

	def keyMove(self, dx, dy):
		self.cursor = nearest(SPOTS, self.cursor, dx, dy)
		self.draw()

	def keyOk(self):
		g = self.game
		if self.over is not None:
			return self.restart()
		if self.computersTurn():
			return None
		if self.taking:
			if self.cursor in g.prey():
				step, self.taking = self.taking, None
				self.move(step + (self.cursor,))
			return None
		start = None if g.hand[g.side] else self.chosen
		if (start, self.cursor) in g.steps():
			if g.closes(start, self.cursor):
				self.taking = (start, self.cursor)
				self.draw()
			else:
				self.move((start, self.cursor, None))
			return None
		if not g.hand[g.side]:
			self.chosen = self.cursor if g.board[self.cursor] == g.side and self.cursor != self.chosen else None
			self.draw()

	def boardInfo(self):
		g = self.game
		return [_("%s: %d men, %d to place") % (self.sideName(s), g.board.count(s), g.hand[s]) for s in (engine.WHITE, engine.BLACK)]

	def hint(self):
		g = self.game
		if self.taking:
			return _("A mill! Take a man away")
		if g.hand[g.side]:
			return _("Place a man")
		return _("Choose where it goes") if self.chosen is not None else _("Choose a man")

	def draw(self):
		g = self.game
		self.place("board", "board")
		mine = self.over is None and not self.computersTurn()
		marks = {}
		board = list(g.board)
		if g.last:
			marks[g.last[1]] = "last"
		if mine and self.taking:
			marks = dict.fromkeys(g.prey(), "prey")
			start, to = self.taking
			if start is not None:
				board[start] = 0
			board[to] = g.side
		elif mine and self.chosen is not None:
			marks = {b: "target" for a, b in g.steps() if a == self.chosen}
			marks[self.chosen] = "last"
		for i in range(24):
			self.place("man%d" % i, {0: None, 1: "white", -1: "black"}[board[i]])
			self.place("to%d" % i, marks.get(i))
		x, y = SPOTS[self.cursor]
		self.place("cursor", "cursor", x - MAN // 2 - 6, y - MAN // 2 - 6)
		self.drawSide()
