"""Check sampled edge-to-axis distances in the released quadratic fonts."""
import numpy as np
from shapely import MultiLineString, distance, points
from fontTools.pens.basePen import BasePen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont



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


def deviation(font, ch, spec, radius, factor):
    glyph = font.getBestCmap()[ord(ch)]
    outline, skeleton = Samples(), Samples()
    font['glyf'][glyph].draw(outline, font['glyf'])
    data = np.vstack(outline.paths)
    parse_path(spec, skeleton)
    xs = np.vstack(skeleton.paths)[:, 0]
    x = (font['hmtx'][glyph][0] - 1) / 2 - 4 * (xs.min() + xs.max())
    lines = MultiLineString([np.array(a)*8 + [x, radius] for a in skeleton.paths])
    errors = abs(distance(points(data), lines) - radius * factor)
    return float(errors.max())


def verify(root, data, settings):
    for style, spec in settings['styles'].items():
        font = TTFont(root / 'Bezier' / f'Stamp2930Bezier-{style}.ttf')
        cmap = font.getBestCmap()
        errors = {ch: deviation(font, ch, axis, spec['stroke']/2,
                                settings['optical'].get(ch, 1))
                  for ch, axis in data['paths'].items()
                  if len(ch) == 1 and not font['glyf'][cmap[ord(ch)]].isComposite()}
        print(style, len(errors), 'axes, maximum sampled radius error:',
              round(max(errors.values()), 3), 'font units')
        outliers = {ch: err for ch, err in errors.items() if not err <= 1.0}
        if outliers:
            raise ValueError(outliers)
