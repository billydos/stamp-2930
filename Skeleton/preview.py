"""Show the expanded TTF contours with the editable axis on top."""
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont


def preview(directory, weights, ch, axis, offsets):
    samples = []
    for style, r in weights.items():
        font = TTFont(directory / f'Stamp2930Bezier-{style}.ttf')
        key = font.getBestCmap()[ord(ch)]
        glyphs = font.getGlyphSet()
        pen = SVGPathPen(glyphs)
        glyphs[key].draw(pen)
        samples.append((style, r, pen.getCommands(), font['glyf'][key]))
    ymax = max(g.yMax for _, _, _, g in samples)
    ymin = min(g.yMin for _, _, _, g in samples)
    width = max(g.xMax - g.xMin for _, _, _, g in samples)
    scale = min(268 / (ymax - ymin), 244 / width, .44)
    baseline = 167 + (ymax + ymin) * scale / 2
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="398" viewBox="0 0 960 398">',
           f'<title>Stamp 2930 Bezier · U+{ord(ch):04X}</title>',
           '<rect width="960" height="398" fill="#faf9f4"/>',
           '<path d="M320 30V368 M640 30V368" stroke="#d6dbd6"/>']
    for i, (style, r, outline, glyph) in enumerate(samples):
        x = i * 320 + 160
        left = x - scale * (glyph.xMin + glyph.xMax) / 2
        svg.extend([
            f'<g transform="translate({left} {baseline}) scale({scale} {-scale})">',
            f'<path fill="#142832" d="{outline}"/>',
            f'<path transform="translate({offsets[style][ch]} {r}) scale(8)" d="{axis}" '
            f'fill="none" stroke="#ff594c" stroke-width="{2.4/(8*scale)}" '
            'stroke-linecap="round" stroke-linejoin="round"/>',
            '</g>',
            f'<text x="{x}" y="361" text-anchor="middle" fill="#145952" '
            f'font-family="Segoe UI, sans-serif" font-size="21" font-weight="600">{style} · {2*r}</text>'
        ])
    (directory / 'preview.svg').write_text('\n'.join(svg + ['</svg>']) + '\n', encoding='utf8')
