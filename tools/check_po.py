#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Checks that every language has every text of the plugin, with the same
# %-places as the English text.  Usage: python3 tools/check_po.py
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_pot  # noqa: E402
import msgfmt  # noqa: E402

PLACE = re.compile(r"%(?:\(\w+\))?[-+ 0#]*\d*(?:\.\d+)?[sdifxXr%]")


def places(text):
	return sorted(p for p in PLACE.findall(text) if p != "%%")


def main():
	wanted = make_pot.texts()
	bad = 0
	langs = []
	for path in sorted(glob.glob(os.path.join(HERE, "..", "src", "E2games", "locale", "*.po"))):
		lang = os.path.basename(path)[:-3]
		langs.append(lang)
		entries = msgfmt.parse(path)
		for text in sorted(wanted):
			got = entries.get(text)
			if not got:
				print("%s: missing %r" % (lang, text))
				bad += 1
			elif places(got) != places(text):
				print("%s: %%-places differ in %r -> %r" % (lang, text, got))
				bad += 1
	if bad:
		print("%d problems" % bad)
		sys.exit(1)
	print("translations ok: %s, %d texts" % (", ".join(langs), len(wanted)))


if __name__ == "__main__":
	main()
