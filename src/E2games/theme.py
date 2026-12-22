# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - one look for all games: the colours every screen uses.
import re

BG = "#101a33"                # every screen that is not a green table
TABLE = "#0d4a32"             # card tables
PANEL = "#182444"             # boxes on the background
LINE = "#2f4274"
TEXT = "#ffffff"
SOFT = "#c8d2ee"              # help and other longer texts
CAPTION = "#7cc7ff"
MUTED = "#8796c4"
GOLD = "#ffd23c"
BAD = "#ff6b6b"

# the colours older screens were written with -> the common ones
_SAME = {
	"#0c1633": BG, "#000000": BG, "#1c2433": BG, "#0a0e1a": BG, "#161c30": BG, "#10141e": BG, "#141a2c": BG,
	"#141824": BG, "#0c1a2c": BG, "#0e1626": BG, "#0c0a18": BG, "#0a0e1c": BG, "#0c1020": BG, "#0a0f24": BG,
	"#101828": BG, "#14120f": BG, "#0e1a14": BG,
	"#0b5a2a": TABLE, "#0f4d3c": TABLE, "#163828": TABLE,
}
_SAME_TEXT = {
	"#ffe060": GOLD, "#ff8070": BAD, "#ff8080": BAD, "#a09080": MUTED, "#8fb4d8": MUTED,
	"#c8d8cc": SOFT, "#d8d0c8": SOFT, "#e0f0e4": SOFT, "#e8e4d0": SOFT, "#f0e0c8": SOFT, "#c8d8e8": SOFT,
	"#96d7ff": CAPTION, "#ffd28c": CAPTION, "#f2b179": CAPTION, "#c8a0ff": CAPTION, "#96f0b4": CAPTION, "#bfe8d8": CAPTION,
	"#bfe8c8": CAPTION, "#c8f0d0": CAPTION, "#c8cce0": SOFT, "#e0e4f0": SOFT, "#8088b0": MUTED,
}
_screen = re.compile(r'<screen [^>]*backgroundColor="(#[0-9a-fA-F]{6})"')


def unify(skin):
	"""Give a screen the common background and text colours.  Only the colour
	of the screen itself and the text colours change; boxes keep theirs."""
	m = _screen.search(skin)
	if m:
		old = m.group(1)
		new = _SAME.get(old.lower(), old)
		skin = skin.replace('backgroundColor="%s"' % old, 'backgroundColor="%s"' % new)
	for old, new in _SAME_TEXT.items():
		skin = skin.replace('foregroundColor="%s"' % old, 'foregroundColor="%s"' % new)
	return skin
