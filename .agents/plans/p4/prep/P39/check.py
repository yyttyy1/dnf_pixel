"""Read only pinned J26 and P38 files, then compile and replay the patched campaign separately."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import tempfile

from wire import HERE, TMP, RT, apply

CASES = {'p4-j26': 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e',
         'p4-prep-p38': '7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b'}
WORK = TMP / 'p4-prep-p39'
G08 = HERE.parents[1] / 'next/G08/check.py'


def digest(data):
    return sha256(data).hexdigest()


def stage(case, name, sources):
    src = TMP / name
    manifest = (src / 'candidate.sha256').read_bytes()
    if digest(manifest) != CASES[name]:
        raise ValueError('Unexpected snapshot: ' + name)
    sources[f'{name}/candidate.sha256'] = CASES[name]
    for line in manifest.decode('utf8').splitlines():
        fingerprint, rel = line.split('  ', 1)
        if rel != 'Assets/Data/Campaign.json' and not (
                rel.startswith((RT + '/', 'Assets/Scripts/Characters/')) and rel.endswith('.cs')):
            continue
        dst = case / rel
        data = (src / 'Project' / rel).read_bytes()
        if not dst.resolve().is_relative_to(case) or digest(data) != fingerprint:
            raise ValueError('Input drift: ' + rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        sources[f'{name}/Project/{rel}'] = fingerprint
    apply(case)
    try:
        apply(case)
    except ValueError:
        pass
    else:
        raise ValueError('Duplicate installation')
    shutil.copyfile(HERE / 'Check.cs', case / 'Check.cs')


def listing(files):
    return ''.join(f'{h}  {rel}\n' for rel, h in sorted(files.items())).encode('utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true', help='refresh P39 evidence')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('Redirected workspace')
    session = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(session, flush=True)
    sources = {'plans/p4/next/G08/check.py': digest(G08.read_bytes())}
    compile_and_run = runpy.run_path(str(G08))['compile_and_run']
    reports = {}
    for name in CASES:
        case = session / name
        stage(case, name, sources)
        print(name, 'runtime', len(list((case / 'Assets').rglob('*.cs'))), flush=True)
        compile_and_run(case)
        for key, rel in [('checks.txt', 'run.log'), ('replay.csv', 'replay.csv')]:
            result = (case / rel).read_bytes().replace(b'\r\n', b'\n')
            if reports.setdefault(key, result) != result:
                raise ValueError(f'J26/P38 mismatch: {key}')
    reports['inputs.sha256'] = listing(sources)
    evidence = {f.relative_to(HERE).as_posix(): digest(f.read_bytes()) for f in [
        HERE / 'Check.cs', HERE / 'check.py', HERE / 'wire.py', HERE / 'interface.md',
        *(HERE / 'Runtime').glob('*.cs*')]}
    evidence.update({name: digest(data) for name, data in reports.items()})
    reports['evidence.sha256'] = listing(evidence)
    for name, data in reports.items():
        (session / name).write_bytes(data)
        if args.record:
            (HERE / name).write_bytes(data)
        elif (HERE / name).read_bytes() != data:
            raise ValueError('Evidence drift: ' + name)
    print('P39 PASS', digest(reports['evidence.sha256']))


if __name__ == '__main__':
    main()
