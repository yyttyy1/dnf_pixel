"""Build and exercise the runtime candidate in an isolated copy only."""
import argparse
import difflib
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PATCH = HERE / 'skill-runtime.patch'
sys.dont_write_bytecode = True


def write_patch():
    parts = []
    for name in ('CombatActor', 'BattleSimulation'):
        rel = f'Assets/Scripts/Combat/{name}.cs'
        previous, changed = [(folder / rel).read_text(encoding='utf-8').splitlines(True)
                             for folder in (ROOT, HERE / 'edit')]
        parts.append(f'diff --git a/{rel} b/{rel}\n')
        parts.extend(difflib.unified_diff(previous, changed, f'a/{rel}', f'b/{rel}'))
    PATCH.write_bytes(''.join(parts).encode('utf-8'))


def apply_runtime(tree):
    prefix = tree.relative_to(ROOT).as_posix()
    subprocess.run(['git', 'apply', '--whitespace=error', '--directory=' + prefix, str(PATCH)],
                   check=True, cwd=ROOT)


def verify(tree):
    unlocks = runpy.run_path(str(HERE.parent / 'skill-unlock/verify.py'))
    unlocks['prepare'](tree)
    unlocks['apply_unlocks'](tree)
    apply_runtime(tree)
    subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, check=True)
    env = dict(os.environ, TEMP=str(tree), TMP=str(tree), TMPDIR=str(tree))
    subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run-tests.ps1'), '-Tree', str(tree)],
                   cwd=tree, env=env, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep', action='store_true', help='retain the private verification tree')
    parser.add_argument('--from-edit', action='store_true', help='refresh patch from local edit/ before testing')
    args = parser.parse_args()
    if args.from_edit:
        write_patch()
    sandbox = Path(tempfile.mkdtemp(prefix='run-', dir=HERE)).resolve()
    if sandbox.parent != HERE or not sandbox.name.startswith('run-'):
        raise ValueError(sandbox)
    try:
        verify(sandbox)
    finally:
        if args.keep:
            print('Isolated tree:', sandbox)
        else:
            shutil.rmtree(sandbox)
