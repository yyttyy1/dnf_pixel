"""Rehearse the first chapter against a fresh copy of the actual exporter and rules."""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from prepare import HERE, install

ROOT = HERE.parents[3]


def mirror(tree):
    patterns = ['Config/*.csv', 'Tools/export-config.mjs', 'Tools/Tests/CombatCoreTests.cs', 'Tools/Tests/WorldM3Tests.cs']
    patterns += [f'Assets/Scripts/{module}/*.cs' for module in ['Combat', 'Progression', 'World']]
    patterns += [f'Assets/Scripts/Input/{name}.cs' for name in ['InputKey', 'InputActionCatalog', 'InputProfile', 'ActionInputBuffer']]
    for pattern in patterns:
        for src in ROOT.glob(pattern):
            dst = tree / src.relative_to(ROOT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    # Reuse the claim team's existing item fixture without declaring a new loot table.
    fixtures = (HERE.parent / 'claim/ClaimTests.cs').read_text(encoding='utf-8')
    fixtures = fixtures.replace('private static readonly Dictionary<string, string[]> Drops',
                                'internal static readonly Dictionary<string, string[]> Drops')
    (tree / 'Tools/Tests/ClaimTests.cs').write_text(fixtures, encoding='utf-8')
    install(tree)


def export(tree):
    command = ['node', 'Tools/export-config.mjs']
    subprocess.run(command + ['--check'], cwd=tree, check=True)
    subprocess.run(command, cwd=tree, check=True)
    files = [tree / name for name in ['Assets/Data/CombatConfig.json', 'prototype/data/config.json', 'prototype/data/config.js']]
    original = [file.read_bytes() for file in files]
    unity, web = [json.loads(data) for data in original[:2]]
    assert len(unity['dungeons']) == 3 and len(unity['chapterRooms']) == 4
    assert unity['chapterRooms'] == web['chapterRooms']
    print('PASS export: 3 legacy dungeons + 4 chapter rooms; Unity / web room parity', flush=True)
    invalid = [
        ('ChapterRoom', 'watcher-1|thrower-1', 'watcher-1|watcher-1', 'duplicate instance'),
        ('ChapterRoom', '620|780', '620|1194', 'spawn outside arena'),
        ('ChapterRoom', '旧门守门人,trial_3', '旧门守门人,trial_2', 'legacy mapping'),
        ('ChapterEncounter', 'mixed,watcher_guard', 'mixed,bad_enemy', 'unknown enemy'),
        ('ChapterEncounter', 'mixed,watcher_guard', 'mixed,stone_thrower', 'expected mixed room'),
        ('ChapterRouteStep', 'clock,bell_gate,8,clear:C1-04', 'clock,bell_gate,8,clear:C1-03', 'invalid path'),
        ('ChapterRouteStep', 'bridge,sentry_route,1,', 'bridge,bell_gate,1,', 'invalid world route'),
        ('ChapterRouteStep', 'standard,mountain_trial,4,claim:slope_survey',
         'standard,mountain_trial,4,claim:tower_route', 'misordered chapter'),
    ]
    for table, old, new, message in invalid:
        path = tree / 'Config' / (table + '.csv')
        source = path.read_bytes()
        assert source.count(old.encode()) == 1, old
        try:
            path.write_bytes(source.replace(old.encode(), new.encode()))
            result = subprocess.run(command, cwd=tree, capture_output=True, encoding='utf-8')
            assert result.returncode != 0 and message in result.stderr, (table, old, result.stderr)
            assert [file.read_bytes() for file in files] == original, 'Invalid config overwrote exports'
        finally:
            path.write_bytes(source)
    print(f'PASS {len(invalid)} rejected export cases; all 3 prior outputs intact', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep', action='store_true')
    parser.add_argument('--export-only', action='store_true')
    args = parser.parse_args()
    tree = Path(tempfile.mkdtemp(dir=HERE, prefix='run-'))
    try:
        mirror(tree)
        export(tree)
        if not args.export_only:
            env = dict(os.environ, TEMP=str(tree), TMP=str(tree), TMPDIR=str(tree))
            subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run.ps1'), str(tree)], cwd=tree, env=env, check=True)
    finally:
        if args.keep:
            print('Isolated tree:', tree)
        elif tree.resolve().parent == HERE and tree.name.startswith('run-'):
            shutil.rmtree(tree)


if __name__ == '__main__':
    main()
