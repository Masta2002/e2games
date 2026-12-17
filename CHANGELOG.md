# Changelog

## 0.7.011

New game:

- **Hex Stacks**: put stacks of coloured hexagon tiles on a board of hexagons. Neighbouring
  stacks with the same colour on top slide together, and ten tiles of one colour on top are
  cleared. Clear enough tiles to finish the level before the board is full; more colours and
  bigger boards as the levels go on. Starts with the level choice.

Other changes:

- Little Wanderers: CH- goes down the list of jobs and CH+ up.

## 0.7.010

- Little Wanderers and Turning Rings start with the level choice: any level reached so far, or
  the unfinished one to go on with. MENU brings the choice back during a game.
- Arrow Escape: BLUE chooses the level (it used to start again from level 1).
- Turning Rings: fixed a crash on the receiver when a ring was chosen or turned (a name the game
  used was one Enigma2 keeps for its own screens).

## 0.7.008

New game:

- **Turning Rings**: rings inside rings with circles of coloured beads; turn them until every
  spoke from the middle outwards is one colour. Later levels have more rings and beads, and
  linked rings that turn each other the same way or the other way. Undo, and endless levels.

Other changes:

- Little Wanderers: the pointer moves more slowly; one press of an arrow moves it a little, and
  it glides only when the arrow is held down.

## 0.7.007

New game:

- **Little Wanderers**: the wanderers walk on and on, and you bring them home by giving some of
  them jobs: climber, floater, bomber, blocker, builder, basher, miner and digger. Move the pointer
  with the arrows, choose the job with 1-8 (or CH+ / CH-) and give it with OK. Twelve levels with
  water, steel and long falls; fast forward, and the start level can be chosen among the levels
  reached. Its own characters and graphics.

## 0.7.006

New games:

- **Graveyard Knight**: a platform game in which a knight in armour fights his way through a
  graveyard, a haunted forest and a castle: zombies rise from the ground, bats and ghosts fly,
  skull pillars spit fire, and a demon guards the key at the end of each level. A hit takes the
  armour, a second hit a life. Lance, dagger and axe; jumps, ladders and pits. New armour every
  1000 points, an extra life every 5000 points, and the start level can be chosen among the
  levels reached. Its own characters, rooms and graphics.
- **Minefield**: open every safe square and mark the mines; easy (9 x 9), normal (16 x 16) and
  hard (24 x 14). The first square is always safe; OK on a number whose mines are marked opens the
  squares around it. Each level keeps its game in progress and its best time.
- **Code Breaker**: find the hidden row of colours; black and white pins tell how close each try
  was. Three levels, number keys for the colours, and hints.
- **Arrow Escape**: send the arrows off the board one by one; a blocked arrow costs one of three
  hearts. Endless levels from 5 x 5 to 12 x 12, with hints.
- **Domino**: the draw game with a double-six set against one to three computer players (easy or
  normal); first to 100 points wins the match.

Other changes:

- Every game keeps a game in progress when you leave it (fast games come back paused).
- BLUE in the start menu shows E2games in the receiver's main menu too.
- New languages: German and Italian (Lululla Team), Greek (giorbak), Swedish, Spanish and
  Portuguese.
- Help texts get a little smaller when a language needs more room.
- Smoother play on slower receivers (for example Vu+ Duo2): translated texts are looked up once,
  not on every frame.
- `tools/make_pot.py` and `tools/check_po.py` for translators.

## 0.7.000

New games:

- **Last Card**: a shedding card game against one to three computer players, with its own cards
  (skip, reverse, +2, wild and wild +4); the first to 500 points wins the match.
- **Sea Battle**: place your fleet (ships may not touch) and sink the computer's; easy and normal
  computer.
- **Balloon Flight**: a hot air balloon side-scroller. Hold OK to rise, let go to sink; collect coins
  and keep clear of trees, buildings, birds, rocks, bats, crates, cranes and drones. Nine levels in
  the countryside, caves and factory halls.
- **Minigolf**: 18 holes for one to four players, with sand, water, slopes, bumpers, a windmill and
  a moving gate, and a scorecard.
- **Mahjong**: mahjong solitaire on four layouts (Turtle, Pyramid, Wall, Fortress) with its own
  tiles. Every deal can be cleared; tiles that can not be taken yet are shown a little darker.
- **Connect Dots**: join the dots of each colour with lines that fill the grid; endless puzzles from
  5 x 5 to 10 x 10, with hints.
- **Sliding Puzzle**: 3 x 3, 4 x 4 and 5 x 5, with numbers or one of two original pictures.
- **Air Hockey**: against the computer on three levels; hold the arrows to move the paddle.

Other changes:

- Only the WQHD pictures are installed; HD and FHD receivers get resized copies made when the
  plugin runs. The package is much smaller per game, and the pictures stay sharp.
- Fixed: a picture that was hidden and shown again could appear for a moment at its old place
  (Chess, Backgammon, Bowling, Billiards, Star Defense, Mouse Maze).
- Finnish translations for everything new.

## 0.6.000

- New start menu: a grid of game pictures, and all screens are centred.
- Sharp graphics on WQHD (2560 x 1440) screens.
- New games: **Snake**, **Four in a Row** (computer on three levels or two players), **Mouse Maze**
  and **Star Defense** (both with a speed setting), **Chess** and **Backgammon** (computer or two
  players), **Bowling** (ten-pin, with pin physics) and **Billiards** (eight-ball, computer or two
  players).
- Licence changed to GPL-3.0-or-later.
- A bitbake recipe for image builders; each release points it at the new version.
