#!/usr/bin/env python3
"""Space and kern Garaflect: writes sources/spacing.json and sources/kerning.json.

    pip install numpy pillow; python3 build/space.py; python3 build/build.py

Not part of the build: its results are sources, committed and editable by hand. Run it again when an
outline changes. Each letter is built unspaced (as drawn, its outline's own width) and rasterised at one
unit a pixel. For every row of the band from the baseline to the cap line (0-560) it finds how far in
the ink starts, from each side. Two letters side by side leave a white gap on each row: the gaps,
each capped at DEPTH (a deep gap reads as open, however deep), are averaged into the pair's white.

1. Spacing. Every letter's left and right side bearings are fitted so that, over all 47 x 47 pairs,
   the pairs' white is as near to one target (the median) as two numbers per letter can make it. A
   letter starts from an optical guess (STEM less the white it brings itself) and the fit moves it, but
   never so far in that any of its ink comes nearer the edge than half of GAP (Wendy: none too close).
   The target is a little tighter than the median pair (LOOSE).
2. Kerning. What the fit can't even out is pair by pair (a short letter hanging from the cap line next
   to one open below, two diagonals): each pair still off by KERN_MIN or more is kerned by the
   difference, at most KERN_MAX, and never closer than GAP anywhere, descenders included.
"""
import json, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'build'))
import build

CAP, DEPTH, STEM, OPEN = 560, 300, 55, 0.8          # band, gap cap, a flat side's start, how much open white counts
KERN_MIN, KERN_MAX, GAP, LOOSE = 10, 40, 64, 35   # GAP: two letters' closest ink, anywhere; LOOSE: target percentile
TOP, BOTTOM, PAD = 800, -300, 200                   # raster rows (y TOP down to BOTTOM), columns padded by PAD


def outline_polygons(rec):
    """A TrueType glyph's contours as polygons (quadratics flattened)."""
    polys, cur = [], []
    def quad(a, b, c, n=12):
        return [((1-t)**2*a[0] + 2*(1-t)*t*b[0] + t*t*c[0], (1-t)**2*a[1] + 2*(1-t)*t*b[1] + t*t*c[1])
                for t in (i / n for i in range(1, n + 1))]
    for op, args in rec:
        if op == 'moveTo': cur = [args[0]]
        elif op == 'lineTo': cur.append(args[0])
        elif op == 'qCurveTo':
            pts = [p for p in args if p is not None]; start = cur[-1]; offs, end = pts[:-1], pts[-1]
            for i, o in enumerate(offs):
                e = end if i == len(offs) - 1 else ((o[0] + offs[i+1][0]) / 2, (o[1] + offs[i+1][1]) / 2)
                cur += quad(start, o, e); start = e
        elif op in ('closePath', 'endPath'): polys.append(cur); cur = []
    return polys


def raster(font, gn):
    gs = font.getGlyphSet(); rp = DecomposingRecordingPen(gs); gs[gn].draw(rp)
    w = font['hmtx'][gn][0] + 2 * PAD; ink = np.zeros((TOP - BOTTOM, w), bool)
    for poly in outline_polygons(rp.value):                  # contours XORed: holes come out
        im = Image.new('1', (w, TOP - BOTTOM), 0)
        ImageDraw.Draw(im).polygon([(x + PAD, TOP - y) for x, y in poly], fill=1)
        ink ^= np.array(im)
    return ink


def edges(rows):
    """Per row, the x of the first and last ink (nan where the row is empty)."""
    any_ = rows.any(1)
    left = np.where(any_, rows.argmax(1) - PAD, np.nan)
    right = np.where(any_, rows.shape[1] - 1 - rows[:, ::-1].argmax(1) - PAD, np.nan)
    return left, right


def main():
    hexes = sorted(build.SPACING)
    plain = {h: [0, w] for h, w in ((h, build.outline_width(h)) for h in hexes)}
    with tempfile.TemporaryDirectory() as tmp:
        build.main(tmp, plain, {})
        font = TTFont(Path(tmp) / 'Garaflect.ttf')
    cmap = font.getBestCmap()
    Lz, Rz, Lf, Rf, x0, x1 = [], [], [], [], [], []
    for h in hexes:
        ink = raster(font, cmap[int(h, 16)])
        l, r = edges(ink[TOP - CAP:TOP])                     # the band, cap line to baseline
        a, b = np.nanmin(l), np.nanmax(r); x0.append(a); x1.append(b)
        Lz.append(l - a); Rz.append(b - r)                   # how far in the ink starts, from the band's edges
        fl, fr = edges(ink)                                  # every row, for collisions
        Lf.append(fl - a); Rf.append(b - fr)
    Lz, Rz, Lf, Rf = map(np.array, (Lz, Rz, Lf, Rf))

    def guess(p):
        return np.maximum(12, STEM - OPEN * np.where(np.isnan(p), DEPTH / 3, np.minimum(p, DEPTH / 3)).mean(1))

    def white(sl, sr):
        g = (sr[:, None] + Rz)[:, None, :] + (sl[:, None] + Lz)[None, :, :]       # [left letter, right letter, row]
        live = ~np.isnan(g) & (g < DEPTH)
        return np.where(np.isnan(g), DEPTH, np.minimum(g, DEPTH)).mean(2), live.mean(2)

    # No side closer than half of GAP to its letter's furthest-out ink, on any row.
    fl, fr = GAP / 2 - np.nanmin(Lf, 1), GAP / 2 - np.nanmin(Rf, 1)
    sl, sr = np.maximum(fl, guess(Lz)), np.maximum(fr, guess(Rz))
    target = np.percentile(white(sl, sr)[0], LOOSE)
    for _ in range(200):
        w, live = white(sl, sr); step = (target - w) / np.maximum(live, 0.15)
        sr = np.maximum(fr, sr + step.mean(1) / 4); sl = np.maximum(fl, sl + step.mean(0) / 4)
    off = target - white(sl, sr)[0]

    spacing = {h: [round(sl[i] - x0[i]), round(sl[i] + x1[i] - x0[i] + sr[i])] for i, h in enumerate(hexes)}
    kerning = {}
    for i, a in enumerate(hexes):
        for j, b in enumerate(hexes):
            k = max(-KERN_MAX, min(KERN_MAX, off[i, j]))
            gap = (sr[i] + Rf[i]) + (sl[j] + Lf[j])
            closest = np.nanmin(gap) if not np.isnan(gap).all() else np.inf
            if k < 0 and closest + k < GAP: k = min(0, GAP - closest)
            k = int(round(k / 2) * 2)
            if abs(k) >= KERN_MIN: kerning[f'{a} {b}'] = k
    (ROOT / 'sources' / 'spacing.json').write_text(json.dumps(spacing, indent=1, sort_keys=True) + '\n')
    (ROOT / 'sources' / 'kerning.json').write_text(json.dumps(kerning, indent=0, sort_keys=True) + '\n')
    print(f'{len(spacing)} letters spaced, {len(kerning)} pairs kerned '
          f'({min(kerning.values())} to {max(kerning.values())})')


if __name__ == '__main__':
    main()
