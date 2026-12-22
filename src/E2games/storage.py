# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - settings and high scores: small files in /etc/enigma2.
import json
import os


def write(path, text):
	"""The old file stays whole when the receiver is switched off meanwhile."""
	try:
		with open(path + ".tmp", "w", encoding="utf-8") as f:
			f.write(text)
		os.replace(path + ".tmp", path)
	except OSError as err:
		print("[E2games] could not write %s: %s" % (path, err))


def loadSettings(path):
	try:
		with open(path, encoding="utf-8") as f:
			return dict(json.load(f))
	except (OSError, TypeError, ValueError):
		return {}


def saveSettings(path, data):
	write(path, json.dumps(data))


def readNumber(path, default=0):
	try:
		with open(path, encoding="utf-8") as f:
			return int(f.read())
	except (OSError, ValueError):
		return default


def writeNumber(path, value):
	write(path, "%d\n" % value)
