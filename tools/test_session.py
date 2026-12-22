#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# The start menu and the guard with a session that works as Enigma2's does
# (StartEnigma.py and Screens/Screen.py of openATV): a screen is closed a
# moment after close(), the screen below is active again before the callback
# of the closed one runs, and a screen that fails while it is opened leaves
# the session in one of several states.  No error may reach the session.
import importlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim


def realScreens():
	"""e2sim's screens do everything at once; here they go step by step."""
	Screen = e2sim.Screen
	plainInit, plainLayout = Screen.__init__, Screen.layout

	def __init__(self, session, parent=None):
		plainInit(self, session, parent)
		self.execing = False
		self.closeOnNextExec = None
		self.alreadyShown = False

	def applySkin(self):
		kept = self.onExecBegin, self.onShown, self.onShow
		self.onExecBegin, self.onShown, self.onShow = [], [], []
		try:
			plainLayout(self)                    # the widgets and onLayoutFinish
		finally:
			added = self.onExecBegin, self.onShown, self.onShow
			self.onExecBegin, self.onShown, self.onShow = kept
			for old, new in zip(kept, added):
				old.extend(new)

	def execBegin(self):
		if self.closeOnNextExec is not None:
			result, self.closeOnNextExec = self.closeOnNextExec, None
			self.execing = True
			self.close(*result)
			return
		first, self.onFirstExecBegin = self.onFirstExecBegin, []
		for method in self.onExecBegin + first:
			method()
			if self.session.current_dialog != self:
				return
		self.execing = True
		for method in self.onShown:
			method()

	def execEnd(self):
		self.execing = False
		for method in self.onExecEnd:
			method()

	def doClose(self):
		self.hide()
		for method in self.onClose:
			method()
		for name in list(self):
			del self[name]
		self.__dict__.clear()

	def close(self, *result):
		if not self.execing:
			self.closeOnNextExec = result
		else:
			self.session.close(self, *result)

	def show(self):
		if not (self.shown and self.alreadyShown) and self.instance:
			self.shown = self.alreadyShown = True
			for method in self.onShow:
				method()

	def hide(self):
		if self.shown and self.instance:
			self.shown = False
			for method in self.onHide:
				method()

	for method in (__init__, applySkin, execBegin, execEnd, doClose, close, show, hide):
		setattr(Screen, method.__name__, method)


class Session:
	"""StartEnigma.Session without the display's screens.  bsod: the setting
	config.crash.bsodpython, with it open() puts the old screen back itself."""

	def __init__(self, bsod):
		self.bsod = bsod
		self.delay_timer = e2sim.eTimer()
		self.delay_timer.callback.append(self.processDelay)
		self.pendingCallbacks = []
		self.current_dialog = None
		self.dialog_stack = []
		self.in_exec = False

	top = property(lambda self: self.current_dialog)
	stack = property(lambda self: [d for d, shown in self.dialog_stack] + [d for d in [self.current_dialog] if d is not None])

	def processDelay(self):
		dialog = self.current_dialog
		callback, result = dialog.callback, dialog.returnValue
		if self.pendingCallbacks:
			self.pendingCallbacks.append((None, (), dialog))
		else:
			dialog.doClose()
		self.current_dialog = None
		try:
			self.popCurrent()
			if callback is not None:
				self.pendingCallbacks.append((callback, result, None))
			while self.pendingCallbacks:
				callback, result, dialog = self.pendingCallbacks[0]
				if dialog is None and not (self.in_exec or self.current_dialog is None):
					break
				self.pendingCallbacks.pop(0)
				if dialog is not None:
					dialog.doClose()
				else:
					callback(*result)
		except Exception:
			pending, self.pendingCallbacks = self.pendingCallbacks, []
			for callback, result, dialog in pending:
				if dialog is not None:
					dialog.doClose()
			raise

	def execBegin(self, first=True, do_show=True):
		if self.in_exec:
			raise AssertionError("[StartEnigma] Error: Already in exec!")
		self.in_exec = True
		dialog = self.current_dialog
		dialog.execBegin()
		if dialog == self.current_dialog and do_show:
			dialog.show()

	def execEnd(self, last=True):
		assert self.in_exec
		self.in_exec = False
		self.current_dialog.execEnd()
		self.current_dialog.hide()

	def instantiateDialog(self, screen, *arguments, **kwargs):
		dialog = screen(self, *arguments, **kwargs)
		dialog.applySkin()
		return dialog

	def pushCurrent(self):
		if self.current_dialog is not None:
			self.dialog_stack.append((self.current_dialog, self.current_dialog.shown))
			self.execEnd(last=False)

	def popCurrent(self):
		if self.dialog_stack:
			self.current_dialog, do_show = self.dialog_stack.pop()
			self.execBegin(first=False, do_show=do_show)
		else:
			self.current_dialog = None

	def openWithCallback(self, callback, screen, *arguments, **kwargs):
		dialog = self.open(screen, *arguments, **kwargs)
		dialog.callback = callback
		return dialog

	def open(self, screen, *arguments, **kwargs):
		if self.dialog_stack and not self.in_exec:
			raise RuntimeError("[StartEnigma] Error: Modal open are allowed only from a screen which is modal!")
		self.pushCurrent()
		if self.bsod:
			try:
				dialog = self.current_dialog = self.instantiateDialog(screen, *arguments, **kwargs)
			except Exception:
				self.popCurrent()
				raise
		else:
			dialog = self.current_dialog = self.instantiateDialog(screen, *arguments, **kwargs)
		dialog.callback = None
		self.execBegin()
		return dialog

	def close(self, screen, *result):
		if not self.in_exec:
			return
		if screen != self.current_dialog:
			raise AssertionError("[StartEnigma] Error: Attempt to close non-current screen!")
		self.current_dialog.returnValue = result
		self.delay_timer.start(0, True)
		self.execEnd()


