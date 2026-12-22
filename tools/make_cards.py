#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the playing cards of Solitaire, Black Jack and Joker Poker,
# src/E2games/images/cards.svgz (needs fontTools).
# Usage: python3 tools/make_cards.py
from svgsheet import Sheet, path, rect, use

CW, CH = 100, 140            # card size on a 1280x720 screen
SUITS = "♠♥♦♣"   # spades, hearts, diamonds, clubs
SUIT_KEYS = "shdc"
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
BLACK, RED = "#14141c", "#c8141e"


def blank(fill):
	return rect(0.75, 0.75, CW - 1.5, CH - 1.5, 7.25, fill, "#5a5a5a", 1.5)


def court(fill, colour):
	"""The inner field of jack, queen and king."""
	return rect(18.75, 38.75, CW - 37.5, CH - 55.5, 4.25, fill, colour, 1.5)


def face(sheet, rank, suit):
	red = suit in (1, 2)
	colour, text, sign = RED if red else BLACK, RANKS[rank - 1], SUITS[suit]
	# the top strip must stay readable when cards overlap
	out = use("face") + sheet.text(text, 23, 7, 14, colour, "start")
	out += sheet.text(sign, 22, 7 + (30 if len(text) == 2 else 17), 14, colour, "start") + sheet.text(sign, 22, CW - 8, 14, colour, "end")
	if rank > 10:
		return out + use("redcourt" if red else "blackcourt") + sheet.text(text, 46, CW / 2.0, 76, colour) + sheet.text(sign, 24, CW / 2.0, 108, colour)
	return out + sheet.text(sign, 64 if rank == 1 else 50, CW / 2.0, 86, colour)


def back():
	spots = "".join("M%d %sL%s %dL%d %sL%s %dZ" % (x, y - 3.2, x + 3.2, y, x, y + 3.2, x - 3.2, y)
		for y in range(10, CH - 5, 10) for x in range(10, CW - 5, 10) if (x + y) // 10 % 2 == 0)
	return blank("#fafafa") + rect(5, 5, CW - 10, CH - 10, 5, "#1c3c96") + path(spots, "#78a0f0") + rect(5.75, 5.75, CW - 11.5, CH - 11.5, 4.25, stroke="#c8d7ff", line=1.5)


def main():
	sheet = Sheet()
	sheet.part("face", blank("#fcfcf6"))
	sheet.part("redcourt", court("#ffeec8", RED))
	sheet.part("blackcourt", court("#dee6f5", BLACK))
	sheet.part("place", rect(2, 2, CW - 4, CH - 4, 6, "#000000", fill_opacity=0.18) + rect(1, 1, CW - 2, CH - 2, 7, stroke="#ffffff", line=2, stroke_opacity=0.43))
	for suit in range(4):
		for rank in range(1, 14):
			sheet.picture("c%02d%s" % (rank, SUIT_KEYS[suit]), CW, CH, face(sheet, rank, suit))
	sheet.picture("back", CW, CH, back())
	for name, sign in (("slot", ""), ("slot_f", "A"), ("slot_s", "\u21bb")):
		sheet.picture(name, CW, CH, use("place"), sheet.text(sign, 44, CW / 2.0, CH / 2.0, "#ffffff", fill_opacity=0.35))
	sheet.save("cards")


if __name__ == "__main__":
	main()
