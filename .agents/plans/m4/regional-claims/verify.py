"""Apply the regional candidate on top of the isolated settlement and route candidates."""
import csv
import argparse
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
M4 = HERE.parent
BRIDGE = M4 / 'data-bridge/candidate'


def apply(tree, patch, data=None):
    if tree.resolve().parent != HERE or not tree.name.startswith('run-'):
        raise ValueError('Expected a private rehearsal tree')
    cmd = ['git', 'apply', '--directory=' + tree.relative_to(ROOT).as_posix(),
           '--whitespace=error', str(patch) if data is None else '-']
    raw = data.encode('utf-8') if data is not None else None
    subprocess.run([*cmd, '--check'], input=raw, cwd=ROOT, check=True)
    subprocess.run(cmd, input=raw, cwd=ROOT, check=True)


def prepare(tree):
    runpy.run_path(str(M4 / 'settlement/verify.py'))['stage'](tree)
    apply(tree, M4 / 'settlement/settlement.patch')
    apply(tree, M4 / 'workshop/schema.patch')
    runpy.run_path(str(M4 / 'c1-room/prepare.py'))['install'](tree)
    apply(tree, M4 / 'chapter-route/chapter-route.patch')


def workshop(tree, seed):
    # Follow workshop/verify.py's existing merge points, then layer the route and payout.
    runpy.run_path(str(M4 / 'settlement/verify.py'))['stage'](tree)
    for name in ('M2AdventureGame', 'M3TownGame'):
        path = Path('Assets/Scripts/Adventure') / (name + '.cs')
        (tree / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, tree / path)
    apply(tree, M4 / 'slot-adapter/slot-adapter.patch')
    patch = M4 / 'settlement/settlement.patch'
    text = patch.read_text(encoding='utf-8')
    for call in ('Profile.Clone()', 'fresh', 'candidate'):
        text = text.replace('\n                 store.Save(' + call, '\n                 SaveCandidate(' + call)
    apply(tree, patch, text)
    apply(tree, M4 / 'save-v3/save-v3.patch')
    apply(tree, M4 / 'workshop/schema.patch')
    service = tree / 'Assets/Scripts/Progression/ProgressionService.cs'
    text = service.read_text(encoding='utf-8')
    bridge = (M4 / 'save-v3/capacity-bridge.patch').read_text(encoding='utf-8')
    for old, new in [('const int InventoryCapacity = 20;', 'const int InventoryCapacity = GameProfile.DefaultCapacity;'),
                     ('candidate.inventory.Count >= InventoryCapacity', 'candidate.inventory.Count >= candidate.inventoryCapacity'),
                     ('newEquipment > InventoryCapacity -', 'newEquipment > candidate.inventoryCapacity -')]:
        if text.count(old) != 1 or new not in bridge:
            raise ValueError('Review capacity bridge ' + old)
        text = text.replace(old, new)
    service.write_text(text, encoding='utf-8', newline='\n')
    apply(tree, M4 / 'workshop/workshop.patch')
    runpy.run_path(str(M4 / 'c1-room/prepare.py'))['install'](tree)
    apply(tree, M4 / 'chapter-route/chapter-route.patch')
    apply(tree, HERE / 'regional-claims.patch')
    apply(tree, HERE / 'v3-capacity.patch')
    for name in ('standardFalse.json', 'regional-0-0.json', 'Assets/Data/CombatConfig.json'):
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(seed / name, tree / name)


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def check_bridge():
    config = json.loads((BRIDGE / 'Assets/Data/CombatConfig.json').read_text(encoding='utf-8'))
    first = {r['nodeId']: r for r in config['firstClears']}
    for row in read(M4 / 'equipment/FirstClear.csv'):
        pairs = [s.split(':') for s in row['Grants'].split('|')]
        expected = dict(nodeId=row['NodeId'], rewardId=row['RewardId'],
                        grants=[dict(itemId=i, quantity=int(n)) for i, n in pairs],
                        blueprints=row['Blueprints'].split('|') if row['Blueprints'] else [],
                        optionalPool=int(row['OptionalPool'] or 0))
        if first.get(row['NodeId']) != expected:
            raise ValueError('FirstClear and bridge disagree: ' + row['NodeId'])
    ledger = read(M4 / 'chapter-encounters/chapter1-experience-ledger.csv') + read(M4 / 'regions/experience-ledger.csv')
    if sorted(ledger, key=lambda r: r['RewardId']) != sorted(read(BRIDGE / 'Planning/ExperienceLedger.csv'), key=lambda r: r['RewardId']):
        raise ValueError('Ledger and bridge disagree')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quick', action='store_true', help='one regional route plus the workshop bridge')
    quick = parser.parse_args().quick
    check_bridge()
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as directory:
        tree = Path(directory).resolve()
        prepare(tree)
        apply(tree, HERE / 'regional-claims.patch')
        env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree))
        subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, env=env, check=True)
        command = ['pwsh', '-NoProfile', '-File', str(HERE / 'run.ps1')]
        subprocess.run([*command, str(tree), 'Quick' if quick else 'Full'], cwd=tree, env=env, check=True)
        with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as migrated:
            v3 = Path(migrated).resolve()
            workshop(v3, tree)
            env = dict(os.environ, TMP=str(v3), TEMP=str(v3), TMPDIR=str(v3))
            subprocess.run([*command, str(v3), 'Workshop'], cwd=v3, env=env, check=True)
