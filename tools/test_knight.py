# SPDX-License-Identifier: GPL-3.0-or-later
# Graveyard Knight: moving, jumping, ladders, rooms, hits, armour and lives
# from points, the demon, the levels and the start level; a simple bot walks
# and jumps through every room of every level.
import os
import random
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games"))
import knight_engine as ke

start = time.time()


def peaceful(g):
	g.spawn_enemies = lambda dt: None
	g.check_hits = lambda: None


def run(g, seconds, walk=0, up=False, down=False):
	g.set_controls(walk, up, down)
	for i in range(int(seconds / 0.03)):
		g.update(0.03)


# every room can be crossed: walk right, jump at pits and walls
for level, data in enumerate(ke.LEVELS):
	for number, rm in enumerate(data["rooms"]):
		if rm["boss"]:
			continue
		g = ke.Game(rng=random.Random(1))
		g.new_game()
		peaceful(g)
		g.level = level
		g.start_room(number, 40)
		g.enemies = []
		t = 0.0
		while g.room_no == number and t < 30 and g.state == g.PLAY:
			g.set_controls(1, False, False)
			if g.on_ground:
				ahead = g.x + 6
				top = ke.ground_at(rm, ahead)
				plat = any(x0 <= ahead <= x1 and abs(y - g.y) < 1 for x0, x1, y in rm["platforms"])
				wall = any(s[0] <= g.x + 24 <= s[2] and s[1] < g.y - 1 for s in g.solid)
				if (top is None or top > g.y + 100) and not plat or wall:
					g.jump(1)
			g.update(0.03)
			t += 0.03
		assert g.state == g.PLAY and g.room_no == number + 1, ("level", level, "room", number, g.x, g.y, g.state)

g = ke.Game(rng=random.Random(2))
assert g.state == g.TITLE and g.reached == 0
g.new_game()
peaceful(g)
g.enemies = []
assert g.state == g.PLAY and g.armor and g.lives == ke.LIVES and g.y == ke.GROUND
run(g, 1.0, walk=1)
assert abs(g.x - (60 + ke.WALK)) < 8 and g.face == "r" and g.knight_picture().startswith("ka_walk")
# a jump lands where it started from the same height
assert g.jump(0)
run(g, 1.2)
assert g.on_ground and g.y == ke.GROUND
# a jump to the right goes right
x = g.x
assert g.jump(1)
run(g, 0.3)
assert g.x > x + 30 and not g.on_ground
run(g, 1.0)
g.x = 200.0
# graves block the way
x = g.x
run(g, 2.0, walk=1)
grave = ke.LEVELS[0]["rooms"][0]["graves"][0]
assert g.x < grave[0] - grave[1] / 2 and g.x > x, g.x
# throwing
assert g.throw() and len(g.shots) == 1 and not g.throw()     # cool-down
run(g, 0.5)
assert g.throw() and len(g.shots) <= 2
# a ladder: level 1, room 2 has one at x 600 up to a platform at 420
g.start_room(1, 600)
g.enemies = []
assert g.climb() and g.climbing
run(g, 2.0, up=True)
assert not g.climbing and g.on_ground and g.y == 420
run(g, 0.5, walk=1)
assert g.y == 420                       # standing on the platform
g.x = 600.0
run(g, 0.1, down=True)
assert g.climbing
run(g, 2.0, down=True)
assert g.on_ground and g.y == ke.GROUND
# a pit costs a life
g.start_room(1, 430)
run(g, 1.5)
assert g.state == g.DYING
run(g, 2.0)
assert g.state == g.PLAY and g.lives == ke.LIVES - 1 and g.room_no == 0
# hits: first the armour, then a life
g = ke.Game(rng=random.Random(3))
g.new_game()
g.spawn_enemies = lambda dt: None
g.enemies = [ke.Enemy("bat", g.x + 5, g.y - 30, 99)]
g.enemies[0].vx = 0.0
g.update(0.03)
assert not g.armor and g.hurt > 0 and g.state == g.PLAY and g.knight_picture().startswith("kt_")
run(g, ke.HURT_TIME + 0.5)
g.enemies = [ke.Enemy("bat", g.x, g.y - 30, 98)]
g.enemies[0].vx = 0.0
g.update(0.03)
assert g.state == g.DYING
# a lance kills a zombie, and items can be picked up
g = ke.Game(rng=random.Random(4))
g.new_game()
g.spawn_enemies = lambda dt: None
z = ke.Enemy("zombie", 250.0, ke.GROUND, 50)
z.state, z.t, z.vx = "walk", 0.0, 0.0
g.enemies = [z]
g.throw()
run(g, 0.8)
assert not g.enemies and g.score == 100
g.items = [ke.Item("axe", g.x, g.y - 10, 60)]
run(g, 0.3)
assert g.weapon == "axe" and not g.items
assert g.throw() and g.shots[0].kind == "axe" and g.shots[0].vy < 0
# every 1000 points the next enemy leaves armour, every 5000 points a life
g = ke.Game(rng=random.Random(7))
g.new_game()
g.add_score(900)
assert not g.armour_due
g.add_score(100)
assert g.armour_due
e = ke.Enemy("bat", 400.0, 300.0, 80)
g.enemy_killed(e)
assert [it.kind for it in g.items] == ["armor"] and not g.armour_due
g.items = []
lives = g.lives
g.add_score(ke.EXTRA_LIFE - g.score)
assert g.lives == lives + 1 and g.extra_at == 2 * ke.EXTRA_LIFE
g.add_score(2 * ke.EXTRA_LIFE)
assert g.lives == lives + 3
# without armour zombies often leave armour
g = ke.Game(rng=random.Random(8))
g.new_game()
g.armor = False
got = 0
for i in range(200):
	g.items = []
	g.armour_due = False
	g.enemy_killed(ke.Enemy("zombie", 400.0, ke.GROUND, 90 + i))
	got += sum(1 for it in g.items if it.kind == "armor")
