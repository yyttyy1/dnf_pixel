"""Run semantic input scripts against CostAdapter, EventBridge and SkillTimeline in memory."""
import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
from scenarios import BC, DERIVED, NO_ATTACK, scripts, spec_for

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
TEMP = PLAN.parents[1] / 'tmp/sword-input-branches'
module = importlib.util.spec_from_file_location('adapter', PLAN / 'cost-adapter/check.py')
adapter = importlib.util.module_from_spec(module)
module.loader.exec_module(adapter)
load, require = adapter.load, adapter.require


def gather():
    rows, costs, _, times, bridges = adapter.prepare()
    prior = load(PLAN / 'cost-adapter/report.json')['skills']
    control = load(PLAN / 'skill-timeline-probe/report.json')['battleControl']
    preview = load(PLAN / 'sword-soul-skill-preview/candidates.json')['candidates']
    items = {s['number']: s for s in preview if s['batch'] in 'ABC'}
    require(len(items) == 30 and set(costs) == set(prior) == {s['id'] for s in items.values()}, 'active scope')
    require({s['id'] for s in items.values() if s['crossClass']} == {'ss_soul_grip'} and
            {s['id'] for s in items.values() if s['scope'] == 'above_cap'} == {'ss_formless_cut'}, 'special gates')
    cases, actions = {}, {}
    defs = {r['id']: r['config'] for r in rows if 'config' in r}
    for code, item in sorted(items.items()):
        key = item['id']
        require(prior[key] == dict(costs[key], fixtureStatus='PASS'), key + ' cost report differs')
        timing, definition = times[key], defs[key]['skills'][0]
        require(definition['id'] == item['sourceId'] and definition['interruptible'] and not definition['guard'],
                key + ' guard or interruption requires review')
        actions[code] = s = spec_for(item, costs[key]['intent'])
        require(list(s['phases']) == timing['segments'] and s['total'] == timing['totalMs']
                and s['cancel'] == timing['cancelWindowMs'], key + ' timeline')
        require(bool(timing['hitMs']) == (code not in NO_ATTACK and code != 'A11'), key + ' attack applicability')
        for a, b in zip(defs[key]['animations'], item['phases'], strict=True):
            require(a['frameMs'] == b['durationMs'] and a['id'] == b['anim'], key + ' phases')
        require(list(s['phases'].values()) == [sum(p['durationMs'] for p in item['phases'][:i])
                for i in range(len(item['phases']))], key + ' phase offset')
        cases[code] = scripts(code, s, timing['hitMs'], control['mp'])
    suite = dict(rows=rows, actions=actions, fixtureMp=control['mp'], fixtureSeconds=control['cooldown'],
                 trials=[trial for group in cases.values() for trial, _ in group.values()])
    return suite, cases, items, times, bridges


