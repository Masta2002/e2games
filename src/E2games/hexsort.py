# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Hex Stacks screen (Enigma2 front end for hexsort_engine).
import json
from time import time
try:
	from time import monotonic
except ImportError:
	monotonic = time

from enigma import ePoint, eTimer

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import hexsort_engine as he
from . import gamesave

HW, HH, SIDE = 64, 74, 6      # tools/make_hexsort.py
ROWV = 56                     # rows of hexagons overlap a quarter
LAYER = 6                     # every tile of a stack is this much higher
MAXV = 8                      # tiles shown of a stack (the top ones)
ROWS, COLS = 5, 7
BOARD_CX, BOARD_Y = 440, 170
OFFER_X = (220, 400, 580)
OFFER_Y = 570
STEP_TIME = 0.26
SIDE_X, SIDE_W = 880, 380
BG = "#161c30"
SAVE_FILE = "/etc/enigma2/e2games_hexsort.json"


def loadSettings():
	try:
		with open(SAVE_FILE) as f:
			return dict(json.load(f))
	except Exception:
		return {}


def saveSettings(data):
	try:
		with open(SAVE_FILE, "w") as f:
			json.dump(data, f)
	except Exception:
		pass


class E2HexSort(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"green": _("GREEN: the next stack"), "yellow": _("YELLOW: start the level again")}
		scale, res = screenScale()
		self.hexScale = scale
		self.imgDir = imageFolder("hexsort")
		v = self.px
		parts = ['<screen name="E2HexSort" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def pix(name, x, y, w, h, z):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(x), v(y), v(w), v(h), z))

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8, extra=""):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z, extra))

		# a slot, MAXV tiles and a count on every place of the biggest board
		self.slotNames, self.tileNames, self.countNames = [], [], []
		for r in range(ROWS):
			for c in range(COLS):
				pix("s%d_%d" % (r, c), 0, 0, HW, HH + SIDE, 1)
				self.slotNames.append("s%d_%d" % (r, c))
				for k in range(MAXV):
					pix("t%d_%d_%d" % (r, c, k), 0, 0, HW, HH + SIDE, 3 + r * (MAXV + 1) + k)
					self.tileNames.append("t%d_%d_%d" % (r, c, k))
				label("n%d_%d" % (r, c), 0, 0, HW, 30, 20, "#ffffff", "center", z=60, extra='borderWidth="2" borderColor="#000000" ')
				self.countNames.append("n%d_%d" % (r, c))
		pix("cursor", 0, 0, HW + 8, HH + 8, 59)
		for i in range(he.OFFERS):
			for k in range(MAXV):
				pix("o%d_%d" % (i, k), OFFER_X[i] - HW // 2, OFFER_Y - k * LAYER, HW, HH + SIDE, 3 + k)
				self.tileNames.append("o%d_%d" % (i, k))
			label("on%d" % i, OFFER_X[i] - 15, OFFER_Y + HH + SIDE + 4, 30, 26, 20, "#c8cce0", "center")
		pix("frame", 0, 0, 110, 120, 2)
		pix("fly", 0, 0, HW, HH + SIDE, 62)
		pix("sparkle", 0, 0, 80, 80, 63)
		parts.append('<widget name="messageBack" position="%d,%d" size="%d,%d" backgroundColor="#0c1020" zPosition="70" />' % (v(BOARD_CX - 250), v(260), v(500), v(140)))
		label("message", BOARD_CX - 240, 265, 480, 130, 26, "#ffffff", "center", z=71)
		x = SIDE_X
		label("title", x, 30, SIDE_W, 46, 34, "#ffffff")
		label("level", x, 80, SIDE_W, 30, 22, "#ffd28c")
		label("info", x, 116, SIDE_W, 92, 20, "#e0e4f0", valign="top")
		label("helpCaption", x, 214, SIDE_W, 30, 22, "#ffd28c")
		label("help", x, 248, SIDE_W, 700 - 248 - keyHeight(self.colorKeys, SIDE_W, 17) - 8, 17, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 17, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Hex Stacks"))

		self.pixNames = self.slotNames + self.tileNames + ["cursor", "frame", "fly", "sparkle"]
		for name in self.pixNames:
			self[name] = Pixmap()
		for name in self.countNames + ["on%d" % i for i in range(he.OFFERS)] + ["message", "messageBack", "title", "level", "info", "helpCaption"]:
			self[name] = Label("")
		for i in range(he.OFFERS):
			self["on%d" % i].setText(str(i + 1))
		self["title"].setText(_("Hex Stacks"))
		self["helpCaption"].setText(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: move on the board"),
			_("1 / 2 / 3: choose a stack"),
			_("OK: put the stack down"),
			_("MENU: choose the level"),
			_("EXIT: back to menu"),
			"",
			_("Put the stacks on empty places. Stacks side by side with the same colour on top slide together, and ten tiles of one colour on top are cleared. Clear enough tiles before the board is full."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Put the stack down / start")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(0, -1), _("Left")),
			"right": (lambda: self.keyMove(0, 1), _("Right")),
			"up": (lambda: self.keyMove(-1, 0), _("Up")),
			"down": (lambda: self.keyMove(1, 0), _("Down")),
		}, -1)
		numbers = {}
		for n in range(1, he.OFFERS + 1):
			numbers[str(n)] = (lambda n=n: self.keyStack(n - 1), _("Choose a stack"))
		self["numbers"] = HelpableActionMap(self, "NumberActions", numbers, -1)
		self["menuActions"] = HelpableActionMap(self, "MenuActions", {
			"menu": (self.keyMenu, _("Choose the level")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"green": (self.keyNextStack, _("The next stack")),
			"yellow": (self.keyRestart, _("Start the level again")),
		}, -1)

		self.settings = loadSettings()
		self.best = int(self.settings.get("best", 0))
		self.saved = None
		saved, extra = gamesave.restore("hexsort", he, he.Game)
		if saved is not None and saved.state == saved.PLAY:
			self.game = self.saved = saved
		else:
			self.game = he.Game(int(self.settings.get("level", 1)))
		self.game.best = max(self.game.best, self.best)
		# first the level is chosen: any level up to the one after the best cleared
		self.choosing = True
		self.anim = None
		self.pixmaps = {}
		self.drawn = {}
		self.timer = eTimer()
		self.timer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.hexScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.pixNames + self.countNames + ["message", "messageBack"]:
			self[name].hide()
		self.draw()

	def gameStop(self):
		self.timer.stop()
		self.anim = None
		game = self.saved if self.choosing and self.saved is not None else self.game
		self.settings["level"] = game.level + (1 if game.state == game.CLEARED else 0)
		self.settings["best"] = max(self.best, game.best)
		saveSettings(self.settings)
		if game.state == game.PLAY:
			gamesave.store("hexsort", game, he)
		else:
			gamesave.forget("hexsort")

	# ---- choosing the level ----------------------------------------------
	def highest(self):
		return max(self.best + 1, self.game.best + 1, self.saved.level if self.saved else 1)

	def keyMenu(self):
		if self.choosing:
			return
		self.endAnim()
		game = self.game
		self.saved = game if game.state == game.PLAY else None
		self.choosing = True
		self.draw()

	def chooseLevel(self, step):
		best = max(self.best, self.game.best)
		level = (self.game.level - 1 + step) % self.highest() + 1
		if self.saved is not None and level == self.saved.level:
			self.game = self.saved
		else:
			self.game = he.Game(level)
		self.game.best = best
		self.draw()

	# ---- keys -----------------------------------------------------------
	def keyMove(self, dr, dc):
		if self.choosing:
			self.chooseLevel(dc or -dr)
			return
		if self.game.state == self.game.PLAY:
			self.game.move(dr, dc)
			self.draw()

	def keyStack(self, i):
		if not self.choosing and self.game.state == self.game.PLAY:
			self.game.choose(i)
			self.draw()

	def keyNextStack(self):
		if not self.choosing and self.game.state == self.game.PLAY:
			self.game.choose_next(1)
			self.draw()

	def keyOk(self):
		game = self.game
		if self.choosing:
			self.choosing = False
			if game is not self.saved:
				self.saved = None
			self.draw()
			return
		self.endAnim()
		if game.state == game.CLEARED:
			game.next_level()
			self.settings["level"] = game.level
			saveSettings(self.settings)
			self.draw()
			return
		if game.state == game.OVER:
			game.restart()
			self.draw()
			return
		steps = game.place()
		if steps is None:
			return
		self.best = max(self.best, game.best)
		if game.state != game.PLAY:
			self.settings["best"] = self.best
			saveSettings(self.settings)
		if steps:
			self.anim = [list(steps), monotonic(), None]
			self.timer.start(30, False)
		self.draw()

	def keyRestart(self):
		if self.choosing:
			return
		self.endAnim()
		self.game.restart()
		self.draw()

	# ---- the slides and clears ---------------------------------------------------
	def endAnim(self):
		if self.anim is not None:
			self.anim = None
			self.timer.stop()
			self.draw()

	def tick(self):
		if self.anim is None:
			self.timer.stop()
			return
		steps, start, prev = self.anim
		if monotonic() - start >= STEP_TIME * len(steps):
			self.endAnim()
			return
		self.draw()

	# ---- drawing --------------------------------------------------------
	def place(self, name, key, x=None, y=None):
		pos = None if x is None else (self.px(x), self.px(y))
		state = (key, pos if key is not None else None)
		old = self.drawn.get(name)
		if old == state:
			return
		self.drawn[name] = state
		widget = self[name]
		if key is None:
			widget.hide()
			return
		if old is None or old[0] != key:
			widget.instance.setPixmap(self.pic(key))
		if pos is not None and (old is None or old[1] != pos):
			widget.instance.move(ePoint(*pos))
		if old is None or old[0] is None:
			widget.show()

	def setText(self, name, text, x=None, y=None):
		if x is not None:
			pos = (self.px(x), self.px(y))
			if self.drawn.get(name + "@") != pos:
				self.drawn[name + "@"] = pos
				self[name].instance.move(ePoint(*pos))
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)
			if text:
				self[name].show()
			else:
				self[name].hide()

	def setShown(self, name, on):
		if self.drawn.get("vis_" + name) != on:
			self.drawn["vis_" + name] = on
			if on:
				self[name].show()
			else:
				self[name].hide()

	def cellXY(self, cell):
		"""Top-left corner of the picture of the bottom tile of a cell."""
		r, c = cell
		cells = self.game.cells
		xs = [cc * HW + (HW // 2 if rr % 2 else 0) for rr, cc in cells]
		x0 = BOARD_CX - (min(xs) + max(xs) + HW) // 2            # the board in the middle
		return x0 + c * HW + (HW // 2 if r % 2 else 0), BOARD_Y + r * ROWV

	def draw(self):
		game = self.game
		stacks = game.stacks
		fly = sparkle = None
		if self.anim is not None:
			steps, start, prev = self.anim
			i = min(len(steps) - 1, int((monotonic() - start) / STEP_TIME))
			f = ((monotonic() - start) - i * STEP_TIME) / STEP_TIME
			what, data, snap = steps[i]
			stacks = dict((c, snap.get(c, [])) for c in game.cells)
			if what == "move":
				src, dst, colour, n = data
				if f < 0.7:
					# the tiles fly from the stack they left to the one they join
					sx, sy = self.cellXY(src)
					dx, dy = self.cellXY(dst)
					g = min(1.0, f / 0.7)
					sh = min(len(stacks[src]) + n - 1, MAXV - 1)        # where the top tile was
					dh = min(len(stacks[dst]) - n, MAXV - 1)            # where it lands
					top0, top1 = sy - sh * LAYER, dy - dh * LAYER
					fly = ("tile%d" % colour, int(sx + (dx - sx) * g), int(top0 + (top1 - top0) * g))
					stacks = dict(stacks)
					stacks[dst] = stacks[dst][:-n]
			elif f < 0.8:
				cell, colour, n = data
				x, y = self.cellXY(cell)
				sparkle = (x + HW // 2 - 40, y + HH // 2 - 40 - min(len(stacks[cell]), MAXV) * LAYER)
		cells = set(game.cells)
		for r in range(ROWS):
			for c in range(COLS):
				cell = (r, c)
				x, y = self.cellXY(cell)
				on = cell in cells and not self.choosing
				self.place("s%d_%d" % cell, "slot" if cell in cells else None, x, y)
				stack = stacks.get(cell, []) if cell in cells else []
				shown = stack[-MAXV:]
				for k in range(MAXV):
					self.place("t%d_%d_%d" % (r, c, k), "tile%d" % shown[k] if k < len(shown) else None, x, y - k * LAYER)
				colour, n = he.top_run(stack)
				top = y - (len(shown) - 1) * LAYER if shown else y
				self.setText("n%d_%d" % cell, str(n) if n and on else "", x, top + 36)
		for i in range(he.OFFERS):
			offer = game.offers[i] if game.state == game.PLAY and not self.choosing else []
			for k in range(MAXV):
				self.place("o%d_%d" % (i, k), "tile%d" % offer[k] if k < len(offer) else None)
		if game.state == game.PLAY and not self.choosing and game.offers[game.chosen]:
			self.place("frame", "frame", OFFER_X[game.chosen] - 55, OFFER_Y - 46)
		else:
			self.place("frame", None)
		if game.state == game.PLAY and not self.choosing:
			x, y = self.cellXY(game.cursor)
			h = min(len(stacks.get(game.cursor, [])), MAXV)
			self.place("cursor", "cursor" if game.can_place() else "cursor_no", x - 4, y - 4 + SIDE - h * LAYER)
		else:
			self.place("cursor", None)
		if fly:
			self.place("fly", fly[0], fly[1], fly[2])
		else:
			self.place("fly", None)
		if sparkle:
			self.place("sparkle", "sparkle", sparkle[0], sparkle[1])
		else:
			self.place("sparkle", None)
		self.setText("level", _("Level %d") % game.level)
		lines = [_("Cleared: %d / %d") % (min(game.cleared, game.target), game.target),
			_("%d colours, %d places") % (game.colours, len(game.cells)),
			_("Best level: %d") % max(self.best, game.best)]
		self.setText("info", "\n".join(lines))
		if self.choosing:
			msg = _("Level %d") % game.level
			if self.highest() > 1:
				msg += "\n" + _("LEFT / RIGHT: choose the level (1-%d)") % self.highest()
			msg += "\n" + (_("Press OK to go on") if game is self.saved else _("Press OK to start"))
		elif self.anim is not None:
			msg = ""
		elif game.state == game.CLEARED:
			msg = _("Level %d cleared!") % game.level + "\n" + _("Press OK for the next level")
		elif game.state == game.OVER:
			msg = _("The board is full.") + "\n" + _("Press OK to try the level again")
		else:
			msg = ""
		self.setText("message", msg)
		self.setShown("messageBack", bool(msg))
