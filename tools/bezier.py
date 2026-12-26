"""Expand a centerline with a circular pen into quadratic TrueType curves."""
import pathops
from fontTools.svgLib.path import parse_path
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates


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


def curved(d, radius, width, factor, tolerance):
    path = pathops.Path()
    parse_path(d, path.getPen())
    path = path.transform(8, 0, 0, 8)
    path.stroke(2 * radius * factor, pathops.LineCap.ROUND_CAP,
                pathops.LineJoin.ROUND_JOIN, 4)
    path.convertConicsToQuads(tolerance)
    path = pathops.simplify(path, clockwise=True)
    left, _, right, _ = path.bounds
    offset = (width - 1 - left - right) / 2
    path = path.transform(1, 0, 0, 1, offset, radius)
    pen = TTGlyphPen(None)
    path.draw(pen)
    return remove_collapsed(pen.glyph()), offset
