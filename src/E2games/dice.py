# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Five Dice screen.
from . import _
from . import dice_engine as engine
from . import theme
from .gamescreen import GameScreen

TABLE_X, TABLE_Y, ROW_H, NAME_W, COL_W = 30, 66, 38, 240, 105
DICE_X, DICE_Y, DICE_STEP = 740, 66, 112
# human and computer players: chosen with the red key
PLAYERS = ((1, 0), (1, 1), (1, 2), (1, 3), (2, 0), (3, 0), (4, 0))


class E2Dice(GameScreen):
	NAME = "dice"
	ENGINE = engine
	GAME_CLASS = engine.Game
	NUMBERS = True

	def build(self):
		self.game = self.savedGame() or self.newGame()
		self.field = 0
		self.onDice = True                 # the arrows are on the dice, not on the table
		self.die = 0
		self.heldShown = False             # the computer has chosen its dice and rolls next
		self.box("line", TABLE_X, TABLE_Y, NAME_W + 4 * COL_W + 20, ROW_H, theme.LINE, 1)
		self.box("back", TABLE_X, 24, NAME_W + 4 * COL_W + 20, 40 + 16 * ROW_H, theme.PANEL, 0)
		self.box("turn", TABLE_X + NAME_W + 8, 28, COL_W - 6, 34, theme.LINE, 1)       # behind the name of who plays
		for p in range(4):
			self.label("head%d" % p, TABLE_X + NAME_W + p * COL_W, 26, COL_W + 10, 38, 19, theme.CAPTION, "center")
		for row in range(16):
			colour = theme.GOLD if row in (6, 15) else theme.TEXT if row % 2 else theme.SOFT
			y = TABLE_Y + row * ROW_H
			self.label("name%d" % row, TABLE_X + 14, y, NAME_W - 14, ROW_H, 22, colour)
			for p in range(4):
				self.label("v%d_%d" % (p, row), TABLE_X + NAME_W + p * COL_W, y, COL_W + 10, ROW_H, 23, colour, "center")
		for i in range(5):
			self.pix("die%d" % i, DICE_X, DICE_Y + i * DICE_STEP, 96, 96, 4)
			self.pix("held%d" % i, DICE_X - 6, DICE_Y - 6 + i * DICE_STEP, 108, 108, 3)
		self.pix("cursor", 0, 0, 116, 116, 5)
		self.label("rolls", DICE_X - 40, 634, 176, 60, 20, theme.SOFT, "center", valign="top")
		self.messageArea = (150, 250, 540, 190)

	def newGame(self):
		humans, computers = PLAYERS[self.settings.get("players", 1) % len(PLAYERS)]
		return engine.Game(humans, computers, self.settings.get("level", 1))

	def finished(self):
		return self.game.over()

	def helpLines(self):
		return [_("OK: roll / hold a die / write"), _("1-5: hold a die"), _("LEFT / RIGHT: dice or table"), _("UP / DOWN: choose"),
			_("EXIT: save and back to menu"), "",
			_("Three rolls in each turn, then write the dice into a free field. 63 points in the upper part bring 35 more.")]

	def colourKeys(self):
		return {"red": (_("players (new game)"), self.nextPlayers), "green": (_("roll the dice"), self.keyRoll),
			"yellow": (_("new game"), self.restart), "blue": (_("computer level (new game)"), self.nextLevel)}

	def fieldName(self, field):
		return (_("Ones"), _("Twos"), _("Threes"), _("Fours"), _("Fives"), _("Sixes"), _("Three of a kind"), _("Four of a kind"),
			_("Full house"), _("Small straight (4)"), _("Large straight (5)"), _("Five of a kind"), _("Chance"))[field]

	# ---- keys --------------------------------------------------------------------
	def nextPlayers(self):
		self.settings["players"] = (self.settings.get("players", 1) + 1) % len(PLAYERS)
		self.restart()

	def nextLevel(self):
		self.settings["level"] = 1 - self.settings.get("level", 1)
		self.restart()

	def restart(self):
		self.stepTimer.stop()
		self.game = self.newGame()
		self.onDice = True
		self.draw()

	def started(self):
		self.field = self.freeField(0, 1)
		if self.game.isComputer() and not self.game.over():
			self.later(800)

	def freeField(self, start, step):
		row = self.game.table[self.game.turn]
		for k in range(13):
			f = (start + k * step) % 13
			if row[f] is None:
				return f
		return 0

	def myTurn(self):
		return not self.game.isComputer() and not self.game.over()

	def keyRoll(self):
		g = self.game
		if self.myTurn() and g.roll():
			if g.rolls == 3:
				self.toTable()
			self.draw()

	def toTable(self):
		self.onDice = False
		free = [f for f in range(13) if self.game.table[self.game.turn][f] is None]
		self.field = max(free, key=lambda f: self.game.worth(f, self.game.dice))

	def keyOk(self):
		g = self.game
		if g.over():
			return self.restart()
		if not self.myTurn():
			return None
		if not g.rolls:
			return self.keyRoll()
		if self.onDice:
			g.toggle(self.die)
		elif g.write(self.field):
			self.onDice = True
			self.die = 0
			if g.over():
				self.remember()
			elif g.isComputer():
				self.later(800)
			else:
				self.field = self.freeField(0, 1)
		self.draw()

	def remember(self):
		g = self.game
		best = max(g.total(p) for p in range(g.humans))
		if best > self.settings.get("best", 0):
			self.settings["best"] = best
			self.keep()

	def keyNumber(self, n):
		if 1 <= n <= 5 and self.myTurn() and 0 < self.game.rolls < 3:
			self.die = n - 1
			self.onDice = True
			self.game.toggle(n - 1)
			self.draw()

	def keyMove(self, dx, dy):
		if not self.myTurn() or not self.game.rolls:
			return
		if dx:
			if self.onDice and dx < 0:
				self.toTable()
			elif not self.onDice and dx > 0 and self.game.rolls < 3:
				self.onDice = True
		elif self.onDice:
			self.die = (self.die + dy) % 5
		else:
			self.field = self.freeField(self.field + dy, dy)
		self.draw()

	def step(self):
		g = self.game
		if g.over() or not g.isComputer():
			return
		if not g.rolls:
			g.roll()
			self.heldShown = False
		elif self.heldShown:
			g.roll()
			g.held = [False] * 5
			self.heldShown = False
		else:
			todo = g.choose()
			if isinstance(todo, list):
				g.held = todo                             # show what is held, then roll
				self.heldShown = True
			else:
				g.write(todo)
				if g.over():
					self.remember()
		if not g.over() and g.isComputer():
			self.later(800)
		elif not g.over():
			self.field = self.freeField(0, 1)
		self.draw()

	# ---- drawing --------------------------------------------------------------------
	def playerName(self, p):
		g = self.game
		if p >= g.humans:
			return _("Computer") if g.computers == 1 else _("Comp. %d") % (p - g.humans + 1)
		return _("You") if g.humans == 1 else _("Player %d") % (p + 1)

	def draw(self):
		g = self.game
		mine = self.myTurn()
		for row in range(16):
			name = self.fieldName(row if row < 6 else row - 1) if row not in (6, 14, 15) else ""
			if row == 6:
				name = _("Bonus from 63")
			elif row == 15:
				name = _("Total")
			self.setText("name%d" % row, name)
			for p in range(4):
				text = ""
				if p < g.players and row != 14:
					if row == 6:
						text = "%d" % g.bonus(p) if g.bonus(p) else "(%d)" % g.upper(p)
					elif row == 15:
						text = "%d" % g.total(p)
					else:
						f = row if row < 6 else row - 1
						v = g.table[p][f]
						if v is not None:
							text = "%d" % v
						elif mine and p == g.turn and g.rolls:
							text = "·%d·" % engine.points(f, g.dice)
				self.setText("v%d_%d" % (p, row), text)
		for p in range(4):
			self.setText("head%d" % p, self.playerName(p) if p < g.players else "")
		self.setShown("turn", not g.over())
		self.moveBox("turn", TABLE_X + NAME_W + g.turn * COL_W + 8, 28)
		chosen = mine and g.rolls and not self.onDice
		self.setShown("line", bool(chosen))
		if chosen:
			self.moveBox("line", TABLE_X, TABLE_Y + (self.field if self.field < 6 else self.field + 1) * ROW_H)
		for i in range(5):
			self.place("die%d" % i, "die%d" % g.dice[i] if g.rolls else "blank", DICE_X, DICE_Y + i * DICE_STEP)
			self.place("held%d" % i, "held" if g.held[i] and g.rolls else None, DICE_X - 6, DICE_Y - 6 + i * DICE_STEP)
		self.place("cursor", "cursor" if mine and g.rolls and self.onDice else None, DICE_X - 10, DICE_Y - 10 + self.die * DICE_STEP)
		self.setText("rolls", _("Roll %d of 3") % g.rolls if g.rolls else "")
		level = _("Level: %s") % (_("easy"), _("normal"))[g.level] if g.computers else ""
		status = ""
		if mine:
			if not g.rolls:
				status = _("%s: OK to roll") % self.playerName(g.turn)
			elif g.rolls < 3:
				status = _("Hold dice, GREEN: roll again")
			else:
				status = _("Choose a field, then OK")
		elif not g.over():
			status = _("%s is playing") % self.playerName(g.turn)
		self.side(level, [_("Best: %s") % (self.settings.get("best") or "-")], status)
		text = ""
		if g.over():
			order = g.ranking()
			text = "\n".join("%d. %s: %d" % (k + 1, self.playerName(p), g.total(p)) for k, p in enumerate(order))
			text += "\n" + _("Press OK for a new game")
		self.message(text)
