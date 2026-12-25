"""Compile original combat types in memory and compare an independent event schedule."""
import argparse
import csv
import importlib.util
import itertools
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
TMP = PLAN.parents[1] / 'tmp/sword-event-bridge'
PROBE = PLAN / 'skill-timeline-probe'
# Reuse the validated data reader, not the prior result as an event oracle. No upstream files written.
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('prior', PROBE / 'check.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
require, load, f32 = prior.require, prior.load, prior.f32


def expected(rule, track, contact):
    events = sorted((e for e in rule['events'] if e['active']),
                    key=lambda e: (e['segmentIndex'], f32(e['at']), e['index']))
    stop = 0
    result = []
    for (segment, at), items in itertools.groupby(events, lambda e: (e['segmentIndex'], f32(e['at']))):
        _, start, duration, _ = track[segment - 1]
        local = f32(at * duration)
        group_stop = 0
        for e in items:
            result.append(dict(segmentIndex=segment, index=e['index'], type=e['type'], ref=e.get('ref'),
                               activeMs=start + local, wallMs=start + local + stop, localMs=local))
            if contact and e['type'] == 'hitbox':
                group_stop = max(group_stop, e['hitstopMs'])
        stop += group_stop
    return result, stop


def check_events(actual, expected_events, tag, step=None):
    require(len(actual) == len(expected_events), f'{tag}: count {len(actual)} vs {len(expected_events)}')
    for got, (cast, event) in zip(actual, expected_events, strict=True):
        msg = f"{tag}/{cast}/{event['segmentIndex']}/{event['index']}"
        require(got['cast'] == cast, msg + ' generation')
        for k in ('segmentIndex', 'index', 'type', 'ref'):
            require(got[k] == event[k], msg + ' ' + k)
        for k in ('activeMs', 'wallMs', 'localMs'):
            require(abs(got[k] - event[k]) < 0.0001, msg + ' ' + k)
        if step is not None:
            boundary = max(1, math.ceil(event['wallMs'] / step)) * step
            require(abs(got['observedMs'] - boundary) < 0.0001, msg + ' dispatch step')


def verify(row, rule, track):
    sid = rule['skillId']
    require(row['id'] == sid and len(row['samples']) == 6, sid + ' sample coverage')
    keys = itertools.product((False, True), (1, f32(1000/120), 60000))
    for sample, (contact, step) in zip(row['samples'], keys, strict=True):
        tag = f'{sid}/{contact}/{step}'
        require(sample['contact'] == contact and f32(sample['step']) == step, tag + ' mode')
        events, stopped = expected(rule, track, contact)
        end = sum(p[2] for p in track) + stopped
        require(abs(sample['freeze'] - stopped) < 0.001 and sample['checks'] == math.ceil(end/step),
                tag + ' freeze or step count')
        check_events(sample['full'], [(1, e) for e in events], tag, step)
        if step == 1:
            # A cancelled cast must leave no queued tail. New casts keep their own at=0 events.
            limits = {2:sample['cutoff'], 3:end-sample['window'], 4:0, 5:end}
            check_events(sample['lifecycle'], [(c, e) for c, limit in limits.items() for e in events
                                                if e['wallMs'] <= limit], tag + '/lifecycle')


def edge_case():
    # End-of-segment markers on both sides of a shared hitstop; no user or game config mutated.
    def evt(kind, stop=0, at=1, active=True):
        return dict(type=kind, at=at, active=active, hitstopMs=stop, ref=None if kind=='hitbox' else 'test')
    segments = [dict(id='a', anim='a', chain='next', durationScale=0.5, events=[
                    evt('sfx', at=0), evt('hitbox', 8), evt('projectile'), evt('hitbox', 13),
                    evt('lunge', active=False), evt('vfx')]),
                dict(id='b', anim='b', chain='end', durationScale=1, events=[
                    evt('sfx', at=0), evt('lunge', at=0.5)])]
    config = dict(animations=[dict(id=k, frames=[k], frameMs=100) for k in ('a','b')],
                  skills=[dict(id='boundary_fixture', segments=segments)])
    rule = dict(skillId='boundary_fixture', events=[dict(e,segmentIndex=i,index=j)
                for i,s in enumerate(segments,1) for j,e in enumerate(s['events'],1)])
    return config, rule, [('a',0,50,'a'),('b',50,100,'b')]


def movement_hints():
    hints = {}
    for path, field in [('batch-flow-mid/timelines.csv','ForwardPx'), ('batch-high/motions.csv','DeltaXPx')]:
        with (PLAN / path).open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                hints[row['SkillId'], int(row['SegmentIndex'])] = {field:int(row[field])}
    return hints


def run():
    entries = [s for s in load(PLAN / 'catalog.json')['skills'] if s['batch'] in prior.TABLES]
    tracks = prior.read_tracks()
    baseline = load(PROBE / 'report.json')
    require(len(entries) == 30 and set(baseline['skills']) == {s['id'] for s in entries}, 'candidate scope')
    cases = [prior.prepare(e, tracks[e['sourceId']]) for e in entries]
    edge, edge_rule, edge_track = edge_case()
    configs = [c for c, _, _ in cases] + [edge]
    proc = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-File', str(HERE / 'replay.ps1')],
                          input=json.dumps(configs), capture_output=True, encoding='utf-8', timeout=60)
    require(proc.returncode == 0, proc.stderr or proc.stdout)
    raw = json.loads(proc.stdout)
    verify(raw[-1], edge_rule, edge_track)
    hints = movement_hints()
    totals = Counter()
    steps = frozen = 0
    skills = {}
    for entry, (_, _, rule), row in zip(entries, cases, raw[:-1], strict=True):
        key, sid = entry['id'], entry['sourceId']
        verify(row, rule, tracks[sid])
        samples = row['samples']
        steps += sum(t['checks'] for t in samples)
        frozen += int(samples[3]['inFreeze'])
        prior_result = baseline['skills'][key]
        events = []
        for miss, hit in zip(samples[0]['full'], samples[3]['full'], strict=True):
            item = {k:miss[k] for k in ('segmentIndex','index','type','ref','activeMs')}
            item['contactMs'] = hit['wallMs']
            if item['type'] == 'lunge':
                item['motionHint'] = hints.get((sid,item['segmentIndex']))
            events.append(item)
        count = Counter(e['type'] for e in events)
        totals.update(count)
        require(count.pop('hitbox',0) == len(prior_result['hitMs']) and count == prior_result['unsupportedEvents']
                and samples[3]['end'] == prior_result['contactTotalMs'], key + ' previous report differs')
        skills[key] = dict(sourceId=sid, events=events, dispatched=dict(sorted(count.items())),
                           resourceStatus=prior_result['resourceStatus'])
    require(totals == dict(hitbox=47, sfx=45, vfx=40, lunge=13, projectile=2), 'coverage')
    TMP.mkdir(parents=True, exist_ok=True)
    (TMP / 'traces.json').write_text(json.dumps(raw, indent=1)+'\n', encoding='utf-8')
    return dict(schema=1, scope='Callback timing only. No collision, movement, projectile, audio or visual execution.',
                summary=dict(skills=len(entries), counts=dict(sorted(totals.items())), fullRuns=len(entries)*6,
                             stateComparisons=steps, lifecycleRuns=len(entries)*2, cancelledFrozen=frozen),
                missingBindings=dict(sfx='audio clip, playback routing', vfx='effect resource, anchor, lifetime',
                    lunge='motion curve and boundary policy; null motionHint means no structured distance',
                    projectile='entity definition, travel, despawn and collision policy'), skills=skills)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh verified report')
    args = parser.parse_args()
    try:
        data = run()
        path = HERE / 'report.json'
        if args.write:
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        require(load(path) == data, 'replay differs from report.json')
        print('PASS callbacks:', data['summary'])
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f'FAIL: {error}')
