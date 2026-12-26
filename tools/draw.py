"""Create complete TrueType drafts without using any prebuilt font."""
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from bezier import curved
from segments import polygonal

FAMILIES = {'Segments': ('Stamp 2930', polygonal), 'Bezier': ('Stamp 2930 Bezier', curved)}


def advance(ch, width, spec, factor):
    if ch.isspace():
        return width
    # Retain the single-unit rounding differences of the original metrics.
    adjust = int(ch in spec.get('wider', '')) - int(ch in spec.get('narrower', ''))
    return width + round((spec['stroke'] - 94) * factor) + adjust


def draw(out, data, family, style, settings, options):
    title, expand = FAMILIES[family]
    spec = settings['styles'][style]
    r = spec['stroke'] / 2
    names, links = data['names'], data['links']
    glyphs, metrics, offsets = {}, {}, {}
    cmap = {ord(ch): key for ch, key in names.items() if ch != '.notdef'}
    for ch, key in names.items():
        factor = settings['optical'].get(ch, 1)
        width = advance(ch, data['widths'][ch], spec, factor)
        if ch in links and ch not in links.values():
            # Keep composite aliases. Intermediate reference targets (e.g. О)
            # are flattened to avoid nested TrueType components.
            continue
        if ch.isspace():
            glyphs[key], metrics[key] = TTGlyphPen(None).glyph(), (width, 0)
            continue
        axis = data['paths'].get(ch)
        if not axis:
            raise ValueError(f'Missing centerline for {key}')
        glyph, offsets[ch] = expand(axis, r, width, factor, **options)
        glyph.recalcBounds(None)
        glyphs[key], metrics[key] = glyph, (width, glyph.xMin)
    for ch, base in links.items():
        key = names[ch]
        if key in glyphs:
            continue
        pen = TTGlyphPen(glyphs)
        pen.addComponent(names[base], (1, 0, 0, 1, 0, 0))
        glyphs[key] = pen.glyph()
        metrics[key] = metrics[names[base]]
        if base in offsets:
            offsets[ch] = offsets[base]

    font = FontBuilder(1000, isTTF=True)
    font.setupGlyphOrder(['.notdef'] + [cmap[u] for u in sorted(cmap)])
    font.setupCharacterMap(cmap)
    font.setupGlyf(glyphs)
    font.setupHorizontalMetrics(metrics)
    font.setupHorizontalHeader(ascent=970, descent=-240, lineGap=0)
    version = data['version']
    stem = title.replace(' ', '') + '-' + style
    bold = style == 'Bold'
    font.setupNameTable({
        0: data['legal']['Copyright'],
        13: data['legal']['License'],
        14: data['legal']['License URL'],
        'familyName': title + (' Light' if style == 'Light' else ''),
        'styleName': 'Bold' if bold else 'Regular',
        'typographicFamily': title, 'typographicSubfamily': style,
        'fullName': title + ' ' + style, 'psName': stem,
        'uniqueFontIdentifier': version + ';' + stem, 'version': 'Version ' + version,
    })
    font.font['head'].macStyle = int(bold)
    font.font['head'].fontRevision = float(version)
    font.setupOS2(sTypoAscender=970, sTypoDescender=-240, sTypoLineGap=0,
                  usWinAscent=970, usWinDescent=240, usWeightClass=spec['weight'],
                  fsSelection=32 if bold else 64, fsType=0, usBreakChar=32,
                  sxHeight=448+spec['stroke'], sCapHeight=640+spec['stroke'],
                  ulCodePageRange1=13, ulCodePageRange2=0, achVendID='NONE',
                  ySubscriptXSize=650, ySubscriptYSize=650, ySubscriptYOffset=140,
                  ySuperscriptXSize=650, ySuperscriptYSize=650, ySuperscriptYOffset=350,
                  yStrikeoutPosition=320, yStrikeoutSize=64)
    font.setupPost(underlinePosition=-130, underlineThickness=64)
    font.setupMaxp()
    font.save(out/(stem + '.ttf'))
    return offsets
