# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the well-known names of the games, an option.
#
# The games have names of their own.  Some are like games whose names are
# registered trademarks; those names are not part of the plugin.  Anyone who
# wants them can load the file names/registered.json from the GitHub repository
# on the page "Settings & info".  It is kept in /etc/enigma2 and used instead of
# the plugin's names until it is removed on the same page.
#
# The file: {"version": 1, "names": {"<game id>": "<name>" or {"<language>": "<name>", ...}}}
# A name for a language ("de") is used for that language; "" holds the name for
# all others.  A game without a name for the receiver's language keeps its own.
import json
import os
import threading
from urllib.request import urlopen

from .storage import write

PACK_FILE = "/etc/enigma2/e2games_names.json"
URL = "https://raw.githubusercontent.com/onni-k/e2games/main/names/registered.json"
MAX_BYTES = 65536              # the file is about 1 KB: anything much bigger is not it
MAX_NAME = 40                  # characters
TIMEOUT = 15                   # seconds for the download

_pack = {"loaded": False, "names": {}}


def clean(data, games):
	"""The names in `data` (the file, read as JSON) that are fit to show: only known
	games, short plain text.  Raises ValueError for a file that is not a names file."""
	if not isinstance(data, dict) or not isinstance(data.get("names"), dict):
		raise ValueError("not a names file")

	def fit(text):
		return isinstance(text, str) and 0 < len(text.strip()) <= MAX_NAME and text.isprintable()

	names = {}
	for game, value in data["names"].items():
		if game not in games:
			continue
		if isinstance(value, str):
			value = {"": value}
		if not isinstance(value, dict):
			continue
		kept = {lang: text.strip() for lang, text in value.items()
			if isinstance(lang, str) and (lang == "" or (len(lang) == 2 and lang.isalpha() and lang.islower())) and fit(text)}
		if kept:
			names[game] = kept
	if not names:
		raise ValueError("no names in the file")
	return names


def installed():
	return os.path.exists(PACK_FILE)


def _load(games):
	_pack["loaded"] = True
	_pack["names"] = {}
	try:
		with open(PACK_FILE, encoding="utf-8") as f:
			_pack["names"] = clean(json.loads(f.read(MAX_BYTES + 1)), games)
	except (OSError, ValueError) as err:
		if installed():
			print("[E2games] the names file can not be used: %s" % err)


def name(game, language, games):
	"""The well-known name of a game for a language ("de"), or None."""
	if not _pack["loaded"]:
		_load(games)
	value = _pack["names"].get(game)
	if not value:
		return None
	return value.get(language) or value.get("")


def forget():
	"""Read the file again the next time a name is asked for."""
	_pack["loaded"] = False


def remove():
	try:
		os.remove(PACK_FILE)
	except OSError as err:
		if installed():
			print("[E2games] could not delete %s: %s" % (PACK_FILE, err))
			return False
	forget()
	return True


class Download:
	"""Loads the names file in a thread; `done(error)` is called in the GUI thread
	(error is None when the file was saved).  The receiver keeps running meanwhile."""

	def __init__(self, games, done):
		from enigma import eTimer
		self.games = games
		self.done = done
		self.result = None
		self.thread = threading.Thread(target=self.run)
		self.thread.daemon = True
		self.timer = eTimer()
		self.timer.callback.append(self.check)
		self.thread.start()
		self.timer.start(200, False)

	def run(self):
		try:
			with urlopen(URL, timeout=TIMEOUT) as answer:
				raw = answer.read(MAX_BYTES + 1)
			if len(raw) > MAX_BYTES:
				raise ValueError("the file is too big")
			data = json.loads(raw.decode("utf-8"))
			clean(data, self.games)                  # check it before it is kept
			write(PACK_FILE, json.dumps(data, ensure_ascii=False, indent=1))
			if not installed():
				raise OSError("could not write %s" % PACK_FILE)
			self.result = ("ok", None)
		except Exception as err:  # pylint: disable=broad-exception-caught  # no network, a missing file, anything
			self.result = ("error", str(err) or err.__class__.__name__)

	def check(self):
		if self.result is None:
			return
		self.timer.stop()
		forget()
		self.done(None if self.result[0] == "ok" else self.result[1])

	def cancel(self):
		self.timer.stop()
		self.done = lambda error: None
