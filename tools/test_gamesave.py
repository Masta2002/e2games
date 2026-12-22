# SPDX-License-Identifier: GPL-3.0-or-later
# Games in progress are written as JSON and read back the same: tuples, sets,
# dicts with tuple keys, engine objects (also with __slots__) and random.
import os
import random
import py_compile
import sys
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
sys.modules.setdefault("E2games", type(sys)("E2games"))
import gamesave  # noqa: E402
import knight_engine as ke  # noqa: E402
import sweeper_engine as se  # noqa: E402

gamesave.SAVE_DIR = tempfile.mkdtemp()
g = ke.Game(rng=random.Random(3))
g.new_game()
for i in range(200):
	g.set_controls(1, False, False)
	if i % 10 == 0:
		g.throw()
	g.update(0.03)
g.score = 4321
gamesave.store("knight", g, ke, {"x": (1, 2)})
back, extra = gamesave.restore("knight", ke, ke.Game)
assert back is not None and back.score == 4321 and back.level == g.level and back.room_no == g.room_no
assert [e.kind for e in back.enemies] == [e.kind for e in g.enemies]
assert isinstance(back.rng, random.Random)
s = se.Game(1, random.Random(4))
s.open((5, 5))
s.flag((0, 0))
gamesave.store("sweeper1", s, se)
b, extra = gamesave.restore("sweeper1", se, se.Game)
assert b.opened == s.opened and b.mines == s.mines and b.flags == s.flags and isinstance(b.opened, set)
gamesave.forget("sweeper1")
assert gamesave.restore("sweeper1", se, se.Game) == (None, None)
assert gamesave.restore("nothing", se, se.Game) == (None, None)

# only the saved game that the game being opened has used is given up
gamesave.store("sweeper1", s, se)
gamesave.newStart()
gamesave.restore("knight", ke, ke.Game)
gamesave.newStart()                                    # another game is opened, and fails
gamesave.dropRestored()
assert gamesave.restore("knight", ke, ke.Game)[0] is not None
gamesave.dropRestored()
assert gamesave.restore("knight", ke, ke.Game) == (None, None) and gamesave.restore("sweeper1", se, se.Game)[0] is not None

# a receiver has only the compiled engine: its fingerprint must not change
# with the time the file was made
folder = tempfile.mkdtemp()
source = os.path.join(folder, "engine.py")
marks = set()
for when in (1700000000, 1700000777):
	with open(source, "w") as f:
		f.write("VALUE = 1\n")
	os.utime(source, (when, when))
	module = type(sys)("engine")
	module.__file__ = py_compile.compile(source, os.path.join(folder, "engine%d.pyc" % when), doraise=True)
	marks.add(gamesave.engineVersion(module))
assert len(marks) == 1 and "?" not in marks, marks
with open(source, "w") as f:
	f.write("VALUE = 2\n")
module.__file__ = py_compile.compile(source, os.path.join(folder, "other.pyc"), doraise=True)
assert gamesave.engineVersion(module) not in marks
print("game saving ok")
