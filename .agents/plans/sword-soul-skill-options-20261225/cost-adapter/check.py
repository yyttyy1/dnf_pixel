"""Replay isolated cost bindings. No writes outside this package and its private traces."""
import argparse
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
TEMP = PLAN.parents[1] / 'tmp/sword-cost-adapter'
PROBE = PLAN / 'skill-timeline-probe'
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('probe', PROBE / 'check.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
load, require = probe.load, probe.require


def prepare():
    catalog = load(PLAN / 'catalog.json')
    probe_report = load(PROBE / 'report.json')['skills']
    bridge_report = load(PLAN / 'event-bridge/report.json')['skills']
    tracks = probe.read_tracks()
    entries = catalog['skills']
    require(Counter(s['batch'] for s in entries) == dict(A=15, B=8, C=7, D=22), 'catalog scope')
    excluded = {s['referenceRow'] for s in catalog['excluded']}
    require(len(excluded) == 3 and not excluded.intersection(s['referenceRow'] for s in entries), 'exclusions')
    require(len({s['id'] for s in entries}) == len(entries), 'duplicate ID')
    rows, skills, support = [], {}, {}
    for entry in entries:
        key, sid = entry['id'], entry['sourceId']
        row = {k: entry[k] for k in ('id', 'sourceId', 'batch', 'type')}
        rows.append(row)
        if entry['batch'] == 'D':
            support[key] = entry['type']
            continue
        row['config'], _, rule = probe.prepare(entry, tracks[sid])
        old, bridge = probe_report[key], bridge_report[key]
        status = {'none': 'NO_HOOK', 'on_start_success': 'UNBOUND'}[rule['resourceHook']]
        require(old['sourceId'] == bridge['sourceId'] == sid and
                old['resourceStatus'] == bridge['resourceStatus'] == status, key + ' upstream mismatch')
        mode = {'action': 'Cast', 'stance': 'EnterStance', 'chain': 'AttackChain', 'state': 'PlaceField'}[entry['type']]
        skills[key] = dict(sourceId=sid, batch=entry['batch'], type=entry['type'], intent=mode,
                           resourceHook=rule['resourceHook'], resourceStatus=status, bindingStatus='UNBOUND',
                           mpCost=None, cooldownSeconds=None)
    require(set(skills) == set(probe_report) == set(bridge_report), 'upstream skill coverage')
    return rows, skills, support, probe_report, bridge_report


def run():
    rows, skills, support, timing, bridge = prepare()
    proc = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-File', str(HERE / 'replay.ps1')],
                          input=json.dumps(rows), capture_output=True, encoding='utf-8', timeout=45)
    require(proc.returncode == 0, proc.stderr or proc.stdout)
    trace = json.loads(proc.stdout)
    control = load(PROBE / 'report.json')['battleControl']
    require(trace['fixtureOnly'] and trace['fixtureMp'] == control['mp'] and
            trace['fixtureSeconds'] == control['cooldown'], 'fixture control mismatch')
    require(trace['support'] == list(support), 'D support exercised as casts')
    total_events = 0
    for key, test in zip(skills, trace['tests'], strict=True):
        item = skills[key]
        require(test['id'] == key and test['intent'] == item['intent'], key + ' intent')
        require(test['peer'] != key and skills[test['peer']]['intent'] == 'Cast', key + ' isolation')
        require(test['starts'] == 3 and test['remainingMp'] == control['mp'], key + ' extra charge')
        require(test['cancelMs'] == control['cooldown'] * 1000 - 1 and
                test['afterHits'] == 1 + timing[key]['hitstopMs'], key + ' cooldown')
        expected = [f"{e['segmentIndex']}/{e['index']}/{e['type']}" for e in bridge[key]['events']]
        require(test['events'] == expected, key + ' event order/count')
        total_events += len(expected)
        item['fixtureStatus'] = 'PASS'
    modes = Counter(s['intent'] for s in skills.values())
    statuses = Counter(s['resourceStatus'] for s in skills.values())
    require(modes == dict(Cast=27, EnterStance=1, AttackChain=1, PlaceField=1), 'cast modes')
    require(statuses == dict(NO_HOOK=17, UNBOUND=13) and total_events == 147, 'coverage')
    TEMP.mkdir(exist_ok=True, parents=True)
    (TEMP / 'traces.json').write_text(json.dumps(trace, indent=2) + '\n', encoding='utf-8')
    return dict(schema=1, scope='Isolated only. No default values; support entries cannot start casts.',
                summary=dict(candidates=len(skills), sourceStatus=statuses, bindings={'UNBOUND': len(skills)},
                             intents=modes, supportOnly=len(support), fixtureEvents=total_events),
                contract=dict(key='ss_ ID', required=['mpCost', 'cooldownSeconds'], commit='on_start_success',
                              fixtureOnly=True, explicitZeroAllowed=True, missing='UNBOUND', support='SUPPORT_ONLY'),
                skills=skills, supportOnly=support)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh this package report after all checks')
    args = parser.parse_args()
    try:
        data = run()
        path = HERE / 'report.json'
        if args.write:
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        require(load(path) == data, 'report.json differs from replay')
        print('PASS isolated fixture:', json.dumps(data['summary']))
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(f'FAIL: {error}')
