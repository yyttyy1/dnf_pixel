"""Compile the loadout candidate against the actual level-cap + skill-unlock sandbox."""
import csv
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True


def apply_loadout(tree):
    prefix = tree.relative_to(ROOT).as_posix()
    subprocess.run(['git', 'apply', '--whitespace=error', '--directory=' + prefix,
                    str(HERE / 'skill-loadout.patch')], cwd=ROOT, check=True)
    shutil.copyfile(HERE / 'SkillLoadout.cs', tree / 'Assets/Scripts/Progression/SkillLoadout.cs')


def verify(tree):
    skills = runpy.run_path(str(M4 / 'skill-unlock/verify.py'))
    skills['prepare'](tree)
    skills['apply_unlocks'](tree)
    apply_loadout(tree)
    battle = '--battle' in sys.argv
    if battle:
        runpy.run_path(str(M4 / 'skill-runtime/verify.py'))['apply_runtime'](tree)
    subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, check=True)
    with (M4 / 'skill-drafts/SkillPlan.csv').open(encoding='utf-8-sig', newline='') as plan:
        rows = list(csv.DictReader(plan))
    (tree / 'plan.json').write_text(json.dumps(rows), encoding='utf-8')
    codec = 'Assets/Scripts/Input/InputSettingsCodec.cs'
    shutil.copyfile(ROOT / codec, tree / codec)
    env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree))
    subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run-tests.ps1'), '-Tree', str(tree)] +
                   (['-Battle'] if battle else []),
                   cwd=tree, env=env, check=True)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as directory:
        sandbox = Path(directory).resolve()
        if sandbox.parent != HERE or not sandbox.name.startswith('run-'):
            raise ValueError(sandbox)
        verify(sandbox)
