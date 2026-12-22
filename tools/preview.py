#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Runs game screens on a computer (tools/e2sim.py) and writes pictures of them.
#
#   python3 tools/preview.py OUTDIR SIZE LANG GAME[:key,key,...] ...
#
# SIZE is hd, fhd or wqhd, LANG a language of src/E2games/locale (or en).  A key is ok,
# exit, left, right, up, down, red, green, yellow, blue, 0-9, a number of
# seconds to wait (w2.5) or "shot".  GAME "menu" is the start menu.  Without
# keys a short standard run is made.  Ends with an error when a screen fails
# or something does not fit.
import os
import sys
import tempfile
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim

STANDARD = "w1,shot,ok,w0.5,right,w0.3,down,w0.3,ok,w1.5,shot,exit"


def run(game, keys, outdir, size, lang):
	import importlib
	plugin = importlib.import_module("E2games.plugin")
	session = e2sim.Session()
	if game == "menu":
		plugin.main(session)
	else:
		plugin.openGame(session, game)
	shot = 0
	for key in keys.split(","):
		if key == "shot":
			shot += 1
			e2sim.paint(session.top).save(os.path.join(outdir, "%s_%s_%s_%d.png" % (game, size, lang, shot)))
		elif key.startswith("w"):
			e2sim.advance(float(key[1:]))
		elif session.top is not None:
			e2sim.press(session, key)
	while session.stack:
		session.top.close()


def main():
	outdir, size, lang = sys.argv[1:4]
	os.makedirs(outdir, exist_ok=True)
	e2sim.install(size, tempfile.mkdtemp(), lang)
	bad = 0
	for item in sys.argv[4:]:
		game, _, keys = item.partition(":")
		e2sim.state["problems"] = []
		try:
			run(game, keys or STANDARD, outdir, size, lang)
		except Exception:
			print("%s %s %s: FAILED" % (game, size, lang))
			traceback.print_exc()
			bad += 1
		for text in e2sim.state["problems"]:
			print("%s %s %s: %s" % (game, size, lang, text))
			bad += 1
	print("%d screens, %d problems" % (len(sys.argv) - 4, bad))
	sys.exit(1 if bad else 0)


if __name__ == "__main__":
	main()
