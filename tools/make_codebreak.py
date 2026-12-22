#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Generates the Code Breaker graphics (needs Pillow): pegs in eight colours,
# holes, answer pegs and a cursor.  Original design.
# Usage: python3 tools/make_codebreak.py
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "src", "E2games")
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SS = 4
PEG = 40                      # src/E2games/codebreak.py
SMALL = 16
COLOURS = [(225, 50, 50), (245, 140, 30), (245, 215, 40), (60, 170, 70), (40, 110, 225), (150, 75, 205),
	(40, 200, 215), (240, 240, 240)]


def shade(c, f):
	return tuple(max(0, min(255, int(v * f))) for v in c)


def peg(colour, size=PEG):
	img = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	s = size * SS
	d.ellipse([s * 0.06, s * 0.1, s * 0.96, s * 0.98], fill=(0, 0, 0, 90))
	d.ellipse([s * 0.04, s * 0.04, s * 0.92, s * 0.92], fill=shade(colour, 0.7))
	d.ellipse([s * 0.07, s * 0.06, s * 0.86, s * 0.85], fill=colour)
	d.ellipse([s * 0.22, s * 0.18, s * 0.46, s * 0.4], fill=shade(colour, 1.35) if colour != (240, 240, 240) else (255, 255, 255))
	return img


def hole(size=PEG):
	img = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	s = size * SS
	d.ellipse([s * 0.3, s * 0.3, s * 0.66, s * 0.66], fill=(20, 26, 36))
	d.ellipse([s * 0.33, s * 0.35, s * 0.66, s * 0.66], fill=(52, 62, 78))
	return img


def hidden():
	img = Image.new("RGBA", (PEG * SS, PEG * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	s = PEG * SS
	d.rounded_rectangle([s * 0.04, s * 0.04, s * 0.96, s * 0.96], radius=s * 0.2, fill=(70, 82, 104))
	font = ImageFont.truetype(BOLD, int(s * 0.6))
	d.text((s / 2, s / 2), "?", font=font, fill=(200, 208, 224), anchor="mm")
	return img


def cursor():
	size = PEG + 8
	img = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
	d = ImageDraw.Draw(img)
	d.ellipse([SS, SS, (size - 1) * SS, (size - 1) * SS], outline=(255, 200, 30), width=3 * SS)
	return img


def save(img, size, path):
	img.resize((size * 2, size * 2), Image.BOX).save(path)      # wqhd: src/E2games/imageload.py makes the others


def main():
	outdir = os.path.join(PLUGIN, "images", "wqhd", "codebreak")
	os.makedirs(outdir, exist_ok=True)
	for i, c in enumerate(COLOURS):
		save(peg(c), PEG, os.path.join(outdir, "peg%d.png" % i))
	save(hole(), PEG, os.path.join(outdir, "hole.png"))
	save(hidden(), PEG, os.path.join(outdir, "hidden.png"))
	save(cursor(), PEG + 8, os.path.join(outdir, "cursor.png"))
	save(peg((25, 25, 25), SMALL), SMALL, os.path.join(outdir, "black.png"))
	save(peg((245, 245, 245), SMALL), SMALL, os.path.join(outdir, "white.png"))
	save(hole(SMALL), SMALL, os.path.join(outdir, "small_hole.png"))
	print("code breaker graphics written")


if __name__ == "__main__":
	main()
