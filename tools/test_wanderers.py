# SPDX-License-Identifier: GPL-3.0-or-later
# Little Wanderers: every level is lost without jobs and won with a known
# solution; the jobs change the cells as they should; levels, the end of a
# level and the start level.
import os
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import wanderers_engine as we


def W(w):
	return w.state == "walk"


SOLUTIONS = {
	0: [("digger", lambda w, g: W(w) and 90 <= w.x <= 95)],
	1: [("builder", lambda w, g: W(w) and w.dir > 0 and 95 <= w.x <= 98), ("builder", lambda w, g: w.state == "shrug")],
	2: [("basher", lambda w, g: W(w) and w.dir > 0 and 100 <= w.x <= 108)],
	3: [("climber", lambda w, g: True)] * 10 + [("floater", lambda w, g: True)] * 10,
	4: [("miner", lambda w, g: W(w) and w.dir > 0 and 40 <= w.x <= 45)],
	5: [("blocker", lambda w, g: W(w) and w.dir > 0 and 100 <= w.x <= 110)],
	6: [("builder", lambda w, g: W(w) and w.dir > 0 and 50 <= w.x <= 54), ("builder", lambda w, g: w.state == "shrug")],
	7: [("bomber", lambda w, g: W(w) and 70 <= w.x <= 80)],
	8: [("basher", lambda w, g: W(w) and w.dir > 0 and 70 <= w.x <= 78), ("miner", lambda w, g: W(w) and w.dir > 0 and 120 <= w.x <= 125)],
	9: [("builder", lambda w, g: W(w) and w.dir > 0 and 68 <= w.x <= 69), ("basher", lambda w, g: W(w) and w.dir > 0 and 140 <= w.x <= 148)],
	10: [("basher", lambda w, g: W(w) and w.dir > 0 and 128 <= w.x <= 136)],
	11: [("basher", lambda w, g: W(w) and w.dir > 0 and 90 <= w.x <= 98)],
}


def play(number, actions):
	g = we.Game(reached=len(we.LEVELS) - 1)
	g.number = number
	g.start()
	todo = list(actions)
	while g.state == g.PLAY:
		for a in list(todo):
			skill, pred = a
			for w in g.wanderers:
				if w.alive() and g.can_take(w, skill) and pred(w, g):
					got = g.assign(w.x * we.CELL + 2, (w.y - 2) * we.CELL, skill)
					if got is w:
						todo.remove(a)
						break
		g.tick()
	return g, todo


start = time.time()
assert len(SOLUTIONS) == len(we.LEVELS)
for n, lv in enumerate(we.LEVELS):
	assert lv["need"] <= lv["count"] and 0 < lv["rate"] and lv["minutes"] > 0
	assert all(s in we.SKILLS for s in lv["skills"])
	cells = we.shapes_terrain(lv["shapes"])
	ex, ey = lv["entrance"]
	assert cells[ey * we.COLS + ex] == we.AIR
	fx, fy = lv["exit"]
	assert cells[fy * we.COLS + fx] == we.AIR and cells[(fy + 1) * we.COLS + fx] != we.AIR, n
	g, todo = play(n, [])
	assert g.state == g.DONE and not g.result, (n, g.saved)
	g, todo = play(n, SOLUTIONS[n])
	assert g.state == g.DONE and g.result and not todo, (n, lv["name"], g.saved, lv["need"])
	assert g.saved + g.dead + sum(1 for w in g.wanderers if w.alive()) == lv["count"]
	used = sum(lv["skills"].get(s, 0) - g.skills[s] for s in we.SKILLS)
	assert used == len(SOLUTIONS[n]), (n, used)

# jobs change the cells: a digger digs down, a builder builds, steel stops them
g = we.Game()
g.start()
for i in range(60):
	g.tick()
w = [w for w in g.wanderers if w.state == "walk"][0]
x, y = w.x, w.y
assert g.assign(w.x * we.CELL + 2, (w.y - 2) * we.CELL, "digger") is w and w.state == "dig" and g.skills["digger"] == 1
for i in range(20):
	g.tick()
assert w.y > y and not g.solid(x, y + 1) and g.patches and g.patches[0][0] == "hole"
assert g.assign(w.x * we.CELL + 2, (w.y - 2) * we.CELL, "digger") is None      # already digging
assert g.at(-100, -100) is None
g = we.Game(reached=11)
g.number = 6
g.start()
for i in range(400):
	g.tick()
	if g.wanderers and g.wanderers[0].state == "walk" and g.wanderers[0].x == 60:
		break
w = g.wanderers[0]
g.assign(w.x * we.CELL + 2, (w.y - 2) * we.CELL, "builder")
for i in range(6 * we.BRICK_TICKS + 1):
	g.tick()
assert w.bricks >= 5 and [p[0] for p in g.patches[:3]] == ["brick"] * 3 and w.y < 127
# a bomb counts down and goes off; the nuke sets them all off
g = we.Game(reached=11)
g.number = 7
g.start()
for i in range(80):
	g.tick()
w = [w for w in g.wanderers if w.state == "walk"][0]
assert g.assign(w.x * we.CELL + 2, (w.y - 2) * we.CELL, "bomber") is w
assert g.bombs() and g.bombs()[0][1] == 5
for i in range(we.BOMB_TICKS + we.DIE_TICKS + 2):
	g.tick()
assert w.state == "gone" and g.dead == 1
g.nuke()
assert g.released == g.lv["count"]
for i in range(40 * we.TPS):
	if g.state != g.PLAY:
		break
	g.tick()
assert g.state == g.DONE and not g.result and g.out() == 0
# levels: the start level and the reached level
g = we.Game(reached=3)
assert g.start_level == 3 and g.number == 3
g.choose_level(1)
assert g.number == 0
g.choose_level(-1)
assert g.number == 3
g.start()
g.saved = g.lv["need"]
g.finish()
assert g.result and g.reached == 4 and g.best["3"] == g.lv["need"]
assert g.next_level() and g.number == 4 and g.state == g.PLAY and g.saved == 0
g.number = len(we.LEVELS) - 1
assert not g.next_level()
print("little wanderers engine ok (%d levels, %.1f s)" % (len(we.LEVELS), time.time() - start))
