#!/usr/bin/env python3
"""Build Garaflect.

    python3 build/build.py            -> dist/Garaflect.ttf, dist/Garaflect.woff2, dist/Garaflect-LICENSE.txt

Garaflect is Graflect (U+ECBF-U+ECED, U+EC71 between words) as a serif in the manner of EB Garamond.
Version 2 is drawn by hand, letter by letter: each letter is one outline in sources/outlines/<HEX>.svg
(Bezier contours, 1000 units per em, y down: y_svg = 600 - y_font, so the baseline is at 600 and the cap
line at 40; the viewBox's width is the width it was drawn in). Its form is Fairfax HD's Graflect letter; its
style is EB Garamond's, with lowercase serifs like the letter ra (Wendy's call). sources/spacing.json gives
each letter its place and advance and sources/kerning.json its pairs, both fitted by build/space.py. sources/codepoints.json names
each file's letter. Version 1 (stroke centrelines and a formula pen) is in the history, at tag v1.000.
"""
import json, re, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'sources'), str(ROOT / 'build')]
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.misc.timeTools import timestampFromString
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import ttProgram
from fontTools.ttLib.tables.O_S_2f_2 import Panose
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
import pathops

VERSION = "2.000"
RELEASED = "Sat Dec 12 00:00:00 2026"   # head.created / modified
FAMILY = "Garaflect"
UPM, ASC, DESC = 1000, 850, 250
CP = {n: int(u[2:], 16) for n, u in json.loads((ROOT / 'sources' / 'codepoints.json').read_text()).items()}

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


SPACING = json.loads((ROOT / 'sources' / 'spacing.json').read_text())
KERNING = json.loads((ROOT / 'sources' / 'kerning.json').read_text())


def outline_width(hexname):
    """The width the letter was drawn in (its outline's viewBox), before spacing."""
    svg = (ROOT / 'sources' / 'outlines' / f'{hexname}.svg').read_text()
    return round(float(re.search(r'viewBox="\S+ \S+ ([\d.]+) ', svg).group(1)))


def letter(hexname, spacing):
    """One outline file -> (TrueType glyph, advance). Overlaps and the file's fill rule are resolved
    into clean non-zero contours, then curves go to quadratics (max error 1 unit). sources/spacing.json
    moves the letter right by its shift and gives its advance (build/space.py)."""
    svg = (ROOT / 'sources' / 'outlines' / f'{hexname}.svg').read_text()
    shift, width = spacing[hexname]
    d = re.search(r' d="([^"]+)"', svg).group(1)
    rule = re.search(r'fill-rule="([a-z]+)"', svg)
    path = pathops.Path()
    path.fillType = pathops.FillType.EVEN_ODD if rule and rule.group(1) == 'evenodd' else pathops.FillType.WINDING
    parse_path(d, TransformPen(path.getPen(), (1, 0, 0, -1, shift, 600)))  # y down -> y up, spaced
    path.simplify(fix_winding=True, clockwise=True)                          # TrueType: outer contours clockwise
    pen = TTGlyphPen(None)
    path.draw(Cu2QuPen(pen, 1.0, reverse_direction=False))
    return pen.glyph(), round(width)


def main(out=ROOT / 'dist', spacing=None, kerning=None):
    """Build into out. build/space.py passes its own spacing (and no kerning) to measure the letters."""
    spacing = SPACING if spacing is None else spacing
    kerning = KERNING if kerning is None else kerning
    empty = TTGlyphPen(None).glyph()
    glyphs = {'.notdef': notdef(), 'space': empty, 'uni00A0': empty, 'uniEC71': empty}
    metrics = {'.notdef': (500, 50), 'space': (230, 0), 'uni00A0': (230, 0), 'uniEC71': (230, 0)}
    cmap = {0x20: 'space', 0xA0: 'uni00A0', 0xEC71: 'uniEC71'}
    order = list(glyphs)
    for name, cp in CP.items():
        gn = 'uni%04X' % cp
        glyphs[gn], adv = letter('%04X' % cp, spacing)
        metrics[gn] = (adv, 0)                     # left side bearings are set from the outlines below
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
    for gn in order:
        g = font['glyf'][gn]
        font['hmtx'][gn] = (font['hmtx'][gn][0], g.xMin if g.numberOfContours else 0)
    os2.usWinAscent = max(g.yMax for g in yb if g.numberOfContours)
    os2.usWinDescent = max(0, -min(g.yMin for g in yb if g.numberOfContours))
    # Kerning: sources/kerning.json, "AAAA BBBB": value (build/space.py), as pair positioning in GPOS.
    pairs = '\n'.join(f'  pos uni{a} uni{b} {v};' for (a, b), v in
                      sorted((tuple(k.split()), v) for k, v in kerning.items()))
    font.cfg['fontTools.ttLib.tables.otBase:USE_HARFBUZZ_REPACKER'] = False   # same bytes with uharfbuzz installed or not
    if pairs:
        addOpenTypeFeaturesFromString(font, f'languagesystem DFLT dflt;\nfeature kern {{\n{pairs}\n}} kern;\n')
    prep = newTable('prep'); prep.program = ttProgram.Program()
    prep.program.fromAssembly(['PUSHW[]', '511', 'SCANCTRL[]', 'PUSHB[]', '4', 'SCANTYPE[]'])   # smart dropout control
    font['prep'] = prep
    fb.setupPost(keepGlyphNames=True)
    font['head'].fontRevision = float(VERSION)
    font['head'].flags |= 1 << 3
    out = Path(out); out.mkdir(exist_ok=True)
    font.save(out / 'Garaflect.ttf', reorderTables=True)
    w = TTFont(out / 'Garaflect.ttf', recalcTimestamp=False); w.flavor = 'woff2'; w.save(out / 'Garaflect.woff2')
    shutil.copyfile(ROOT / 'LICENSE', out / 'Garaflect-LICENSE.txt')
    print(f'Garaflect {VERSION}: {len(CP)} letters')


if __name__ == '__main__':
    main()
