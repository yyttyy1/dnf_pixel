"""Run the patch against a small private copy of the actual tables and rules."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PATCH = HERE / 'level-cap.patch'
TABLE = 'Config/CharacterProgression.csv'


def check(ok, detail):
    if not ok:
        raise AssertionError(detail)


def mirror(tree):
    paths = ['Config/*.csv', 'Config/README.md', 'Tools/export-config.mjs',
             'Tools/Tests/ProgressionM2Tests.cs', 'Tools/Tests/WorldM3Tests.cs']
    paths += [f'Assets/Scripts/{module}/*.cs' for module in ('Combat', 'Progression', 'World')]
    paths += [f'Assets/Scripts/Input/{name}.cs' for name in (
        'InputKey', 'InputActionCatalog', 'InputProfile', 'ActionInputBuffer')]
    for pattern in paths:
        for src in ROOT.glob(pattern):
            dst = tree / src.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    # Use the new local tree as a mandatory prefix for every patch path.
    prefix = tree.relative_to(ROOT).as_posix()
    subprocess.run(['git', 'apply', '--whitespace=error', '--directory=' + prefix, str(PATCH)],
                   check=True, cwd=ROOT)


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as src:
        return list(csv.reader(src))


def verify_table(tree):
    draft = read_csv(HERE.parent / 'progression' / 'CharacterProgression.draft.csv')
    rows = read_csv(tree / TABLE)
    check(len(rows) == len(draft) == 91, 'Expected header + 90 levels')
    check(rows[:10] == read_csv(ROOT / TABLE)[:10], 'Lv.1–9 must match the existing table')
    check([r[:-1] for r in rows] == [r[:-1] for r in draft], 'Draft values changed')
    pending = [[r[1], r[-1]] for r in draft[10:] if r[-1]]
    check(pending == read_csv(HERE / 'deferred-unlocks.csv')[1:], 'Unreviewed deferred unlocks')
    check(all(not r[-1] for r in rows[10:]), 'Unimplemented unlock in the patch')
    print('PASS numeric draft parity; deferred unlocks:', sum(len(v.split('|')) for _, v in pending))
    for output in ('Assets/Data/CombatConfig.json', 'prototype/data/config.json'):
        levels = json.loads((tree / output).read_text(encoding='utf-8'))['progression']
        check(len(levels) == 90 and sum(r['expToNext'] for r in levels) == 76433, output)


def export_cases(tree):
    export = ['node', 'Tools/export-config.mjs']
    subprocess.run(export + ['--check'], cwd=tree, check=True)
    subprocess.run(export, cwd=tree, check=True)
    verify_table(tree)
    outputs = {tree / p: (tree / p).read_bytes() for p in
               ('Assets/Data/CombatConfig.json', 'prototype/data/config.js', 'prototype/data/config.json')}

    def fixture(table, index, field, value, expected):
        path = tree / 'Config' / (table + '.csv')
        original = path.read_bytes()
        rows = read_csv(path)
        if value is None:
            del rows[index]
        else:
            if field == 'RequirementAmount':
                rows[index][rows[0].index('RequirementKind')] = 'level'
            rows[index][rows[0].index(field)] = value
        try:
            with path.open('w', encoding='utf-8', newline='') as out:
                csv.writer(out).writerows(rows)
            result = subprocess.run(export if expected else export + ['--check'], cwd=tree,
                                    capture_output=True, text=True, encoding='utf-8')
            ok = result.returncode == 0 if not expected else (
                result.returncode != 0 and expected in result.stderr)
            check(ok, (table, index, field, value, expected, result.stderr))
            check(all(p.read_bytes() == data for p, data in outputs.items()), 'Changed output on bad fixture')
        finally:
            path.write_bytes(original)

    for index, field, value, why in (
            (39, 'Level', None, '必须完整且连续'), (39, 'Level', '40', '重复'),
            (90, 'Level', '91', '1~90'), (10, 'ExpToNext', '0', '必须 > 0'),
            (89, 'ExpToNext', '1.5', '应为整数'), (90, 'ExpToNext', '1', '必须为 0'),
            (10, 'ExpToNext', '2147483647', 'Int32'),
            (20, 'Unlocks', 'skill.swordsman_whirlwind', '不存在的技能'),
            (30, 'Unlocks', 'recipe.forge_steel', '不存在的配方'),
            (10, 'Unlocks', 'feature.chapter_2', '未知解锁词'),
            (10, 'Unlocks', 'equipment.head', '未知解锁词')):
        fixture('CharacterProgression', index, field, value, why)
    fixture('DropTable', 1, 'Quantity', '2147483648', 'Int32')
    for name in ('Item', 'DungeonRoom', 'WorldInteractable'):
        field = 'RequirementAmount' if name == 'WorldInteractable' else 'RequiredLevel'
        fixture(name, 1, field, '90', None)
        fixture(name, 1, field, '91', '1~90')
    print('PASS export fixtures; invalid input left all three outputs intact')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep', action='store_true', help='Retain the isolated tree after the run')
    args = parser.parse_args()
    tree = Path(tempfile.mkdtemp(prefix='run-', dir=HERE))
    try:
        mirror(tree)
        export_cases(tree)
        env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree))
        subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run-tests.ps1'), '-Tree', str(tree)],
                       check=True, cwd=tree, env=env)
    finally:
        if args.keep:
            print('Isolated tree:', tree)
        elif tree.resolve().parent == HERE and tree.name.startswith('run-'):
            shutil.rmtree(tree)


if __name__ == '__main__':
    main()
