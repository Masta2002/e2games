# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Box Pusher screen.
from . import _
from . import sokoban_engine as engine
from .gamescreen import GameScreen
from .sokoban_levels import LEVELS

COLS, ROWS = 12, 10
AREA_X, AREA_Y, AREA_W, AREA_H = 30, 30, 860, 660


class E2Sokoban(GameScreen):
	NAME = "sokoban"
	ENGINE = engine
	GAME_CLASS = engine.Game

	def build(self):
		self.game = self.savedGame() or self.newGame()
		for i in range(COLS * ROWS):
			self.pix("t%d" % i, 0, 0, 90, 90, 2)
		for i in range(4):
			self.pix("box%d" % i, 0, 0, 90, 90, 4)
		self.pix("man", 0, 0, 90, 90, 5)
		self.floorOf, self.floor = None, set()
		self.messageArea = (190, 285, 540, 150)

	def solvedLevels(self):
		return self.settings.setdefault("solved", {})          # number -> fewest pushes

	def newGame(self, number=None):
		if number is None:
			number = self.settings.get("level", 0)
		number %= len(LEVELS)
		self.settings["level"] = number
		return engine.Game(number, LEVELS[number][1])

	def finished(self):
		return self.game.solved() or not self.game.moves

	def helpLines(self):
		return [_("Arrows: walk and push"), _("OK: next level when solved"), _("EXIT: save and back to menu"), "",
			_("Push all boxes onto the marked places. You can only push, not pull, and only one box at a time.")]

	def colourKeys(self):
		return {"red": (_("take back a step"), self.keyUndo), "green": (_("next level"), lambda: self.go(1)),
			"yellow": (_("start the level again"), self.keyAgain), "blue": (_("previous level"), lambda: self.go(-1))}

	def go(self, step):
		self.game = self.newGame(self.game.number + step)
		self.draw()

	def keyAgain(self):
		self.game.restart()
		self.draw()

	def keyUndo(self):
		if not self.game.solved() and self.game.undo():
			self.draw()

	def keyOk(self):
		if self.game.solved():
			self.go(1)

	def keyMove(self, dx, dy):
		g = self.game
		g.step(dx, dy)
		if g.solved():
			key = str(g.number)
			if g.pushes < self.solvedLevels().get(key, g.pushes + 1):
				self.solvedLevels()[key] = g.pushes
				self.keep()
		self.draw()

	def draw(self):
		g = self.game
		cell = min(76, AREA_W // g.cols, AREA_H // g.rows)
		x0, y0 = AREA_X + (AREA_W - cell * g.cols) // 2, AREA_Y + (AREA_H - cell * g.rows) // 2
		if self.floorOf != g.number:             # it stays the same while the level is played
			self.floorOf, self.floor = g.number, g.floor()
		for i in range(COLS * ROWS):
			p = (i % COLS, i // COLS)
			key = "wall" if p in g.walls else "goal" if p in g.goals else "floor" if p in self.floor else None
			self.place("t%d" % i, key and "%s:%d" % (key, cell), x0 + p[0] * cell, y0 + p[1] * cell)
		boxes = sorted(g.boxes)
		for i in range(4):
			if i < len(boxes):
				x, y = boxes[i]
				self.place("box%d" % i, "%s:%d" % ("done" if boxes[i] in g.goals else "box", cell), x0 + x * cell, y0 + y * cell)
			else:
				self.place("box%d" % i, None)
		look = {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}[g.look]
		self.place("man", "%s:%d" % (look, cell), x0 + g.man[0] * cell, y0 + g.man[1] * cell)
		best = self.solvedLevels().get(str(g.number))
		status = _("A box is stuck in a corner") if g.stuck() else ""
		self.side(_("Level %d of %d") % (g.number + 1, len(LEVELS)), [_("Steps: %d") % g.moves,
			_("Pushes: %d (possible: %d)") % (g.pushes, LEVELS[g.number][0]), _("Your best: %s") % (best or "-"),
			_("Solved levels: %d") % len(self.solvedLevels())], status)
		text = ""
		if g.solved():
			text = _("Solved with %d pushes!") % g.pushes + "\n" + _("OK: next level")
		self.message(text)
