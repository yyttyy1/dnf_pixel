"""Add the C3 renderer to a fresh private M4 scripts tree. No shared wiring."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[2] / 'tmp'


def install(scripts):
    scripts = Path(scripts).absolute()
    if '..' in scripts.parts or not scripts.is_relative_to(TMP):
        raise ValueError('Expected private M4 Assets/Scripts')
    parts = scripts.relative_to(TMP).parts
    owners = ('m4-play-rift-cues', 'm4-play-world-join')
    if (len(parts) not in (4, 5) or parts[0] not in owners or
            (len(parts) == 5 and not parts[1].startswith('run-')) or
            parts[-3:] != ('Project', 'Assets', 'Scripts')):
        raise ValueError('Refusing source, build or unrelated copy')
    dest = scripts / 'Adventure' / 'RiftCues.cs'
    for folder in (dest.parent, scripts / 'Combat'):
        if not folder.is_dir() or folder.resolve(strict=True) != folder:
            raise ValueError('Expected an unlinked copy: ' + str(folder))
    for path in (dest.parent / 'CombatSliceView.cs', scripts / 'Combat' / 'RiftBattle.cs'):
        if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError('Expected a private source: ' + str(path))
    data = (HERE / 'RiftCues.cs').read_bytes()
    with dest.open('xb') as out:
        out.write(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scripts', type=Path)
    install(parser.parse_args().scripts)
