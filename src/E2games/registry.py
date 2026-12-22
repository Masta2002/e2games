# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - the list of all games.  A game's module is only loaded when the
# game is started, so the menu opens quickly however many games there are.
from . import _

ALL, FAVOURITES, RECENT = "all", "favourites", "recent"
BOARD, CARDS, PUZZLE, ACTION, SPORT = "board", "cards", "puzzle", "action", "sport"
CATEGORIES = (ALL, FAVOURITES, RECENT, BOARD, CARDS, PUZZLE, ACTION, SPORT)


def categoryName(category):
	return {ALL: _("All"), FAVOURITES: _("Favourites"), RECENT: _("Recent"), BOARD: _("Board"), CARDS: _("Cards & dice"),
		PUZZLE: _("Puzzle"), ACTION: _("Action"), SPORT: _("Sport")}[category]


# id (also the icon's name): category, module, screen class or function(session)
GAMES = {
	"2048": (PUZZLE, "g2048", "E2Game2048"),
	"arrows": (PUZZLE, "arrows", "openArrows"),
	"backgammon": (BOARD, "backgammon", "E2Backgammon"),
	"balloon": (ACTION, "balloon", "E2Balloon"),
	"billiards": (SPORT, "billiards", "E2Billiards"),
	"blackjack": (CARDS, "blackjack", "E2BlackJack"),
	"blocks": (ACTION, "blocks", "E2Blocks"),
	"bowling": (SPORT, "bowling", "E2Bowling"),
	"bubble": (ACTION, "bubble", "E2Bubble"),
	"checkers": (BOARD, "checkers", "E2Checkers"),
	"chess": (BOARD, "chess", "E2Chess"),
	"codebreak": (PUZZLE, "codebreak", "openCodeBreaker"),
	"dice": (CARDS, "dice", "E2Dice"),
	"domino": (BOARD, "domino", "E2Domino"),
	"dots": (PUZZLE, "dots", "openDots"),
	"four": (BOARD, "four", "E2Four"),
	"halma": (BOARD, "halma", "E2Halma"),
	"hexsort": (PUZZLE, "hexsort", "E2HexSort"),
	"hockey": (SPORT, "hockey", "E2Hockey"),
	"invaders": (ACTION, "invaders", "E2Invaders"),
	"jpoker": (CARDS, "jpoker", "E2JokerPoker"),
	"knight": (ACTION, "knight", "E2Knight"),
	"lastcard": (CARDS, "lastcard", "E2LastCard"),
	"ludo": (BOARD, "ludo", "E2Ludo"),
	"mahjong": (PUZZLE, "mahjong", "openMahjong"),
	"maze": (ACTION, "maze", "E2Maze"),
	"memory": (PUZZLE, "memory", "E2Memory"),
	"mill": (BOARD, "mill", "E2Mill"),
	"mine": (ACTION, "mine", "E2Mine"),
	"minigolf": (SPORT, "minigolf", "E2Minigolf"),
	"pinball": (ACTION, "pinball", "openPinball"),
	"quiz": (PUZZLE, "quiz", "E2Quiz"),
	"rings": (PUZZLE, "rings", "E2Rings"),
	"runner": (ACTION, "runner", "E2Runner"),
	"same": (PUZZLE, "same", "E2Same"),
	"seabattle": (BOARD, "seabattle", "E2SeaBattle"),
	"slide": (PUZZLE, "slide", "E2Slide"),
	"snake": (ACTION, "snake", "E2Snake"),
	"sokoban": (PUZZLE, "sokoban", "E2Sokoban"),
	"solitaire": (CARDS, "solitaire", "E2Solitaire"),
	"sudoku": (PUZZLE, "sudoku", "E2Sudoku"),
	"sweeper": (PUZZLE, "sweeper", "openSweeper"),
	"tanks": (ACTION, "tanks", "E2Tanks"),
	"wanderers": (ACTION, "wanderers", "E2Wanderers"),
}


def gameName(game):
	return {
		"2048": "2048",
		"arrows": _("Arrow Escape"),
		"backgammon": _("Backgammon"),
		"balloon": _("Balloon Flight"),
		"billiards": _("Billiards"),
		"blackjack": _("Black Jack"),
		"blocks": _("Tetris"),
		"bowling": _("Bowling"),
		"bubble": _("Bubble Shooter"),
		"checkers": _("Checkers"),
		"chess": _("Chess"),
		"codebreak": _("Mastermind"),
		"dice": _("Yahtzee"),
		"domino": _("Domino"),
		"dots": _("Flow Free"),
		"four": _("Connect Four"),
		"halma": _("Halma"),
		"hexsort": _("Hex Stacks"),
		"hockey": _("Air Hockey"),
		"invaders": _("Space Invaders"),
		"jpoker": _("Joker Poker"),
		"knight": _("Ghosts 'n Goblins"),
		"lastcard": _("UNO"),
		"ludo": _("Ludo"),
		"mahjong": _("Mahjong"),
		"maze": _("Pac-Man"),
		"memory": _("Memory"),
		"mill": _("Nine Men's Morris"),
		"mine": _("Boulder Dash"),
		"minigolf": _("Minigolf"),
		"pinball": _("Pinball"),
		"quiz": _("Quiz"),
		"rings": _("Turning Rings"),
		"runner": _("LCD Runner"),
		"same": _("eSame"),
		"seabattle": _("Battleship"),
		"slide": _("Sliding Puzzle"),
		"snake": _("Snake"),
		"sokoban": _("Sokoban"),
		"solitaire": _("Solitaire"),
		"sudoku": _("Sudoku"),
		"sweeper": _("Minesweeper"),
		"tanks": _("Tank Wars"),
		"wanderers": _("Lemmings"),
	}[game]


def groupName(game):
	"""The name of the group a game is in, for the line under its title."""
	return categoryName(GAMES[game][0])


def starter(game):
	"""The screen class or the function that opens the game (loads its module)."""
	from importlib import import_module
	module, name = GAMES[game][1:]
	return getattr(import_module("." + module, __package__), name)
