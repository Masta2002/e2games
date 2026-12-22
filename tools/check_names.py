#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Fails if a plugin screen class uses an attribute or method name that the
# Enigma2 Screen base class already owns (taken from Screens/Screen.py of
# OpenViX and of openATV).
import re
import sys

RESERVED = set("""active_components additionalWidgets alreadyShown already_shown close close_on_next_exec
createGUIScreen deleteGUIScreen desktop execing globalScreen handledWidgets helpList hide instance items
keyboardMode mandatoryWidgets onClose onContentChanged onExecBegin onExecEnd onFirstExecBegin onHide
onLayoutFinish onShow onShown parent renderer scale screenImage screenPath screenTitle session setImage
setTitle shown skinAttributes skinName stacks standAlone stand_alone summaries values title path
execBegin execEnd doClose show getScreenPath getTitle setFocus setKeyboardModeNone setKeyboardModeAscii
restoreKeyboardMode saveKeyboardMode setDesktop setAnimationMode getRelatedScreen callLater
screenContentChanged applySkin addToStack createSummary addSummary removeSummary
keys get pop update clear copy setdefault popitem fromkeys
showHelp callHelpAction key_help helpActions
activeComponents closeOnNextExec isAlreadyShown getStandAlone setStandAlone ignoreWidgets reloadSkin
image getImage checkImage screenImageGlyph ALLOW_SUSPEND NO_SUSPEND SUSPEND_PAUSES SUSPEND_STOPS""".split())
ALLOWED = {"session", "skin", "close", "setTitle", "execing", "onLayoutFinish", "onClose", "instance"}

bad = []
for path in sys.argv[1:]:
	with open(path, encoding="utf-8") as f:
		src = f.read()
	names = set(re.findall(r"self\.([A-Za-z_]\w*)\s*=[^=]", src)) | set(re.findall(r"^\tdef ([A-Za-z_]\w*)\(self", src, re.M))
	bad += ["%s: %s" % (path, n) for n in sorted(names & RESERVED - ALLOWED)]
if bad:
	sys.exit("name clashes with Screen:\n" + "\n".join(bad))
print("names ok")
