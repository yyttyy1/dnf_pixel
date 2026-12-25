"""Assemble private M4 sources and replay three normal journeys with the supplied production rules."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
M4 = HERE.parent
JOINS = [M4 / name / 'assemble.py' for name in ('profile-join', 'battle-join', 'trial-gate')]


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def expect(valid, message):
    if not valid:
        raise ValueError(message)


def prepare(tree):
    plan = read(HERE / 'routes.json')
    matrix = read(M4 / 'route-matrix/report.json')
    expect(matrix['ok'] and not matrix['failures'], 'Route matrix has failures')
    for name, expected in matrix['inputs']['files'].items():
        expect(sha256((M4 / name).read_bytes()).hexdigest() == expected, 'Stale route matrix: ' + name)
    # The no-hidden run must take the minimum XP line at every room, including the four exits.
    plan['bounds'] = {name: {'xp': value['xp'][0], 'level': value['levels'][0]}
                      for name, value in matrix['entryBounds'].items()}
    plan['unlocks'] = {k: next(iter(v)) for k, v in matrix['noHiddenSkillSources'].items()}
    ledger = rows(tree / 'Planning/ExperienceLedger.csv')
    mandatory = [row for row in ledger if row['Required'] == '1']
    expect(len(mandatory) == 36 and sum(int(r['XP']) for r in mandatory) == matrix['requiredXP'],
           'Unexpected required chapter ledger')
    presets = rows(tree / 'Config/Preset.csv')
    slots = [row['Slot'] for row in rows(tree / 'Config/Slot.csv')]
    expect(len(slots) == 12 and presets == rows(M4 / 'equipment/Preset.csv'), 'Template drift')
    expect(sorted(r['template'] for r in plan['runs']) == ['chase', 'flow', 'guard'], 'Expected all builds once')
    comparisons = rows(M4 / 'equipment/Comparison.csv')
    for route in plan['runs']:
        expect(len(route['branches']) == 3 and set(route['branches']) <= {'A', 'B'}, 'Invalid branch plan')
        item = next(p for p in presets if p['Id'] == route['template'])
        route['gear'] = {slot: item[slot] for slot in slots}
        route['comparisons'] = {r['Before']: r for r in comparisons if route['template'] in r['Presets'].split('|')}
    return plan


def assemble(tree):
    for path in JOINS:
        module = runpy.run_path(str(path))
        module['install'](tree)
        if path.parent.name == 'trial-gate':
            module['install_tests'](tree)
    plan = prepare(tree)
    (tree / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False), encoding='utf-8')
    for name in ('Journey.cs', 'Trace.cs', 'Run.ps1'):
        (tree / name).write_bytes((HERE / name).read_bytes())
    (tree / 'BattlePilot.cs').write_bytes((M4 / 'battle-join/BattlePilot.cs').read_bytes())
    # Pin the effective script/data tree before creating any saves. No temporary names or timestamps.
    patterns = [f'Assets/Scripts/{name}/*.cs' for name in ('Combat', 'Progression', 'World', 'Input', 'SoloTrial')]
    patterns += ['Assets/Data/CombatConfig.json', 'Planning/*.csv',
                'Config/*.csv', '*.cs', 'Tests/TrialInputs.cs', 'Run.ps1', 'plan.json']
    manifest = {p.relative_to(tree).as_posix(): sha256(p.read_bytes()).hexdigest()
                for pattern in patterns for p in sorted(tree.glob(pattern))}
    return sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preflight', action='store_true', help='Check input contracts only; no game launched')
    parser.add_argument('--write-report', action='store_true', help='Replace only journey/report.json')
    args = parser.parse_args()
    plan = prepare(M4 / 'data-bridge/candidate')
    print('PLAN (not gameplay)', plan['seed'], [(r['template'], r['branches']) for r in plan['runs']], flush=True)
    if args.preflight:
        return 0
    required = ['battle-join/BattlePilot.cs', 'battle-join/battle.patch', 'profile-join/profile.patch',
                'profile-join/route-lock.patch', 'c1-grants/grants.patch']
    missing = [p for p in JOINS + [M4 / path for path in required] if not p.is_file()]
    if missing:
        print('WAIT missing:', ', '.join(str(p.relative_to(M4)) for p in missing))
        return 2
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as tmp:
        tree = Path(tmp).resolve()
        expect(tree.parent == HERE and tree.name.startswith('run-'), 'Not a private run')
        stamp = assemble(tree)
        env = dict(os.environ, TMP=tmp, TEMP=tmp, TMPDIR=tmp)
        subprocess.run(['pwsh', '-NoProfile', '-File', 'Run.ps1'], cwd=tree, env=env, check=True)
        result = read(tree / 'result.json')
    result['inputsSha256'] = stamp
    report = HERE / 'report.json'
    if args.write_report:
        report.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    for run in result['runs']:
        print(run['template'], run['status'], run['node'], run['failure'] or '', 'ticks', run['ticks'])
        if run['lowerRun'] and run['lowerRun']['failure']:
            print('LOWER', run['lowerRun']['node'], run['lowerRun']['failure'])
    if not result['ok']:
        return 1
    comparisons = [b for run in result['runs'] for b in run['balance']]
    expect(len(comparisons) == 10, 'Missing equipment comparisons')
    hits = {name for run in result['runs'] for room in run['rooms'] for name in room['trace']['hits']}
    expect(plan['unlocks'].keys() <= hits, 'No contact: ' + str(plan['unlocks'].keys() - hits))
    print('PASS 3 record/replay pairs + 3 lower journeys; 10 boss comparisons; all 4 new skills landed')
    if not args.write_report and report.exists() and read(report) != result:
        print('DRIFT effective tree or journey changed; review before --write-report')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
