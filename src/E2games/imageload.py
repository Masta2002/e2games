# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - loading pictures for any screen size from one set of files.
#
# The pictures are made for 1280x720 (hd), 1920x1080 (fhd) and 2560x1440
# (wqhd) skins. Only the wqhd ones need to be installed: a picture that is
# missing from the folder of the current size is taken from the wqhd folder
# and made smaller by Enigma2's own picture loader (once, then kept).
# A picture can still be given its own hd or fhd version where the smaller
# copy should look different: such a file is always used first.
# Nearly all games have all their pictures in one SVG file (tools/svgsheet.py),
# images/<game>.svgz (packed with gzip): Enigma2 draws them in the size that is needed.
import gzip
import os
import re
import struct
import tempfile
from collections import OrderedDict

from enigma import ePicLoad, eTimer

from Tools.LoadPixmap import LoadPixmap

from . import guard, theme
from .screenscale import screenScale

MASTER = ("wqhd", 2.0)
SIZES = {"hd": 1.0, "fhd": 1.5, "wqhd": 2.0}
LIMIT = 32000000              # bytes: more pictures are not kept in memory
RELEASE_DELAY_MS = 500        # some games open again at once: a new layout, another table
_cache = OrderedDict()        # path -> (pixmap, bytes) until the screen is closed, the one used last at the end
_menu = set()                 # the start menu's pictures: they stay while it is open
_folder = re.compile(r"/images/(hd|fhd|wqhd)/")
_drawings = {}                # game -> {name of a picture or a shared part: (width, height, shapes)}
_drawing = re.compile(r'<(?:g|svg) id="([^"]+)"(?: x="[^"]+" y="[^"]+" width="([^"]+)" height="([^"]+)")?>(.*)</(?:g|svg)>')
_use = re.compile(r'<use href="#([^"]+)"([^>]*)/>')


def pngSize(path):
	"""Width and height of a PNG file, read from its header."""
	with open(path, "rb") as f:
		head = f.read(24)
	return struct.unpack(">II", head[16:24])


def masterPath(path):
	"""The wqhd file for a picture path of any size, and the size factor to use."""
	m = _folder.search(path)
	if not m:
		return None, 1.0
	return path[:m.start()] + "/images/%s/" % MASTER[0] + path[m.end():], SIZES[m.group(1)] / MASTER[1]


def scaled(path, width, height):
	"""Load a picture made smaller (or larger) to width x height, keeping transparency."""
	loader = ePicLoad()
	# Aspect ratio 0: Enigma2 fills width x height.  Given a ratio it works out
	# the size itself and can end a pixel short of the place; what stays free
	# is then filled with a colour (a black line on some receivers).
	para = (width, height, 0, 0, False, 1, "#00000000")
	try:
		loader.setPara(para)
	except TypeError:
		loader.setPara(para[:6])
	if loader.startDecode(path, 0, 0, False) == 0:
		return loader.getData()
	return None


def loadFile(path):
	"""LoadPixmap(), but Enigma2 does not keep the picture: openATV holds the last
	256 it has loaded, whatever their size, and so the boards of closed games."""
	return LoadPixmap(path, cached=False)


def drawings(game):
	"""What is in the SVG file of a game, {} if it has none."""
	if game not in _drawings:
		path = "%s/images/%s.svgz" % (PLUGIN_DIR, game)
		text = ""
		if os.path.exists(path):
			with gzip.open(path, "rt", encoding="utf-8") as f:
				text = f.read()
		_drawings[game] = {name: (w, h, shapes) for name, w, h, shapes in _drawing.findall(text)}
	return _drawings[game]


def drawn(path, width=0, height=0):
	"""The picture from the SVG file of its game, or None.  Enigma2 can only draw a
	file, so this one picture (about 1 KB) is written to one for a moment."""
	m = _folder.search(path)
	if not m:
		return None
	game, _slash, name = path[m.end():-4].rpartition("/")
	game = game or "pinball"
	if name not in drawings(game):
		return None
	w, h, shapes = drawings(game)[name]
	while "<use " in shapes:
		shapes = _use.sub(lambda u: "<g%s>%s</g>" % (u.group(2), drawings(game)[u.group(1)][2]), shapes)
	if not width:
		width, height = [int(round(float(side) * SIZES[m.group(1)])) for side in (w, h)]
	handle, path = tempfile.mkstemp(".svg")
	try:
		with os.fdopen(handle, "w") as f:
			f.write('<svg width="%s" height="%s">%s</svg>' % (w, h, shapes))
		return LoadPixmap(path, cached=False, width=width, height=height)
	finally:
		os.remove(path)


def memory(pixmap):
	size = pixmap.size()
	return 4 * size.width() * size.height()


def keep(key, pixmap):
	"""Remember a picture.  When they take too much memory, those that were not used
	for the longest time go.  What is on the screen stays there: its widget holds it."""
	_cache[key] = pixmap, memory(pixmap) if pixmap else 0
	total = sum(size for _pixmap, size in _cache.values())
	for old in list(_cache):
		if total <= LIMIT:
			break
		if old != key and old not in _menu:
			total -= _cache.pop(old)[1]
	return pixmap


def kept(key):
	"""A remembered picture, or None."""
	if key not in _cache:
		return None
	_cache.move_to_end(key)
	return _cache[key][0]


