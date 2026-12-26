"""FontForge side of the Skeleton build. Never save changes to the input."""
import json
from pathlib import Path
import sys

import fontforge


class AxisPen:
    """Write SVG commands on the original 8-unit grid, y up."""

    def __init__(self):
        self.commands = []

    def emit(self, op, *points):
        self.commands.append(op)
        for x, y in points:
            self.commands.extend((str((x - 105) / 8), str((y - 47) / 8)))
        self.last = points[-1]

    def moveTo(self, p):
        self.emit('M', p)

    def lineTo(self, p):
        self.emit('L', p)

    def curveTo(self, a, b, p):
        # Recover exact quadratic segments elevated to cubic in the SFD.
        u = tuple((3*x-y)/2 for x, y in zip(a, self.last))
        v = tuple((3*x-y)/2 for x, y in zip(b, p))
        if max(abs(x-y) for x, y in zip(u, v)) < .00001:
            self.emit('Q', tuple(round(x, 6) for x in u), p)
        else:
            self.emit('C', a, b, p)

    def closePath(self):
        self.commands.append('Z')

    def endPath(self):
        if self.commands[-3] == 'M':
            self.lineTo(self.last)


def export(source, output):
    font = fontforge.open(str(source))
    try:
        if not font.strokedfont or font.layers[1].is_quadratic:
            raise ValueError('Expected a cubic Stroked font')
        paths, widths, names, kern = {}, {}, {}, []
        if font.em != 1000:
            raise ValueError('Skeleton must have 1000 units per em')
        links = {}
        for glyph in font.glyphs():
            if glyph.unicode < 0 and glyph.glyphname != '.notdef':
                continue
            ch = chr(glyph.unicode) if glyph.unicode >= 0 else '.notdef'
            widths[ch] = glyph.width
            names[ch] = glyph.glyphname
            for record in glyph.getPosSub('*'):
                if record[1] != 'Pair':
                    raise ValueError('Only horizontal kerning pairs are supported')
                kern.append((glyph.glyphname, record[2], record[5]))
            count = len(glyph.foreground)
            if not count and len(glyph.references) == 1:
                name, matrix, _ = glyph.references[0]
                if matrix == (1, 0, 0, 1, 0, 0):
                    links[ch] = chr(font[name].unicode)
            if glyph.references:
                glyph.unlinkRef()
            pen = AxisPen()
            contours = list(glyph.foreground)
            # FontForge prepends components. Keep the original stroke order
            # for rho and sigma so the generated contours start at the same node.
            if ch in 'ρσ' and count:
                contours = contours[-count:] + contours[:-count]
            for contour in contours:
                contour.draw(pen)
            if pen.commands:
                paths[ch] = ' '.join(pen.commands)
        legal = {key: value for lang, key, value in font.sfnt_names
                 if lang == 'English (US)' and key in ('Copyright', 'License', 'License URL')}
        output.write_text(json.dumps(dict(
            legal=legal,
            paths=paths, links=links, widths=widths, names=names, kern=kern,
            version=font.version)), encoding='utf8')
    finally:
        font.close()


def generate(work):
    data = json.loads((work/'axes.json').read_text(encoding='utf8'))
    for path in sorted((work/'draft').glob('*.ttf')):
        font = fontforge.open(str(path))
        try:
            font.selection.all()
            font.addExtrema()
            font.round()
            font.selection.none()
            scripts = tuple((tag, ('dflt',)) for tag in ('DFLT', 'cyrl', 'grek', 'latn'))
            font.addLookup('Stamp Kern', 'gpos_pair', (), (('kern', scripts),))
            font.addLookupSubtable('Stamp Kern', 'Pairs')
            for left, right, delta in data['kern']:
                font[left].addPosSub('Pairs', right, delta)
            errors = [(g.glyphname, g.validate(True)) for g in font.glyphs() if g.validate(True)]
            if errors:
                raise ValueError((path.name, errors))
            family = 'Bezier' if 'Bezier' in path.name else 'Segments'
            target = work/'fonts'/family
            target.mkdir(parents=True, exist_ok=True)
            font.generate(str(target/path.name), flags=('opentype', 'round'))
        finally:
            font.close()


if __name__ == '__main__':
    if sys.argv[1] == 'export':
        export(Path(sys.argv[2]), Path(sys.argv[3]))
    elif sys.argv[1] == 'generate':
        generate(Path(sys.argv[2]))