class Below(e2sim.Screen):
	"""The screen the menu is opened from (the plugin list)."""

	def __init__(self, session):
		self.skin = '<screen position="center,center" size="400,200"><widget name="text" position="0,0" size="400,200" font="Regular;20" /></screen>'
		e2sim.Screen.__init__(self, session)
		self["text"] = e2sim.Label("below")


class Other(Below):
	"""The screen of another plugin."""


class Bench:
	"""A session with the menu open, and its own folder for the saved files."""

	def __init__(self, bsod=True, files=None):
		self.folder = tempfile.mkdtemp()
		e2sim.redirect(self.folder)
		for name, text in (files or {}).items():
			with open(os.path.join(self.folder, name), "w") as f:
				f.write(text)
		self.plugin = importlib.import_module("E2games.plugin")
		self.guard = importlib.import_module("E2games.guard")
		self.guard.takeError()
		self.session = Session(bsod)
		self.session.open(Below)
		self.plugin.main(self.session)
		self.menu = self.session.top
		assert type(self.menu).__name__ == "E2gamesMenu" and self.session.in_exec

	def wait(self, seconds=0.5):
		e2sim.advance(seconds)

	def key(self, *keys):
		for key in keys:
			e2sim.press(self.session, key)
			self.wait(0)

	def play(self, game):
		"""OK on a game in the menu, as the player does it."""
		self.menu.category = "all"
		self.menu.fill(game)
		assert self.menu.current() == game
		self.key("ok")
		return self.session.top

	def told(self, part):
		"""The menu is back and tells about the error; the message is closed."""
		self.wait()
		box = self.session.top
		assert type(box).__name__ == "MessageBox", "no message, on top: %s" % type(box).__name__
		assert part in box["text"].text, box["text"].text
		self.key("ok")
		self.back()

	def back(self):
		self.wait()
		assert self.session.top is self.menu and self.session.in_exec and len(self.session.dialog_stack) == 1, (
			type(self.session.top).__name__, self.session.in_exec, len(self.session.dialog_stack))
		assert self.guard.lastError is None

	def saved(self):
		return sorted(name for name in os.listdir(self.folder) if name.endswith(".save"))

	def end(self):
		self.key("exit")
		self.wait()
		assert type(self.session.top).__name__ == "Below"
		assert not [t for t in e2sim.state["timers"] if t.due is not None and t is not self.session.delay_timer], "a timer still runs"


def boom(*args):
	raise ValueError("boom")


def changed(cls, **methods):
	"""Give a class other methods; returns what puts the old ones back."""
	old = {name: cls.__dict__.get(name) for name in methods}
	for name, method in methods.items():
		setattr(cls, name, method)

	def undo():
		for name, method in old.items():
			if method is None:
				delattr(cls, name)
			else:
				setattr(cls, name, method)
	return undo


def testFailingStart(bsod):
	"""The game fails while it is made, laid out or begun."""
	dice = importlib.import_module("E2games.dice").E2Dice
	for step in ("build", "started", "begin"):
		bench = Bench(bsod)
		if step == "begin":
			undo = changed(dice, started=lambda self: self.onExecBegin.append(boom))
		else:
			undo = changed(dice, **{step: boom})
		try:
			bench.play("dice")
			bench.told("boom")
		finally:
			undo()
		screen = bench.play("dice")                      # and it can be played again
		assert type(screen).__name__ == "E2Dice", step
		bench.key("exit")
		bench.back()
		bench.end()


def testOtherPlugin(bsod):
	"""Another plugin opens its screen and fails after that."""
	bench = Bench(bsod)

	def opener(session):
		session.open(Other)
		boom()

	assert bench.guard.startGame(bench.session, opener, "other") is False
	bench.told("boom")
	bench.end()


