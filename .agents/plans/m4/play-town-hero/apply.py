"""Add the standalone town actor to a fresh, private Adventure scripts copy."""
import argparse
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[2] / 'tmp'
OWN = TMP / 'm4-play-town-hero'
JOIN = TMP / 'm4-play-world-join'


def install(scripts):
    path = Path(scripts).absolute()
    work = path.parent.parent.parent
    own = work == OWN or (work.parent == OWN and work.name.startswith('run-'))
    if (not own and work != JOIN) or path != work / 'Project/Assets/Scripts' or '..' in path.parts:
        raise ValueError('Expected a fresh hero or world-join copy at Project/Assets/Scripts')
    folder = path / 'Adventure'
    campaign = folder / 'Campaign.cs'
    if campaign.resolve(strict=True) != campaign or not campaign.is_file() or campaign.stat().st_nlink != 1:
        raise ValueError('Expected an unlinked Adventure copy')
    if 'namespace DnfPixel.Adventure' not in campaign.read_text(encoding='utf-8-sig'):
        raise ValueError('Missing M4 Adventure namespace')
    for parent in (work, work / 'Project'):
        if any(os.path.lexists(parent / item) for item in ('Player', 'Build', 'Builds', 'Library', 'Temp', '.git')):
            raise ValueError('Existing build or active project')
    target = folder / 'TownMotion.cs'
    if os.path.lexists(target) or os.path.lexists(target.with_suffix('.cs.meta')):
        raise ValueError('TownMotion already present')
    data = (HERE / target.name).read_bytes()
    with target.open('xb') as stream:
        stream.write(data)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scripts', type=Path)
    install(parser.parse_args().scripts)
