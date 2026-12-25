"""Rehearse the adapter only in a fresh child of this directory."""
import argparse
import csv
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = HERE.parent / 'equipment'
LEVELS = HERE.parent / 'level-cap'
V3 = HERE.parent / 'save-v3'
MERGED = HERE.parent / 'data-bridge' / 'candidate' / 'Config'


def check(ok, detail):
    if not ok:
        raise AssertionError(detail)


def apply(tree, patch):
    check(tree.resolve().parent == HERE and tree.name.startswith('run-'), tree)
    prefix = tree.relative_to(ROOT).as_posix()
    subprocess.run(['git', 'apply', '--whitespace=error', '--directory=' + prefix, str(patch)],
                   cwd=ROOT, check=True)


def mirror(tree):
    patterns = ['Config/*.csv', 'Config/README.md', 'Tools/export-config.mjs',
                'Tools/Tests/ProgressionM2Tests.cs', 'Tools/Tests/WorldM3Tests.cs']
    patterns += [f'Assets/Scripts/{module}/*.cs' for module in ('Combat', 'Progression', 'World')]
    patterns += [f'Assets/Scripts/Input/{name}.cs' for name in (
        'InputKey', 'InputActionCatalog', 'InputProfile', 'ActionInputBuffer')]
    patterns += [f'Assets/Scripts/Adventure/{name}.cs' for name in ('M2AdventureGame', 'M3TownGame')]
    for pattern in patterns:
        for src in ROOT.glob(pattern):
            dst = tree / src.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    apply(tree, LEVELS / 'level-cap.patch')


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as src:
        return list(csv.DictReader(src))


