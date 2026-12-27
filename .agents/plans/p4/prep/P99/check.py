"""Verify J30 and P39, compile the patched campaign in isolation, then replay the orders."""
import argparse
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import tempfile

from wire import HERE, TMP, RT, apply

P39 = HERE.parent / 'P39'
G08 = HERE.parents[1] / 'next/G08/check.py'
WORK = TMP / 'p4-prep-p99'
BASE = TMP / 'p4-j30'
INPUTS = {}


def digest(data):
    return sha256(data).hexdigest()


def read(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f'Input mismatch: {path}')
    INPUTS[path.relative_to(TMP.parent).as_posix()] = expected
    return data


def manifest(path, expected):
    for row in read(path, expected).decode().splitlines():
        sha, name = row.split('  ', 1)
        yield sha, name


def stage(project):
    read(G08, 'bf4524d1216823e1a69eee7a435a6bc9e26fc7485ad9452a8e575fdd581b5297')
    for sha, rel in manifest(P39 / 'evidence.sha256', '4ed06b739aaf987de6421cf519aa1f792d50177a147a04ab23f7c01cc1cb4ba5'):
        read(P39 / rel, sha)
    for sha, rel in manifest(BASE / 'candidate.sha256', 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'):
        if rel == 'Assets/Data/Campaign.json' or rel.endswith('.cs') and rel.startswith((RT.as_posix() + '/', 'Assets/Scripts/Characters/')):
            path = project / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(read(BASE / 'Project' / rel, sha))
    run_path(str(P39 / 'wire.py'))['apply'](project)


def expect_refusal(project):
    combat = project / RT / 'Combat'
    def snapshot():
        return {p.name:digest(p.read_bytes()) for p in combat.glob('*.cs*')}
    before = snapshot()
    try:
        apply(project)
    except ValueError:
        if before == snapshot():
            return
    raise ValueError('Expected refusal before any write')


def listing(values):
    return ''.join(f'{sha}  {path}\n' for path, sha in sorted(values.items())).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('Redirected workspace')
    session = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    project = session / 'Project'
    print(session, flush=True)
    stage(project)
    core = project / RT / 'Combat/BattleSimulation.cs'
    good = core.read_bytes()
    core.write_bytes(good.replace(b'Summon?.orders.CancelArc();', b'/* stale */'))
    expect_refusal(project)
    core.write_bytes(good)
    edits = apply(project)
    expect_refusal(project)
    compile_run = run_path(str(G08))['compile_and_run']
    def result(rel):
        return (project / rel).read_bytes().replace(b'\r\n', b'\n')
    (project / 'Check.cs').write_bytes((P39 / 'Check.cs').read_bytes())
    compile_run(project)
    for old, new in [('checks.txt','run.log'), ('replay.csv','replay.csv')]:
        if (P39 / old).read_bytes().replace(b'\r\n', b'\n') != result(new):
            raise ValueError('Original P39 regression: ' + old)
    (project / 'Check.cs').write_bytes((HERE / 'Check.cs').read_bytes())
    compile_run(project)
    outputs = {'checks.txt':result('run.log'), 'variants.csv':result('variants.csv'), 'inputs.sha256':listing(INPUTS),
               'changes.sha256':listing({p.relative_to(project).as_posix():digest(p.read_bytes()) for p in edits})}
    fingerprints = {p.relative_to(HERE).as_posix(): digest(p.read_bytes()) for p in
                    [HERE / 'Check.cs', HERE / 'wire.py', HERE / 'check.py', *(HERE / 'Runtime').glob('*.cs*')]}
    fingerprints.update({key:digest(data) for key, data in outputs.items()})
    outputs['evidence.sha256'] = listing(fingerprints)
    for name, data in outputs.items():
        (session / name).write_bytes(data)
        if args.record:
            (HERE / name).write_bytes(data)
        elif (HERE / name).read_bytes() != data:
            raise ValueError('Result drift: ' + name)
    print('P99 PASS', digest(outputs['evidence.sha256']))


if __name__ == '__main__':
    main()
