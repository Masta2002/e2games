# SPDX-License-Identifier: GPL-3.0-or-later
# Draws with the commands of Pillow, but writes shapes instead of pixels: the
# scripts tools/make_*.py import Image, ImageDraw, ... from here, and all
# pictures of a game end up in one file, src/E2games/images/<game>.svgz
# (see svgsheet.py; needs Pillow and fontTools).
#
# Enigma2 knows no clipping, masks or filters.  So a mask really cuts the shapes
# (this needs a mask or a shape without dents), and a blurred circle or box gets
# an edge that fades out.
import gzip
import math
import os
import re
import xml.etree.ElementTree as ET

from PIL import Image as RealImage
from PIL import ImageColor
from PIL import ImageDraw as RealDraw
from PIL import ImageFont as RealFont
from svgsheet import IMAGES, Sheet, fontFile

SAME = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
_sheets = {}                  # game -> {name: Picture}
_glyphs = {}


# ---- geometry ---------------------------------------------------------------------
def apply(m, p):
	return m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5]


def times(m, n):
	"""First n, then m."""
	return (m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3],
		m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5])


def growth(m):
	return math.sqrt(abs(m[0] * m[3] - m[1] * m[2]))


def area(line):
	return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(line, line[1:] + line[:1])) / 2


def tidy(line):
	"""Without points that are there twice."""
	out = [p for i, p in enumerate(line) if i == 0 or abs(p[0] - line[i - 1][0]) + abs(p[1] - line[i - 1][1]) > 1e-6]
	while len(out) > 1 and abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) <= 1e-6:
		out.pop()
	return out


def convex(line):
	line = tidy(line)
	size = abs(area(line))
	turns = [(b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) for a, b, c in zip(line, line[1:] + line[:1], line[2:] + line[:2])]
	return len(line) > 2 and (min(turns) >= -1e-6 * size or max(turns) <= 1e-6 * size)


def cut(line, by):
	"""The part of a polygon inside another one, which has no dents."""
	if area(by) < 0:
		by = by[::-1]
	for a, b in zip(by, by[1:] + by[:1]):
		def side(p):
			return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
		out = []
		for p, q in zip(line, line[1:] + line[:1]):
			s, t = side(p), side(q)
			if s >= 0:
				out.append(p)
			if (s > 0 > t) or (s < 0 < t):
				k = s / (s - t)
				out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
		line = out
		if len(line) < 3:
			return []
	line = tidy(line)
	return line if len(line) > 2 and abs(area(line)) > 1e-3 else []


def inset(line, by):
	"""A polygon without dents, smaller by a border."""
	by = by if area(line) > 0 else -by
	line = [b for a, b, c in zip(line[-1:] + line[:-1], line, line[1:] + line[:1])                       # only the corners
		if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-3 * math.dist(a, b) * math.dist(b, c)]
	moved = []
	for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
		n = math.hypot(x1 - x0, y1 - y0)
		u, v = -(y1 - y0) / n * by, (x1 - x0) / n * by
		moved.append((x0 + u, y0 + v, x1 - x0, y1 - y0))
	out = []
	for (x, y, dx, dy), (x2, y2, dx2, dy2) in zip(moved[-1:] + moved[:-1], moved):      # where the moved sides meet
		k = ((x2 - x) * dy2 - (y2 - y) * dx2) / (dx * dy2 - dy * dx2)
		out.append((x + dx * k, y + dy * k))
	return out


def bow(cx, cy, rx, ry, start, end, step=8.0):
	"""Points on an ellipse, in degrees."""
	n = max(2, int(math.ceil(abs(end - start) / step)))
	return [(cx + rx * math.cos(math.radians(start + (end - start) * k / n)), cy + ry * math.sin(math.radians(start + (end - start) * k / n))) for k in range(n + 1)]


def glyph(font, char):
	"""The outlines of a letter in a font of size 100, and how wide it is."""
	if (font, char) not in _glyphs:
		from fontTools.pens.recordingPen import DecomposingRecordingPen
		tt = fontFile(font)
		units, shapes = 100.0 / tt["head"].unitsPerEm, tt.getGlyphSet()
		name = tt.getBestCmap()[ord(char)]
		pen = DecomposingRecordingPen(shapes)
		shapes[name].draw(pen)
		d, lines = [], []

		def at(p):
			return p[0] * units, -p[1] * units
		for what, points in pen.value:
			points = [at(p) for p in points]
			if what == "moveTo":
				lines.append(points)
				d.append("M" + pair(points[0]))
			elif what == "lineTo":
				lines[-1] += points
				d.append("L" + pair(points[0]))
			elif what == "qCurveTo":
				ends = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(points[:-2], points[1:-1])] + points[-1:]
				for c, e in zip(points[:-1], ends):
					a = lines[-1][-1]
					lines[-1] += [tuple((1 - t) ** 2 * u + 2 * t * (1 - t) * v + t * t * w for u, v, w in zip(a, c, e)) for t in (0.2, 0.4, 0.6, 0.8, 1.0)]
					d.append("Q" + pair(c) + " " + pair(e))
			elif what != "closePath":
				raise ValueError(what)
			else:
				d.append("Z")
		_glyphs[font, char] = "".join(d), lines, shapes[name].width * units
	return _glyphs[font, char]


