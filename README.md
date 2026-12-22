# <p align="center">E2games Plugin for Enigma2 (E²)</p>

<p align="center">
  <a href="https://github.com/oe-alliance-plugins/E2games"><img alt="Repository size" src="https://img.shields.io/github/repo-size/oe-alliance-plugins/E2games.svg"></a>
  <a href="https://visitorbadge.io/status?path=https://github.com/oe-alliance-plugins/E2games"><img alt="Views" src="https://api.visitorbadge.io/api/visitors?path=https://github.com/oe-alliance-plugins/E2games&label=Views&countColor=blue&style=flat"></a>
  <a href="https://visitorbadge.io/status?path=https://github.com/oe-alliance-plugins/E2games"><img alt="Visitors today" src="https://api.visitorbadge.io/api/daily?path=https://github.com/oe-alliance-plugins/E2games&label=Visitors%20Today&countColor=blue&style=flat"></a>
</p>

---

### 📦 Overview

44 games for Enigma2 receivers in one plugin, with one look, played with the remote control.

| Group | Games |
| --- | --- |
| **Board** | Backgammon, Battleship, Checkers, Chess, Connect Four, Domino, Halma, Ludo, Nine Men's Morris |
| **Cards & dice** | Black Jack, Joker Poker, Solitaire, UNO, Yahtzee |
| **Puzzle** | 2048, Arrow Escape, eSame, Flow Free, Hex Stacks, Mahjong, Mastermind, Memory, Minesweeper, Quiz, Sliding Puzzle, Sokoban, Sudoku, Turning Rings |
| **Action** | Balloon Flight, Boulder Dash, Bubble Shooter, Ghosts 'n Goblins, LCD Runner, Lemmings, Pac-Man, Pinball, Snake, Space Invaders, Tank Wars, Tetris |
| **Sport** | Air Hockey, Billiards, Bowling, Minigolf |

**Key features**
- **Start menu:** groups, favourites and the games played last
- **Settings & info:** MENU or BLUE in the start menu
- **Pure Python 3:** no extra libraries and no internet access; an error in a game leads back to the menu
- **HD, FHD and WQHD:** the pictures are SVG drawings, one packed file per game; Enigma2 draws them in the size of the screen
- **Saved games:** leave with EXIT and go on later (`/etc/enigma2/e2games_<game>.save`)
- **Help:** the HELP key shows the keys of every game, see also [GAMES.md](GAMES.md)
- **Languages:** English and German complete; Finnish, Greek, Italian, Portuguese, Spanish and Swedish in part

Package: `enigma2-plugin-extensions-e2games`

---

### 🛠️ Development

    python3 tools/check_all.py [DIR]   # all tests, names, translations and every screen in three sizes (needs Pillow and resvg_py)
    python3 tools/check_po.py          # what is missing in the translations
    python3 tools/optimize_png.py      # pack new pictures smaller, no pixel changes
    cd src/E2games/locale && ./updatepot.sh   # collect the texts

Every game has a screen (`<game>.py`), rules without any Enigma2 import (`<game>_engine.py`) and a test
(`tools/test_<game>.py`). New games use the common screen in `gamescreen.py`. The pictures are made by
`tools/make_*.py`, all of a game in one packed SVG file (`tools/vector.py` takes the drawing commands of Pillow, needs
Pillow and fontTools); only the landscapes of Lemmings are PNG files. To add a language, copy `E2games.pot` to
`<language>.po` and fill in the texts.

---

