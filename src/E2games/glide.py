# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - how a bat moves while an arrow key is held down.
# Pure Python, no Enigma2 imports.
#
# A remote control reports even the shortest press as a key held for about
# 0.2 seconds (measured on a receiver: 0.19 to 0.24).  So a bat sets off at
# once, slowly enough to be placed by short presses, and gets fast when the
# key stays down.
FLAT = 0.2                    # seconds at the slow speed
RISE = 0.15                   # and from there to the fast one


def glide(held, way, dt, slow, fast):
	"""held: seconds the key has been down so far, below 0 for the way back;
	way: -1, 0 or 1.  Returns the new `held` and how far to move."""
	if not way:
		return 0.0, 0.0
	if held * way < 0:
		held = 0.0
	rise = max(0.0, min(1.0, (abs(held) - FLAT) / RISE))
	return held + way * dt, way * (slow + (fast - slow) * rise) * dt
