#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Collects every _("...") text of the plugin into src/E2games/locale/E2games.pot.
# Usage: python3 tools/make_pot.py
import ast
import glob
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "src", "E2games")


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


def esc(s):
	return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def main():
	found = texts()
	out = ["# E2games - texts to translate", "# SPDX-License-Identifier: GPL-3.0-or-later",
		'msgid ""\nmsgstr ""\n"Project-Id-Version: E2games\\n"\n"MIME-Version: 1.0\\n"\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Content-Transfer-Encoding: 8bit\\n"\n']
	for text in sorted(found):
		refs = "#: " + " ".join(found[text][:4]) + "\n"
		flag = "#, python-format\n" if "%" in text else ""
		out.append('%s%smsgid "%s"\nmsgstr ""\n' % (refs, flag, esc(text)))
	with open(os.path.join(PLUGIN, "locale", "E2games.pot"), "w", encoding="utf-8") as f:
		f.write("\n".join(out))
	print("%d texts written to src/E2games/locale/E2games.pot" % len(found))


if __name__ == "__main__":
	main()