def write(path, rows):
    with path.open('w', encoding='utf-8', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def project(tree):
    # Slot-only fixtures: use exact source stats, effects and levels; do not import
    # blueprint/recipe grants or unimplemented skills into this test harness.
    cfg = tree / 'Config'
    for name in ('Slot', 'Preset'):
        shutil.copyfile(DATA / f'{name}.csv', cfg / f'{name}.csv')
    templates = read(DATA / 'Preset.csv')
    for name in ('Item', 'Modifier'):
        path = cfg / f'{name}.csv'
        rows = {r['Id']: r for r in read(path)}
        for r in read(DATA / f'{name}.delta.csv'):
            if name == 'Item':
                r['RecipeId'] = rows.get(r['Id'], {}).get('RecipeId', '')
            rows[r['Id']] = r
        write(path, list(rows.values()))
    path = cfg / 'CharacterProgression.csv'
    levels = read(path)
    source = read(MERGED / path.name)
    check(len(levels) == len(source) == 90, 'Level count mismatch')
    for r, upstream in zip(levels, source):
        check(all(r[k] == upstream[k] for k in r if k != 'Unlocks'), r['Level'])
        keys = [s for s in r['Unlocks'].split('|') if s and not s.startswith('equipment.')]
        keys += [s for s in upstream['Unlocks'].split('|') if s.startswith('equipment.')]
        r['Unlocks'] = '|'.join(keys)
    write(path, levels)
    # Compare against the economy group's independent rank-zero projection, never
    # the two ascensions in report.json (not part of this adapter).
    economy = runpy.run_path(str(DATA / 'verify.py'))
    tables = {k: {r['Id']: r for r in read(cfg / (k + '.csv'))} for k in ('Item', 'Modifier')}
    tables['Ascension'] = {r['Id']: r for r in read(DATA / 'Ascension.csv')}
    for template in templates:
        keys = [template[r['Slot']] for r in read(cfg / 'Slot.csv')]
        projection = economy['power'](tables, keys, rank=0)
        for values in projection.values():
            template.update({k: str(v) for k, v in values.items()})
    (tree / 'templates.json').write_text(json.dumps(templates, ensure_ascii=False), encoding='utf-8')


def export_cases(tree):
    cmd = ['node', 'Tools/export-config.mjs']
    subprocess.run(cmd + ['--check'], cwd=tree, check=True)
    subprocess.run(cmd, cwd=tree, check=True)
    outputs = {tree / p: (tree / p).read_bytes() for p in
               ('Assets/Data/CombatConfig.json', 'prototype/data/config.json', 'prototype/data/config.js')}
    unity, web = [json.loads(data) for path, data in outputs.items() if path.suffix == '.json']
    expected = [{k[0].lower() + k[1:]: int(v) if k == 'Level' else v for k, v in r.items()}
                for r in read(DATA / 'Slot.csv')]
    check(unity['equipmentSlots'] == web['equipmentSlots'] == expected, 'Slot export mismatch')
    cases = [
        ('Slot', 2, 'Slot', 'top', '重复槽位'), ('Slot', 2, 'Group', 'special', '分组错误'),
        ('Slot', 7, 'LegacySlot', 'necklace', 'LegacySlot 错误'),
        ('Slot', 7, 'Unlock', 'equipment.necklace', '解锁词错误'),
        ('Slot', 4, 'Level', '21', '等级错误'), ('Slot', 11, 'Level', '91', '等级不存在'),
        ('CharacterProgression', 79, 'Unlocks', '', '缺失'),
        ('CharacterProgression', 29, 'Unlocks', 'equipment.bracelet|equipment.necklace', '未知解锁词'),
        ('CharacterProgression', 30, 'Unlocks', 'equipment.head', '重复'),
        ('Item', 8, 'Slot', 'accessory', '只能填'),
        ('Preset', 1, 'Id', 'chase', 'ID 重复'), ('Preset', 1, 'weapon', 'moon_earring', 'guard/weapon'),
        ('Preset', 2, 'necklace', 'iron_ore', 'flow/necklace'), ('Preset', 2, 'belt', '', 'flow/belt'),
        ('Preset', 0, 'ring', 'item_0099', 'chase/ring'),
    ]
    for name, i, field, value, error in cases:
        path = tree / 'Config' / (name + '.csv')
        old = path.read_bytes()
        try:
            rows = read(path)
            rows[i][field] = value
            write(path, rows)
            result = subprocess.run(cmd, cwd=tree, capture_output=True, text=True, encoding='utf-8')
            check(result.returncode != 0 and error in result.stderr, (name, i, field, result.stderr))
            check(all(path.read_bytes() == data for path, data in outputs.items()), 'Bad input replaced outputs')
        finally:
            path.write_bytes(old)
    print(f'PASS slot schema, template references, Unity/web parity and {len(cases)} rejection cases', flush=True)


def csharp(tree, *args):
    env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree))
    subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run-tests.ps1'), '-Tree', str(tree), *args],
                   cwd=tree, check=True, env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep', action='store_true', help='retain mirror under slot-adapter/run-*')
    args = parser.parse_args()
    tree = Path(tempfile.mkdtemp(prefix='run-', dir=HERE))
    try:
        mirror(tree)
        csharp(tree, '-WriteLegacy')
        for patch in (HERE / 'slot-adapter.patch', V3 / 'save-v3.patch', V3 / 'save-v3-tests.patch',
                      HERE / 'slot-export.patch'):
            apply(tree, patch)
        shutil.copyfile(HERE / 'slot-schema.mjs', tree / 'Tools/slot-schema.mjs')
        project(tree)
        export_cases(tree)
        full = MERGED.parent / 'Assets/Data/CombatConfig.json'
        output = tree / 'Assets/Data/CombatConfig.json'
        source = json.loads(full.read_text(encoding='utf-8'))
        local = json.loads(output.read_text(encoding='utf-8'))
        check(source['equipmentSlots'] == local['equipmentSlots'], 'Merged slot schema diverged')
        for name in ('items', 'modifiers'):
            def projection(data):
                return {r['id']: {k: v for k, v in r.items() if k != 'recipeId'} for r in data[name]}
            check(projection(source) == projection(local), f'Merged {name} diverged')
        shutil.copyfile(full, output)
        print('PASS full data-bridge slot/item/effect parity; C# uses full candidate export', flush=True)
        csharp(tree)
    finally:
        if args.keep:
            print('Isolated tree:', tree)
        elif tree.resolve().parent == HERE and tree.name.startswith('run-'):
            shutil.rmtree(tree)


if __name__ == '__main__':
    main()
