#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# The screens of the new games: the computer's turn in Five Dice, the cursors of
# Nine Men's Morris and Halma, and the cursor of eSame.
import importlib
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2sim


def testDice(plugin):
	"""The computer rolls right after it has shown which dice it holds."""
	session = e2sim.Session()
	plugin.openGame(session, "dice")
	screen = session.top
	screen.settings.update(players=1, level=0)
	screen.restart()
	g = screen.game
	g.turn = g.humans
	chosen = []
	choose = g.choose
	g.choose = lambda: chosen.append(g.rolls) or choose()
	while g.isComputer():
		screen.step()
	assert len(chosen) == len(set(chosen)), "chosen twice after one roll: %s" % chosen
	del g.choose
	session.top.close()


def testCursors(plugin):
	"""Nine Men's Morris: an arrow key follows the line to the next point.
	Halma: every hole next to the cursor is two key presses away at most."""
	session = e2sim.Session()
	moves = ((-1, 0), (1, 0), (0, -1), (0, 1))
	plugin.openGame(session, "mill")
	screen, engine = session.top, importlib.import_module("E2games.mill_engine")
	for place in range(24):
		reached = set()
		for move in moves:
			screen.cursor = place
			screen.keyMove(*move)
			reached.add(screen.cursor)
		assert set(engine.NEAR[place]) <= reached, place
	session.top.close()
	plugin.openGame(session, "halma")
	screen, engine = session.top, importlib.import_module("E2games.halma_engine")
	for hole, (row, column) in enumerate(engine.HOLES):
		reached = set()
		for first in moves:
			for second in moves + (None,):
				screen.cursor, screen.column = hole, column
				screen.keyMove(*first)
				if second:
					screen.keyMove(*second)
				reached.add(screen.cursor)
		assert {near for near in engine.NEAR[hole] if near is not None} <= reached, hole
	session.top.close()


def testSame(plugin):
	"""The cursor is on a stone after every key, also after taking a move back."""
	session = e2sim.Session()
	plugin.openGame(session, "same")
	screen = session.top
	rng = random.Random(7)
	for n in range(4000):
		e2sim.press(session, rng.choice(("ok", "ok", "ok", "left", "right", "up", "down", "red", "red")))
		game = screen.game
		assert not game.columns or game.at(screen.col, screen.row) is not None, n
	session.top.close()


def main():
	folder = tempfile.mkdtemp()
	e2sim.install("hd", folder, "en")
	plugin = importlib.import_module("E2games.plugin")
	for _n in range(20):
		testDice(plugin)
	testCursors(plugin)
	testSame(plugin)
	assert {"e2games_dice.json", "e2games_same.json"} <= set(os.listdir(folder)), os.listdir(folder)
	print("game screens ok")


if __name__ == "__main__":
	main()
