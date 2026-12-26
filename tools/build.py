"""Build the two families from Skeleton.sfd in a clean staging directory."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from draw import FAMILIES, draw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def fontforge(executable, *args):
    if os.name == 'nt' and executable == 'fontforge' and not shutil.which(executable):
        installed = Path(os.environ['ProgramFiles']) / 'FontForgeBuilds/bin/fontforge.exe'
        if installed.exists():
            executable = str(installed)
    env = os.environ.copy()
    for key in ('PYTHONHOME', 'PYTHONPATH'):
        env.pop(key, None)  # FontForge has its own Python interpreter.
    subprocess.run([executable, '-lang=py', '-script', HERE/'bridge.py', *args],
                   env=env, check=True)


def read_config(name):
    return json.loads((ROOT/'config'/(name + '.json')).read_text(encoding='utf8'))


def build(work, executable):
    source = ROOT/'sources/Skeleton.sfd'
    fontforge(executable, 'export', source, work/'axes.json')
    data = json.loads((work/'axes.json').read_text(encoding='utf8'))
    settings = read_config('weights')
    (work/'draft').mkdir()
    offsets = {}
    for family in FAMILIES:
        options = read_config(family.lower())
        offsets[family] = {}
        for style in settings['styles']:
            offsets[family][style] = draw(work/'draft', data, family, style, settings, options)
    fontforge(executable, 'generate', work)
    return data, settings, offsets


def normalize(fonts):
    # Avoid changing the release files just because of the time of a rebuild.
    from fontTools.ttLib import TTFont
    source = (ROOT/'sources/Skeleton.sfd').read_text(encoding='utf8')
    stamps = {}
    for line in source.splitlines():
        if line.startswith(('CreationTime:', 'ModificationTime:')):
            key, value = line.split()
            stamps[key] = int(value) + 2082844800  # Unix to OpenType epoch
    for path in fonts.glob('*/*.ttf'):
        font = TTFont(path, recalcTimestamp=False)
        font['head'].created = stamps['CreationTime:']
        font['head'].modified = stamps['ModificationTime:']
        if 'FFTM' in font:
            del font['FFTM']
        font.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fontforge', default='fontforge', help='FontForge executable')
    parser.add_argument('--preview', default='6', help='Character for the SVG proof')
    parser.add_argument('--fonts-only', action='store_true', help='Skip PDF, PNG and SVG proofs')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Run without -O so validation is enabled')
    from check import check_all
    from verify import verify
    from preview import preview
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        data, settings, offsets = build(work, args.fontforge)
        normalize(work/'fonts')
        check_all(work/'fonts', data['kern'])
        verify(work/'fonts', data, settings)
        if not args.fonts_only:
            (work/'specimens').mkdir()
            ch = args.preview
            if len(ch) != 1 or ch not in data['paths']:
                raise ValueError('Choose a single visible character in the font')
            preview(work, settings, ch, data['paths'][ch], offsets)
            for family in FAMILIES:
                subprocess.run([sys.executable, HERE/'specimen.py', work, family, data['version']],
                               check=True)
            subprocess.run([sys.executable, HERE/'compare.py', work], check=True)

        # Only publish after every font and requested proof has passed.
        for folder in ('fonts', 'specimens'):
            for path in (work/folder).rglob('*'):
                if path.is_file():
                    target = ROOT/path.relative_to(work)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if not target.exists() or path.read_bytes() != target.read_bytes():
                        shutil.copyfile(path, target)
        print('Built Stamp 2930', data['version'])


if __name__ == '__main__':
    main()