assert 40 < got < 90, got
# the demon: hits until it falls, then the key opens the next level
g = ke.Game(rng=random.Random(5))
g.new_game()
g.start_room(5, 60)
assert g.boss is not None and g.boss.hp == ke.LEVELS[0]["boss_hp"]
g.check_hits = lambda: None
run(g, 5.0)
assert g.state == g.PLAY and 0 < g.boss.x < ke.FIELD_W
while g.boss is not None:
	g.enemy_killed(g.boss) if g.boss.hp <= 1 else None
	if g.boss is not None:
		g.boss.hp -= 1
assert any(it.kind == "key" for it in g.items)
del g.check_hits
g.x = [it for it in g.items if it.kind == "key"][0].x
g.y = ke.GROUND
g.enemies = []
g.fires = []
run(g, 3.0)
assert g.state in (g.CLEARED, g.PLAY) and (g.state == g.CLEARED or g.level == 1)
assert g.reached == 1
run(g, ke.CLEAR_TIME + 0.5)
assert g.level == 1 and g.room_no == 0 and g.state == g.PLAY
# the end of the last level
g.level = 2
g.collect(ke.Item("key", 0, 0, 70))
run(g, ke.CLEAR_TIME + 0.5)
assert g.state == g.WON
# the start level: any level reached so far
g = ke.Game(rng=random.Random(9), reached=2)
assert g.start_level == 2 and g.level == 2
g.choose_level(1)
assert g.start_level == 0 and g.level == 0 and g.background() == "room0_0"
g.choose_level(-1)
assert g.start_level == 2
g.choose_level(-1)
g.new_game()
assert g.level == 1 and g.score == 0 and g.state == g.PLAY
g.choose_level(1)
assert g.level == 1                         # only on the title
g = ke.Game(reached=7)
assert g.reached == len(ke.LEVELS) - 1
# a game full of enemies keeps going
g = ke.Game(rng=random.Random(6))
g.new_game()
for level in range(3):
	g.level = level
	for number in range(6):
		g.start_room(number, 60)
		g.armor = True
		for i in range(300):
			g.set_controls(random.choice((-1, 0, 1)), False, False)
			if i % 20 == 0:
				g.throw()
			g.update(0.03)
			if g.state == g.DYING:
				g.state = g.PLAY
		assert len(g.enemies) <= ke.MAX_ENEMIES + 3
		for k, pic, x, y in g.visible():
			assert pic in ke.SIZES, pic
		assert g.knight_picture() in ke.SIZES
print("graveyard knight engine ok (%.1f s)" % (time.time() - start))
