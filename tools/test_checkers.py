#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import checkers_engine as ce


def count(board, side, depth, flying):
	if not depth:
		return 1
	return sum(count(ce.play(board, m), -side, depth - 1, flying) for m in ce.moves(board, side, flying))


# the known numbers of positions of English draughts
assert [count(ce.startBoard(), ce.WHITE, d, False) for d in range(1, 6)] == [7, 49, 302, 1469, 7361]


def board(**pieces):
	b = [0] * 64
	for name, p in pieces.items():
		b["abcdefgh".index(name[0]) + (8 - int(name[1])) * 8] = p
	return b


def names(move):
	return "".join("abcdefgh"[s % 8] + str(8 - s // 8) for s in move[0])


# one must capture, and go on capturing
b = board(b2=1, c3=-1, e5=-1, h2=1)
assert [names(m) for m in ce.moves(b, 1)] == ["b2d4f6"]
b = ce.play(b, ce.moves(b, 1)[0])
assert sum(b) == 2
# a man does not capture backwards; it stops on the last row
assert all(not m[1] for m in ce.moves(board(d4=1, c3=-1), 1))
b = board(c6=1, d7=-1, f7=-1)
assert [names(m) for m in ce.moves(b, 1)] == ["c6e8"] and ce.play(b, ce.moves(b, 1)[0])[4] == 2
# kings: any distance or one step
b = board(a1=2, d4=-1)
assert sorted(names(m) for m in ce.moves(b, 1, True)) == ["a1e5", "a1f6", "a1g7", "a1h8"]
assert [names(m) for m in ce.moves(b, 1, False)] == ["a1b2"]
# the same piece is not captured twice
b = board(a1=2, b2=-1, b4=-1)
assert all(len(set(m[1])) == len(m[1]) for m in ce.moves(b, 1, True))

wins = 0
for seed in range(6):
	g = ce.Game(seed % 2 == 0, random.Random(seed))
	rng = random.Random(seed)
	mine = ce.WHITE if seed % 3 else ce.BLACK
	while g.winner() is None:
		g.play(g.bestMove(0) if g.side == mine else rng.choice(g.moves()))
	wins += g.winner() == mine
	n = len(g.past)
	while g.undo():
		pass
	assert g.board == ce.startBoard() and n
assert wins == 6, wins
print("checkers engine ok, computer won", wins, "of 6")
