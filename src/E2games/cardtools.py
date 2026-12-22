# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - playing cards for the card games: a card is (rank 1-13, suit 0-3),
# the joker is (0, 0).
SUITS = "shdc"                # spades, hearts, diamonds, clubs, as in the picture names


def cardName(card):
	"""The name of the card's picture."""
	return "joker" if card[0] == 0 else "c%02d%s" % (card[0], SUITS[card[1]])
