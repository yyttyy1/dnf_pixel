"""Assemble the sword extension on the local J23/J25 snapshot; run the game rules offline."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
TEMP = P4.parents[1] / 'tmp'
WORK = TEMP / 'p4-prep-p23'
BASE = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
CANDIDATE = '5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d'
RUNTIME = 'Assets/Campaign/Runtime/'


def digest(data):
    return sha256(data).hexdigest()


def manifest(stage, expected):
    data = (TEMP / stage / 'candidate.sha256').read_bytes()
    if digest(data) != expected:
        raise ValueError('Unexpected snapshot: ' + stage)
    return {p: h for h, p in (s.split('  ', 1) for s in data.decode().splitlines())}


def stage(case):
    base = manifest('p4-j23', BASE)
    built = manifest('p4-j25', CANDIDATE)
    records = []
    for path, h in sorted(built.items()):
        if not (path in ('Tools/export-campaign.mjs', 'Assets/Data/Campaign.json') or
                path.startswith('Config/Campaign/') and path.endswith('.csv') or
                path.startswith((RUNTIME, 'Assets/Scripts/Characters/')) and path.endswith('.cs')):
            continue
        source = 'p4-j23' if base.get(path) == h else 'p4-j25'
        data = (TEMP / source / 'Project' / path).read_bytes()
        if digest(data) != h or not (case / path).resolve().is_relative_to(case):
            raise ValueError(path)
        records.append(f'{h}  {source}/Project/{path}\n')
        (case / path).parent.mkdir(exist_ok=True, parents=True)
        (case / path).write_bytes(data)
    for f in (P4/'next/G08/check.py', P4/'next/J25/Skills/Check.cs', P4.parent/'m4/solo-trial/TrialChecks.cs',
              P4.parent/'m4/trial-gate/TrialInputs.cs.in'):
        records.append(f'{digest(f.read_bytes())}  {f.relative_to(P4.parent).as_posix()}\n')
    (case / 'inputs.sha256').write_bytes(''.join(records).encode())


def apply_patch(case, patch):
    for args in (['--check'], [], ['-R', '--check']):
        subprocess.run(['git', 'apply', '--no-index', '--whitespace=error', *args, patch], cwd=case,
                       env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(case.parent)), check=True)


def configure(case):
    apply_patch(case, HERE / 'SwordForms.patch')
    for item in (HERE / 'Runtime').glob('*.cs*'):
        dest = case / RUNTIME / 'Combat' / item.name
        if dest.exists():
            raise ValueError('Duplicate file: ' + item.name)
        shutil.copyfile(item, dest)
    old = json.loads((case / 'Assets/Data/Campaign.json').read_bytes())
    for opts in ([], ['--verify'], ['--tables', '--verify']):
        subprocess.run(['node', 'Tools/export-campaign.mjs', *opts], cwd=case, check=True)
    new = json.loads((case / 'Assets/Data/Campaign.json').read_bytes())
    if len(new['skills']) != 10 or len(new['animations']) != len(old['animations']) + 6:
        raise ValueError('Expected 10 skills and 6 added clips')
    del new['skills'][8:]
    del new['animations'][-6:]
    for level in (15, 30):
        new['progression'][level - 1]['unlocks'].pop()
    if old != new:
        raise ValueError('Collateral config changes')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true', help='refresh isolated evidence in P23')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('Redirected workspace')
    case = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(case, flush=True)
    stage(case)
    configure(case)
    compile_and_run = runpy.run_path(str(P4 / 'next/G08/check.py'))['compile_and_run']
    for suite, label in ((HERE / 'Check.cs', 'sword'), (P4 / 'next/J25/Skills/Check.cs', 'summoner')):
        shutil.copyfile(suite, case / 'Check.cs')
        compile_and_run(case)
        shutil.copyfile(case / 'run.log', case / (label + '.txt'))
    apply_patch(case, HERE / 'SoloCore.patch')
    m4 = P4.parent / 'm4'
    source = (m4 / 'solo-trial/TrialChecks.cs').read_text('utf-8-sig')
    code = source[source.index('        static CombatCommand X()'):source.index('        static string Replay(')]
    pilot = (m4 / 'trial-gate/TrialInputs.cs.in').read_text('utf-8-sig').replace('// INPUTS', code)
    (case / 'Assets/TrialInputs.cs').write_text(pilot, encoding='utf8')
    shutil.copyfile(HERE / 'SoloCheck.cs', case / 'Check.cs')
    compile_and_run(case)
    shutil.copyfile(case / 'run.log', case / 'solo.txt')
    files = ['inputs.sha256', 'sword.txt', 'summoner.txt', 'ticks.csv', 'solo.txt']
    refs = [HERE / name for name in ('SwordForms.patch', 'SoloCore.patch', 'Check.cs', 'SoloCheck.cs', 'check.py')]
    refs += sorted((HERE / 'Runtime').glob('*.cs*'))
    records = ''.join(f'{digest(f.read_bytes())}  {f.relative_to(HERE).as_posix()}\n' for f in refs)
    records += ''.join(f'{digest((case/f).read_bytes())}  {f}\n' for f in files)
    (case / 'evidence.sha256').write_bytes(records.encode())
    for path in files + ['evidence.sha256']:
        if args.record:
            shutil.copyfile(case / path, HERE / path)
        elif (case / path).read_bytes() != (HERE / path).read_bytes():
            raise ValueError('Evidence drift: ' + path)
    print('PASS', digest(records.encode()))


if __name__ == '__main__':
    main()
