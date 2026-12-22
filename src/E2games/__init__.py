# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# E2games - translations follow the receiver's system language automatically.
import gettext

from Components.Language import language
from Tools.Directories import resolveFilename, SCOPE_PLUGINS

PluginLanguageDomain = "E2games"
PluginLanguagePath = "Extensions/E2games/locale"


# Every gettext call looks for the .mo files on disk again (several file
# checks each time), and the games ask for texts on every frame, which makes
# slower receivers stutter.  So every text is looked up once per language.
_cache = {}


def localeInit():
	_cache.clear()
	gettext.bindtextdomain(PluginLanguageDomain, resolveFilename(SCOPE_PLUGINS, PluginLanguagePath))


def _(txt):
	try:
		return _cache[txt]
	except KeyError:
		pass
	translated = gettext.dgettext(PluginLanguageDomain, txt)
	if translated == txt:
		translated = gettext.gettext(txt)
	_cache[txt] = translated
	return translated


localeInit()
language.addCallback(localeInit)

__version__ = "0.8.000"
