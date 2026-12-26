"""Polygonal pen strokes from the common cubic skeleton."""
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path
from shapely import LineString, Point, orient_polygons, set_precision, union_all
from shapely.affinity import translate


class Polylines(BasePen):
    def __init__(self, steps):
        super().__init__(None)
        self.paths = []
        self.steps = steps

    def _moveTo(self, p):
        self.paths.append([p])

    def _lineTo(self, p):
        self.paths[-1].append(p)

    def _curveToOne(self, a, b, end):
        start = self.paths[-1][-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps
            s = 1 - t
            self._lineTo(tuple(s**3*x + 3*s*s*t*y + 3*s*t*t*z + t**3*w
                               for x, y, z, w in zip(start, a, b, end)))

    def _closePath(self):
        self._lineTo(self.paths[-1][0])


def polygonal(d, radius, width, factor, steps, cap_steps):
    axes = Polylines(steps)
    parse_path(d, axes)
    parts = []
    for path in axes.paths:
        pts = [(8*x, 8*y) for x, y in path]
        axis = Point(pts[0]) if len(set(pts)) == 1 else LineString(pts)
        parts.append(axis.buffer(radius * factor, quad_segs=cap_steps))
    shape = union_all(parts)
    left, _, right, _ = shape.bounds
    offset = (width - 1 - left - right) / 2
    shape = translate(shape, offset, radius)
    shape = orient_polygons(set_precision(shape, 1).simplify(.55), exterior_cw=True)
    pen = TTGlyphPen(None)
    for poly in getattr(shape, 'geoms', [shape]):
        for ring in [poly.exterior, *poly.interiors]:
            pen.moveTo(ring.coords[0])
            for point in ring.coords[1:-1]:
                pen.lineTo(point)
            pen.closePath()
    return pen.glyph(), offset