<div align="center">
<table>
  <tr>
    <td><b>🏗️ Build</b></td>
    <td>
      <a href="https://github.com/oe-alliance-plugins/E2games/actions/workflows/buildbot.yml"><img alt="Build" src="https://github.com/oe-alliance-plugins/E2games/actions/workflows/buildbot.yml/badge.svg"></a>
      <a href="https://github.com/oe-alliance-plugins/E2games/actions/workflows/compile.yml"><img alt="Compile" src="https://github.com/oe-alliance-plugins/E2games/actions/workflows/compile.yml/badge.svg"></a>
      <br>
      <a href="https://github.com/oe-alliance-plugins/E2games/actions/workflows/pylint.yml"><img alt="Lint" src="https://github.com/oe-alliance-plugins/E2games/actions/workflows/pylint.yml/badge.svg"></a>
      <a href="https://github.com/oe-alliance-plugins/E2games/actions/workflows/ruff.yml"><img alt="Ruff" src="https://github.com/oe-alliance-plugins/E2games/actions/workflows/ruff.yml/badge.svg"></a>
      <a href="https://github.com/oe-alliance-plugins/E2games/actions/workflows/autotag.yml"><img alt="Autotag" src="https://github.com/oe-alliance-plugins/E2games/actions/workflows/autotag.yml/badge.svg"></a>
    </td>
  </tr>
  <tr>
    <td><b>🔍 Code quality</b></td>
    <td>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_E2games"><img alt="Quality Gate" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_E2games&metric=alert_status"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_E2games"><img alt="Reliability" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_E2games&metric=reliability_rating"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_E2games"><img alt="Security" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_E2games&metric=security_rating"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_E2games"><img alt="Maintainability" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_E2games&metric=sqale_rating"></a>
      <br>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_E2games"><img alt="Bugs" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_E2games&metric=bugs"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_E2games"><img alt="Vulnerabilities" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_E2games&metric=vulnerabilities"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_E2games"><img alt="Code smells" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_E2games&metric=code_smells"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_E2games"><img alt="Duplicated lines" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_E2games&metric=duplicated_lines_density"></a>
      <a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_E2games"><img alt="Lines of code" src="https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_E2games&metric=ncloc"></a>
    </td>
  </tr>
  <tr>
    <td><b>📦 Releases</b></td>
    <td>
      <a href="https://github.com/oe-alliance-plugins/E2games/tags"><img alt="Latest version" src="https://img.shields.io/github/v/tag/oe-alliance-plugins/E2games?label=Latest%20version&color=darkviolet"></a>
      <a href="https://github.com/oe-alliance-plugins/E2games/releases/latest"><img alt="Release date" src="https://img.shields.io/github/release-date/oe-alliance-plugins/E2games?label=From&color=darkviolet"></a>
    </td>
  </tr>
  <tr>
    <td><b>📈 Activity</b></td>
    <td>
      <a href="https://github.com/oe-alliance-plugins/E2games/commits"><img alt="Last commit" src="https://img.shields.io/github/last-commit/oe-alliance-plugins/E2games"></a>
      <a href="https://github.com/oe-alliance-plugins/E2games/commits"><img alt="Commits per year" src="https://img.shields.io/github/commit-activity/y/oe-alliance-plugins/E2games.svg?label=commits%2Fyear"></a>
      <a href="https://github.com/oe-alliance-plugins/E2games/commits"><img alt="Commits per month" src="https://img.shields.io/github/commit-activity/m/oe-alliance-plugins/E2games.svg?label=commits%2Fmonth"></a>
      <a href="https://github.com/oe-alliance-plugins/E2games/graphs/contributors"><img alt="Contributors" src="https://img.shields.io/github/contributors/oe-alliance-plugins/E2games?style=flat"></a>
    </td>
  </tr>
  <tr>
    <td><b>🤝 Community</b></td>
    <td>
      <a href="https://github.com/oe-alliance-plugins/E2games/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/oe-alliance-plugins/E2games?style=flat"></a>
      <a href="https://github.com/oe-alliance-plugins/E2games/forks"><img alt="Forks" src="https://img.shields.io/github/forks/oe-alliance-plugins/E2games?style=flat"></a>
      <a href="https://github.com/oe-alliance-plugins/E2games/issues"><img alt="Issues" src="https://img.shields.io/github/issues/oe-alliance-plugins/E2games?color=blue&style=flat"></a>
      <a href="https://github.com/oe-alliance-plugins/E2games/pulls"><img alt="Pull requests welcome" src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg?style=flat"></a>
    </td>
  </tr>
  <tr>
    <td><b>🧾 Project</b></td>
    <td>
      <a href="LICENSE.txt"><img alt="License GPLv3" src="https://img.shields.io/badge/License-GPLv3-blue.svg"></a>
      <img alt="Platform Enigma2" src="https://img.shields.io/badge/Platform-Enigma2-orange.svg">
      <a href="https://python.org"><img alt="Python 3" src="https://img.shields.io/badge/Python-3.x-darkviolet.svg?style=flat"></a>
    </td>
  </tr>
</table>
<a href="https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_E2games"><img alt="SonarQube Cloud" src="https://sonarcloud.io/images/project_badges/sonarcloud-light.svg"></a>
</div>

---

### 📜 License Information [![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)

This is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation

This plugin is released under GPLv3. See [LICENSE](https://www.gnu.org/licenses/gpl-3.0.html#license-text) for full details.

<img width="120" height="58" alt="GPLv3_Logo svg" src="https://github.com/user-attachments/assets/67d32b0a-2a44-4fa9-a972-202daf28808e" />

---

### 🙏 Credits

**🧑‍💻 Author**
- Original idea and created by **onni-k** ([e2games](https://github.com/onni-k/e2games)): the plugin and 32 of the games

**🌍 Translations**
- German and Italian by Lululla, Greek by giorbak

**Special thanks**
- All contributors and testers
- Open source community
- Enigma2 developers

---

### 🤝 Contributing & Contact

E2games is created by users for users and we welcome every contribution. There are no highly paid developers. There are only users who have seen a problem and done their best to fix it. This means E2games will always need the contributions of users like you. How can you get involved?

For questions or feedback, feel free and please open an issue or contribute with a Pull Request!

Pull requests are very welcome for:
- **Coding:** Developers can help by fixing a bug, adding new features, Integration improvements, Feature enhancements
- **Localization:** Translate into your native language.
- **Helping users:** Our support process relies on enthusiastic contributors like you to help others.

Your contribution is very welcome! Follow these steps:

1. 🍴 Fork this repository
2. 🔄 Create a branch for your feature
3. 💻 Make your changes
4. ✅ Commit using conventional messages
5. 📤 Push to your branch
6. 🔍 Open a Pull Request

Enjoy and help us improve it today. :)

### 🚨 Disclaimer

The chips in the card games are play money: they cannot be bought, sold or paid out.

---

### 🤝 Contributing Details

For detailed contributing guidelines including testing procedures and AI policy, please see [CONTRIBUTING.md](https://github.com/oe-alliance-plugins/.github/blob/main/docs/CONTRIBUTING.md).

---

⭐️ If you find this plugin useful, please give it a star on GitHub!
Thanks! ❤️ 💞 💖 ❤️‍🔥 💗
