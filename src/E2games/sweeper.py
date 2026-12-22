# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Minefield screen (Enigma2 front end for sweeper_engine).
import json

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
from . import sweeper_engine as se
from . import gamesave

CELL = (64, 40, 36)           # square size for each level (tools/make_sweeper.py)
AREA_X, AREA_Y, AREA_W, AREA_H = 30, 40, 870, 640
SIDE_X, SIDE_W = 930, 330
BG = "#1c2433"
SAVE_FILE = "/etc/enigma2/e2games_sweeper.json"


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


def openSweeper(session, level=None):
	"""Open the game; another level has another board, so the screen closes
	with the level and is opened again."""
	def closed(*result):
		if result and result[0] is not None:
			openSweeper(session, result[0])
	session.openWithCallback(closed, E2Sweeper, level)


def clock(seconds):
	return "%d:%02d" % (seconds // 60, seconds % 60)


class E2Sweeper(Screen, HelpableScreen):
	def __init__(self, session, level=None):
		self.colorKeys = {"red": _("RED: mark a mine"), "green": _("GREEN: level (new game)"), "yellow": _("YELLOW: new game")}
		self.settings = loadSettings()
		if level is None:
			level = int(self.settings.get("level", 0)) % len(se.LEVELS)
		self.settings["level"] = level
		saved, extra = gamesave.restore("sweeper%d" % level, se, se.Game)
		self.game = saved if saved is not None and not saved.over() else se.Game(level)
		game = self.game
		scale, res = screenScale()
		self.sweepScale = scale
		self.imgDir = imageFolder("sweeper")
		v = self.px
		c = self.cell = CELL[level]
		self.left = AREA_X + (AREA_W - c * game.w) // 2
		self.top = AREA_Y + (AREA_H - c * game.h) // 2
		parts = ['<screen name="E2Sweeper" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra="", z=8):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, BG, z, extra))

		self.cellNames = {}
		for y in range(game.h):
			for x in range(game.w):
				name = "s%d_%d" % (x, y)
				self.cellNames[(x, y)] = name
				parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="2" alphatest="blend" />' % (name, v(self.left + x * c), v(self.top + y * c), v(c), v(c)))
		parts.append('<widget name="cursor" position="0,0" size="%d,%d" zPosition="4" alphatest="blend" />' % (v(c), v(c)))
		parts.append('<widget name="messageBack" position="%d,%d" size="%d,%d" backgroundColor="#0e1420" zPosition="9" />' % (v(AREA_X + AREA_W // 2 - 260), v(300), v(520), v(120)))
		label("message", AREA_X + AREA_W // 2 - 250, 305, 500, 110, 28, "#ffffff", "center", z=10)
		x = SIDE_X
		label("title", x, 30, SIDE_W, 46, 34, "#ffffff")
		label("level", x, 80, SIDE_W, 30, 22, "#96d7ff")
		label("info", x, 120, SIDE_W, 130, 22, "#e0e4f0", valign="top")
		label("helpCaption", x, 262, SIDE_W, 30, 22, "#96d7ff")
		keysTop = 700 - keyHeight(self.colorKeys, SIDE_W, 17)
		label("help", x, 296, SIDE_W, keysTop - 296 - 8, 17, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 17, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Minefield"))

		for name in self.cellNames.values():
			self[name] = Pixmap()
		self["cursor"] = Pixmap()
		for name in ("message", "messageBack", "title", "level", "info", "helpCaption"):
			self[name] = Label("")
		self["title"].setText(_("Minefield"))
		self["helpCaption"].setText(_("Controls"))
		self["help"] = Label("\n".join((
			_("Arrows: move"),
			_("OK: open the square"),
			_("EXIT: back to menu"),
			"",
			_("A number tells how many mines lie around the square. Mark the mines with RED; OK on a number whose mines are all marked opens the squares around it. Open every safe square to win."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Open the square / new game")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1, 0), _("Left")),
			"right": (lambda: self.keyMove(1, 0), _("Right")),
			"up": (lambda: self.keyMove(0, -1), _("Up")),
			"down": (lambda: self.keyMove(0, 1), _("Down")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyFlag, _("Mark a mine / take the mark away")),
			"green": (self.keyLevel, _("Level (new game)")),
			"yellow": (self.keyNewGame, _("New game")),
		}, -1)

		self.newBest = False
		self.pixmaps = {}
		self.drawn = {}
		self.timer = eTimer()
		self.timer.callback.append(self.tick)
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.sweepScale))

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + "c%d_%s.png" % (self.cell, name))
		return self.pixmaps[name]

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		self.draw()
		self.timer.start(1000, False)

	def gameStop(self):
		self.timer.stop()
		game = self.game
		saveSettings(self.settings)
		name = "sweeper%d" % game.level
		if game.state == game.PLAY:
			gamesave.store(name, game, se)
		else:
			gamesave.forget(name)

	def tick(self):
		if self.game.state == self.game.PLAY:
			self.game.tick(1)
			self.drawInfo()

	# ---- keys -----------------------------------------------------------
	def keyMove(self, dx, dy):
		if not self.game.over():
			self.game.move(dx, dy)
			self.draw()

	def keyOk(self):
		game = self.game
		if game.over():
			self.keyNewGame()
			return
		game.open()
		if game.state == game.WON:
			best = self.settings.get("best%d" % game.level)
			if best is None or game.seconds < best:
				self.settings["best%d" % game.level] = game.seconds
				self.newBest = True
			saveSettings(self.settings)
		self.draw()

	def keyFlag(self):
		if self.game.flag():
			self.draw()

	def keyNewGame(self):
		self.game.new_game()
		self.newBest = False
		self.draw()

	def keyLevel(self):
		# the game of this level is kept (gameStop) and the next level opens
		self.close((self.game.level + 1) % len(se.LEVELS))

	# ---- drawing --------------------------------------------------------
	def setCell(self, name, key):
		if self.drawn.get(name) != key:
			self.drawn[name] = key
			self[name].instance.setPixmap(self.pic(key))

	def setText(self, name, text):
		if self.drawn.get(name) != text:
			self.drawn[name] = text
			self[name].setText(text)

	def setShown(self, name, on):
		if self.drawn.get("vis_" + name) != on:
			self.drawn["vis_" + name] = on
			if on:
				self[name].show()
			else:
				self[name].hide()

	def key(self, cell):
		game = self.game
		if game.state == game.LOST:
			if cell == game.hit:
				return "boom"
			if cell in game.flags and cell not in game.mines:
				return "wrong"
			if cell in game.mines and cell not in game.flags:
				return "mine"
		if cell in game.opened:
			return "open%d" % game.count(cell)
		return "flag" if cell in game.flags else "hidden"

	def draw(self):
		game = self.game
		for cell, name in self.cellNames.items():
			self.setCell(name, self.key(cell))
		x, y = game.cursor
		pos = (self.px(self.left + x * self.cell), self.px(self.top + y * self.cell))
		if self.drawn.get("cursorAt") != pos:
			self.drawn["cursorAt"] = pos
			self["cursor"].instance.move(ePoint(*pos))
		self.setCell("cursor", "cursor")
		self.setShown("cursor", not game.over())
		message = ""
		if game.state == game.WON:
			message = _("All mines found in %s!") % clock(game.seconds)
			if self.newBest:
				message += "\n" + _("New best time!")
		elif game.state == game.LOST:
			message = _("Boom! You hit a mine.")
		if message:
			message += "\n" + _("Press OK for a new game")
		self.setText("message", message)
		self.setShown("message", bool(message))
		self.setShown("messageBack", bool(message))
		self.drawInfo()

	def drawInfo(self):
		game = self.game
		names = (_("easy"), _("normal"), _("hard"))
		self.setText("level", _("Level: %s") % names[game.level] + "   (%d x %d)" % (game.w, game.h))
		lines = [_("Mines left: %d") % game.mines_left(), _("Time: %s") % clock(game.seconds)]
		best = self.settings.get("best%d" % game.level)
		if best is not None:
			lines.append(_("Best time: %s") % clock(best))
		self.setText("info", "\n".join(lines))