# ---- shapes -----------------------------------------------------------------------
class Shape:
	"""kind and data:
	box: x0, y0, x1, y1, radius       oval: the middle and the ends of its two axes
	area: closed lines                line: points; its width is `width`
	sign: (font, letter), matrix"""

	def __init__(self, kind, data, fill, width=0.0):
		self.kind, self.data, self.fill, self.width = kind, data, fill, width      # fill: ((r, g, b), opacity) or Shade

	def moved(self, m):
		fill = self.fill.moved(m) if isinstance(self.fill, Shade) else self.fill
		if self.kind == "box":
			x0, y0, x1, y1, r = self.data
			if abs(m[1]) + abs(m[2]) < 1e-9 or abs(m[0]) + abs(m[3]) < 1e-9:
				(x0, y0), (x1, y1) = apply(m, (x0, y0)), apply(m, (x1, y1))
				if not r or abs(abs(m[0] * m[3] - m[1] * m[2]) - max(abs(v) for v in m[:4]) ** 2) < 1e-3 * growth(m) ** 2:
					return Shape("box", (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), r * growth(m)), fill, self.width * growth(m))
			if self.width:
				return Shape("line", [apply(m, p) for p in self.corners() + self.corners()[:1]], fill, self.width * growth(m))
			return Shape("area", [[apply(m, p) for p in self.corners()]], fill)
		if self.kind == "area":
			return Shape("area", [[apply(m, p) for p in line] for line in self.data], fill)
		if self.kind == "sign":
			return Shape("sign", (self.data[0], times(m, self.data[1])), fill)
		return Shape(self.kind, [apply(m, p) for p in self.data], fill, self.width * growth(m))

	def corners(self):
		x0, y0, x1, y1, r = self.data
		if not r:
			return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
		return tidy(bow(x1 - r, y0 + r, r, r, -90, 0) + bow(x1 - r, y1 - r, r, r, 0, 90) + bow(x0 + r, y1 - r, r, r, 90, 180) + bow(x0 + r, y0 + r, r, r, 180, 270))

	def outline(self):
		if self.kind == "box":
			return self.corners()
		c, a, b = self.data
		a, b = (a[0] - c[0], a[1] - c[1]), (b[0] - c[0], b[1] - c[1])
		return [(c[0] + a[0] * x + b[0] * y, c[1] + a[1] * x + b[1] * y) for x, y in bow(0, 0, 1, 1, 0, 360, 6)[:-1]]

	def lines(self):
		"""The shape as closed lines, all of them the same way round unless they are holes."""
		if self.kind == "area":
			return self.data
		if self.kind == "sign":
			return [[apply(self.data[1], p) for p in line] for line in glyph(*self.data[0])[1]]
		if not self.width:
			return [self.outline()]
		points = self.data if self.kind == "line" else self.outline() + self.outline()[:1]
		h, out = self.width / 2, []
		for (x0, y0), (x1, y1) in zip(points, points[1:]):
			n = math.hypot(x1 - x0, y1 - y0)
			if n:
				u, v = (y1 - y0) / n * h, -(x1 - x0) / n * h
				out.append([(x0 + u, y0 + v), (x1 + u, y1 + v), (x1 - u, y1 - v), (x0 - u, y0 - v)])
		out += [bow(x, y, h, h, 0, 360, 30)[:-1] for x, y in (points[1:-1] if points[0] != points[-1] else points[:-1])]
		return [line if area(line) > 0 else line[::-1] for line in out]

	def around(self):
		points = [p for line in self.lines() for p in line]
		return (min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)) if points else (0, 0, 0, 0)

	def within(self, mask):
		"""The part of the shape inside a mask (a shape too), None if nothing is."""
		mine, theirs = self.around(), mask.around()
		if mine[0] >= theirs[2] or mine[2] <= theirs[0] or mine[1] >= theirs[3] or mine[3] <= theirs[1]:
			return None
		out, whole = [], True
		for by in mask.lines():
			round_ = convex(by)
			if not round_ and not self.width and self.kind == "box" and not self.data[4] and all(a <= b for a, b in ((mine[0], theirs[0] + 1e-6), (mine[1], theirs[1] + 1e-6), (theirs[2], mine[2] + 1e-6), (theirs[3], mine[3] + 1e-6))):
				out, whole = out + [by], False
				continue
			for line in self.lines():
				if round_:
					part = cut(line, by)
				elif convex(line):
					part = cut(by, line)
					if part and area(part) * area(line) < 0:
						part = part[::-1]
				else:
					raise ValueError("a shape with dents in a mask with dents")
				whole = whole and part and abs(abs(area(part)) - abs(area(line))) <= 1e-3 * abs(area(line))
				if part:
					out.append(part)
		if whole and out:
			return self
		return Shape("area", out, self.fill) if out else None

	def faded(self, by):
		fill = self.fill.faded(by) if isinstance(self.fill, Shade) else (self.fill[0], self.fill[1] * by)
		return Shape(self.kind, self.data, fill, self.width)

	def soft(self, sigma):
		"""Blurred (what is no oval or box stays sharp)."""
		if isinstance(self.fill, Shade):
			return [self]
		colour, opacity = self.fill
		if self.kind == "oval" and not self.width:
			c, a, b = self.data
			r = (math.dist(a, c) + math.dist(b, c)) / 2
			far = 1 + 2.4 * sigma / r
			steps = [max(0.0, 1 - 2.4 * sigma / r) + (far - max(0.0, 1 - 2.4 * sigma / r)) * k / 6.0 for k in range(7)]
			stops = [(s / far, colour, opacity * 0.5 * math.erfc((s - 1) * r / sigma / math.sqrt(2)) if k < 6 else 0.0) for k, s in enumerate(steps)]
			a, b = [(c[0] + (p[0] - c[0]) * far, c[1] + (p[1] - c[1]) * far) for p in (a, b)]
			return [Shape("oval", [c, a, b], Shade("radial", [c, a, b], stops))]
		if self.kind == "box" and not self.width:
			x0, y0, x1, y1, r = self.data
			out, before = [], 0.0
			for k in (1.5, 0.9, 0.3, -0.3, -0.9, -1.5):            # one on the other, each a little smaller
				g = k * sigma
				if x1 - x0 + 2 * g > 0 and y1 - y0 + 2 * g > 0:
					want = opacity * 0.5 * math.erfc((k - 0.3) / math.sqrt(2))
					out.append(Shape("box", (x0 - g, y0 - g, x1 + g, y1 + g, max(0.0, r + g)), (colour, (want - before) / (1 - before))))
					before = want
			return out
		return [self]

	def without(self, line):
		"""The shape with a hole, None if nothing stays."""
		if self.width or not convex(self.lines()[0]):
			return self
		hole = cut(line, self.lines()[0])
		if not hole:
			return self
		if abs(area(hole)) > abs(area(self.lines()[0])) * 0.999:
			return None
		return Shape("area", self.lines() + [hole if area(hole) * area(self.lines()[0]) < 0 else hole[::-1]], self.fill)


