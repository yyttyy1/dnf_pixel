"""Exercise only a fresh, private copy of the real progression / combat sources."""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ROOT = HERE.parents[3]
spec = importlib.util.spec_from_file_location('level', M4 / 'level-cap/verify.py')
level = importlib.util.module_from_spec(spec)
spec.loader.exec_module(level)


def stage(tree):
    level.mirror(tree)
    for source in ('claim/ChapterClaims.cs', 'integration/LegacyBridge.cs'):
        shutil.copyfile(M4 / source, tree / 'Assets/Scripts/Progression' / Path(source).name)


def verify(tree, rooms):
    stage(tree)
    pref = tree.relative_to(ROOT).as_posix()
    cmd = ['git', 'apply', '--whitespace=error', '--directory=' + pref, str(HERE / 'settlement.patch')]
    subprocess.run(cmd + ['--check'], check=True, cwd=ROOT)
    subprocess.run(cmd, check=True, cwd=ROOT)
    if rooms:
        subprocess.run([sys.executable, '-B', str(M4 / 'c1-room/prepare.py'), str(tree)], check=True, cwd=ROOT)
    env = dict(os.environ, TEMP=str(tree), TMP=str(tree), TMPDIR=str(tree))
    subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, env=env, check=True)
    level.verify_table(tree)
    subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'Run-Tests.ps1'), '-Tree', str(tree)] +
                   (['-Rooms'] if rooms else []), cwd=tree, env=env, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--without-rooms', action='store_true', help='compile the adapter-independent patch and run M2/M3/levels only')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE, prefix='run-') as directory:
        verify(Path(directory), not args.without_rooms)
