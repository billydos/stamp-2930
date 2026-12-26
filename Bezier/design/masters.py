"""Run via FontForge after draw.py. Only write editable drafts, never overwrite sources."""
from pathlib import Path
import fontforge

DRAFT = Path(__file__).resolve().parents[1] / 'draft'
FAMILY = 'Stamp 2930 Bezier'
VERSION = '1.100'


def make_master(style):
    font = fontforge.open(str(DRAFT / (style + '.ttf')))
    try:
        font.encoding = 'UnicodeFull'
        font.selection.all()
        font.addExtrema()
        font.round()
        font.selection.none()
        name = 'Stamp2930Bezier-' + style
        font.fontname = name
        font.familyname = FAMILY
        font.fullname = FAMILY + ' ' + style
        font.version = VERSION
        font.sfntRevision = float(VERSION)
        legal = tuple(row for row in font.sfnt_names
                      if row[1] in ('Copyright', 'License', 'License URL'))
        font.os2_fstype = 0
        font.sfnt_names = legal + tuple(('English (US)', k, v) for k, v in [
            ('Family', FAMILY),
            ('SubFamily', 'Regular' if style == 'Logic' else 'Bold'),
            ('UniqueID', VERSION + ';' + name),
            ('Fullname', font.fullname),
            ('Version', 'Version ' + VERSION),
            ('PostScriptName', name),
            ('Preferred Family', FAMILY),
            ('Preferred Styles', style),
        ])
        font.comment = 'Stamp 2930 Bezier. Shared centerlines, quadratic TrueType contours.'
        errors = [(g.glyphname, g.validate(True)) for g in font.glyphs() if g.validate(True)]
        if errors:
            raise ValueError((style, errors))
        font.save(str(DRAFT / (name + '.sfd')))
        print('Saved', name)
    finally:
        font.close()


for weight in ('Logic', 'Memory'):
    make_master(weight)
