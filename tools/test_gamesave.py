# SPDX-License-Identifier: GPL-3.0-or-later
# Games in progress are written as JSON and read back the same: tuples, sets,
# dicts with tuple keys, engine objects (also with __slots__) and random.
import os, random, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
sys.modules.setdefault("E2games", type(sys)("E2games"))
import gamesave
import knight_engine as ke
import sweeper_engine as se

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
s.open((5, 5)); s.flag((0, 0))
gamesave.store("sweeper1", s, se)
b, extra = gamesave.restore("sweeper1", se, se.Game)
assert b.opened == s.opened and b.mines == s.mines and b.flags == s.flags and isinstance(b.opened, set)
gamesave.forget("sweeper1")
assert gamesave.restore("sweeper1", se, se.Game) == (None, None)
assert gamesave.restore("nothing", se, se.Game) == (None, None)
print("game saving ok")