def loadImage(path):
	"""Drop-in for LoadPixmap(): the file itself if it is there, else drawn from the
	game's SVG file or a resized wqhd copy."""
	pixmap = kept(path)
	if pixmap is not None:
		return pixmap
	pixmap = loadFile(path) if os.path.exists(path) else drawn(path)
	if pixmap is None:
		master, factor = masterPath(path)
		if not master or not os.path.exists(master):
			print("[E2games] missing picture %s" % path)
			return None
		try:
			w, h = pngSize(master)
			pixmap = scaled(master, max(1, int(round(w * factor))), max(1, int(round(h * factor))))
		except Exception as err:
			print("[E2games] could not resize %s: %s" % (master, err))
			pixmap = None
		if pixmap is None:
			pixmap = loadFile(master)          # better too big than nothing
	return keep(path, pixmap)


def loadScaled(path, width, height, menu=False):
	"""A picture of any size (path in the wqhd folder) as width x height."""
	key = (path, width, height)
	if menu:
		_menu.add(key)
	if key not in _cache:
		try:
			keep(key, drawn(path, width, height) or scaled(path, width, height))
		except Exception as err:
			print("[E2games] could not resize %s: %s" % (path, err))
			keep(key, None)
	return kept(key)


def release(everything=False):
	"""Forget the pictures of a closed game (the menu's stay).  They take
	graphics memory, and a receiver has too little for the pictures of all games:
	after some games the boards would stay black."""
	_releaseTimer.stop()
	if everything:
		_menu.clear()
	for key in list(_cache):
		if key not in _menu:
			del _cache[key]
	_drawings.clear()


_releaseTimer = eTimer()
_releaseTimer.callback.append(release)


PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))


def imageFolder(sub=""):
	"""Folder of the pictures for the current screen size, always ending in "/".
	(Not resolveFilename(): Enigma2 only adds the final "/" to folders that exist,
	and the hd and fhd folders usually do not.)"""
	path = os.path.join(PLUGIN_DIR, "images", screenScale()[1], sub)
	return path.rstrip("/") + "/"


# ---- pictures named in a skin ----------------------------------------------------
_pixmapAttr = re.compile(r'<(ePixmap|widget)\b([^>]*?)\spixmap="([^"]+)"([^>]*)>')


def prepareSkin(skin):
	"""The pictures of a skin are loaded in code instead: the file may not be there
	for this size, and Enigma2 would keep it (see loadFile).
	Returns the changed skin and a list of (widget name, picture path)."""
	late = []

	def change(m):
		tag, before, path, after = m.groups()
		attrs = before + after
		if tag == "ePixmap":
			name = "e2img%d" % len(late)
			late.append((name, path))
			return '<widget name="%s"%s>' % (name, attrs)
		name = re.search(r'name="([^"]+)"', attrs).group(1)
		late.append((name, path))
		return "<%s%s>" % (tag, attrs)

	skin = theme.unify(_pixmapAttr.sub(change, skin))
	# help texts: made a little smaller when a language needs more room
	for m in _helpLabel.finditer(skin):
		late.append(("fit", m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))))
	return skin, late


_helpLabel = re.compile(r'<widget name="(help|title|game)" position="[^"]*" size="(\d+),(\d+)" font="Regular;(\d+)"')


def fittingSize(text, width, height, size):
	"""A font size (at most `size`) at which the text roughly fits the label:
	labels wrap long lines, so count the lines it needs."""
	smallest = int(size * 0.66)
	while size > smallest:
		per_line = max(8, int(width / (size * 0.5)))
		lines = sum(max(1, -(-len(part) // per_line)) for part in text.split("\n"))
		if lines * size * 1.3 <= height:
			break
		size -= 1
	return size


class _SkinImages:
	"""Sets the pictures of a screen's skin widgets once the screen is laid out."""

	def __init__(self, screen, late):
		self.screen = screen
		self.late = late

	def apply(self):
		for item in self.late:
			if item[0] == "fit":
				self.fit(*item[1:])
				continue
			name, path = item
			pixmap = loadImage(path)
			if pixmap is not None and self.screen[name].instance:
				self.screen[name].instance.setPixmap(pixmap)

	def closed(self):
		getattr(self.screen, "pixmaps", {}).clear()
		_releaseTimer.start(RELEASE_DELAY_MS, True)

	def fit(self, name, width, height, size):
		try:
			widget = self.screen[name]
			text = widget.getText() if hasattr(widget, "getText") else ""
			new = fittingSize(text or "", width, height, size)
			if new < size and widget.instance:
				from enigma import gFont
				widget.instance.setFont(gFont("Regular", new))
		except Exception as err:
			print("[E2games] help text size: %s" % err)


def attachSkinImages(screen, late):
	"""Call after Screen.__init__: makes the widgets and sets their pictures when shown."""
	from Components.Pixmap import Pixmap
	guard.protect(screen)
	_releaseTimer.stop()               # the game was opened again: it still needs its pictures
	for item in late:
		if item[0] != "fit" and item[0] not in screen:
			screen[item[0]] = Pixmap()
	images = _SkinImages(screen, late)
	screen.onClose.append(images.closed)
	if late:
		# Enigma2 runs anything in onLayoutFinish that is not a bound method with
		# exec(), as code text: so this must be a method, not a plain function
		screen.onLayoutFinish.insert(0, images.apply)
