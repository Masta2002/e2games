# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Arrow Escape screen (Enigma2 front end for arrows_engine).
import json
from time import time
try:
	from time import monotonic
except ImportError:
	monotonic = time

from enigma import ePoint, eTimer, gRGB

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import arrows_engine as ae
from . import gamesave

BOARD = 640                   # tools/make_arrows.py
BOARD_X, BOARD_Y = 140, 40
SIDE_X, SIDE_W = 900, 360
BG = "#1c2433"
LINE = 0.16                   # line thickness, part of a cell
COLOURS = {"n": 0x34465e, "h": 0xff8c1a, "x": 0xe53935}
HEADS = 90                    # head pictures: more than arrows can lie on a 12 x 12 board
STEP_TIME = 0.035             # seconds per cell when an arrow slides out
FLASH_TIME = 0.8
SAVE_FILE = "/etc/enigma2/e2games_arrows.json"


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


def openArrows(session):
	"""Open the game; a bigger board needs a new screen, so the screen closes
	with True when it needs one and is opened again (the game is saved)."""
	def closed(*result):
		if result and result[0]:
			openArrows(session)
	session.openWithCallback(closed, E2Arrows)


class E2Arrows(Screen, HelpableScreen):
	def __init__(self, session):
		self.colorKeys = {"green": _("GREEN: hint"), "yellow": _("YELLOW: start the level again"), "blue": _("BLUE: choose the level")}
		data = loadSettings()
		self.bestLevel = int(data.get("best", 0))
		saved, extra = gamesave.restore("arrows", ae, ae.Game)
		if saved is not None and saved.state in (saved.PLAY, saved.CLEARED, saved.OVER):
			self.game = saved
		else:
			self.game = ae.Game(1)
		n = self.game.n
		scale, res = screenScale()
		self.arrowScale = scale
		self.imgDir = imageFolder("arrows")
		v = self.px
		self.cell = BOARD // n
		c = self.cell
		self.left = BOARD_X + (BOARD - c * n) // 2
		self.top = BOARD_Y + (BOARD - c * n) // 2
		self.thick = max(3, int(round(c * LINE)))
		parts = ['<screen name="E2Arrows" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]
		parts.append('<ePixmap pixmap="%sboard%d.png" position="%d,%d" size="%d,%d" zPosition="1" alphatest="blend" />' % (self.imgDir, n, v(self.left), v(self.top), v(c * n), v(c * n)))

		def label(name, x, y, w, h, size, color, align="left", valign="center", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z))

		def box(name, x, y, w, h):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" backgroundColor="#34465e" zPosition="3" />' % (name, v(x), v(y), v(w), v(h)))

		# a line is drawn with boxes: one in every cell, and one between a
		# cell and its right and lower neighbours
		t = self.thick
		self.boxNames = []
		for r in range(n):
			for col in range(n):
				cx, cy = self.left + col * c + c // 2, self.top + r * c + c // 2
				box("m%d_%d" % (col, r), cx - t // 2, cy - t // 2, t, t)
				self.boxNames.append("m%d_%d" % (col, r))
				if col < n - 1:
					box("h%d_%d" % (col, r), cx, cy - t // 2, c, t)
					self.boxNames.append("h%d_%d" % (col, r))
				if r < n - 1:
					box("v%d_%d" % (col, r), cx - t // 2, cy, t, c)
					self.boxNames.append("v%d_%d" % (col, r))
		self.headNames = ["a%d" % i for i in range(HEADS)]
		for name in self.headNames:
			parts.append('<widget name="%s" position="0,0" size="%d,%d" zPosition="4" alphatest="blend" />' % (name, v(c), v(c)))
		parts.append('<widget name="cursor" position="0,0" size="%d,%d" zPosition="5" alphatest="blend" />' % (v(c), v(c)))
		parts.append('<widget name="messageBack" position="%d,%d" size="%d,%d" backgroundColor="#2a3448" zPosition="6" />' % (
			v(BOARD_X + 110), v(BOARD_Y + 240), v(BOARD - 220), v(160)))
		label("message", BOARD_X + 120, BOARD_Y + 250, BOARD - 240, 140, 28, "#ffffff", "center", z=7)
		x = SIDE_X
		label("title", x, 30, SIDE_W, 46, 34, "#ffffff")
		label("level", x, 80, SIDE_W, 32, 22, "#96d7ff")
		for i in range(ae.HEARTS):
			parts.append('<widget name="heart%d" position="%d,%d" size="%d,%d" zPosition="8" alphatest="blend" />' % (i, v(x + i * 38), v(122), v(30), v(28)))
		label("info", x, 160, SIDE_W, 90, 20, "#e0e4f0", valign="top")
		label("helpCaption", x, 260, SIDE_W, 30, 22, "#96d7ff")
		label("help", x, 294, SIDE_W, 700 - 294 - keyHeight(self.colorKeys, SIDE_W, 17), 17, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 17, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Arrow Escape"))

		for name in self.boxNames + ["message", "messageBack", "title", "level", "info", "helpCaption"]:
			self[name] = Label("")
		for name in self.headNames + ["cursor"] + ["heart%d" % i for i in range(ae.HEARTS)]:
			self[name] = Pixmap()
		self["title"].setText(_("Arrow Escape"))
		self["helpCaption"].setText(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: move"),
			_("OK: send the arrow out"),
			_("EXIT: back to menu"),
			"",
			_("An arrow can leave when nothing lies in front of its head, all the way to the edge. A blocked arrow costs a heart. Clear the board!"))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Send the arrow out / go on")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1, 0), _("Left")),
			"right": (lambda: self.keyMove(1, 0), _("Right")),
			"up": (lambda: self.keyMove(0, -1), _("Up")),
			"down": (lambda: self.keyMove(0, 1), _("Down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"green": (self.keyHint, _("Hint")),
			"yellow": (self.keyRestart, _("Start the level again")),
			"blue": (self.keyChoose, _("Choose the level")),
		}, -1)

		self.choosing = None         # the level being chosen (BLUE)
		self.moving = None           # (cells it goes through, step, start time)
		self.flash = None            # (arrow, until)
		self.hinted = None
		self.pixmaps = {}
		self.drawn = {}
		self.timer = eTimer()
		self.timer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.arrowScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.boxNames + self.headNames + ["cursor", "message", "messageBack"]:
			self[name].hide()
		self.draw()

	def gameStop(self):
		self.timer.stop()
		self.store()

	def store(self):
		game = self.game
		self.bestLevel = max(self.bestLevel, game.best)
		saveSettings({"best": self.bestLevel})
		gamesave.store("arrows", game, ae)

	# ---- keys -----------------------------------------------------------
	def keyMove(self, dx, dy):
		if self.choosing is not None:
			top = max(self.bestLevel, self.game.best, self.game.level - 1) + 1
			self.choosing = (self.choosing - 1 + (dx or -dy)) % top + 1
			self.draw()
			return
		if self.game.state == self.game.PLAY:
			self.game.move(dx, dy)
			self.draw()

	def keyOk(self):
		game = self.game
		if self.choosing is not None:
			level, self.choosing = self.choosing, None
			if level == game.level and game.state == game.PLAY:
				self.draw()                 # the same level: go on with it
			else:
				self.goLevel(lambda: game.new_level(level))
			return
		if self.moving is not None:
			self.finishMove()
		if game.state == game.CLEARED:
			self.goLevel(game.next_level)
			return
		if game.state == game.OVER:
			self.goLevel(game.restart)
			return
		result = game.choose()
		if result is None:
			return
		what, arrow = result
		self.hinted = None
		if what == "out":
			path = arrow.cells + ae.ray(game.n, arrow.head(), arrow.heading())
			# beyond the edge the arrow is not drawn: it slides out of sight
			self.moving = (arrow.heading(), path + [None] * len(arrow.cells), len(arrow.cells), monotonic())
			if game.state == game.CLEARED:
				self.bestLevel = max(self.bestLevel, game.level)
				self.store()
		else:
			self.flash = (arrow, monotonic() + FLASH_TIME)
		self.timer.start(20, False)
		self.draw()

	def keyHint(self):
		if self.game.state == self.game.PLAY and self.moving is None and self.choosing is None:
			self.hinted = self.game.hint()
			if self.hinted is not None:
				self.game.cursor = self.hinted.head()
			self.draw()

	def keyRestart(self):
		self.choosing = None
		self.goLevel(self.game.restart)

	def keyChoose(self):
		"""Choose a level: any level up to the one after the best cleared
		(BLUE again goes back to the game)."""
		self.choosing = self.game.level if self.choosing is None else None
		self.draw()

	def goLevel(self, change):
		"""Change the level; a board of another size opens the screen again."""
		n = self.game.n
		self.moving = self.flash = self.hinted = None
		change()
		if self.game.n != n:
			self.store()
			self.close(True)
			return
		self.draw()

	def finishMove(self):
		self.moving = None

	def tick(self):
		now = monotonic()
		if self.moving is not None:
			heading, path, length, start = self.moving
			if (now - start) / STEP_TIME >= len(path) - length + 1:
				self.moving = None
		if self.flash is not None and now >= self.flash[1]:
			self.flash = None
		if self.moving is None and self.flash is None:
			self.timer.stop()
		self.draw()

	# ---- drawing --------------------------------------------------------
	def place(self, name, key, x=None, y=None):
		pos = None if x is None else (self.px(x), self.px(y))
		# a hidden widget has no place: it must be moved again when it is shown
		state = (key, pos if key is not None else None)
		old = self.drawn.get(name)
		if old == state:
			return
		self.drawn[name] = state
		widget = self[name]
		if key is None:
			widget.hide()
			return
		if pos is not None and (old is None or old[1] != pos):
			widget.instance.move(ePoint(*pos))
		if old is None or old[0] != key:
			widget.instance.setPixmap(self.pic(key))
		if old is None or old[0] is None:
			widget.show()

	def paint(self, name, colour):
		"""Show a line box in a colour (None hides it)."""
		old = self.drawn.get(name)
		if old == colour:
			return
		self.drawn[name] = colour
		widget = self[name]
		if colour is None:
			widget.hide()
			return
		widget.instance.setBackgroundColor(gRGB(COLOURS[colour]))
		if old is None:
			widget.show()

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def cellXY(self, cell):
		return self.left + cell[0] * self.cell, self.top + cell[1] * self.cell

	def draw(self):
		game = self.game
		n = game.n
		boxes = {}
		heads = []
		chosen = game.at(game.cursor) if game.state == game.PLAY else None
		flashed = self.flash[0] if self.flash is not None else None
		lines = [(a.cells, a.heading(), "x" if a is flashed else ("h" if a is chosen or a is self.hinted else "n")) for a in game.arrows]
		if self.moving is not None:
			heading, path, length, start = self.moving
			k = min(int((monotonic() - start) / STEP_TIME), len(path) - length)
			cells = [c for c in path[k:k + length]]
			if cells and cells[-1] is not None:
				lines.append(([c for c in cells if c is not None], heading, "h"))
			else:
				lines.append(([c for c in cells if c is not None], None, "h"))
		for cells, heading, colour in lines:
			for i, cell in enumerate(cells):
				boxes["m%d_%d" % cell] = colour
				if i:
					a, b = cells[i - 1], cell
					x, y = min(a[0], b[0]), min(a[1], b[1])
					boxes[("h%d_%d" if a[1] == b[1] else "v%d_%d") % (x, y)] = colour
			if cells and heading is not None:
				heads.append((cells[-1], heading, colour))
		for name in self.boxNames:
			self.paint(name, boxes.get(name))
		for i, name in enumerate(self.headNames):
			if i < len(heads):
				cell, heading, colour = heads[i]
				self.place(name, "head%d_%s%s" % (n, heading, colour), *self.cellXY(cell))
			else:
				self.place(name, None)
		if game.state == game.PLAY:
			self.place("cursor", "cursor%d" % n, *self.cellXY(game.cursor))
		else:
			self.place("cursor", None)
		for i in range(ae.HEARTS):
			self.place("heart%d" % i, "heart" if i < game.hearts else "heart_empty", SIDE_X + i * 38, 122)
		self.setText("level", _("Level %d") % game.level + "   (%d x %d)" % (n, n))
		lines = [_("Arrows left: %d") % len(game.arrows), _("Best level: %d") % max(self.bestLevel, game.best)]
		if game.hints:
			lines.append(_("Hints used: %d") % game.hints)
		self.setText("info", "\n".join(lines))
		if self.choosing is not None:
			top = max(self.bestLevel, game.best, game.level - 1) + 1
			msg = _("Level %d") % self.choosing + "\n" + _("LEFT / RIGHT: choose the level (1-%d)") % top + "\n" + _("Press OK to start")
		elif game.state == game.CLEARED and self.moving is None:
			msg = _("Level %d cleared!") % game.level + "\n" + _("Press OK for the next level")
		elif game.state == game.OVER:
			msg = _("No hearts left") + "\n" + _("Press OK to try the level again")
		elif self.flash is not None:
			msg = _("Blocked!")
		else:
			msg = ""
		self.setText("message", msg)
		vis = bool(msg)
		if self.drawn.get("msgVisible") != vis:
			self.drawn["msgVisible"] = vis
			for name in ("message", "messageBack"):
				if vis:
					self[name].show()
				else:
					self[name].hide()
