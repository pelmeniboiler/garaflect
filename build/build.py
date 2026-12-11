#!/usr/bin/env python3
"""Build Garaflect.

    python3 build/build.py            -> dist/Garaflect.ttf, dist/Garaflect.woff2, dist/Garaflect-LICENSE.txt

Garaflect is Graflect (U+ECBF-U+ECED, U+EC71 between words) as a serif in the manner of EB Garamond.
Each letter's form is traced from Fairfax HD's Graflect (sources/strokes.py: centrelines on Fairfax's
grid, with what each stroke end does). build/pen.py and build/draw.py draw them: straight strokes at
solved weights (stems 76, hairlines 28), serifs, fangs and balls. The curved letters that formula could
not get right are drawn by hand, outline by outline, in sources/hand.py (notation: build/dsl.py).
"""
import shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'sources'), str(ROOT / 'build')]
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.misc.timeTools import timestampFromString
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import ttProgram
from fontTools.ttLib.tables.O_S_2f_2 import Panose
from strokes import G
import pen as D4
import draw as D5

VERSION = "1.000"
RELEASED = "Fri Dec 11 00:00:00 2026"   # head.created / modified
FAMILY = "Garaflect"
UPM, ASC, DESC = 1000, 850, 250
KEEP = {'rä', '4', 'y', 'w'}              # Wendy's favourites, kept as first drawn

NAMES = {
    0: "Copyright 2026 Wendy (https://pelmeniboiler.github.io/). Letterforms after Fairfax HD, "
       "copyright (c) Kreative Software 2017-2025.",
    1: FAMILY, 2: "Regular", 3: f"{VERSION};NONE;{FAMILY}-Regular", 4: f"{FAMILY} Regular",
    5: f"Version {VERSION}", 6: f"{FAMILY}-Regular",
    8: "pelmeniboiler",
    9: "Wendy (direction); Claude (drawing)",
    10: "Graflect as an old-style serif, after EB Garamond, its letterforms from Fairfax HD.",
    11: "https://pelmeniboiler.github.io/",
    13: "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
        "This license is available with a FAQ at: https://openfontlicense.org",
    14: "https://openfontlicense.org",
}


def notdef():
    p = TTGlyphPen(None)
    for (x0, y0, x1, y1), cw in (((50, 0, 450, 560), True), ((100, 50, 400, 510), False)):
        pts = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
        if not cw:
            pts.reverse()
        p.moveTo(pts[0]); [p.lineTo(q) for q in pts[1:]]; p.closePath()
    return p.glyph()


def main():
    empty = TTGlyphPen(None).glyph()
    glyphs = {'.notdef': notdef(), 'space': empty, 'uni00A0': empty, 'uniEC71': empty}
    metrics = {'.notdef': (500, 50), 'space': (230, 0), 'uni00A0': (230, 0), 'uniEC71': (230, 0)}
    cmap = {0x20: 'space', 0xA0: 'uni00A0', 0xEC71: 'uniEC71'}
    order = list(glyphs)
    for name in G:
        g = D4.glyph(name) if name in KEEP else D5.glyph(name)
        x0, y0, x1, y1 = g.bounds
        pen = TTGlyphPen(None); D4.draw(pen, g, D5.SB - x0)
        cp = D4.CP[name]; gn = 'uni%04X' % cp
        glyphs[gn] = pen.glyph(); metrics[gn] = (round(x1 - x0 + 2 * D5.SB), D5.SB)
        cmap[cp] = gn; order.append(gn)
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap); fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASC, descent=-DESC, lineGap=0)
    fb.setupNameTable({k: v for k, v in NAMES.items()}, windows=True, mac=False)
    fb.setupOS2(sTypoAscender=ASC, sTypoDescender=-DESC, sTypoLineGap=0, usWinAscent=ASC, usWinDescent=DESC,
                sCapHeight=560, sxHeight=400, achVendID='NONE', fsType=0, usWeightClass=400,
                fsSelection=0x40)
    font = fb.font
    os2 = font['OS/2']; os2.version = 4
    os2.ulCodePageRange1 = 1                       # Latin 1 (space and no-break space)
    pan = Panose(); pan.bFamilyType, pan.bSerifStyle, pan.bProportion = 2, 2, 3   # Latin text, cove serifs, proportional
    os2.panose = pan
    font['head'].created = font['head'].modified = timestampFromString(RELEASED)
    yb = [font['glyf'][g] for g in order]
    for g in yb: g.recalcBounds(font['glyf'])
    os2.usWinAscent = max(g.yMax for g in yb if g.numberOfContours)
    os2.usWinDescent = max(0, -min(g.yMin for g in yb if g.numberOfContours))
    prep = newTable('prep'); prep.program = ttProgram.Program()
    prep.program.fromAssembly(['PUSHW[]', '511', 'SCANCTRL[]', 'PUSHB[]', '4', 'SCANTYPE[]'])   # smart dropout control
    font['prep'] = prep
    fb.setupPost(keepGlyphNames=True)
    font['head'].fontRevision = float(VERSION)
    font['head'].flags |= 1 << 3
    out = ROOT / 'dist'; out.mkdir(exist_ok=True)
    font.save(out / 'Garaflect.ttf', reorderTables=True)
    w = TTFont(out / 'Garaflect.ttf', recalcTimestamp=False); w.flavor = 'woff2'; w.save(out / 'Garaflect.woff2')
    shutil.copyfile(ROOT / 'LICENSE', out / 'Garaflect-LICENSE.txt')
    print(f'Garaflect {VERSION}: {len(G)} letters')


if __name__ == '__main__':
    main()
