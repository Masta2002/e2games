#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Tests the page "Settings & info" of the start menu (needs Pillow and resvg_py).
import importlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim


class Plugins:
	"""The part of Enigma2's list of plugins that E2games uses."""

	def __init__(self, found):
		self.found = found

	def getPlugins(self, where):
		return [p for p in self.found if p.where == where]

	def addPlugin(self, plugin):
		self.found.append(plugin)

	def removePlugin(self, plugin):
		self.found.remove(plugin)


def row(session, settings, key):
	while settings.ROWS[session.top.row] != key:
		e2sim.press(session, "down")


def main():
	e2sim.install("hd", None, "en")
	folder = tempfile.mkdtemp()
	e2sim.redirect(folder)
	menu_file = os.path.join(folder, "e2games_menu.json")
	plugin = importlib.import_module("E2games.plugin")
	settings = importlib.import_module("E2games.settings")
	registry = importlib.import_module("E2games.registry")
	descriptor = sys.modules["Plugins.Plugin"].PluginDescriptor

	# without a file, and with nonsense in it, the defaults count
	assert [settings.setting({}, k) for k in ("mainmenu", "extensions", "start")] == [False, True, "last"]
	assert settings.setting({"start": ["x"]}, "start") == "last"

	found = plugin.Plugins()
	assert len(found) == 3
	other = descriptor(name="Old Sudoku", where=descriptor.WHERE_PLUGINMENU, fnc=len, path="/x/Extensions/Sudoku/")
	for p in found:
		p.path = "/x/Extensions/E2games"
	plugins = sys.modules["Components.PluginComponent"].plugins = Plugins(found + [other])
	in_extensions = lambda: len(plugins.getPlugins(descriptor.WHERE_EXTENSIONSMENU))  # noqa: E731

	session = e2sim.Session()
	plugin.main(session)
	menu = session.top
	assert sorted(menu.games) == sorted(registry.GAMES)
	for key in ("menu", "blue"):
		e2sim.press(session, key)
		assert isinstance(session.top, settings.E2gamesSettings), key
		e2sim.press(session, "exit")
		assert session.top is menu
	e2sim.press(session, "menu")
	page = session.top

	row(session, settings, "mainmenu")
	assert not plugin.mainMenuEntry("mainmenu")
	e2sim.press(session, "ok")
	assert plugin.mainMenuEntry("mainmenu") and page["value0"].getText() == "yes"
	e2sim.press(session, "left")
	assert not plugin.mainMenuEntry("mainmenu")

	row(session, settings, "extensions")
	assert in_extensions() == 1
	e2sim.press(session, "ok")
	assert in_extensions() == 0 and len(plugin.Plugins()) == 2
	assert len(plugins.getPlugins(descriptor.WHERE_PLUGINMENU)) == 2          # only the one entry is gone
	e2sim.press(session, "ok")
	assert in_extensions() == 1 and len(plugin.Plugins()) == 3

	# deleting: only files of the games, and only after a yes
	ours = ["e2games_2048.best", "e2games_dice.save", "e2games_maze.speed", "e2games_mine.progress", "e2games_pinball_t2.score", "e2games_quiz.json"]
	keep = ["e2games_backup.tar", "settings", "e2gamesx.json", "e2games_menu.json"]
	for name in ours + keep[:-1]:
		with open(os.path.join(folder, name), "w") as f:
			f.write("1")
	row(session, settings, "delete")
	page.refresh()
	assert page["value4"].getText() == "6 files", page["value4"].getText()
	e2sim.press(session, "ok")
	e2sim.press(session, "exit")
	assert session.top is page and set(ours) <= set(os.listdir(folder))
	e2sim.press(session, "ok")
	e2sim.press(session, "ok")
	assert session.top is page and sorted(os.listdir(folder)) == sorted(keep), os.listdir(folder)
	e2sim.press(session, "ok")                                                # nothing left: only a message
	assert session.top is not page
	e2sim.press(session, "exit")

	# the well-known names: loaded from GitHub (here from the file in the repository), kept by "delete"
	names = importlib.import_module("E2games.names")
	import time
	here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "names", "registered.json")
	answers = {"ok": True}

	class Answer:
		def __init__(self):
			if not answers["ok"]:
				raise OSError("no network")
			self.f = open(here, "rb")

		def read(self, n):
			return self.f.read(n)

		def __enter__(self):
			return self

		def __exit__(self, *a):
			self.f.close()
	names.urlopen = lambda url, timeout=0: Answer()

	def loaded():
		for _i in range(100):
			e2sim.advance(0.25)
			if not page.loading:
				return
			time.sleep(0.02)
		raise AssertionError("the names did not load")
	row(session, settings, "names")
	i = settings.ROWS.index("names")
	assert page["value%d" % i].getText() == "no" and menu.names["blocks"] == "Blocks"
	e2sim.press(session, "ok")
	assert page["value%d" % i].getText() == "loading..."
	loaded()
	assert session.top is page and page["value%d" % i].getText() == "yes"
	assert menu.names["blocks"] == "Tetris" and menu.names["ludo"] == "Ludo" and menu.names["pinball"] == "Pinball"
	assert os.path.exists(os.path.join(folder, "e2games_names.json"))
	assert "e2games_names.json" not in [os.path.basename(f) for f in settings.gameFiles()]
	e2sim.press(session, "ok")                                                # off again
	assert page["value%d" % i].getText() == "no" and menu.names["blocks"] == "Blocks"
	assert not os.path.exists(os.path.join(folder, "e2games_names.json"))
	answers["ok"] = False                                                     # no network: a message, nothing kept
	e2sim.press(session, "ok")
	loaded()
	assert isinstance(session.top, e2sim.MessageBox) and page["value%d" % i].getText() == "no"
	e2sim.press(session, "exit")
	assert session.top is page

	# the group at the start
	row(session, settings, "start")
	e2sim.press(session, "right")
	e2sim.press(session, "right")
	assert page["value2"].getText() == "Favourites"
	while session.stack:
		session.top.close()
	with open(menu_file) as f:
		assert json.load(f)["start"] == registry.FAVOURITES
	for start, category in ((registry.FAVOURITES, registry.FAVOURITES), (registry.ALL, registry.ALL), ("last", registry.SPORT)):
		with open(menu_file, "w") as f:
			json.dump({"start": start, "category": registry.SPORT}, f)
		plugin.main(session)
		assert session.top.category == category, (start, session.top.category)
		session.top.close()
	assert not e2sim.state["problems"], e2sim.state["problems"]
	print("settings ok")


if __name__ == "__main__":
	main()
