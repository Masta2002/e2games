# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - Quiz screen.
from Components.Language import language

from . import _
from . import quiz_engine as engine
from . import theme
from .gamescreen import GameScreen
from .imageload import PLUGIN_DIR

BOX_X, BOX_Y, BOX_W, BOX_H, STEP = 40, 300, 840, 84, 98


class E2Quiz(GameScreen):
	NAME = "quiz"
	ENGINE = engine
	GAME_CLASS = engine.Game
	NUMBERS = True

	def build(self):
		try:
			lang = language.getLanguage()[:2]
		except Exception:
			lang = "en"
		self.questions = engine.load(PLUGIN_DIR, lang)
		self.game = self.newGame()
		self.cursor = 0
		self.box("back", BOX_X, 30, BOX_W, 240, theme.PANEL, 1)
		self.label("top", BOX_X + 20, 40, BOX_W - 40, 34, 21, theme.CAPTION)
		self.label("question", BOX_X + 24, 80, BOX_W - 48, 170, 32, theme.TEXT, "center")
		self.box("timeBack", BOX_X, 276, BOX_W, 8, theme.LINE, 1)
		self.box("time", BOX_X, 276, BOX_W, 8, theme.GOLD, 2)
		for i in range(4):
			self.pix("a%d" % i, BOX_X, BOX_Y + i * STEP, BOX_W, BOX_H, 3)
			self.label("n%d" % i, BOX_X + 24, BOX_Y + i * STEP, 50, BOX_H, 30, theme.GOLD)
			self.label("t%d" % i, BOX_X + 80, BOX_Y + i * STEP, BOX_W - 100, BOX_H, 28, theme.TEXT)
		self.messageArea = (190, 250, 540, 190)

	def newGame(self):
		group = self.settings.get("group")
		return engine.Game(self.questions, group if group in engine.GROUPS else None, self.settings.get("seen", []))

	def finished(self):
		return True                      # a question with a clock is not kept

	def groupName(self, group):
		return {None: _("All subjects"), "geo": _("Geography"), "nat": _("Nature and science"), "his": _("History"), "kul": _("Art and books"),
			"spo": _("Sport"), "tec": _("Technology"), "all": _("Everyday life")}[group]

	def helpLines(self):
		return [_("UP / DOWN or 1-4: choose an answer"), _("OK: give the answer / go on"), _("EXIT: back to menu"), "",
			_("Twelve questions that get harder. A quick answer brings more points. Each help can be used once.")]

	def colourKeys(self):
		return {"red": (_("help: two answers less"), self.keyHalf), "green": (_("help: another question"), self.keySkip),
			"yellow": (_("new game"), self.restart), "blue": (_("subject (new game)"), self.nextGroup)}

	# ---- keys -------------------------------------------------------------------
	def nextGroup(self):
		groups = (None,) + engine.GROUPS
		now = self.settings.get("group")
		self.settings["group"] = groups[(groups.index(now) + 1) % len(groups)] if now in groups else None
		self.restart()

	def restart(self):
		self.game = self.newGame()
		self.cursor = 0
		self.started()
		self.draw()

	def started(self):
		self.repeat(1000)

	def step(self):
		if self.game.state == engine.ASK:
			self.game.second()
			self.answered()
			self.draw()

	def answered(self):
		"""After an answer, or when the time is over."""
		g = self.game
		if g.state == engine.ASK:
			return
		seen = self.settings.get("seen", []) + [g.question()[2]]
		self.settings["seen"] = seen[-60:]
		if g.number + 1 >= len(g.round):             # the last question: the score is complete
			self.settings["best"] = max(self.settings.get("best", 0), g.score)
			self.keep()

	def keyHalf(self):
		if self.game.useHalf():
			while self.cursor in self.game.gone:
				self.cursor = (self.cursor + 1) % 4
			self.draw()

	def keySkip(self):
		if self.game.useSkip(self.questions):
			self.repeat(1000)                        # the new question has its whole time
			self.draw()

	def keyMove(self, dx, dy):
		if self.game.state == engine.ASK:
			for k in range(4):
				self.cursor = (self.cursor + (dy or dx)) % 4
				if self.cursor not in self.game.gone:
					break
			self.draw()

	def keyNumber(self, n):
		if 1 <= n <= 4 and self.game.state == engine.ASK and n - 1 not in self.game.gone:
			self.cursor = n - 1
			self.draw()

	def keyOk(self):
		g = self.game
		if g.state == engine.OVER:
			return self.restart()
		if g.state == engine.ASK:
			g.answer(self.cursor)
			self.answered()
		else:
			g.next()
			self.cursor = 0
			if g.state == engine.ASK:
				self.repeat(1000)                    # the new question has its whole time
		self.draw()

	# ---- drawing -----------------------------------------------------------------
	def draw(self):
		g = self.game
		q = g.question()
		self.setText("top", _("Question %d of %d") % (g.number + 1, len(g.round)) + "   -   " + self.groupName(q[0]) + "   -   " + (_("easy"), _("normal"), _("hard"))[q[1] - 1])
		self.setText("question", q[2])
		self.moveBox("time", BOX_X, 276, max(1, BOX_W * g.left // engine.SECONDS), 8)
		for i in range(4):
			if g.state == engine.ASK:
				key = "gone" if i in g.gone else "chosen" if i == self.cursor else "plain"
			else:
				key = "right" if i == g.correct() else "wrong" if i == g.given else "gone" if i in g.gone else "plain"
			self.place("a%d" % i, key)
			self.setText("n%d" % i, "" if i in g.gone else "%d" % (i + 1))
			self.setText("t%d" % i, "" if i in g.gone else g.answers[i])
		status = ""
		if g.state == engine.SHOW:
			status = _("Right!") if g.given == g.correct() else _("The time is over") if g.given is None else _("Wrong!")
			status += "\n" + _("OK: go on")
		elif g.state == engine.ASK:
			status = _("%d seconds") % g.left
		self.side(self.groupName(g.group), [_("Score: %d") % g.score, _("Right answers: %d") % g.right,
			_("High score: %d") % self.settings.get("best", 0), _("Helps left: %d") % (int(g.half) + int(g.skip))], status)
		text = ""
		if g.state == engine.OVER:
			text = _("%d of %d right") % (g.right, len(g.round)) + "\n" + _("Score: %d") % g.score + "\n" + _("Press OK for a new game")
		self.message(text)
