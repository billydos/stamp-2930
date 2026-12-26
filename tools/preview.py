"""Show both TTF families with the original centerline on top."""
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from draw import FAMILIES


def preview(directory, settings, ch, axis, offsets):
    samples = []
    for row, (family, (title, _)) in enumerate(FAMILIES.items()):
        for col, (style, spec) in enumerate(settings['styles'].items()):
            stem = title.replace(' ', '') + '-' + style
            font = TTFont(directory/'fonts'/family/(stem + '.ttf'))
            key = font.getBestCmap()[ord(ch)]
            glyphs = font.getGlyphSet()
            pen = SVGPathPen(glyphs)
            glyphs[key].draw(pen)
            samples.append((row, col, family, style, spec['stroke'], pen.getCommands(), font['glyf'][key]))
    ymax = max(g.yMax for *_, g in samples)
    ymin = min(g.yMin for *_, g in samples)
    width = max(g.xMax - g.xMin for *_, g in samples)
    scale = min(228 / (ymax - ymin), 244 / width, .44)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="680" viewBox="0 0 960 680">',
           f'<title>Stamp 2930 · U+{ord(ch):04X}</title>',
           '<rect width="960" height="680" fill="#faf9f4"/>',
           '<path d="M320 30V650 M640 30V650 M30 340H930" stroke="#d6dbd6"/>']
    for row, col, family, style, stroke, outline, glyph in samples:
        x = col * 320 + 160
        left = x - scale * (glyph.xMin + glyph.xMax) / 2
        baseline = row * 340 + 144 + (ymax + ymin) * scale / 2
        dx = offsets[family][style][ch]
        svg.extend([
            f'<g transform="translate({left} {baseline}) scale({scale} {-scale})">',
            f'<path fill="#142832" d="{outline}"/>',
            f'<path transform="translate({dx} {stroke/2}) scale(8)" d="{axis}" '
            f'fill="none" stroke="#ff594c" stroke-width="{2.4/(8*scale)}" '
            'stroke-linecap="round" stroke-linejoin="round"/>',
            '</g>',
            f'<text x="{x}" y="{row*340+307}" text-anchor="middle" fill="#145952" '
            f'font-family="Segoe UI, sans-serif" font-size="18" font-weight="600">'
            f'{family}  ·  {style}  /  {stroke}</text>'
        ])
    (directory/'specimens'/'Skeleton.svg').write_text('\n'.join(svg + ['</svg>']) + '\n', encoding='utf8')
