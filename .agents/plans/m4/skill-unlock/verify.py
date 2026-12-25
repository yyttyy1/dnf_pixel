"""Layer the unlock patch onto level-cap and the four skill drafts, only inside this package."""
import argparse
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
PATCH = HERE / 'skill-unlock.patch'
sys.dont_write_bytecode = True


def prepare(tree):
    cap = runpy.run_path(str(M4 / 'level-cap/verify.py'))
    skills = runpy.run_path(str(M4 / 'skill-drafts/verify.py'))
    cap['mirror'](tree)
    base, draft = skills['load']()
    skills['validate'](base, draft)
    for table in skills['TABLES']:
        with (tree / 'Config' / (table + '.csv')).open('w', encoding='utf-8', newline='') as out:
            writer = csv.DictWriter(out, base[table][0].keys(), lineterminator='\n')
            writer.writeheader()
            writer.writerows(base[table] + draft[table])
    shutil.copyfile(ROOT / 'Tools/Tests/CombatCoreTests.cs', tree / 'Tools/Tests/CombatCoreTests.cs')
    return draft


def apply_unlocks(tree):
    prefix = tree.relative_to(ROOT).as_posix()
    subprocess.run(['git', 'apply', '--whitespace=error', '--directory=' + prefix, str(PATCH)],
                   check=True, cwd=ROOT)


def verify(tree, draft):
    apply_unlocks(tree)
    subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, check=True)
    config = json.loads((tree / 'Assets/Data/CombatConfig.json').read_text(encoding='utf-8'))
    assert len(config['progression']) == 90 and len(config['skills']) == 8
    for row, source in zip(config['progression'], draft['Levels']):
        expected = [v for v in source['Unlocks'].split('|') if v and
                    (row['level'] < 10 or v.startswith('skill.'))]
        if row['unlocks'] != expected:
            raise ValueError(f"Lv.{row['level']} unlocks differ: {row['unlocks']} != {expected}")
    candidate = M4 / 'data-bridge/candidate/Config/CharacterProgression.csv'
    if candidate.exists():
        with candidate.open(encoding='utf-8-sig', newline='') as data:
            unified = [(int(r['Level']), v) for r in csv.DictReader(data)
                       for v in r['Unlocks'].split('|') if v.startswith('skill.')]
        actual = [(r['level'], v) for r in config['progression'] for v in r['unlocks'] if v.startswith('skill.')]
        if unified != actual:
            raise ValueError('data-bridge candidate changed skill unlocks')
        print('PASS data-bridge skill tokens/levels', flush=True)
    nodes = M4 / 'regions/nodes.csv'
    with nodes.open(encoding='utf-8-sig', newline='') as data:
        assert [n['NodeId'] for n in csv.DictReader(data) if 'C3-H1' in n['Side'].split('|')] == ['C3-04']
    assert all(r['RepeatPolicy'] == 'once' for r in draft['Ledger'])
    (tree / 'ledger.json').write_text(json.dumps(draft['Ledger']), encoding='utf-8')
    env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree))
    subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run-tests.ps1'), '-Tree', str(tree)],
                   cwd=tree, env=env, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep', action='store_true', help='keep the isolated copy for inspection')
    args = parser.parse_args()
    sandbox = Path(tempfile.mkdtemp(prefix='run-', dir=HERE)).resolve()
    if sandbox.parent != HERE or not sandbox.name.startswith('run-'):
        raise ValueError(sandbox)
    try:
        verify(sandbox, prepare(sandbox))
    finally:
        if args.keep:
            print('Isolated tree:', sandbox)
        else:
            shutil.rmtree(sandbox)
