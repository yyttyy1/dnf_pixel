"""Rebuild and audit an isolated, temporary copy of data-bridge. See README.md."""

import argparse
import json
from copy import deepcopy
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys

sys.dont_write_bytecode = True
from compile_quests import BASE, BRIDGE, HERE, compile_tables, upstream
from merge import emit, put, require, rows


def check_survey(output):
    amounts = {r['RewardId']: int(r['Quantity']) for r in output['Config/Reward.csv']}
    sources = output['Planning/QuestSource.csv']
    central = [r for r in sources if r['Route'] == 'standard' and r['Step'] in ('3', '4', '5', '6')]
    xp = {r['RewardId']: amounts[r['RewardId']] for r in central}
    require(len(xp) == 4 and sum(xp.values()) == 690, 'C1 middle budget')
    cases = {}
    for route in ('bridge', 'clock'):
        survey = [r for r in sources if r['Route'] == route and r['GrantMode'] == 'backfill']
        require([r['RewardId'] for r in survey] == list(xp), f'{route}: not the same four keys')
        require(all(r['Action'] == 'Survey' and r['Trigger'] == 'claim:route_survey'
                    and not any(r[f] for f in ('FirstClearNodeId', 'WorldFlag', 'DiscoveredEvent', 'NodeId'))
                    for r in survey), f'{route}: false clear or side effect')
        cases[route] = []
        for mask in range(16):
            claimed = {key for i, key in enumerate(xp) if mask & 1 << i}
            cleared = set()

            def pay(events):
                credit, first = 0, []
                for row in events:
                    key, room = row['RewardId'], row['FirstClearNodeId']
                    if key not in claimed:
                        credit += amounts[key]
                        claimed.add(key)
                    if room and room not in cleared:
                        cleared.add(room)
                        first.append(room)
                return credit, first

            delta = sum(xp[k] for k in xp.keys() - claimed)
            require(pay(survey) == (delta, []) and pay(survey) == (0, []), 'survey replay')
            require(pay(central) == (0, ['C1-02', 'C1-03']) and pay(central) == (0, []), 'late real clear')
            cases[route].append(delta)
    return cases


def run(*args, expected=(0,)):
    proc = subprocess.run(['node', *args], capture_output=True, encoding='utf-8')
    require(proc.returncode in expected, proc.stderr or proc.stdout[:1000])
    return proc.returncode, proc.stdout


def inspect(stage):
    run(stage / 'Tools/export-config.mjs')
    code, text = run(BRIDGE / 'audit.mjs', stage, '--strict', expected=(0, 1))
    audit = json.loads(text)
    merged = audit['candidate']
    require(code == int(bool(merged['errors'])) and merged['referencesChecked'], 'incomplete strict check')
    before = json.loads((BRIDGE / 'content-report.json').read_text(encoding='utf8'))['candidate']
    require(before['sources'] == merged['sources'], 'quest changed item supply')
    for name in ('candidate', 'originalCheckerOnM4'):
        errors = [i for i in audit[name]['issues'] if i['file'] in ('Quest.csv', 'Reward.csv')]
        require(not errors, f'{name}: {errors}')
    for table in ('Quest', 'Reward'):
        require(merged['tables'][table] == 40, f'{table}: missing rows')
    errors = json.loads(run(HERE / 'corrupt.mjs', stage, HERE.parents[3])[1])
    return code, audit, errors


def negative_tests(inputs, tables):
    rejected = {}
    samples = [
        ('wrongFirstClear', 'FirstClear', 'NodeId', 'C2-03', 'RewardId', 'c2_q04_bell'),
        ('extraRoll', 'FirstClear', 'NodeId', 'C4-04', 'OptionalPool', '1'),
        ('earlyRescue', 'Node', 'NodeId', 'C3-03', 'Side', 'C3-H1'),
        ('secondChoiceKey', 'Node', 'NodeId', 'C2-B', 'RewardIds', 'c2_q01_signal'),
        ('wrongStory', 'RouteC1', 'Trigger', 'claim:route_survey', 'GrantMode', 'direct'),
        ('hiddenRequired', 'ExperienceLedger', 'Trigger', 'resolve:C4-H1', 'Required', '1'),
        ('wrongPanel', 'WorldInteractable', 'Id', 'gate', 'OutcomeValue', 'workshop'),
    ]
    for name, table, field, key, col, value in samples:
        bad = deepcopy(inputs)
        next(r for r in bad[table] if r[field] == key)[col] = value
        try:
            compile_tables(bad)
        except ValueError as e:
            rejected[name] = str(e)
        else:
            raise ValueError(f'{name}: accepted')
    bad = deepcopy(tables)
    next(r for r in bad['Planning/QuestSource.csv'] if r['Action'] == 'Survey')['FirstClearNodeId'] = 'C1-02'
    try:
        check_survey(bad)
    except ValueError as e:
        rejected['fakeSurveyClear'] = str(e)
    else:
        raise ValueError('survey granted an item pack')
    return rejected


def export_quests(stage):
    # The base exporter does not consume these tables. Keep their projection separate.
    names = {'quests': 'Config/Quest.csv', 'rewards': 'Config/Reward.csv',
             'questSources': 'Planning/QuestSource.csv', 'legacyCredits': 'Planning/LegacyCredit.csv'}
    def convert(key, value):
        if key in ('Quantity', 'Step', 'HistoricalXP', 'MissingKeyXP'):
            return int(value or 0)
        return value
    return {name: [{key[0].lower() + key[1:]: convert(key, value) for key, value in row.items()}
                   for row in rows(stage / path)] for name, path in names.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='regenerate local candidate and reports')
    parser.add_argument('--strict', action='store_true', help='return the full M4 content exit status')
    args = parser.parse_args()
    inputs = upstream()
    output, xp = compile_tables(inputs)
    cases = check_survey(output)
    rejected = negative_tests(inputs, output)
    with tempfile.TemporaryDirectory(dir=HERE, prefix='join-') as temp:
        stage = shutil.copytree(BASE, Path(temp) / 'joined')
        for name, expected in output.items():
            require(not (stage / name).exists(), f'upstream now owns {name}, review overlay')
            emit(stage / name, expected)
            require(rows(stage / name) == expected, f'{name}: round trip')
            if not args.write:
                require((HERE / name).read_bytes() == (stage / name).read_bytes(), f'{name}: candidate drift')
        code, audit, errors = inspect(stage)
        merged = audit['candidate']
        report = dict(counts={k: len(v) for k, v in output.items()}, xp=xp,
                      surveyByOwnedMask=cases, chapterRejected=rejected, contentRejected=errors,
                      strictExit=code, remaining=merged['codes'], sourceCount=len(merged['sources']),
                      unchangedItemSources=True)
        sidecar = 'QuestCatalog.json'
        for name, data in [('report.json', report), ('content-report.json', audit), (sidecar, export_quests(stage))]:
            put(stage / name, json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        if args.write:
            for name in [*output, 'report.json', 'content-report.json', sidecar]:
                put(HERE / name, (stage / name).read_text(encoding='utf8'))
        else:
            require((stage / sidecar).read_bytes() == (HERE / sidecar).read_bytes(), 'QuestCatalog.json drift')
        print(json.dumps({k: report[k] for k in ('counts', 'strictExit', 'remaining', 'sourceCount')}))
        print(f"{xp['routes']} XP paths; 32 survey subsets; {len(errors) + len(rejected)} rejected samples.")
        return code if args.strict else 0


if __name__ == '__main__':
    sys.exit(main())