def validate(code, name, trial, expected, trace, spec, timing, bridge, mp):
    label = trial['key']
    log = trace['log']
    own = [e for e in log if e['skill'] == code]
    counts = Counter(e['kind'] for e in own)
    counts.update(e['kind'] + ':' + e['detail'] for e in own if e['detail'])
    for prop in ('current', 'mp'):
        require(trace[prop] == expected[prop], f"{label}: {prop}={trace[prop]}, expected {expected[prop]}")
    for kind, n in expected['counts'].items():
        require(counts[kind] == n, f'{label}: {kind} {counts[kind]} != {n}')
    if not counts['ActionStarted']:
        require(trace['cooldown'] in (None, 0), label + ' failed start changed cooldown')
    if counts['SkillCancelled'] and counts['SkillEnded'] == 0:
        index = next(i for i, e in enumerate(own) if e['kind'] == 'SkillCancelled')
        require(not any(e['kind'] == 'Delivery' for e in own[index:]), label + ' stale delivery')
    if name == 'release':
        events = [e for e in own if e['kind'] == 'Delivery']
        for actual, ref in zip(events, bridge['events'], strict=True):
            require(actual['detail'] == f"{ref['segmentIndex']}/{ref['index']}/{ref['type']}" and
                    abs(actual['active'] - ref['activeMs']) < .001, label + ' delivery order or time')
        wall = [e['wall'] for e in own if e['kind'] in ('ActionStarted', 'SkillEnded')]
        require(wall[1] - wall[0] == timing['contactTotalMs'], label + ' duration')
        require(counts['FollowConsumed'] == len(spec['follow']), label + ' chain')
        effect = {'A02': 'Launch', 'A08': 'Rotate', 'A09': 'Push', 'A15': 'Burst'}.get(code)
        if effect:
            require(counts[effect] == 1, label + ' ' + effect)
    if name == 'turn-after-start':
        require(counts['SampleFacing:-1'] == 1, label + ' turned during counter')
    if name in ('miss', 'block', 'perfect', 'armored', 'immune'):
        require(not any(counts[k] for k in ('Hit', 'Interrupted', 'Grabbed', 'Rotate', 'Burst')), label + ' false positive')
    if name.startswith('skip-'):
        cutoff = spec['follow'][int(name[-1])-2][1]
        require(all(e['active'] < cutoff for e in own if e['kind'] == 'Delivery'), label + ' extra phase')
        require(own[-1]['active'] == cutoff + spec['recovery'], label + ' recovery duration')
    if name in ('retry', 'wave-retry', 'field-retry'):
        require(trace['cooldown'] == trace['occupants'] == trace['field'] == 0 and trace['mp'] == mp, label + ' reset')
    if name == 'pause':
        require([e['wall'] for e in own if e['kind'] in ('Pause', 'Resume')] == [own[0]['wall']]*2, label + ' pause')
    if code == 'A07' and (name.startswith('field-') or name in ('membership', 'replace')):
        require((trace['field'], trace['occupants']) == {'membership': (1, 1), 'replace': (2, 1)}.get(name, (0, 0)),
                label + ' stale membership')
    if name == 'dedup':
        require(counts['Hit:one'] == counts['Hit:two'] == len(timing['hitMs']), label + ' target uniqueness')
    if name == 'wrong-wave':
        require([e['kind'] for e in log if e['kind'] in ('StaleWave', 'Hit')] == ['StaleWave', 'StaleWave', 'Hit'],
                label + ' wave identity')
    if name in ('independent', 'switch'):
        other = 'A02' if code == 'A01' else 'A01'
        peer = [e for e in log if e['skill'] == other]
        require(sum(e['kind'] == 'Hit' for e in peer) == 1 and sum(e['kind'] == 'Rejected' for e in peer)
                == int(name == 'switch'), label + ' peer')
    if code in DERIVED:
        taken = sum(e['kind'] == 'StanceTaken' for e in log)
        require(taken == counts['ActionStarted'], label + ' stance consumption')
    if name.startswith('derive-'):
        require(sum(e['kind'] == 'Hit' and e['skill'] == name[-3:] for e in log) == 1, label + ' derived hit')


