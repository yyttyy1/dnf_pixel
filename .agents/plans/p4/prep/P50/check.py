"""Build and exercise P50 with actual J26, P23, P39 and P48 sources. No Editor, player or profile."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
AGENTS = HERE.parents[3]
TMP = AGENTS / 'tmp'
WORK = TMP / 'p4-prep-p50'
BASE = TMP / 'p4-j26'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
RT = 'Assets/Campaign/Runtime/'
G08 = PREP.parent / 'next/G08/check.py'


def digest(data):
    return sha256(data).hexdigest()


def inputs(case):
    src = BASE / 'candidate.sha256'
    table = src.read_bytes()
    if digest(table) != PIN:
        raise ValueError('J26 manifest')
    evidence = [src, G08]
    for line in table.decode().splitlines():
        h, path = line.split('  ', 1)
        if not (path in ('Tools/export-campaign.mjs', 'Assets/Data/Campaign.json') or
                path.startswith('Config/Campaign/') and path.endswith('.csv') or
                path.startswith((RT, 'Assets/Scripts/Characters/')) and path.endswith('.cs')):
            continue
        source = BASE / 'Project' / path
        data = source.read_bytes()
        if digest(data) != h or not (case / path).resolve().is_relative_to(case):
            raise ValueError(path)
        evidence.append(source)
        (case / path).parent.mkdir(exist_ok=True, parents=True)
        (case / path).write_bytes(data)
    p23 = PREP / 'P23'
    manifest = (p23 / 'evidence.sha256').read_bytes()
    if digest(manifest) != '90e876de7e5d6a4c6e8d0837faf061dc9c76e30b07bd162abd3630e0df9d6c9c':
        raise ValueError('P23 manifest')
    for line in manifest.decode().splitlines():
        h, path = line.split('  ', 1)
        if path not in ('check.py', 'SwordForms.patch') and not path.startswith('Runtime/'):
            continue
        if digest((p23 / path).read_bytes()) != h:
            raise ValueError(path)
        evidence.append(p23 / path)
    p39 = PREP / 'P39'
    p48 = PREP / 'P48/Runtime'
    evidence += [p39 / 'wire.py', *sorted((p39 / 'Runtime').glob('*.cs*')),
                 p48 / 'MirrorFrame.cs', p48 / 'MirrorRun.cs']
    fingerprints = ''.join(f'{digest(f.read_bytes())}  {f.relative_to(AGENTS).as_posix()}\n' for f in evidence)
    (case / 'inputs.sha256').write_bytes(fingerprints.encode())
    runpy.run_path(str(p23 / 'check.py'))['configure'](case)
    runpy.run_path(str(p39 / 'wire.py'))['apply'](case)
    for name in ('MirrorFrame.cs', 'MirrorRun.cs'):
        shutil.copyfile(p48 / name, case / RT / 'Combat' / name)


def main():
    sys.stdout.reconfigure(encoding='utf8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true', help='refresh local P50 evidence')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('Redirected workspace')
    case = Path(tempfile.mkdtemp(dir=WORK))
    print(case, flush=True)
    inputs(case)
    apply = runpy.run_path(str(HERE / 'wire.py'))['apply']
    apply(case)
    try:
        apply(case)
    except ValueError as exc:
        if str(exc) != 'P50 collision':
            raise
    else:
        raise ValueError('duplicate installation')
    shutil.copyfile(HERE / 'Check.cs', case / 'Check.cs')
    runpy.run_path(str(G08))['compile_and_run'](case)
    files = ['inputs.sha256', 'results.csv', 'events.csv', 'origins.csv', 'review.txt']
    sources = [HERE / n for n in ('check.py', 'wire.py', 'Check.cs')] + sorted((HERE / 'Runtime').glob('*.cs*'))
    listing = ''.join(f'{digest(f.read_bytes())}  {f.relative_to(HERE).as_posix()}\n' for f in sources)
    listing += ''.join(f'{digest((case / f).read_bytes())}  {f}\n' for f in files)
    (case / 'evidence.sha256').write_bytes(listing.encode())
    for name in files + ['evidence.sha256']:
        if args.record:
            shutil.copyfile(case / name, HERE / name)
        elif (case / name).read_bytes() != (HERE / name).read_bytes():
            raise ValueError('evidence drift: ' + name)
    print('PASS', digest(listing.encode()))


if __name__ == '__main__':
    main()
