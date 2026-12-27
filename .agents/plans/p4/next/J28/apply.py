"""Stage the fixed-roster overlay once. J30 may install the resulting J28 sources in its own copy."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
PREP = HERE.parents[1] / 'prep'
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-j28'
BASE = TMP / 'p4-j26'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
RT = Path('Assets/Campaign/Runtime')
DEST = RT / 'Features/j28'
DATA = Path('Assets/Data/Campaign.json')
LAN = RT / 'Features/lan/LanPeer.cs'
TABLES = RT / 'Adventure/CampaignTables.cs'
SEAT = PREP / 'P19/SeatCheck'
E2 = '147e1a0a61b54e2feac945dec2a386ededf57045bce6592941d5d3cc9edf5438'


def require(ok, message):
    if not ok:
        raise RuntimeError(str(message))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def manifest(path, fingerprint):
    require(digest(path) == fingerprint, path)
    rows = path.read_text(encoding='utf8').splitlines()
    result = {n: h for h, n in (row.split('  ', 1) for row in rows)}
    require(len(rows) == len(result), 'duplicate inputs')
    return result


def fresh():
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, WORK)
    return Path(tempfile.mkdtemp(prefix='run-', dir=WORK))


def copy(src, dst, expected):
    data = src.read_bytes()
    require(sha256(data).hexdigest() == expected, src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open('xb') as output:
        output.write(data)


def patch(folder, file):
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK), TMP=str(folder), TEMP=str(folder))
    for flags in [('--check',), (), ('--reverse', '--check')]:
        subprocess.run(['git', 'apply', '--no-index', *flags, file], cwd=folder, env=env, check=True, timeout=20)


def overlay(folder):
    require(folder.resolve() == folder and folder.is_relative_to(WORK), folder)
    before = manifest(PREP/'P19/evidence/inputs.sha256', 'd5d668cbfa89bd2c78fa024047b5d911e4be772e6927d5b12875fade867d02c9')
    after = manifest(SEAT/'evidence/inputs.sha256', E2)
    names = [n for n in before if n.startswith('P1') and n != 'P19/Checks/Driver.cs']
    for name in names:
        copy(PREP/name, folder/name, before[name])
    copy(SEAT/'Seats.patch', folder/'Seats.patch', after['patches/Seats.patch'])
    patch(folder, folder/'Seats.patch')
    for name in names:
        require(digest(folder/name) == after[name], name)
    print('PASS fixed seats E2:', len(names), 'sources; Seats.patch forward/reverse; no Driver.patch', flush=True)


def meta(path, folder):
    guid = uuid.uuid5(uuid.NAMESPACE_URL, 'DnfPixel/J28/' + path).hex
    extra = ('folderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n' if folder else
             'MonoImporter:\n  externalObjects: {}\n  serializedVersion: 2\n  defaultReferences: []\n'
             '  executionOrder: 0\n  icon: {instanceID: 0}\n')
    return (f'fileFormatVersion: 2\nguid: {guid}\n' + extra +
            '  userData: \n  assetBundleName: \n  assetBundleVariant: \n').encode('utf8')


def install(project, seats, with_session=True):
    """Add to a NEW private project only. `seats` is a P13..19 tree with Seats.patch already applied."""
    project = Path(project).resolve(strict=True)
    require(project.is_relative_to(TMP) and not project.is_relative_to(BASE) and project.name == 'Project', project)
    candidate = manifest(BASE/'candidate.sha256', PIN)
    for rel in (LAN, DATA, TABLES, RT/'Input/InputRouter.cs', RT/'Adventure/SummonControls.cs'):
        require(digest(project/rel) == candidate[rel.as_posix()], rel)
    post = manifest(SEAT/'evidence/inputs.sha256', E2)
    sources = []
    for name in ('ExpeditionLink.cs', 'ExpeditionWire.cs'):
        rel = 'P14/Runtime/' + name
        require(digest(seats/rel) == post[rel], rel)
        sources.append(seats/rel)
    sources.append(HERE/'Runtime/ExpeditionControls.cs')
    if with_session:
        sources.append(HERE/'Adapters/ExpeditionSeat.cs')
    target = project/DEST
    require(not target.exists() and not target.with_suffix('.meta').exists(), 'J28 already installed')
    for src in sources:
        require(not list((project/RT).rglob(src.name)), 'duplicate runtime: ' + src.name)
    data = {Path(str(DEST)+'.meta'): meta(DEST.as_posix(), True)}
    for src in sources:
        data[DEST/src.name] = src.read_bytes()
        data[DEST/(src.name+'.meta')] = meta((DEST/src.name).as_posix(), False)
    target.mkdir()
    for name, blob in data.items():
        with (project/name).open('xb') as stream:
            stream.write(blob)
    return sorted(data)


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path)
    cli.add_argument('--seats', type=Path, help='already patched P13..P19 staged tree; never patch twice')
    cli.add_argument('--standalone', action='store_true', help='omit the adapter until P19 is present')
    args = cli.parse_args()
    seats = args.seats or fresh()
    if not args.seats:
        overlay(seats)
    print('J28 additions', len(install(args.project, seats, not args.standalone)))
