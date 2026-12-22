#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Checks that a translation has the same %-places as the English text, and that
# German has every text; what other languages do not have yet is only counted
# (the game shows it in English).  Usage: python3 tools/check_po.py
import ast
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import msgfmt  # noqa: E402

PLUGIN = os.path.join(HERE, "..", "src", "E2games")
COMPLETE = ("de",)
PLACE = re.compile(r"%(?:\(\w+\))?[-+ 0#]*\d*(?:\.\d+)?[sdifxXr%]")


def texts():
	"""{text: [file:line, ...]} of every _("...") call with a plain string."""
	found = {}
	for path in sorted(glob.glob(os.path.join(PLUGIN, "*.py"))):
		tree = ast.parse(open(path, encoding="utf-8").read(), path)
		for node in ast.walk(tree):
			if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_" and node.args:
				arg = node.args[0]
				if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
					found.setdefault(arg.value, []).append("%s:%d" % (os.path.basename(path), node.lineno))
	return found


def places(text):
	return sorted(p for p in PLACE.findall(text) if p != "%%")


def main():
	wanted = texts()
	bad = 0
	missing = {}
	langs = []
	for path in sorted(glob.glob(os.path.join(HERE, "..", "src", "E2games", "locale", "*.po"))):
		lang = os.path.basename(path)[:-3]
		langs.append(lang)
		entries = msgfmt.parse(path)
		for text in sorted(wanted):
			got = entries.get(text)
			if not got:
				missing[lang] = missing.get(lang, 0) + 1
				if lang in COMPLETE:
					print("%s: missing %r" % (lang, text))
					bad += 1
			elif places(got) != places(text):
				print("%s: %%-places differ in %r -> %r" % (lang, text, got))
				bad += 1
	if bad:
		print("%d problems" % bad)
		sys.exit(1)
	if missing:
		print("not translated yet: " + ", ".join("%s %d" % (lang, missing[lang]) for lang in sorted(missing)))
	print("translations ok: %s, %d texts" % (", ".join(langs), len(wanted)))


if __name__ == "__main__":
	main()