def testOpenedAgain(bsod):
	"""A game that closes to be opened again in another size fails then."""
	sweeper = importlib.import_module("E2games.sweeper").E2Sweeper
	bench = Bench(bsod)
	screen = bench.play("sweeper")
	plain = sweeper.__init__

	def init(self, session, level=None):
		if level == 2:
			boom()
		plain(self, session, level)

	undo = changed(sweeper, __init__=init)
	try:
		screen.close(1)                              # as the screen does it for another level
		bench.wait()
		assert type(bench.session.top).__name__ == "E2Sweeper" and bench.session.top is not screen
		bench.session.top.close(2)
		bench.told("boom")
	finally:
		undo()
	bench.end()


def testErrorWhilePlaying(bsod):
	bench = Bench(bsod)
	screen = bench.play("dice")
	screen.game = None
	bench.key("ok")
	bench.told("NoneType")
	bench.end()


def testSavedGames():
	"""Only the saved game of the game that fails is given up."""
	dice = importlib.import_module("E2games.dice").E2Dice
	memory = importlib.import_module("E2games.memory").E2Memory
	bench = Bench()
	bench.play("dice")
	bench.key("ok", "exit")                              # a roll: there is something to keep
	bench.back()
	assert bench.saved() == ["e2games_dice.save"]
	bench.play("dice")                                   # goes on with the saved game
	bench.key("exit")
	bench.back()
	undo = changed(memory, build=boom)
	try:
		bench.play("memory")
		bench.told("boom")
	finally:
		undo()
	assert bench.saved() == ["e2games_dice.save"], "the saved game of another game is gone"
	undo = changed(dice, started=boom)
	try:
		bench.play("dice")
		bench.told("boom")
	finally:
		undo()
	assert bench.saved() == [], "a saved game that can not be opened is still there"
	bench.end()


def testCovered():
	"""A game stands still while another screen is open over it."""
	engine = importlib.import_module("E2games.quiz_engine")
	bench = Bench()
	quiz = bench.play("quiz")
	bench.wait(3)
	left = quiz.game.left
	assert left == engine.SECONDS - 3, left
	bench.session.open(e2sim.MessageBox, "a message of the receiver")
	bench.wait(60)
	assert quiz.game.left == left and quiz.game.state == engine.ASK
	bench.key("ok")
	bench.wait(2)
	assert quiz.game.left == left - 2, quiz.game.left
	bench.key("exit")
	bench.back()
	# a step that is due once waits and is done when the game is back
	memory = bench.play("memory")
	steps = []
	plain = type(memory).step
	undo = changed(type(memory), step=lambda self: steps.append(1) or plain(self))
	try:
		memory.later(200)
		bench.session.open(e2sim.MessageBox, "a message of the receiver")
		bench.wait(5)
		assert not steps
		bench.key("ok")
		bench.wait(1)
		assert steps == [1], steps
	finally:
		undo()
	bench.key("exit")
	bench.back()
	bench.end()


def testQuizScore():
	"""The high score is kept as soon as the last question is answered."""
	bench = Bench()
	quiz = bench.play("quiz")
	g = quiz.game
	while g.number + 1 < len(g.round):
		quiz.cursor = g.correct()
		bench.key("ok", "ok")
	quiz.cursor = g.correct()
	bench.key("ok")                                      # the last answer
	assert g.score > 0
	with open(os.path.join(bench.folder, "e2games_quiz.json")) as f:
		assert json.load(f)["best"] == g.score
	bench.key("exit")                                    # not OK: the score is there all the same
	bench.back()
	quiz = bench.play("quiz")
	assert quiz.settings["best"] == g.score and len(quiz.settings["seen"]) == len(g.round)
	bench.key("exit")
	bench.back()
	bench.end()


def testMenuFile():
	"""A settings file of the menu with anything in it does no harm."""
	for text in ('{"favourites": null}', '{"favourites": 5, "recent": null}', '{"favourites": {"a": 1}}', '{"recent": [["dice"], {"x": 1}, 7, "dice"]}',
			'{"favourites": [["dice"], null, "quiz"], "category": ["x"], "game": {"y": 2}, "mainmenu": "yes"}', "[1, 2]", "{"):
		bench = Bench(files={"e2games_menu.json": text})
		for group in range(8):
			bench.key("green", "right", "down", "yellow", "yellow")
		bench.play("dice")
		bench.key("exit")
		bench.back()
		bench.end()
		with open(os.path.join(bench.folder, "e2games_menu.json")) as f:
			data = json.load(f)
		assert data["recent"][0] == "dice" and all(isinstance(g, str) for g in data["recent"] + data["favourites"]), data


def main():
	e2sim.install("hd", tempfile.mkdtemp(), "en")
	realScreens()
	guard = importlib.import_module("E2games.guard")
	guard.traceback.print_exc = lambda *args: None         # expected here
	guard.print = lambda *args: None
	for bsod in (True, False):
		testFailingStart(bsod)
		testOtherPlugin(bsod)
		testOpenedAgain(bsod)
		testErrorWhilePlaying(bsod)
	testSavedGames()
	testCovered()
	testQuizScore()
	testMenuFile()
	assert not e2sim.state["problems"], e2sim.state["problems"]
	print("session ok")


if __name__ == "__main__":
	main()
