"""Expand shared stroke axes into three TrueType drafts. Does not write to sources/."""
from pathlib import Path
from fontTools.svgLib.path import parse_path
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
import pathops

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
OUT = HERE.parent / 'draft'
OPTICAL = {'@': .8, '$': .8, '%': .8, 'ξ': .8}


def read_paths():
    paths = {}
    for line in (HERE/'axes.txt').read_text(encoding='utf8').splitlines():
        if line and not line.startswith('//'):
            char, d = line.split(maxsplit=1)
            char = chr(96) if char == 'grave' else char
            assert len(char) == 1 and char not in paths
            paths[char] = d
    paths.update({
        '9': paths['6'],
        'О': paths['0'],
        'Θ': paths['0'] + ' M0 40 H46',
        'Q': paths['0'] + ' M27 21 L53 -1',
        'R': paths['Р'] + ' M25 37 L46 0',
        'b': paths['о'] + ' M0 80 V0',
        'd': paths['о'] + ' M39 80 V0',
        'g': paths['о'] + ' M39 56 V-5 Q39 -24 20 -24 Q10 -24 5 -19',
        'p': paths['о'] + ' M0 -24 V56',
        'q': paths['о'] + ' M39 -24 V56',
        'Ё': paths['Е'] + ' M10.5 104 h0 M35.5 104 h0',
        'ё': paths['e'] + ' M8 80 h0 M31 80 h0',
        'Й': paths['И'] + ' M9 105 Q23 95 37 105',
        'й': paths['и'] + ' M5.5 81 Q19.5 71 33.5 81',
    })
    for char in 'ρσ':
        paths[char] += ' ' + paths['о']
    return paths


def remove_collapsed(glyph):
    """Collapse adjacent nodes that land on the same integer after rounding."""
    coords = GlyphCoordinates()
    flags = bytearray()
    start = 0
    for i, end in enumerate(glyph.endPtsOfContours):
        ring = []
        for j in range(start, end + 1):
            pt, flag = glyph.coordinates[j], glyph.flags[j]
            if ring and ring[-1][0] == pt:
                ring[-1] = (pt, flag | ring[-1][1])
            else:
                ring.append((pt, flag))
        if ring[0][0] == ring[-1][0]:
            ring[0] = (ring[0][0], ring[0][1] | ring.pop()[1])
        coords.extend([pt for pt, _ in ring])
        flags.extend(flag for _, flag in ring)
        glyph.endPtsOfContours[i] = len(coords) - 1
        start = end + 1
    glyph.coordinates, glyph.flags = coords, flags
    return glyph


def expand(ch, d, radius, width, *, rotate_nine=True):
    path = pathops.Path()
    parse_path(d, path.getPen())
    if rotate_nine and ch == '9':
        path = path.transform(-1, 0, 0, -1, 46, 80)
    path = path.transform(8, 0, 0, 8)
    factor = OPTICAL.get(ch, 1)
    path.stroke(2 * radius * factor, pathops.LineCap.ROUND_CAP,
                pathops.LineJoin.ROUND_JOIN, 4)
    path.convertConicsToQuads(.5)
    path = pathops.simplify(path, clockwise=True)
    left, _, right, _ = path.bounds
    offset = (width - 1 - left - right) / 2
    path = path.transform(1, 0, 0, 1, offset, radius)
    pen = TTGlyphPen(None)
    path.draw(pen)
    return remove_collapsed(pen.glyph()), offset


def draw(style, radius, *, axes=None, out=OUT):
    # The SFD supplies all paths in their final orientation, including nine.
    paths = read_paths() if axes is None else axes.copy()
    font = TTFont(PROJECT / 'Segments' / 'fonts' / f'Stamp2930-{style}.ttf')
    offsets = {}
    glyf = font['glyf']
    for code, key in font.getBestCmap().items():
        old = glyf[key]
        if old.numberOfContours <= 0:
            continue
        ch = chr(code)
        width = font['hmtx'][key][0]
        glyph, offsets[ch] = expand(ch, paths.pop(ch), radius, width, rotate_nine=axes is None)
        glyph.recalcBounds(glyf)
        if old.numberOfContours != glyph.numberOfContours:
            raise ValueError(f'{style} U+{code:04X}: unexpected number of contours')
        glyf[key] = glyph
        font['hmtx'][key] = width, glyph.xMin
    assert not paths, list(paths)
    font.save(out / (style + '.ttf'))
    return offsets


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    draw('Light', 35)
    draw('Regular', 47)
    draw('Bold', 59)
