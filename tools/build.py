"""Build the editable masters with FontForge. Optionally select one family."""
from pathlib import Path
import sys
import fontforge

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = {'Segments': 'Stamp2930', 'Bezier': 'Stamp2930Bezier'}

def build(folder):
    target = ROOT / folder / 'fonts'
    target.mkdir(exist_ok=True)
    for weight in ('Light', 'Regular', 'Bold'):
        stem = FAMILIES[folder] + '-' + weight
        source = ROOT / folder / 'sources' / (stem + '.sfd')
        font = fontforge.open(str(source))
        try:
            errors = [(g.glyphname, g.validate()) for g in font.glyphs() if g.validate()]
            if errors:
                raise ValueError((stem, errors))
            if font.fontname != stem:
                raise ValueError('Unexpected PostScript name: ' + font.fontname)
            font.generate(str(target / (stem + '.ttf')), flags=('opentype', 'no-hints', 'round'))
            print('Built', stem)
        finally:
            font.close()

if __name__ == '__main__':
    for folder in sys.argv[1:] or FAMILIES:
        if folder not in FAMILIES:
            raise SystemExit('Specify Segments or Bezier, or omit to build both.')
        build(folder)
