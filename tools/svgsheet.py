# SPDX-License-Identifier: GPL-3.0-or-later
# All pictures of a game in one packed SVG file, src/E2games/images/<game>.svgz.
#
# Sheet writes the file (for tools/make_*.py, most of them draw with vector.py).
# src/E2games/imageload.py takes single pictures out of it, and Enigma2 draws
# them in the size of the screen.  paint() does the same on a computer (for
# tools/e2sim.py).
#
# Every picture and every shared part has a line of its own.  Enigma2 draws no
# text (letters are written as shapes), clipping, masks or filters.
# A browser shows the file as a sheet with all pictures.
import gzip
import os
import re

_fonts = {}
IMAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games", "images")


def number(x):
	return "%g" % round(x, 3)


def attributes(**values):
	return "".join(' %s="%s"' % (name.replace("_", "-"), v if isinstance(v, str) else number(v)) for name, v in values.items() if v is not None)


def rect(x, y, width, height, radius=None, fill="none", stroke=None, line=None, **more):
	return "<rect%s/>" % attributes(x=x, y=y, width=width, height=height, rx=radius, fill=fill, stroke=stroke, stroke_width=line, **more)


def circle(x, y, r, fill):
	return "<circle%s/>" % attributes(cx=x, cy=y, r=r, fill=fill)


def path(d, fill=None):
	return "<path%s/>" % attributes(d=d, fill=fill)


def use(part, x=0, y=0, size=1, fill=None, **more):
	"""A shared part, moved and made larger."""
	moved = ["translate(%s %s)" % (number(x), number(y))] if x or y else []
	moved += ["scale(%s)" % number(size)] if size != 1 else []
	return '<use href="#%s"%s/>' % (part, attributes(transform=" ".join(moved) or None, fill=fill, **more))


def fontFile(name="DejaVuSans-Bold"):
	"""A DejaVu font (needs fontTools)."""
	if name not in _fonts:
		from fontTools.ttLib import TTFont
		file = "/usr/share/fonts/truetype/dejavu/%s.ttf" % name
		if not os.path.exists(file):
			import matplotlib             # brings the same fonts on any computer
			file = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", name + ".ttf")
		_fonts[name] = TTFont(file)
	return _fonts[name]


class Sheet:
	WIDTH = 760

	def __init__(self):
		self.parts, self.pictures, self.letters = [], [], set()
		self.x = self.y = self.row = 10

	def part(self, name, *shapes):
		self.parts.append('<g id="%s">%s</g>' % (name, "".join(shapes)))

	def text(self, text, size, x, y, fill, anchor="middle", **more):
		"""A text as shapes, y is its middle; every letter becomes a part once."""
		from fontTools.pens.svgPathPen import SVGPathPen
		from fontTools.pens.transformPen import TransformPen
		font = fontFile()
		units, names, shapes = float(font["head"].unitsPerEm), font.getBestCmap(), font.getGlyphSet()
		widths = [shapes[names[ord(c)]].width / units * size for c in text]
		x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * sum(widths)
		y += (font["hhea"].ascent + font["hhea"].descent) / units * size / 2
		out = ""
		for c, width in zip(text, widths):
			name = "char%x" % ord(c)
			if name not in self.letters:
				self.letters.add(name)
				pen = SVGPathPen(shapes, number)
				shapes[names[ord(c)]].draw(TransformPen(pen, (100 / units, 0, 0, -100 / units, 0, 0)))
				self.part(name, path(pen.getCommands()))
			out += use(name, x, y, size / 100.0, fill, **more)
			x += width
		return out

	def picture(self, name, width, height, *shapes):
		"""A picture of width x height pixels on a 1280x720 screen."""
		if self.x + width > self.WIDTH:
			self.x, self.y = 10, self.row
		self.pictures.append("<svg%s>%s</svg>" % (attributes(id=name, x=self.x, y=self.y, width=width, height=height), "".join(shapes)))
		self.x += width + 10
		self.row = max(self.row, self.y + height + 10)

	def save(self, game):
		lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d">' % (self.WIDTH, self.row), "<defs>"]
		lines += self.parts + ["</defs>"] + self.pictures + ["</svg>"]
		with open(os.path.join(IMAGES, game + ".svgz"), "wb") as f:
			f.write(gzip.compress(("\n".join(lines) + "\n").encode("utf-8"), 9, mtime=0))     # no time: the same pictures give the same file
		print("%s: %d pictures written" % (game, len(self.pictures)))


# ---- drawing on a computer -------------------------------------------------------
def picture(game, name, width, height):
	"""One picture of a game's SVG file."""
	with gzip.open(os.path.join(IMAGES, game + ".svgz"), "rt", encoding="utf-8") as f:
		text = f.read()
	parts = dict(re.findall(r'<g id="([^"]+)">(.*)</g>', text))
	w, h, shapes = re.search(r'<svg id="%s" x="[^"]+" y="[^"]+" width="([^"]+)" height="([^"]+)">(.*)</svg>' % name, text).groups()
	while "<use " in shapes:
		shapes = re.sub(r'<use href="#([^"]+)"([^>]*)/>', lambda u: "<g%s>%s</g>" % (u.group(2), parts[u.group(1)]), shapes)
	return draw('<svg width="%s" height="%s">%s</svg>' % (w, h, shapes), width, height)


def paint(path, width, height):
	"""The picture in an SVG file, width x height pixels."""
	with open(path, encoding="utf-8") as f:
		return draw(f.read(), width, height)


def draw(text, width, height):
	"""Needs resvg_py."""
	from io import BytesIO

	from PIL import Image
	from resvg_py import svg_to_bytes
	w, h = [float(v) for v in re.search(r'<svg[^>]* width="([^"]+)" height="([^"]+)"', text).groups()]
	head = '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %s %s" preserveAspectRatio="none">' % (width, height, w, h)
	drawn = svg_to_bytes(svg_string=head + text[text.index(">") + 1:], skip_system_fonts=True)
	return Image.open(BytesIO(bytes(drawn))).convert("RGBA")
