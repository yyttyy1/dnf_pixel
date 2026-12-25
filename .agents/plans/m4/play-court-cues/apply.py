"""Add only Adventure/CourtCues.cs to a private test tree or the M4 world join."""
from pathlib import Path
import argparse


HERE = Path(__file__).resolve().parent
TMP = HERE.parents[2] / 'tmp'
SELF = TMP / 'm4-play-court-cues'
JOIN = TMP / 'm4-play-world-join'


def install(scripts):
    folder = Path(scripts).absolute()
    base = folder.parents[2] if len(folder.parents) >= 3 else None
    if (base is None or folder != base / 'Project/Assets/Scripts' or '..' in folder.parts or
            not (base in (SELF, JOIN) or base.parent == SELF and base.name.startswith('run-'))):
        raise ValueError('Expected a private court test or world join Project/Assets/Scripts')
    parent = folder / 'Adventure'
    source = HERE / 'Adventure/CourtCues.cs'
    for item in (parent, parent / 'CombatSliceView.cs', folder / 'Combat/CourtEncounter.cs', source):
        if item.resolve(strict=True) != item or (item != parent and
                (not item.is_file() or item.stat().st_nlink != 1)):
            raise ValueError('Linked or unexpected input: ' + str(item))
    data = source.read_bytes()
    with (parent / source.name).open('xb') as output:
        output.write(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scripts', type=Path)
    install(parser.parse_args().scripts)
