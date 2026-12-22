# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Code Breaker screen (Enigma2 front end for codebreak_engine).
import json

from enigma import ePoint

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen

from . import _
from .screenscale import screenScale
from .imageload import attachSkinImages, imageFolder, loadImage, prepareSkin
from .keyhelp import keyHeight, keyLabels, keySkin
from . import codebreak_engine as ce
from . import gamesave

PEG, PITCH, ROW_H = 40, 48, 48       # tools/make_codebreak.py
SMALL, SMALL_PITCH = 16, 19
BOARD_X = 150
SIDE_X, SIDE_W = 700, 560
BG = "#1c2433"
WOOD = "#7a5a3c"
SAVE_FILE = "/etc/enigma2/e2games_codebreak.json"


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


def openCodeBreaker(session, level=None):
	"""Open the game; another level has another board, so the screen closes
	with the level and is opened again."""
	def closed(*result):
		if result and result[0] is not None:
			openCodeBreaker(session, result[0])
	session.openWithCallback(closed, E2CodeBreaker, level)


class E2CodeBreaker(Screen, HelpableScreen):
	def __init__(self, session, level=None):
		self.colorKeys = {"red": _("RED: level (new game)"), "green": _("GREEN: hint"), "yellow": _("YELLOW: new game")}
		self.settings = loadSettings()
		if level is None:
			level = int(self.settings.get("level", 1)) % len(ce.LEVELS)
		self.settings["level"] = level
		saved, extra = gamesave.restore("codebreak%d" % level, ce, ce.Game)
		self.game = saved if saved is not None and saved.state == saved.PLAY else ce.Game(level)
		game = self.game
		scale, res = screenScale()
		self.codeScale = scale
		self.imgDir = imageFolder("codebreak")
		v = self.px
		# the board: the hidden code at the top, the first guess at the bottom
		self.pegX = BOARD_X + 56
		self.feedX = self.pegX + game.pegs * PITCH + 14
		width = self.feedX + 3 * SMALL_PITCH + 14 - BOARD_X
		height = 70 + game.rows * ROW_H + 10
		self.boardY = 40 + (640 - height) // 2
		self.secretY = self.boardY + 14
		parts = ['<screen name="E2CodeBreaker" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), BG)]

		def label(name, x, y, w, h, size, color, align="left", valign="center", extra="", z=8, bg=BG):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="%d" %s/>' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, bg, z, extra))

		def pix(name, x, y, w, h, z=3):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend" />' % (name, v(x), v(y), v(w), v(h), z))

		def box(name, x, y, w, h, colour, z=1):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" backgroundColor="%s" zPosition="%d" />' % (name, v(x), v(y), v(w), v(h), colour, z))

		box("board", BOARD_X, self.boardY, width, height, WOOD)
		box("line", BOARD_X + 10, self.boardY + 64, width - 20, 3, "#5a412a", z=2)
		box("rowMark", BOARD_X + 6, 0, width - 12, ROW_H, "#9a7652", z=2)
		self.pegNames = []
		for i in range(game.pegs):
			pix("secret%d" % i, self.pegX + i * PITCH, self.secretY, PEG, PEG)
		for r in range(game.rows):
			y = self.rowY(r)
			label("n%d" % r, BOARD_X + 6, y, 44, PEG, 18, "#f0e0c8", "center", z=3)
			for i in range(game.pegs):
				pix("p%d_%d" % (r, i), self.pegX + i * PITCH, y, PEG, PEG)
				fx, fy = self.feedXY(i)
				pix("f%d_%d" % (r, i), fx, y + fy, SMALL, SMALL)
		pix("cursor", 0, 0, PEG + 8, PEG + 8, z=4)
		parts.append('<widget name="messageBack" position="%d,%d" size="%d,%d" backgroundColor="#0e1420" zPosition="9" />' % (v(SIDE_X), v(470), v(SIDE_W - 20), v(110)))
		label("message", SIDE_X + 10, 475, SIDE_W - 40, 100, 26, "#ffffff", "center", z=10)
		x = SIDE_X
		label("title", x, 30, SIDE_W, 46, 34, "#ffffff")
		label("level", x, 80, SIDE_W, 30, 22, "#96d7ff")
		label("info", x, 116, SIDE_W, 60, 20, "#e0e4f0", valign="top")
		for i in range(8):
			pix("legend%d" % i, x + i * 62, 186, PEG, PEG)
			label("legendNo%d" % i, x + i * 62, 228, PEG, 24, 18, "#c8cce0", "center")
		label("helpCaption", x, 262, SIDE_W, 30, 22, "#96d7ff")
		keysTop = 700 - keyHeight(self.colorKeys, SIDE_W, 17)
		label("help", x, 296, SIDE_W, 170, 17, "#c8cce0", valign="top")
		parts.append(keySkin(self.colorKeys, x, 700, SIDE_W, 17, v, BG))
		parts.append("</screen>")
		self.skin = "\n".join(parts)
		self.keysTop = keysTop

		self.skin, lateImages = prepareSkin(self.skin)
		Screen.__init__(self, session)
		attachSkinImages(self, lateImages)
		HelpableScreen.__init__(self)
		self.setTitle("E2games - " + _("Code Breaker"))

		self.pixNames = ["cursor"] + ["secret%d" % i for i in range(game.pegs)] + ["legend%d" % i for i in range(8)]
		self.pixNames += ["p%d_%d" % (r, i) for r in range(game.rows) for i in range(game.pegs)]
		self.pixNames += ["f%d_%d" % (r, i) for r in range(game.rows) for i in range(game.pegs)]
		for name in self.pixNames:
			self[name] = Pixmap()
		labels = ["board", "line", "rowMark", "message", "messageBack", "title", "level", "info", "helpCaption"]
		labels += ["n%d" % r for r in range(game.rows)] + ["legendNo%d" % i for i in range(8)]
		for name in labels:
			self[name] = Label("")
		for r in range(game.rows):
			self["n%d" % r].setText(str(r + 1))
		for i in range(8):
			self["legendNo%d" % i].setText(str(i + 1) if i < game.colours else "")
		self["title"].setText(_("Code Breaker"))
		self["helpCaption"].setText(_("Controls"))
		self["help"] = Label("\n".join((
			_("LEFT / RIGHT: choose a place, UP / DOWN or 1-%d: colour") % game.colours,
			_("OK: try the row"),
			_("EXIT: back to menu"),
			"",
			_("Find the hidden colours. After each try, a black pin means a right colour in the right place, a white pin a right colour in another place."))))
		keyLabels(self, self.colorKeys)

		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.keyOk, _("Try the row / new game")),
			"cancel": (self.close, _("Back to menu")),
		}, -1)
		self["directionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": (lambda: self.keyMove(-1), _("Previous place")),
			"right": (lambda: self.keyMove(1), _("Next place")),
			"up": (lambda: self.keyColour(1), _("Next colour")),
			"down": (lambda: self.keyColour(-1), _("Previous colour")),
		}, -1)
		numbers = {}
		for n in range(1, 9):
			numbers[str(n)] = (lambda n=n: self.keyNumber(n), _("Colour by number"))
		self["numbers"] = HelpableActionMap(self, "NumberActions", numbers, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.keyLevel, _("Level (new game)")),
			"green": (self.keyHint, _("Hint")),
			"yellow": (self.keyNewGame, _("New game")),
		}, -1)

		self.pixmaps = {}
		self.drawn = {}
		self.onLayoutFinish.append(self.gameStart)
		self.onClose.append(self.gameStop)

	def px(self, x):
		return int(round(x * self.codeScale))

	def rowY(self, r):
		"""Guess r (0 = the first) from the bottom up."""
		return self.boardY + 70 + (self.game.rows - 1 - r) * ROW_H + (ROW_H - PEG) // 2

	def feedXY(self, i):
		per = (self.game.pegs + 1) // 2
		return self.feedX + (i % per) * SMALL_PITCH, 2 + (i // per) * SMALL_PITCH

	def pic(self, name):
		if name not in self.pixmaps:
			self.pixmaps[name] = loadImage(self.imgDir + name + ".png")
		return self.pixmaps[name]

	# ---- start / stop -------------------------------------------------
	def gameStart(self):
		for name in self.pixNames + ["message", "messageBack"]:
			self[name].hide()
		self.draw()

	def gameStop(self):
		game = self.game
		saveSettings(self.settings)
		name = "codebreak%d" % game.level
		if game.state == game.PLAY:
			gamesave.store(name, game, ce)
		else:
			gamesave.forget(name)

	# ---- keys -----------------------------------------------------------
	def keyMove(self, delta):
		if self.game.state == self.game.PLAY:
			self.game.move(delta)
			self.draw()

	def keyColour(self, delta):
		if self.game.state == self.game.PLAY:
			self.game.step(delta)
			self.draw()

	def keyNumber(self, n):
		game = self.game
		if game.state == game.PLAY and n <= game.colours:
			game.set(n - 1)
			game.move(1)
			self.draw()

	def keyOk(self):
		game = self.game
		if game.state != game.PLAY:
			self.keyNewGame()
			return
		if game.submit() is None:
			return
		if game.state != game.PLAY:
			key = "%d" % game.level
			stats = self.settings.setdefault("stats" + key, [0, 0])
			stats[0] += 1
			if game.state == game.WON:
				stats[1] += 1
				best = self.settings.get("best" + key)
				if best is None or len(game.guesses) < best:
					self.settings["best" + key] = len(game.guesses)
			saveSettings(self.settings)
		self.draw()

	def keyHint(self):
		if self.game.hint() is not None:
			self.draw()

	def keyNewGame(self):
		self.game.new_game()
		self.draw()

	def keyLevel(self):
		# the game of this level is kept (gameStop) and the next level opens
		self.close((self.game.level + 1) % len(ce.LEVELS))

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

	def draw(self):
		game = self.game
		playing = game.state == game.PLAY
		done = len(game.guesses)
		for i in range(game.pegs):
			key = "peg%d" % game.secret[i] if not playing or i in game.known else "hidden"
			self.place("secret%d" % i, key)
		for r in range(game.rows):
			y = self.rowY(r)
			if r < done:
				guess, black, white = game.guesses[r]
				pins = ["black"] * black + ["white"] * white
			elif r == done and playing:
				guess = game.current
				pins = []
			else:
				guess = [None] * game.pegs
				pins = []
			for i in range(game.pegs):
				c = guess[i]
				self.place("p%d_%d" % (r, i), "hole" if c is None else "peg%d" % c)
				self.place("f%d_%d" % (r, i), pins[i] if i < len(pins) else "small_hole")
		if playing:
			y = self.rowY(done)
			self.place("cursor", "cursor", self.pegX + game.slot * PITCH - 4, y - 4)
			markY = self.px(y - (ROW_H - PEG) // 2)
			if self.drawn.get("rowMarkY") != markY:
				self.drawn["rowMarkY"] = markY
				self["rowMark"].instance.move(ePoint(self.px(BOARD_X + 6), markY))
		else:
			self.place("cursor", None)
		self.setShown("rowMark", playing)
		for i in range(8):
			self.place("legend%d" % i, "peg%d" % i if i < game.colours else None)
		names = (_("easy"), _("normal"), _("hard"))
		self.setText("level", _("Level: %s") % names[game.level])
		rules = _("%d places, %d colours") % (game.pegs, game.colours)
		rules += ", " + (_("colours can repeat") if game.repeats else _("no colour twice"))
		lines = [rules]
		stats = self.settings.get("stats%d" % game.level, [0, 0])
		line = _("Won %d of %d") % (stats[1], stats[0])
		best = self.settings.get("best%d" % game.level)
		if best is not None:
			line += "   " + _("Best: %d tries") % best
		lines.append(line)
		self.setText("info", "\n".join(lines))
		message = ""
		if game.state == game.WON:
			message = _("You found the code in %d tries!") % done
		elif game.state == game.LOST:
			message = _("No tries left - the code is shown above.")
		elif not game.complete():
			message = ""
		if message:
			message += "\n" + _("Press OK for a new game")
		self.setText("message", message)
		self.setShown("message", bool(message))
		self.setShown("messageBack", bool(message))
