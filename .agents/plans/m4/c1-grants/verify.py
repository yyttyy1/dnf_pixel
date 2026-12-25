"""Rehearse C1 rewards in a fresh private v3 mirror. No real saves or project writes."""
import csv
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
M4 = HERE.parent


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def verify_tables(tree):
    ledger = {r['RewardId']: r for r in rows(tree / 'Planning/ExperienceLedger.csv')}
    for table in ('Quest', 'Reward'):
        source = rows(M4 / f'quest-tables/Config/{table}.csv')
        if len(source) != len(ledger) or {r['RewardId'] for r in source} != set(ledger):
            raise ValueError('Quest and campaign ledger disagree: ' + table)
        for r in source:
            key = r['RewardId']
            if table == 'Quest':
                if r['ResultFlag'] != 'claimedRewards:' + key:
                    raise ValueError('Bad quest proof: ' + key)
            elif (r['EntryKind'], r['Entry'], r['Quantity']) != ('xp', 'xp', ledger[key]['XP']):
                raise ValueError('Reward must project XP only: ' + key)
    config = json.loads((tree / 'Assets/Data/CombatConfig.json').read_text(encoding='utf-8'))
    source = json.loads((M4 / 'data-bridge/candidate/Assets/Data/CombatConfig.json').read_text(encoding='utf-8'))
    for key in ('firstClears', 'dropTable'):
        if config[key] != source[key]:
            raise ValueError('C1 rehearsal drifted from data-bridge: ' + key)
    print('PASS 40 Quest + 40 Reward XP-only projections; FirstClear & DropTable match data-bridge', flush=True)


def settlement_fixture(tree):
    # Preserve the settlement package's real combat driver, file faults, replay and legacy tests.
    # Upgrade fixture expectations for v3 + M4. Existing M2/M3 draws are not re-rolled.
    fixture = (M4 / 'settlement/SettlementTests.cs').read_text(encoding='utf-8-sig')
    for before, after in [
        ('public sealed class SettlementTests', 'public sealed partial class SettlementTests'),
        ('{ "iron_ore", "ash_wood", "echo_charm" }', '{ "not_a_real_item", "worn_sword" }'),
        ('p.MaterialCount("iron_ore") == 3', 'p.MaterialCount("iron_ore") == 6 && p.MaterialCount("ash_wood") == 5'),
        ('p.MaterialCount("ash_wood") == 2', 'p.MaterialCount("ash_wood") == 7'),
        ('p.MaterialCount("ash_wood") == 3', 'p.MaterialCount("ash_wood") == 8'),
        ('ProfileCodec.EncodeLegacyV1(p.Profile) : ProfileCodec.Encode(p.Profile)',
         'ProfileCodec.EncodeLegacyV1(p.Profile) : ProfileCodec.EncodeLegacyV2(p.Profile)'),
        ('Reload();\n        Assert(File.ReadAllText(path + ".bak") == original',
         'Reload();\n        if (version > 0) count += 2; // C1-04 guaranteed boots and blade only\n'
         '        Assert(File.ReadAllText(path + ".bak") == original'),
        ('Fight(route, 4, hidden ? 1540 : 1460, hidden);',
         'Fight(route, 4, hidden ? 1540 : 1460, hidden);\n        CheckBoss(route);'),
        ('Console.WriteLine($"PASS {route} hidden=',
         'if (route != "standard") Backtrack(expected);\n        Console.WriteLine($"PASS {route} hidden='),
        ('        Drive(hidden);\n        Return(xp);',
         '        var before = p.Profile.Clone();\n        Drive(hidden);\n'
         '        CheckVictory(before, node);\n        Return(xp);'),
    ]:
        if fixture.count(before) != 1:
            raise ValueError('Review settlement fixture anchor: ' + before)
        fixture = fixture.replace(before, after)
    (tree / 'SettlementTests.cs').write_text(fixture, encoding='utf-8', newline='\n')


def run(tree):
    env = dict(os.environ, TEMP=str(tree), TMP=str(tree), TMPDIR=str(tree))
    runpy.run_path(str(M4 / 'profile-join/assemble.py'))['install'](tree)
    runpy.run_path(str(M4 / 'c1-room/prepare.py'))['install'](tree)
    runpy.run_path(str(M4 / 'profile-join/assemble.py'))['apply'](tree, 'chapter-route/chapter-route.patch')
    subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, env=env, check=True)
    verify_tables(tree)
    settlement_fixture(tree)
    subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run.ps1'), str(tree)], cwd=tree, env=env, check=True)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as directory:
        run(Path(directory).resolve())
