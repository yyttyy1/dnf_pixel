"""Install MineCues once in a new, isolated Assets/Scripts tree. No shared hooks."""
from pathlib import Path
import argparse


HERE = Path(__file__).resolve().parent
TMP = HERE.parents[2] / 'tmp'
PRIVATE = TMP / 'm4-play-mine-cues'
JOIN = TMP / 'm4-play-world-join' / 'Project' / 'Assets' / 'Scripts'


def install(scripts):
    scripts = Path(scripts).absolute()
    rel = scripts.relative_to(PRIVATE).parts if scripts.is_relative_to(PRIVATE) else ()
    local = len(rel) == 4 and rel[0].startswith('run-') and rel[1:] == ('Project', 'Assets', 'Scripts')
    if not (local or scripts == JOIN) or scripts.resolve(strict=True) != scripts:
        raise ValueError('Use a private mine test or the designated new world join copy only')
    folder = scripts / 'Adventure'
    if folder.resolve(strict=True) != folder or not folder.is_dir():
        raise ValueError('Expected a local Adventure directory')
    for src in [folder / 'CombatSliceView.cs', scripts / 'Combat' / 'MineEncounter.cs']:
        if src.resolve(strict=True) != src or not src.is_file() or src.stat().st_nlink != 1:
            raise ValueError('Missing or linked dependency: ' + str(src))
    target = folder / 'MineCues.cs'
    if (folder / 'MineCues.cs.meta').exists():
        raise ValueError('Existing MineCues metadata; expected a new copy')
    data = (HERE / 'Adventure' / target.name).read_bytes()
    with target.open('xb') as out:
        out.write(data)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('scripts', type=Path)
    install(cli.parse_args().scripts)
