"""Rehearse workshop changes only inside a new copy under this package."""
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
M4, ROOT = HERE.parent, HERE.parents[3]
sys.dont_write_bytecode = True


def apply(tree, source, merged=None):
    if tree.resolve().parent != HERE or not tree.name.startswith('run-'):
        raise ValueError(tree)
    args = ['git', 'apply', '--whitespace=error', '--directory=' + tree.relative_to(ROOT).as_posix()]
    subprocess.run(args + [str(source) if merged is None else '-'], cwd=ROOT, check=True,
                   input=None if merged is None else merged.encode('utf-8'))


def stage(tree):
    runpy.run_path(str(M4 / 'settlement/verify.py'))['stage'](tree)
    for name in ('M2AdventureGame', 'M3TownGame'):
        rel = Path('Assets/Scripts/Adventure') / (name + '.cs')
        (tree / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, tree / rel)
    apply(tree, M4 / 'slot-adapter/slot-adapter.patch')
    # Slot validation renamed the save call. Carry this edit into unchanged context lines only.
    settlement = M4 / 'settlement/settlement.patch'
    data = settlement.read_text(encoding='utf-8')
    for call in ('Profile.Clone()', 'fresh', 'candidate'):
        data = data.replace('\n                 store.Save(' + call, '\n                 SaveCandidate(' + call)
    apply(tree, settlement, data)
    for patch in ('save-v3/save-v3.patch', 'save-v3/save-v3-tests.patch', 'workshop/schema.patch'):
        apply(tree, M4 / patch)
    # Settlement already handles multi-item capacity. Resolve the three capacity-bridge
    # overlaps in the service, keeping its pre-consumption guard and skipping the HUD.
    service = tree / 'Assets/Scripts/Progression/ProgressionService.cs'
    data = service.read_text(encoding='utf-8')
    bridge = (M4 / 'save-v3/capacity-bridge.patch').read_text(encoding='utf-8')
    for old, new in [('const int InventoryCapacity = 20;', 'const int InventoryCapacity = GameProfile.DefaultCapacity;'),
                     ('candidate.inventory.Count >= InventoryCapacity', 'candidate.inventory.Count >= candidate.inventoryCapacity'),
                     ('newEquipment > InventoryCapacity -', 'newEquipment > candidate.inventoryCapacity -')]:
        if data.count(old) != 1 or new not in bridge:
            raise ValueError('Review capacity bridge: ' + new)
        data = data.replace(old, new)
    service.write_text(data, encoding='utf-8', newline='\n')
    runpy.run_path(str(M4 / 'save-v3/verify.py'))['history'](tree)
    candidate = M4 / 'data-bridge/candidate'
    source = candidate / 'Assets/Data/CombatConfig.json'
    config = json.loads(source.read_text(encoding='utf-8'))
    if [len(config[k]) for k in ('firstClears', 'ascensions', 'recipes', 'equipmentSlots')] != [16, 2, 14, 12]:
        raise ValueError('Review new campaign data')
    for name in ('Ascension', 'FirstClear', 'Preset'):
        def rows(directory):
            with (directory / (name + '.csv')).open(encoding='utf-8-sig', newline='') as src:
                return list(csv.DictReader(src))
        if rows(candidate / 'Config') != rows(M4 / 'equipment'):
            raise ValueError('Review candidate ' + name)
    shutil.copyfile(source, tree / 'CombatConfig.json')


def run(tree):
    stage(tree)
    apply(tree, HERE / 'workshop.patch')
    env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree))
    subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run-tests.ps1'), '-Tree', str(tree)],
                   cwd=tree, env=env, check=True)


if __name__ == '__main__':
    sandbox = Path(tempfile.mkdtemp(prefix='run-', dir=HERE)).resolve()
    if sandbox.parent != HERE or not sandbox.name.startswith('run-'):
        raise ValueError(sandbox)
    try:
        run(sandbox)
    finally:
        if '--keep' in sys.argv:
            print('Isolated tree:', sandbox)
        elif sandbox.resolve() == sandbox and sandbox.parent == HERE and sandbox.name.startswith('run-'):
            shutil.rmtree(sandbox)
