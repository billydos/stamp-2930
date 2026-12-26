"""Check sampled edge-to-axis distances in the released quadratic fonts."""
import numpy as np
from shapely import MultiLineString, distance, points
from fontTools.pens.basePen import BasePen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
from draw import HERE, OPTICAL, read_paths


class Samples(BasePen):
    """Sample quadratic/cubic segments; preserve separate paths at pen lifts."""

    def __init__(self):
        super().__init__(None)
        self.paths = []

    def _moveTo(self, pt):
        self.paths.append([pt])

    def _lineTo(self, pt):
        self.paths[-1].extend(np.linspace(self.paths[-1][-1], pt, 17)[1:])

    def _qCurveToOne(self, p, q):
        a = np.array(self.paths[-1][-1])
        t = np.linspace(0, 1, 65)[1:, None]
        s = 1 - t
        self.paths[-1].extend(s*s*a + 2*s*t*p + t*t*q)

    def _curveToOne(self, p, q, r):
        a = np.array(self.paths[-1][-1])
        t = np.linspace(0, 1, 101)[1:, None]
        s = 1 - t
        self.paths[-1].extend(s**3*a + 3*s*s*t*p + 3*s*t*t*q + t**3*r)

    def _closePath(self):
        self._lineTo(self.paths[-1][0])


def deviation(font, ch, spec, radius):
    glyph = font.getBestCmap()[ord(ch)]
    outline, skeleton = Samples(), Samples()
    font['glyf'][glyph].draw(outline, font['glyf'])
    data = np.vstack(outline.paths)
    parse_path(spec, skeleton)
    if ch == '9':
        # The axis is the rotated six. Undo that transform on its contour.
        data = np.array([font['hmtx'][glyph][0] - 1, 640 + 2*radius]) - data
    xs = np.vstack(skeleton.paths)[:, 0]
    x = (font['hmtx'][glyph][0] - 1) / 2 - 4 * (xs.min() + xs.max())
    lines = MultiLineString([np.array(a)*8 + [x, radius] for a in skeleton.paths])
    errors = abs(distance(points(data), lines) - radius * OPTICAL.get(ch, 1))
    return float(errors.max())


if __name__ == '__main__':
    for style, r in [('Light', 35), ('Regular', 47), ('Bold', 59)]:
        font = TTFont(HERE.parent / 'fonts' / f'Stamp2930Bezier-{style}.ttf')
        errors = {ch: deviation(font, ch, spec, r) for ch, spec in read_paths().items()}
        print(style, len(errors), 'axes, maximum sampled radius error:',
              round(max(errors.values()), 3), 'font units')
        print(' '.join(f'{ch}={errors[ch]:.3f}' for ch in '2569'))
        outliers = {ch: err for ch, err in errors.items() if not err <= 1.0}
        if outliers:
            raise ValueError(outliers)