class Shade:
	"""A fill that changes, from one point to another or from the middle of an oval to its edge."""

	def __init__(self, kind, points, stops):
		self.kind, self.points, self.stops = kind, points, stops      # stops: [(0..1, (r, g, b), opacity)]

	def moved(self, m):
		return Shade(self.kind, [apply(m, p) for p in self.points], self.stops)

	def faded(self, by):
		return Shade(self.kind, self.points, [(at, colour, opacity * by) for at, colour, opacity in self.stops])


def simpler(shapes):
	"""Many thin stripes with slowly changing colours become one box with a shade."""
	out, i = [], 0

	def stripe(s):
		if isinstance(s.fill, Shade):
			return None
		if s.kind == "line" and len(s.data) == 2 and abs(s.data[0][1] - s.data[1][1]) < 1e-6:
			(x0, y), (x1, _y) = s.data
			return min(x0, x1), max(x0, x1), y, y + s.width
		if s.kind == "box" and not s.width and not s.data[4]:
			return s.data[0], s.data[2], s.data[1], s.data[3]
		return None
	while i < len(shapes):
		n, first = i, stripe(shapes[i])
		last = first
		while first and n + 1 < len(shapes):
			more = stripe(shapes[n + 1])
			if not more or abs(more[0] - first[0]) + abs(more[1] - first[1]) > 1e-6 or abs(more[2] - last[2] - (last[3] - last[2])) > 0.02 * (last[3] - last[2]):
				break
			if abs((more[3] - more[2]) - (last[3] - last[2])) > 1e-6 or shapes[n + 1].fill[1] != shapes[i].fill[1]:
				break
			if max(abs(a - b) for a, b in zip(shapes[n].fill[0], shapes[n + 1].fill[0])) > 12:
				break
			last, n = more, n + 1
		if n - i < 11:
			if first and not isinstance(shapes[i].fill, Shade) and shapes[i].fill[1] == 1 and shapes[i].kind == "box":
				while out and all((a <= b + 1e-6) for a, b in zip((first[0], first[2], -first[1], -first[3]), [v * k for v, k in zip([out[-1].around()[j] for j in (0, 1, 2, 3)], (1, 1, -1, -1))])) and not out[-1].width:
					out.pop()                                             # nothing of it is seen any more
			out.append(shapes[i])
			i += 1
			continue
		colours = [s.fill[0] for s in shapes[i:n + 1]]
		marks, at = [0], 0
		while at < len(colours) - 1:                                  # as few colours as possible
			end = at + 1
			step = 1
			while end < len(colours) - 1:
				to = min(len(colours) - 1, end + step)
				k = [j for j in range(at, to, max(1, (to - at) // 24))]
				if any(abs(colours[at][c] + (colours[to][c] - colours[at][c]) * (j - at) / float(to - at) - colours[j][c]) > 1.6 for j in k for c in range(3)):
					if step == 1:
						break
					step = max(1, step // 4)
					continue
				end, step = to, step * 2
			marks.append(end)
			at = end
		stops = [(m / float(len(colours) - 1), colours[m], shapes[i].fill[1]) for m in marks]
		x0, x1, y0, y1 = first[0], first[1], first[2], last[3]
		out.append(Shape("box", (x0, y0, x1, y1, 0.0), Shade("linear", [(x0, y0), (x0, y1)], stops) if len(set(colours)) > 1 else shapes[i].fill))
		i = n + 1
	return out


# ---- Image ------------------------------------------------------------------------
class Mask:
	"""The alpha channel of a picture, or a part of it."""

	def __init__(self, of, by=None, share=1.0):
		self.of, self.by, self.share, self.size, self.mode = of, by, share, of.size, "L"

	def point(self, change):
		return Mask(self.of, self.by, self.share * change(255) / 255.0)

	def shapes(self):
		shapes = self.of.shapes if self.by is None else within(self.of.shapes, self.by)
		return shapes if self.share == 1 else [s.faded(self.share) for s in shapes]


def within(shapes, mask):
	out = []
	for m in mask.shapes() if isinstance(mask, Mask) else mask.shapes:
		if m.fill[1] == 0:
			raise ValueError("a mask with a hole")
		for s in shapes:
			part = s.within(m)
			if part:
				out.append(part if m.fill[1] == 1 else part.faded(m.fill[1]))
	return out


class Picture:
	def __init__(self, mode, size, colour=None):
		self.mode, self.size = mode, (int(size[0]), int(size[1]))
		self.ground = colour
		self.shapes = []
		if colour is not None and colour[1] > 0:
			self.shapes.append(Shape("box", (0, 0) + self.size + (0.0,), colour))

	width = property(lambda self: self.size[0])
	height = property(lambda self: self.size[1])

	def moved(self, m, size):
		out = Picture(self.mode, size)
		out.shapes = [s.moved(m) for s in simpler(self.shapes)]
		return out

	def copy(self):
		return self.moved(SAME, self.size)

	def convert(self, mode):
		out = self.copy()
		out.mode = mode
		return out

	def resize(self, size, how=None):
		return self.moved((size[0] / float(self.size[0]), 0, 0, size[1] / float(self.size[1]), 0, 0), size)

	def crop(self, box):
		return self.moved((1, 0, 0, 1, -box[0], -box[1]), (box[2] - box[0], box[3] - box[1]))

	def rotate(self, angle, resample=None, expand=False):
		c, s = math.cos(math.radians(-angle)), math.sin(math.radians(-angle))
		w, h = self.size
		size = (int(math.ceil(w * abs(c) + h * abs(s) - 1e-6)), int(math.ceil(w * abs(s) + h * abs(c) - 1e-6))) if expand else self.size
		c, s = [round(v, 9) for v in (c, s)]
		return self.moved((c, s, -s, c, size[0] / 2.0 - c * w / 2.0 + s * h / 2.0, size[1] / 2.0 - s * w / 2.0 - c * h / 2.0), size)

	def transpose(self, how):
		if how == RealImage.FLIP_LEFT_RIGHT:
			return self.moved((-1, 0, 0, 1, self.size[0], 0), self.size)
		return self.moved((1, 0, 0, -1, 0, self.size[1]), self.size)

	def paste(self, what, box=(0, 0), mask=None):
		if isinstance(what, tuple):
			what, box = Picture("RGBA", self.size, paint(what)), box or (0, 0)
		shapes = simpler(what.shapes)
		if mask is not None and not (isinstance(mask, Mask) and mask.of is what and mask.by is None) and mask is not what:
			shapes = within(shapes, mask)
		self.add(what, shapes, box)

	def add(self, picture, shapes, at):
		edge = Shape("box", (0, 0) + picture.size + (0.0,), None)
		for s in shapes:
			x0, y0, x1, y1 = s.around()
			out = ((x0 < -1 and at[0] > 1) or (y0 < -1 and at[1] > 1) or (x1 > picture.size[0] + 1 and at[0] + picture.size[0] < self.size[0] - 1)
				or (y1 > picture.size[1] + 1 and at[1] + picture.size[1] < self.size[1] - 1))
			s = s.within(edge) if out else s
			if s:
				self.shapes.append(s.moved((1, 0, 0, 1, at[0], at[1])))

	def alpha_composite(self, picture, dest=(0, 0)):
		self.add(picture, simpler(picture.shapes), dest)

	def getchannel(self, name):
		return Mask(self)

	def split(self):
		return self, self, self, Mask(self)

	def putalpha(self, mask):
		if isinstance(mask, Mask) and mask.of is self:
			self.shapes = within(self.shapes, mask.by)
			return
		ground = Shape("box", (0, 0) + self.size + (0.0,), (self.ground[0], 1.0)) if self.ground else None
		self.shapes = within(([ground] if ground and self.ground[1] < 1 else []) + simpler(self.shapes), mask)

	def putpixel(self, at, colour):
		self.shapes.append(Shape("box", (at[0], at[1], at[0] + 1, at[1] + 1, 0.0), paint(colour)))

	def filter(self, blur):
		out = self.copy()
		out.shapes = [part for s in out.shapes for part in s.soft(blur.radius)]
		return out

	def tinted(self, colour, share):
		"""Every colour mixed with another one."""
		def mix(c):
			return tuple(a + (b - a) * share for a, b in zip(c, colour))
		out = self.copy()
		for s in out.shapes:
			if isinstance(s.fill, Shade):
				s.fill = Shade(s.fill.kind, s.fill.points, [(at, mix(c), o) for at, c, o in s.fill.stops])
			else:
				s.fill = mix(s.fill[0]), s.fill[1]
		return out

	def save(self, path, optimize=False):
		"""Into the SVG file of the game, see write()."""
		game, name = re.search(r"/images/wqhd/(?:([^/]+)/)?([^/]+)\.png$", path.replace(os.sep, "/")).groups()
		_sheets.setdefault(game or "pinball", {})[name] = self.copy()


def paint(colour, mode="RGBA"):
	"""((r, g, b), opacity) of a colour as Pillow takes it."""
	if colour is None:
		return None
	if isinstance(colour, str):
		colour = ImageColor.getrgb(colour)
	if isinstance(colour, (int, float)):
		return (255, 255, 255), colour / 255.0
	return tuple(colour[:3]), colour[3] / 255.0 if len(colour) > 3 else 1.0


class Image:
	Image = Picture
	LANCZOS, BOX, BICUBIC = RealImage.LANCZOS, RealImage.BOX, RealImage.BICUBIC
	FLIP_LEFT_RIGHT, FLIP_TOP_BOTTOM = RealImage.FLIP_LEFT_RIGHT, RealImage.FLIP_TOP_BOTTOM

	@staticmethod
	def new(mode, size, colour=0):
		if mode == "L":
			return Picture(mode, size, paint(colour) if colour else None)
		return Picture(mode, size, paint(colour) if colour != 0 else None if mode == "RGBA" else ((0, 0, 0), 1.0))

	@staticmethod
	def open(path):
		"""A picture that is already in an SVG file."""
		game, name = re.search(r"([^/]+)/([^/]+)\.png$", path.replace(os.sep, "/")).groups()
		return _sheets[game][name] if name in _sheets.get(game, {}) else read(game, name)

	@staticmethod
	def alpha_composite(a, b):
		out = a.copy()
		out.alpha_composite(b)
		return out

	@staticmethod
	def composite(a, b, mask):
		"""Only used to cut an alpha channel."""
		return Mask(a.of, mask, a.share)


class ImageChops:
	@staticmethod
	def multiply(a, b):
		if isinstance(a, Mask):
			return Mask(a.of, b, a.share)
		out = Picture("L", a.size)
		out.shapes = within(a.shapes, b)
		return out


class ImageOps:
	@staticmethod
	def mirror(picture):
		return picture.transpose(Image.FLIP_LEFT_RIGHT)


class ImageFilter:
	class GaussianBlur:
		def __init__(self, radius):
			self.radius = radius


class ImageFont:
	@staticmethod
	def truetype(path, size):
		return RealFont.truetype(fontFile(os.path.basename(path)[:-4]).reader.file.name, int(size))


# ---- ImageDraw --------------------------------------------------------------------
def numbers(xy):
	return [float(v) for p in xy for v in (p if isinstance(p, (tuple, list)) else (p,))]


def box(xy):
	"""Pillow counts pixels: the last one belongs to the box."""
	x0, y0, x1, y1 = numbers(xy)
	return x0, y0, x1 + 1, y1 + 1


def points(xy):
	"""The middle of the pixels."""
	xy = [v + 0.5 for v in numbers(xy)]
	return list(zip(xy[::2], xy[1::2]))


class Draw:
	def __init__(self, picture):
		self.picture = picture
		self.real = RealDraw.Draw(RealImage.new("L", (8, 8)))

	def put(self, kind, data, colour, width=0.0):
		fill = paint(colour)
		if fill is None:
			return
		shape, before = Shape(kind, data, fill, float(width)), self.picture.shapes
		if self.picture.mode != "L" and fill[1] == 0:                 # Pillow does not mix colours: this makes a hole
			self.picture.shapes = [s for s in [s.without(shape.lines()[0]) for s in before] if s]
		elif 0 < fill[1] < 1 and before and before[-1].fill == fill and not before[-1].width and not width:
			lines = before.pop().lines() + shape.lines()               # and here nothing is seen twice
			before.append(Shape("area", [line if area(line) > 0 else line[::-1] for line in lines], fill))
		else:
			before.append(shape)

	def ellipse(self, xy, fill=None, outline=None, width=1):
		x0, y0, x1, y1 = box(xy)
		c = (x0 + x1) / 2, (y0 + y1) / 2
		for colour, i, line in ((fill, width * 0.5 if outline else 0, 0), (outline, width / 2.0, width)):      # the fill ends below the outline
			if colour is not None and (line or not outline or x1 - x0 > 2 * i):
				self.put("oval", [c, (x1 - i, c[1]), (c[0], y1 - i)], colour, line)

	def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1):
		x0, y0, x1, y1 = box(xy)
		if x1 <= x0 or y1 <= y0:
			return
		radius = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
		for colour, i, line in ((fill, width * 0.5 if outline else 0, 0), (outline, width / 2.0, width)):
			self.put("box", (x0 + i, y0 + i, x1 - i, y1 - i, float(max(0, radius - i))), colour, line)

	def rectangle(self, xy, fill=None, outline=None, width=1):
		self.rounded_rectangle(xy, 0, fill, outline, width)

	def polygon(self, xy, fill=None, outline=None, width=1):
		line = tidy(points(xy))
		if len(line) > 2:
			self.put("area", [line], fill)
			if outline is not None:
				line = inset(line, width / 2.0) if width > 1 and convex(line) else line
				self.put("line", line + line[:1], outline, width)

	def regular_polygon(self, middle, sides, rotation=0, fill=None, outline=None):
		(cx, cy), r = middle if len(middle) == 2 else (middle[:2], middle[2])
		start = 90 - rotation + (180.0 / sides)
		self.polygon([(cx + r * math.cos(math.radians(start + k * 360.0 / sides)), cy + r * math.sin(math.radians(start + k * 360.0 / sides))) for k in range(sides)], fill, outline)

	def line(self, xy, fill=None, width=1, joint=None):
		self.put("line", points(xy), fill, max(1, width))

	def curve(self, xy, start, end, inside=0.0):
		x0, y0, x1, y1 = box(xy)
		return bow((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - inside, (y1 - y0) / 2 - inside, start, end + 360 if end < start else end)

	def arc(self, xy, start, end, fill=None, width=1):
		self.put("line", self.curve(xy, start, end, width / 2.0), fill, width)

	def chord(self, xy, start, end, fill=None, outline=None, width=1):
		self.polygon(self.curve(xy, start, end), fill, outline, width)

	def pieslice(self, xy, start, end, fill=None, outline=None, width=1):
		x0, y0, x1, y1 = box(xy)
		self.polygon(self.curve(xy, start, end) + [((x0 + x1) / 2, (y0 + y1) / 2)], fill, outline, width)

	def textbbox(self, xy, text, font=None, anchor=None):
		return self.real.textbbox(xy, text, font=font, anchor=anchor)

	def textlength(self, text, font=None):
		return self.real.textlength(text, font=font)

	def text(self, xy, text, fill=None, font=None, anchor=None, stroke_width=0, stroke_fill=None):
		left, base = [self.real.textbbox((0, 0), text, font=font, anchor=a) for a in (anchor, "ls")]
		x, y = xy[0] + left[0] - base[0], xy[1] + left[1] - base[1]
		for char in text:
			char = os.path.basename(font.path)[:-4], char
			d, lines, wide = glyph(*char)
			for line in lines if stroke_width else ():
				line = [(x + u * font.size / 100.0, y + v * font.size / 100.0) for u, v in tidy(line)]
				self.put("line", line + line[:1], stroke_fill, 2 * stroke_width)
			if d:
				self.put("sign", (char, (font.size / 100.0, 0, 0, font.size / 100.0, x, y)), fill)
			x += wide * font.size / 100.0


class ImageDraw:
	Draw = Draw


# ---- the SVG file -----------------------------------------------------------------
def number(x, digits=2):
	text = "%.*f" % (digits, x)
	return "0" if float(text) == 0 else (text.rstrip("0").rstrip(".") if "." in text else text)


def pair(p, digits=2):
	return number(p[0], digits) + " " + number(p[1], digits)


def hexed(colour):
	colour = "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in colour)
	return "#" + colour[1::2] if colour[1::2] == colour[2::2] else colour


def trail(line, digits):
	"""A line as path text."""
	out, x, y = "", None, None
	for p in line:
		u, v = [number(n, digits) for n in p]
		if x is None:
			out = "M%s %s" % (u, v)
		elif u != x and v != y:
			out += "L%s %s" % (u, v)
		elif u != x:
			out += "H" + u
		elif v != y:
			out += "V" + v
		x, y = u, v
	return out


class Writer:
	"""The pictures of a game as text; what is there more than once is written once."""

	def __init__(self):
		self.shades, self.signs = {}, {}

	def fill(self, fill, d, what="fill"):
		"""(what must come before the shape, attributes)"""
		if not isinstance(fill, Shade):
			return "", ' %s="%s"' % (what, hexed(fill[0])) + (' %s-opacity="%s"' % (what, number(fill[1])) if fill[1] < 0.995 else "")
		stops = "".join('<stop offset="%s" stop-color="%s"%s/>' % (number(at, 3), hexed(c), ' stop-opacity="%s"' % number(o, 3) if o < 0.995 else "") for at, c, o in fill.stops)
		if fill.kind == "linear":
			(x1, y1), (x2, y2) = fill.points
			name, where = "linearGradient", ' x1="%s" y1="%s" x2="%s" y2="%s"' % tuple(number(v, d) for v in (x1, y1, x2, y2))
		else:
			c, a, b = fill.points
			name, where = "radialGradient", ' cx="0" cy="0" r="1" gradientTransform="matrix(%s)"' % " ".join(number(v, 3) for v in (a[0] - c[0], a[1] - c[1], b[0] - c[0], b[1] - c[1]) + c)
		text = where + ">" + stops
		mark = self.shades.setdefault(text, "shade%d" % len(self.shades))
		return '<%s id="%s" gradientUnits="userSpaceOnUse"%s</%s>' % (name, mark, text, name), ' %s="url(#%s)"' % (what, mark)

	def shape(self, s, d):
		before, fill = self.fill(s.fill, d, "stroke" if s.width else "fill")
		if s.width:
			fill = ' fill="none"%s stroke-width="%s"' % (fill, number(s.width, 2))
		if s.kind == "box":
			x0, y0, x1, y1, r = s.data
			if not s.width and not r:
				return before + '<path d="M%s %sH%sV%sH%sZ"%s/>' % tuple([number(v, d) for v in (x0, y0, x1, y1, x0)] + [fill])
			return before + '<rect x="%s" y="%s" width="%s" height="%s"%s%s/>' % (number(x0, d), number(y0, d), number(x1 - x0, d), number(y1 - y0, d), ' rx="%s"' % number(r) if r else "", fill)
		if s.kind == "oval":
			c, a, b = s.data
			rx, ry = math.dist(a, c), math.dist(b, c)
			if abs(rx - ry) < 0.01:
				return before + '<circle cx="%s" cy="%s" r="%s"%s/>' % (number(c[0], d), number(c[1], d), number(rx), fill)
			if abs(a[1] - c[1]) < 0.01 or abs(a[0] - c[0]) < 0.01:
				rx, ry = max(abs(a[0] - c[0]), abs(b[0] - c[0])), max(abs(a[1] - c[1]), abs(b[1] - c[1]))
				return before + '<ellipse cx="%s" cy="%s" rx="%s" ry="%s"%s/>' % (number(c[0], d), number(c[1], d), number(rx), number(ry), fill)
			angle = math.degrees(math.atan2(a[1] - c[1], a[0] - c[0]))
			return before + '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" transform="rotate(%s %s %s)"%s/>' % (
				number(c[0], d), number(c[1], d), number(rx), number(ry), number(angle), number(c[0], d), number(c[1], d), fill)
		if s.kind == "sign":
			name = self.signs.setdefault(s.data[0], ("char%x" if s.data[0][0].endswith("Bold") else "sans%x") % ord(s.data[0][1]))
			m = s.data[1]
			if abs(m[1]) + abs(m[2]) < 1e-9 and abs(m[0] - m[3]) < 1e-9:
				moved = "translate(%s %s) scale(%s)" % (number(m[4]), number(m[5]), number(m[0], 4))
			else:
				moved = "matrix(%s %s)" % (" ".join(number(v, 4) for v in m[:4]), pair(m[4:]))
			return '<use href="#%s" transform="%s"%s/>' % (name, moved, fill)
		if s.kind == "line":
			closed = len(s.data) > 3 and math.dist(s.data[0], s.data[-1]) < 1e-6
			return before + '<path d="%s"%s%s/>' % (trail(s.data[:-1], d) + "Z" if closed else trail(s.data, d), fill, ' stroke-linejoin="round"' if len(s.data) > 2 else "")
		return before + '<path d="%s"%s/>' % ("".join(trail(line, d) + "Z" for line in s.data), fill)

	def shapes(self, picture):
		w, h = picture.size[0] / 2.0, picture.size[1] / 2.0
		shapes = [s.moved((0.5, 0, 0, 0.5, 0, 0)) for s in picture.shapes]
		for i in range(len(shapes) - 1, 0, -1):                       # what is under a full ground is not seen
			s = shapes[i]
			solid = all(o == 1 for _at, _c, o in s.fill.stops) if isinstance(s.fill, Shade) else s.fill[1] == 1
			if s.kind == "box" and not s.width and not s.data[4] and solid and s.data[0] <= 0.3 and s.data[1] <= 0.3 and s.data[2] >= w - 0.3 and s.data[3] >= h - 0.3:
				shapes = shapes[i:]
				break
		out = []
		for s in shapes:
			x0, y0, x1, y1 = s.around()
			if x1 + s.width > 0 and y1 + s.width > 0 and x0 - s.width < w and y0 - s.width < h and not (s.width and s.width < 0.08):
				out.append(self.shape(s, 1 if max(w, h) > 220 else 2))
		return out


def shared(rows):
	"""Replace what is in the rows more than once: (rows, [(name, items)])."""
	parts = []

	def count(run):
		seen = {}
		for row in rows + [p[1] for p in parts]:
			last = None
			for i in range(len(row) - run + 1):
				key = tuple(row[i:i + run])
				if key == last:                                     # a a a: not twice at the same place
					last = None
					continue
				seen[key] = seen.get(key, 0) + 1
				last = key
		return seen

	while True:
		best, gain = None, 60
		for run in (1, 2):
			for key, n in count(run).items():
				size = sum(len(k) for k in key)
				if n > 1 and not (run == 1 and key[0].startswith("<use ")):
					win = (n - 1) * size - n * 21 - 22
					if win > gain:
						best, gain = key, win
		if not best:
			break
		name = "part%d" % (len(parts) + 1)
		link = '<use href="#%s"/>' % name

		def change(row):
			out, i = [], 0
			while i < len(row):
				if tuple(row[i:i + len(best)]) == best:
					out.append(link)
					i += len(best)
				else:
					out.append(row[i])
					i += 1
			return out
		rows = [change(row) for row in rows]
		parts = [(n, change(items)) for n, items in parts] + [(name, list(best))]
	# a part that is used only once goes back to its place
	again = True
	while again:
		again = False
		for name, items in parts:
			link = '<use href="#%s"/>' % name
			if sum(row.count(link) for row in rows + [p[1] for p in parts]) == 1:
				def back(row):
					return [new for item in row for new in (items if item == link else [item])]
				rows, parts = [back(row) for row in rows], [(n, back(row)) for n, row in parts if n != name]
				again = True
				break
	return rows, parts


def write():
	"""Write the SVG files of all pictures that were saved."""
	for game, pictures in _sheets.items():
		writer = Writer()
		names = sorted(pictures)
		rows, parts = shared([writer.shapes(pictures[name]) for name in names])
		sheet = Sheet()
		for char, name in sorted(writer.signs.items()):
			sheet.part(name, '<path d="%s"/>' % glyph(*char)[0])
		for name, items in parts:
			sheet.part(name, *items)
		sheet.WIDTH = max([760] + [pictures[name].width // 2 + 20 for name in names])
		for name, row in zip(names, rows):
			sheet.picture(name, pictures[name].width / 2.0, pictures[name].height / 2.0, *row)
		sheet.save(game)
	_sheets.clear()


# ---- reading a picture back ---------------------------------------------------------
def matrix(text):
	out = SAME
	for what, values in re.findall(r"(\w+)\(([^)]*)\)", text or ""):
		v = [float(n) for n in values.split()]
		if what == "translate":
			out = times(out, (1, 0, 0, 1, v[0], v[1]))
		elif what == "scale":
			out = times(out, (v[0], 0, 0, v[0], 0, 0))
		elif what == "matrix":
			out = times(out, tuple(v))
		else:
			c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
			out = times(out, (c, s, -s, c, v[1] - c * v[1] + s * v[2], v[2] - s * v[1] - c * v[2]))
	return out


def outlines(d):
	out = []
	for what, values in re.findall(r"([MLHVQZ])([^MLHVQZ]*)", d):
		n = [float(v) for v in values.split()]
		if what == "M":
			out.append([(n[0], n[1])])
		elif what == "L":
			out[-1] += list(zip(n[::2], n[1::2]))
		elif what == "H":
			out[-1].append((n[0], out[-1][-1][1]))
		elif what == "V":
			out[-1].append((out[-1][-1][0], n[0]))
		elif what == "Q":
			for k in range(0, len(n), 4):
				a = out[-1][-1]
				out[-1] += [tuple((1 - t) ** 2 * u + 2 * t * (1 - t) * v + t * t * w for u, v, w in zip(a, n[k:k + 2], n[k + 2:k + 4])) for t in (0.2, 0.4, 0.6, 0.8, 1.0)]
	return out


def read(game, name):
	"""A picture out of an SVG file, as large as on a 2560x1440 screen."""
	with gzip.open(os.path.join(IMAGES, game + ".svgz"), "rt", encoding="utf-8") as f:
		root = ET.fromstring(re.sub(r' xmlns="[^"]+"', "", f.read()))
	parts = {node.get("id"): node for node in root.iter() if node.get("id")}
	top = parts[name]
	out = Picture("RGBA", (round(2 * float(top.get("width"))), round(2 * float(top.get("height")))))

	def colour(node, what, given):
		text = node.get(what) or given.get(what)
		if text == "none" or (text is None and what == "stroke"):
			return None
		if text and text.startswith("url"):
			shade = parts[text[5:-1]]
			stops = [(float(s.get("offset")), ImageColor.getrgb(s.get("stop-color")), float(s.get("stop-opacity", 1))) for s in shade]
			if shade.tag == "linearGradient":
				return Shade("linear", [(float(shade.get("x1")), float(shade.get("y1"))), (float(shade.get("x2")), float(shade.get("y2")))], stops)
			m = matrix(shade.get("gradientTransform"))
			return Shade("radial", [apply(m, p) for p in ((0, 0), (1, 0), (0, 1))], stops)
		return ImageColor.getrgb(text or "#000000"), float(node.get(what + "-opacity") or given.get(what + "-opacity") or 1)

	def walk(node, m, given):
		if node.tag.endswith("Gradient"):
			return
		m = times(m, matrix(node.get("transform")))
		given = dict(given, **{k: node.get(k) for k in ("fill", "fill-opacity") if node.get(k)})
		if node.tag in ("svg", "g", "use"):
			for child in [parts[node.get("href")[1:]]] if node.tag == "use" else node:
				walk(child, m, given)
			return
		v = {k: float(node.get(k, 0)) for k in ("x", "y", "width", "height", "rx", "ry", "cx", "cy", "r", "stroke-width")}
		for fill, width in ((colour(node, "fill", given), 0.0), (colour(node, "stroke", given), v["stroke-width"])):
			if fill is None:
				continue
			if node.tag == "rect":
				shapes = [Shape("box", (v["x"], v["y"], v["x"] + v["width"], v["y"] + v["height"], v["rx"]), fill, width)]
			elif node.tag in ("circle", "ellipse"):
				rx, ry = v["r"] or v["rx"], v["r"] or v["ry"]
				shapes = [Shape("oval", [(v["cx"], v["cy"]), (v["cx"] + rx, v["cy"]), (v["cx"], v["cy"] + ry)], fill, width)]
			elif width:
				shapes = [Shape("line", line + (line[:1] if "Z" in node.get("d") else []), fill, width) for line in outlines(node.get("d"))]
			else:
				shapes = [Shape("area", outlines(node.get("d")), fill)]
			out.shapes += [s.moved(m) for s in shapes]
	walk(ET.Element("g"), SAME, {})
	for child in top:
		walk(child, (2.0, 0, 0, 2.0, 0, 0), {})
	return out
