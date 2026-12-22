# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the page "Settings & info" of the start menu (MENU or BLUE).
import os

from enigma import ePoint

from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen

from . import _, __version__
from . import registry
from . import theme
from .gamesave import SAVE_DIR
from .screenscale import screenScale
from .storage import saveSettings

MENU_FILE = "/etc/enigma2/e2games_menu.json"
LAST = "last"
STARTS = (LAST, registry.ALL, registry.FAVOURITES)
# what the games write; anything else in the folder is not ours
ENDINGS = (".best", ".json", ".level", ".progress", ".save", ".score", ".speed", ".table")

ROWS = ("mainmenu", "extensions", "start", "delete")
DEFAULTS = {"mainmenu": False, "extensions": True, "start": LAST}
LEFT, TOP, WIDTH, ROW_H = 57, 96, 1166, 54


def setting(data, key):
	"""The value of a setting; a file that was changed by hand may hold anything."""
	value = data.get(key, DEFAULTS[key])
	if key == "start":
		return value if value in STARTS else LAST
	return bool(value)


def gameFiles():
	"""The files with saved games, high scores and the settings of the games."""
	try:
		names = sorted(os.listdir(SAVE_DIR))
	except OSError:
		return []
	menu = os.path.basename(MENU_FILE)
	return [SAVE_DIR + "/" + n for n in names if n.startswith("e2games_") and n.endswith(ENDINGS) and n != menu]


class E2gamesSettings(Screen, HelpableScreen):
	"""Changes `data`, the settings of the start menu, and writes them at once."""

	def __init__(self, session, data, changed):
		self.pageScale = screenScale()[0]
		self.data = data
		self.changed = changed            # called with the name of a setting that was changed
		self.row = 0
		v = self.toPx
		parts = ['<screen name="E2gamesSettings" position="center,center" size="%d,%d" title="E2games" flags="wfNoBorder" backgroundColor="%s">' % (v(1280), v(720), theme.BG)]

		def label(name, x, y, w, h, size, color, align="left", valign="center", back=None, z=3):
			parts.append('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" foregroundColor="%s" backgroundColor="%s" %szPosition="%d" />' % (
				name, v(x), v(y), v(w), v(h), v(size), align, valign, color, back or theme.BG, "" if back else 'transparent="1" ', z))

		label("title", LEFT, 14, WIDTH, 50, 36, theme.TEXT)
		label("mark", LEFT, TOP, WIDTH, ROW_H - 4, 20, theme.TEXT, back=theme.LINE, z=1)
		for i in range(len(ROWS)):
			label("name%d" % i, LEFT + 16, TOP + i * ROW_H, 770, ROW_H - 4, 24, theme.TEXT)
			label("value%d" % i, LEFT + 796, TOP + i * ROW_H, 354, ROW_H - 4, 24, theme.GOLD, "right")
		label("about", LEFT + 16, 332, WIDTH - 32, 64, 20, theme.SOFT, valign="top")
		label("line", LEFT, 408, WIDTH, 2, 10, theme.TEXT, back=theme.LINE, z=1)
		label("infoTitle", LEFT + 16, 420, 500, 34, 24, theme.CAPTION)
		label("info", LEFT + 16, 458, WIDTH - 32, 130, 20, theme.SOFT, valign="top")
		label("hint", LEFT, 654, WIDTH, 26, 18, theme.MUTED)
		parts.append("</screen>")
		self.skin = "\n".join(parts)
		Screen.__init__(self, session)
		HelpableScreen.__init__(self)
		self.setTitle("E2games")
		self["title"] = Label(_("Settings & info"))
		self["infoTitle"] = Label(_("Info"))
		self["info"] = Label("\n".join((
			_("Installed version: %s") % __version__,
			_("%d games") % len(registry.GAMES),
			_("Licence: GNU General Public License, version 3 or later"),
			_("Based on: %s") % "e2games, github.com/onni-k/e2games")))
		self["hint"] = Label(_("UP / DOWN: choose    LEFT / RIGHT / OK: change    EXIT: back"))
		for name in ("mark", "line", "about"):
			self[name] = Label("")
		for i in range(len(ROWS)):
			self["name%d" % i] = Label("")
			self["value%d" % i] = Label("")
		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (lambda: self.change(1), _("Change the setting")),
			"cancel": (self.close, _("Back to the start menu")),
		}, -1)
		self["directions"] = HelpableActionMap(self, "DirectionActions", {
			"up": (lambda: self.choose(-1), _("Previous setting")),
			"down": (lambda: self.choose(1), _("Next setting")),
			"left": (lambda: self.change(-1), _("Change the setting")),
			"right": (lambda: self.change(1), _("Change the setting")),
		}, -1)
		self.onLayoutFinish.append(self.refresh)

	def toPx(self, x):
		return int(round(x * self.pageScale))

	def valueText(self, key):
		if key == "delete":
			return _("%d files") % len(gameFiles())
		value = setting(self.data, key)
		if key == "start":
			return _("the one used last") if value == LAST else registry.categoryName(value)
		return _("yes") if value else _("no")

	def refresh(self):
		names = {
			"mainmenu": (_("Show E2games in the main menu"), _("An entry in the main menu of the receiver.")),
			"extensions": (_("Show E2games in the extensions menu"), _("The menu on the BLUE key while watching TV. E2games always stays in the list of plugins.")),
			"start": (_("Group shown at the start"), _("The group that is open when the start menu appears.")),
			"delete": (_("Delete saved games and high scores"), _("Also resets the level, speed and opponent chosen in the games. The favourites and this page stay as they are.")),
		}
		for i, key in enumerate(ROWS):
			self["name%d" % i].setText(names[key][0])
			self["value%d" % i].setText(self.valueText(key))
		self["about"].setText(names[ROWS[self.row]][1])
		self["mark"].instance.move(ePoint(self.toPx(LEFT), self.toPx(TOP + self.row * ROW_H)))

	def choose(self, step):
		self.row = (self.row + step) % len(ROWS)
		self.refresh()

	def change(self, step):
		key = ROWS[self.row]
		if key == "delete":
			self.askDelete()
			return
		value = setting(self.data, key)
		self.data[key] = STARTS[(STARTS.index(value) + step) % len(STARTS)] if key == "start" else not value
		saveSettings(MENU_FILE, self.data)
		self.changed(key)
		self.refresh()

	def askDelete(self):
		if gameFiles():
			self.session.openWithCallback(self.deleteFiles, MessageBox,
				_("Delete all saved games and high scores?") + "\n\n" + _("This cannot be undone."), MessageBox.TYPE_YESNO, default=False)
		else:
			self.session.open(MessageBox, _("There are no saved games or high scores."), MessageBox.TYPE_INFO, timeout=5)

	def deleteFiles(self, answer=False):
		if not answer:
			return
		for path in gameFiles():
			try:
				os.remove(path)
			except OSError as err:
				print("[E2games] could not delete %s: %s" % (path, err))
		self.refresh()
