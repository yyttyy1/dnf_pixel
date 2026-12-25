"""Verify the candidate-only, end-to-end skill path against pinned inputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ROOT = HERE.parents[3]
DATA = M4 / 'data-bridge/candidate'
RUNTIME = Path('Assets/Data/CombatConfig.json')
GROWTH = Path('Config/CharacterProgression.csv')
LOCK = HERE / 'inputs.sha256.json'
PATCHES = [M4 / name / (name + '.patch') for name in
           ('level-cap', 'skill-unlock', 'skill-loadout', 'skill-runtime')] + [HERE / 'entry.patch']
LOADOUT = M4 / 'skill-loadout/SkillLoadout.cs'


def inputs():
    sources = list(PATCHES) + [LOADOUT, HERE / 'verify.py', HERE / 'run.ps1', HERE / 'CombinedTests.cs']
    for module in ('Combat', 'Progression', 'World'):
        sources.extend((ROOT / 'Assets/Scripts' / module).glob('*.cs'))
    for name in ('InputActionCatalog', 'ActionInputBuffer', 'InputKey'):
        sources.append(ROOT / 'Assets/Scripts/Input' / (name + '.cs'))
    for pattern in ('Config/*.csv', 'Planning/*.csv', 'Tools/*.mjs', RUNTIME.as_posix()):
        sources.extend(DATA.glob(pattern))
    # One in-memory snapshot: the hashes, compiler and exporter see the same bytes.
    return {p: p.read_bytes() for p in sources}


def run(snapshot, tree):
    env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree),
               GIT_CEILING_DIRECTORIES=str(HERE))
    for src, data in snapshot.items():
        if src.is_relative_to(DATA):
            if src == DATA / RUNTIME:
                continue  # Always regenerate the runtime JSON from the real candidate tables.
            dest = tree / src.relative_to(DATA)
        elif src.is_relative_to(ROOT / 'Assets'):
            dest = tree / src.relative_to(ROOT)
        elif src == LOADOUT:
            dest = tree / 'Assets/Scripts/Progression/SkillLoadout.cs'
        elif src.parent == HERE and src.suffix in ('.cs', '.ps1'):
            dest = tree / src.name
        else:
            continue
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(data.replace(b'\r\n', b'\n') if src.suffix == '.cs' else data)
    for patch in PATCHES:
        # Standalone patch utility, no parent repository/index. Never apply the CSV or exporter hunks.
        subprocess.run(['git', 'apply', '--whitespace=error', '--include=Assets/Scripts/**', '-'],
                       cwd=tree, env=env, input=snapshot[patch].replace(b'\r\n', b'\n'), check=True)
    subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, env=env, check=True)
    for output in (GROWTH, RUNTIME):
        if (tree / output).read_bytes() != snapshot[DATA / output]:
            raise RuntimeError(f'{output} differs from the data bridge candidate')
    print('PASS unchanged CharacterProgression.csv + byte-identical CombatConfig.json', flush=True)
    subprocess.run(['pwsh', '-NoProfile', '-File', 'run.ps1'], cwd=tree, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lock', action='store_true', help='After reviewing upstream changes, pin only a passing run')
    args = parser.parse_args()
    snapshot = inputs()
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(data).hexdigest() for p, data in snapshot.items()}
    if not args.lock:
        expected = json.loads(LOCK.read_text(encoding='utf-8'))
        changes = [k for k in sorted(expected.keys() | hashes.keys()) if expected.get(k) != hashes.get(k)]
        if changes:
            raise SystemExit('Input drift; review before repinning:\n' + '\n'.join(changes))
    with tempfile.TemporaryDirectory(dir=HERE, prefix='run-') as temporary:
        tree = Path(temporary).resolve()
        if tree.parent != HERE or not tree.name.startswith('run-'):
            raise RuntimeError(tree)
        run(snapshot, tree)
    if args.lock:
        LOCK.write_bytes((json.dumps(hashes, sort_keys=True, indent=2) + '\n').encode('utf-8'))
    print(f'PASS {len(hashes)} inputs; lock SHA256 {hashlib.sha256(LOCK.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    main()
