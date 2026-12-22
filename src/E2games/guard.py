# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - an error in one game must not take the whole receiver down: the
# game's screen is closed, and the start menu tells what happened.
import traceback

from enigma import eTimer

from . import gamesave

lastError = None
listeners = []                # called when a game could not be opened: the menu tells it


def report(where, err):
	global lastError
	print("[E2games] error in %s: %s" % (where, err))
	traceback.print_exc()
	if lastError is None:             # what comes after the first error only follows from it
		lastError = "%s: %s" % (type(err).__name__, err)
	gamesave.broken = True            # the state that failed is not kept


def takeError():
	global lastError
	error, lastError = lastError, None
	return error


def startGame(session, open_it, where):
	"""Open a game; when that fails, go back to the screen that was open."""
	gamesave.newStart()
	depth = len(getattr(session, "dialog_stack", ()))
	try:
		open_it(session)
		return True
	except Exception as err:
		report(where, err)
		gamesave.dropRestored()
		goBack(session, depth)
		for func in list(listeners):
			func()
		return False


def goBack(session, depth):
	"""After a start that failed: the screen that was open is on top again."""
	try:
		if len(getattr(session, "dialog_stack", ())) > depth:
			if getattr(session, "in_exec", False):
				session.close(session.current_dialog)     # the new screen is open: it is closed as usual
			else:
				session.popCurrent()                      # it was never made
	except Exception:
		traceback.print_exc()
	from .imageload import release                    # (imageload needs this module)
	release()


class Guard:
	"""Catches errors in the key functions and timers of a game's screen."""

	def __init__(self, screen):
		self.screen = screen
		self.dead = False                 # an error happened, the screen is closing

	def wrap(self, func):
		def guarded(*args):
			if self.dead:
				return None
			try:
				return func(*args)
			except Exception as err:
				self.failed(err)
		return guarded

	def wrapClose(self, func):
		"""For onClose: it runs also after an error, and nothing may stop it."""
		def guarded(*args):
			try:
				return func(*args)
			except Exception as err:
				report(type(self.screen).__name__, err)
		return guarded

	def failed(self, err):
		self.dead = True
		report(type(self.screen).__name__, err)
		try:
			self.screen.close()
		except Exception:
			traceback.print_exc()

	def apply(self):
		for part in list(self.screen.values()):
			actions = getattr(part, "actions", None)
			if isinstance(actions, dict):
				for name in list(actions):
					actions[name] = self.wrap(actions[name])
		for part in list(self.screen.__dict__.values()):
			callbacks = getattr(part, "callback", None)
			if isinstance(part, eTimer) and isinstance(callbacks, list):
				callbacks[:] = [self.wrap(func) for func in callbacks]
		self.screen.onClose[:] = [self.wrapClose(func) for func in self.screen.onClose]


def protect(screen):
	# must be a bound method: Enigma2 would run anything else with exec()
	screen.onLayoutFinish.append(Guard(screen).apply)
