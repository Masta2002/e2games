# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - keep a game in progress when the player leaves, and give it back
# next time.  The game object is written as JSON: lists, tuples, sets,
# dictionaries (also with tuple keys) and objects of the game's own engine
# module.  Random number generators start fresh, and anything that can be
# called is left out.  A file that does not fit (an older version, a broken
# file) is simply not used.
import base64
import json
import os
import random
import zlib

SAVE_DIR = "/etc/enigma2"
FORMAT = 1


def savePath(name):
	return os.path.join(SAVE_DIR, "e2games_%s.save" % name)


def engineVersion(engine):
	"""A fingerprint of the engine's code: a saved game is only used with
	the same engine it was made with."""
	try:
		path = engine.__file__
		if path.endswith(".pyc") and os.path.exists(path[:-1]):
			path = path[:-1]
		with open(path, "rb") as f:
			return "%08x" % (zlib.crc32(f.read()) & 0xffffffff)
	except Exception:
		return "?"


def encode(value, modules, depth=0):
	if depth > 60:
		raise ValueError("too deep")
	if value is None or isinstance(value, (bool, int, str)):
		return value
	if isinstance(value, float):
		if value != value or value in (float("inf"), float("-inf")):
			return {"__float": repr(value)}
		return value
	if isinstance(value, list):
		return [encode(v, modules, depth + 1) for v in value]
	if isinstance(value, tuple):
		return {"__tuple": [encode(v, modules, depth + 1) for v in value]}
	if isinstance(value, (set, frozenset)):
		return {"__set": [encode(v, modules, depth + 1) for v in value]}
	if isinstance(value, dict):
		return {"__dict": [[encode(k, modules, depth + 1), encode(v, modules, depth + 1)] for k, v in value.items()]}
	if isinstance(value, random.Random):
		return {"__rng": True}
	if isinstance(value, (bytearray, bytes)):
		data = base64.b64encode(zlib.compress(bytes(value))).decode("ascii")
		return {"__bytearray" if isinstance(value, bytearray) else "__bytes": data}
	cls = type(value)
	if cls.__module__ in modules:
		return {"__obj": cls.__name__, "__mod": cls.__module__, "a": attributes(value, modules, depth)}
	raise TypeError("can not save %r" % cls)


def attributes(obj, modules, depth):
	names = []
	if hasattr(obj, "__dict__"):
		names += list(obj.__dict__)
	for c in type(obj).__mro__:
		names += [s for s in getattr(c, "__slots__", ()) if s not in names]
	out = {}
	for name in names:
		if not hasattr(obj, name):
			continue
		v = getattr(obj, name)
		if callable(v) and not isinstance(v, random.Random):
			continue                     # functions, bound methods
		out[name] = encode(v, modules, depth + 1)
	return out


def decode(value, modules):
	if isinstance(value, list):
		return [decode(v, modules) for v in value]
	if not isinstance(value, dict):
		return value
	if "__tuple" in value:
		return tuple(decode(v, modules) for v in value["__tuple"])
	if "__set" in value:
		return set(decode(v, modules) for v in value["__set"])
	if "__dict" in value:
		return dict((decode(k, modules), decode(v, modules)) for k, v in value["__dict"])
	if "__float" in value:
		return float(value["__float"])
	if "__rng" in value:
		return random.Random()
	if "__bytearray" in value or "__bytes" in value:
		raw = zlib.decompress(base64.b64decode(value.get("__bytearray") or value.get("__bytes")))
		return bytearray(raw) if "__bytearray" in value else raw
	if "__obj" in value:
		module = modules.get(value["__mod"])
		if module is None:
			raise ValueError("unknown module %s" % value["__mod"])
		cls = getattr(module, value["__obj"])
		obj = cls.__new__(cls)
		for k, v in value["a"].items():
			setattr(obj, k, decode(v, modules))
		return obj
	raise ValueError("unknown value")


def store(name, game, engine, extra=None):
	"""Write the game; engine is its engine module, extra any small data of
	the screen (JSON)."""
	modules = {engine.__name__: engine}
	try:
		data = {"format": FORMAT, "version": engineVersion(engine), "game": encode(game, modules), "extra": extra}
		path = savePath(name)
		tmp = path + ".tmp"
		with open(tmp, "w") as f:
			json.dump(data, f)
		os.rename(tmp, path)
		return True
	except Exception as err:
		print("[E2games] could not save %s: %s" % (name, err))
		return False


def restore(name, engine, cls):
	"""(the saved game, an instance of cls, and the screen's extra data),
	or (None, None)."""
	if not os.path.exists(savePath(name)):
		return None, None
	try:
		with open(savePath(name)) as f:
			data = json.load(f)
		if data.get("format") != FORMAT or data.get("version") != engineVersion(engine):
			return None, None
		game = decode(data["game"], {engine.__name__: engine})
		if isinstance(game, cls):
			return game, data.get("extra")
	except Exception as err:
		print("[E2games] saved %s not used: %s" % (name, err))
	return None, None


def forget(name):
	try:
		os.remove(savePath(name))
	except Exception:
		pass
