#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Packs the pictures smaller without changing a pixel (needs Pillow).  Run it
# after a tools/make_*.py; --check only tells what could be saved.
# Usage: python3 tools/optimize_png.py [--check]
import glob
import io
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

PLUGIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "E2games")


def packed(img):
	out = io.BytesIO()
	img.save(out, "PNG", optimize=True)
	return out.getvalue()


def smallest(path):
	"""(size now, the smaller file or None)"""
	with open(path, "rb") as f:
		now = f.read()
	img = Image.open(io.BytesIO(now))
	img.load()
	best = packed(img)
	if img.mode == "RGBA" and img.getchannel("A").getextrema() == (255, 255):
		best = min(best, packed(img.convert("RGB")), key=len)          # nothing to see through
	if len(best) >= len(now):
		return len(now), None
	if Image.open(io.BytesIO(best)).convert("RGBA").tobytes() != img.convert("RGBA").tobytes():
		raise ValueError("%s would change" % path)
	return len(now), best


def main():
	paths = sorted(glob.glob(os.path.join(PLUGIN, "**", "*.png"), recursive=True))
	before = saved = count = 0
	with ProcessPoolExecutor() as pool:
		for path, (size, best) in zip(paths, pool.map(smallest, paths, chunksize=20)):
			before += size
			if best is not None:
				saved += size - len(best)
				count += 1
				if "--check" not in sys.argv:
					with open(path, "wb") as f:
						f.write(best)
	print("%d pictures, %d KB: %d can be smaller, %d KB less" % (len(paths), before // 1024, count, saved // 1024))


if __name__ == "__main__":
	main()
