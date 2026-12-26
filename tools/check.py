"""Check both families of exported TrueType fonts with fontTools and Pillow."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.sfnt import calcChecksum
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
alphabet = 'АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯABCDEFGHIJKLMNOPQRSTUVWXYZΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ'
required = set(alphabet + alphabet.lower() + 'ςσ') | set(map(chr, range(32,127)))
required.update(' «°±µ·»×÷‐‑–—‘’“”„…№Ω←→∆−√∞≈≠≤≥')


def kerning(font):
    pairs = {}
    for lookup in font['GPOS'].table.LookupList.Lookup:
        if lookup.LookupType != 2:
            continue
        for table in lookup.SubTable:
            for left, group in zip(table.Coverage.glyphs, table.PairSet):
                for record in group.PairValueRecord:
                    pairs[left, record.SecondGlyph] = record.Value1.XAdvance
    return pairs


def check(path, curved, style):
    assert calcChecksum(path.read_bytes()) == 0xb1b0afba
    font = TTFont(path, checkChecksums=2)
    font.ensureDecompiled()
    cmap = font.getBestCmap()
    coverage = set(map(chr,cmap))
    assert len(cmap) == 241 and required <= coverage, required - coverage
    assert font['name'].getDebugName(17) == style
    assert font['OS/2'].usWeightClass == {'Light': 300, 'Regular': 400, 'Bold': 700}[style]
    assert font['OS/2'].fsSelection == (32 if style == 'Bold' else 64)
    assert font['head'].macStyle == int(style == 'Bold')
    family = font['name'].getDebugName(16)
    assert font['name'].getDebugName(1) == family + (' Light' if style == 'Light' else '')
    assert font['name'].getDebugName(2) == ('Bold' if style == 'Bold' else 'Regular')
    assert font['name'].getDebugName(6) == path.stem
    assert font['OS/2'].usWinAscent >= font['head'].yMax
    assert font['OS/2'].usWinDescent >= -font['head'].yMin
    assert font['OS/2'].ulCodePageRange1 & 13 == 13
    shapes = {}
    for u, key in cmap.items():
        glyph = font['glyf'][key]
        coords, ends, flags = glyph.getCoordinates(font['glyf'])
        if not chr(u).isspace():
            assert ends and coords, (path, key)
            assert any(not (f & 1) for f in flags) == curved, (path, key)
        shapes[u] = (font['hmtx'][key][0], len(ends))
    for px in (16,72,160):
        face = ImageFont.truetype(str(path), px)
        for ch in coverage:
            if not ch.isspace():
                assert face.getmask(ch).getbbox(), (path, px, ch)
    pairs = kerning(font)
    assert len(pairs) == 86
    print(path.name, len(cmap), 'characters,', len(pairs), 'kerning pairs')
    return font, shapes, pairs


ids = set()
families = set()
for style in ('Light', 'Regular', 'Bold'):
    straight, a, kern_a = check(ROOT/'Segments'/'fonts'/f'Stamp2930-{style}.ttf', False, style)
    rounded, b, kern_b = check(ROOT/'Bezier'/'fonts'/f'Stamp2930Bezier-{style}.ttf', True, style)
    assert a == b, 'Coverage, advances or number of contours differ'
    assert kern_a == kern_b, 'Kerning differs'
    for font in (straight, rounded):
        ids.add(font['name'].getDebugName(3))
        families.add(font['name'].getDebugName(16))
assert len(families) == 2 and len(ids) == 6 and None not in ids
print('OK')
