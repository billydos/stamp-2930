"""Build three Bezier previews from the editable FontForge centerlines."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'Bezier' / 'design'))
from draw import draw
from preview import preview

WEIGHTS = {'Light': 35, 'Regular': 47, 'Bold': 59}


def build(executable, source, output, char='6'):
    def run(*args):
        env = os.environ.copy()
        for key in ('PYTHONHOME', 'PYTHONPATH'):
            env.pop(key, None)  # FontForge has its own Python interpreter.
        subprocess.run([executable, '-lang=py', '-script', HERE/'bridge.py', *args],
                       env=env, check=True)

    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        work = Path(tmp)
        data = work / 'axes.json'
        run('export', source, data)
        paths, links = json.loads(data.read_text(encoding='utf8'))
        template = TTFont(HERE.parent/'Segments/fonts/Stamp2930-Regular.ttf')
        axes = {}
        by_name = {k: chr(u) for u, k in template.getBestCmap().items()}
        for u, key in template.getBestCmap().items():
            glyph = template['glyf'][key]
            if glyph.numberOfContours > 0:
                if chr(u) not in paths:
                    raise ValueError(f'Missing centerline for U+{u:04X}')
                axes[chr(u)] = paths[chr(u)]
            elif glyph.isComposite():
                base = glyph.components[0].glyphName
                if links.get(chr(u)) != by_name[base]:
                    raise ValueError(f'Keep U+{u:04X} linked to {by_name[base]}')
        if char in links and char not in axes:
            char = links[char]
        if char not in axes:
            raise ValueError('Choose a single visible character in the font')
        offsets = {style: draw(style, r, axes=axes, out=work) for style, r in WEIGHTS.items()}
        run('generate', work)
        preview(work, WEIGHTS, char, axes[char], offsets)
        output.mkdir(exist_ok=True)
        shutil.copyfile(work/'preview.svg', output/'preview.svg')
        for style in WEIGHTS:
            for ext in ('sfd', 'ttf'):
                name = f'Stamp2930Bezier-{style}.{ext}'
                shutil.copyfile(work/name, output/name)
        print(f'Built {len(axes)} axes in {len(WEIGHTS)} weights: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fontforge', default='fontforge', help='Path to the FontForge executable')
    parser.add_argument('--preview', default='6', help='Character for the SVG proof')
    args = parser.parse_args()
    if os.name == 'nt' and args.fontforge == 'fontforge' and not shutil.which('fontforge'):
        installed = Path(os.environ['ProgramFiles']) / 'FontForgeBuilds/bin/fontforge.exe'
        if installed.exists():
            args.fontforge = str(installed)
    build(args.fontforge, HERE / 'Skeleton.sfd', HERE / 'output', args.preview)
