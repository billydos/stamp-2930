"""Run via FontForge after draw.py. Only write editable drafts, never overwrite sources."""
from pathlib import Path
import fontforge

DRAFT = Path(__file__).resolve().parents[1] / 'draft'
FAMILY = 'Stamp 2930 Bezier'
VERSION = '1.200'


def make_master(style, draft=DRAFT, family=FAMILY):
    font = fontforge.open(str(draft / (style + '.ttf')))
    try:
        font.encoding = 'UnicodeFull'
        font.selection.all()
        font.addExtrema()
        font.round()
        font.selection.none()
        name = family.replace(' ', '') + '-' + style
        font.fontname = name
        font.familyname = family
        font.weight = style
        font.fullname = family + ' ' + style
        font.version = VERSION
        font.sfntRevision = float(VERSION)
        font.sfnt_names = tuple(('English (US)', k, v) for k, v in [
            ('Family', family + (' Light' if style == 'Light' else '')),
            ('SubFamily', 'Bold' if style == 'Bold' else 'Regular'),
            ('UniqueID', VERSION + ';' + name),
            ('Fullname', font.fullname),
            ('Version', 'Version ' + VERSION),
            ('PostScriptName', name),
            ('Preferred Family', family),
            ('Preferred Styles', style),
        ])
        font.comment = 'Stamp 2930 Bezier. Shared centerlines, quadratic TrueType contours.'
        errors = [(g.glyphname, g.validate(True)) for g in font.glyphs() if g.validate(True)]
        if errors:
            raise ValueError((style, errors))
        font.save(str(draft / (name + '.sfd')))
        print('Saved', name)
    finally:
        font.close()


if __name__ == '__main__':
    for weight in ('Light', 'Regular', 'Bold'):
        make_master(weight)