def run():
    suite, cases, items, times, bridges = gather()
    result = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-File', str(HERE / 'replay.ps1')],
                            input=json.dumps(suite), capture_output=True, encoding='utf-8', timeout=45)
    require(result.returncode == 0, result.stderr or result.stdout)
    traces = json.loads(result.stdout)
    require(list(traces) == [trial['key'] for trial in suite['trials']], 'trial coverage')
    TEMP.mkdir(parents=True, exist_ok=True)
    (TEMP / 'traces.json').write_text(json.dumps(traces, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for code, group in cases.items():
        spec = suite['actions'][code]
        key = spec['id']
        for name, (trial, expected) in group.items():
            validate(code, name, trial, expected, traces[trial['key']], spec, times[key], bridges[key], suite['fixtureMp'])
    return suite, cases, items, times, bridges, traces


def report(suite, cases, items, times, bridges, traces):
    stats = Counter(e['kind'] for t in traces.values() for e in t['log'])
    deps = ['catalog.json', 'sword-soul-skill-preview/candidates.json', 'cost-adapter/report.json',
            'cost-adapter/CostAdapter.cs', 'cost-adapter/check.py', 'skill-timeline-probe/check.py',
            'skill-timeline-probe/report.json', 'event-bridge/EventBridge.cs', 'event-bridge/report.json',
            '../../../Assets/Scripts/Combat/SkillTimeline.cs']
    hashes = {p: hashlib.sha256((PLAN / p).read_bytes()).hexdigest() for p in deps}
    # Include flattened source rules and phase lengths (without local paths).
    hashes['preparedRows'] = hashlib.sha256(json.dumps(suite['rows'], sort_keys=True).encode()).hexdigest()
    skills = {}
    for code, group in cases.items():
        spec, item = suite['actions'][code], items[code]
        key = spec['id']
        timings = times[key]
        release = group['release'][0]
        no = {}
        if code in NO_ATTACK:
            no['hit/miss/target-guard/break'] = NO_ATTACK[code]
        if code == 'A11':
            no['body-hit'] = '本体只有 wave_runner 请求，接受独立波的演练回执。'
        if code != 'A03':
            no['self-guard'] = '本动作没有持守段；被挡和精挡来自受击目标。' if code not in NO_ATTACK else '没有防御段。'
        if not spec['cancel']:
            no['window-cancel'] = '原末段窗口为 0。受击、禁用或演练强制终止仍有效。'
        if code not in NO_ATTACK:
            no['native-break'] = '未声明主动破招权；只测外部探针开启后目标可打断与抗打断的结果。'
        summary = dict(number=code, sourceId=item['sourceId'], name=item['name'], alias=item['alias'],
                       input=BC.get(code, item['input']), start=spec, release=release['steps'],
                       fixtureBinding='explicit-zero' if code in ('B01', 'B02') else 'probe-control',
                       bindingStatus='UNBOUND', referenceLevel=item['referenceLevel'],
                       hitMs=timings['hitMs'], noHitbox=not timings['hitMs'],
                       deliveries=len(bridges[key]['events']), notApplicable=no,
                       cases=list(group), status='PASS')
        skills[key] = summary
    return dict(schema=1, scope='Isolated input and outcome fixtures only; not a playable build or approved balance.',
        summary=dict(candidates=len(skills), trials=len(traces), bodyHitboxes=sum(len(v['hitMs']) for v in skills.values()),
                     releaseDeliveries=sum(v['deliveries'] for v in skills.values()),
                     windowCancel=sum(v['start']['cancel'] > 0 for v in skills.values()),
                     contactOutcomeTrials=5*sum('miss' in g for g in cases.values()), events=dict(sorted(stats.items()))),
        fixture=dict(mp=suite['fixtureMp'], seconds=suite['fixtureSeconds'], explicitZero=['B01', 'B02'],
                     defaultVersionCap=90, timing='active ms; 1 ms wall steps',
                     breakProbe='external only', contact='external only', input='semantic; no physical bindings'),
        inputsSHA256=hashes, skills=skills)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='write report after all assertions pass')
    parser.add_argument('--show', metavar='NUMBER:CASE', help='show script and actual trace, e.g. B03:stance-recovery')
    args = parser.parse_args()
    suite, cases, items, times, bridges, traces = run()
    data = report(suite, cases, items, times, bridges, traces)
    path = HERE / 'report.json'
    if args.write:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    require(load(path) == data, 'Saved report differs from this replay')
    if args.show:
        require(args.show in traces, 'Unknown script; see skills[].cases in report.json')
        code, name = args.show.split(':')
        trial, expected = cases[code][name]
        print(json.dumps(dict(script=trial, expected=expected, trace=traces[args.show]), indent=2, ensure_ascii=False))
    else:
        print('PASS isolated semantic inputs:', json.dumps(data['summary']))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        sys.exit(f'FAIL: {exc}')
