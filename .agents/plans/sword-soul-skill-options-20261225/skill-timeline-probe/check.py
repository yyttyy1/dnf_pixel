"""Replay detached candidate definitions against the project's actual C# combat timeline."""
import argparse
import csv
import json
import math
import struct
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
TEMP = PLAN.parents[1] / 'tmp' / HERE.name
REPORT = HERE / 'report.json'
TABLES = dict(A='batch-common/skills.csv', B='batch-flow-mid/candidates.csv', C='batch-high/candidates.csv')


def require(ok, why):
    if not ok:
        raise ValueError(why)


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def f32(value):
    # The engine multiplies normalized time and duration as System.Single.
    return struct.unpack('f', struct.pack('f', value))[0]


def read_tracks():
    tracks = {}
    for row in load(PLAN / 'batch-common/timeline.json'):
        tracks[row['skillId']] = [(p['anim'], p['startMs'], p['durationMs'], p['phase']) for p in row['phases']]
    for file in ['batch-flow-mid/timelines.csv', 'batch-high/motions.csv']:
        with (PLAN / file).open(encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                seq = tracks.setdefault(r['SkillId'], [])
                require(len(seq) + 1 == int(r['SegmentIndex']), r['SkillId'] + ' segment order')
                seq.append((r['Anim'], int(r['StartMs']), int(r['DurationMs']), r.get('Id')))
    return tracks


def prepare(entry, track):
    sid, batch = entry['sourceId'], entry['batch']
    require(entry['file'] == TABLES[batch] and entry['id'] == sid.replace('swordsman_', 'ss_', 1), sid)
    r = load((PLAN / entry['file']).parent / 'rules' / (sid + '.json'))
    require(sid == r['skillId'] and r['placeholder'] and r['awakeningExcluded'], sid + ' wrong rule')
    require(r.get('mpCost', 0) == r.get('cooldownSeconds', 0) == 0, sid + ' review non-placeholder cost')
    definition = {k:r[k] for k in ('kind', 'target', 'facing', 'moveAllowed', 'interruptible', 'guard')}
    definition.update(id=sid, segments=[])
    animations, expected = [], []
    total, events = 0, 0
    for i, (s, (anim, start, length, phase)) in enumerate(zip(r['segments'], track, strict=True), 1):
        window = s.get('cancelWindowMs', 0)
        require(i == s['index'] and anim == s['anim'] and phase in (None, s['id']) and start == total
                and length > 0 and s['durationScale'] == 1 and 0 <= window <= length, f'{sid}/{i} timing')
        require(s['chain'] == ('end' if i == len(track) else 'next') and (not window or i == len(track)),
                f'{sid}/{i} branching')
        # One timing token per segment, never an assertion that an animation file exists.
        animations.append(dict(id=anim, frames=[anim], frameMs=length))
        seg = {k:s[k] for k in ('id', 'anim', 'chain', 'carrier', 'durationScale')}
        seg.update(cancelWindow=window / 1000, events=[])
        for e in sorted((e for e in r['events'] if e['segmentIndex'] == i), key=lambda e:e['index']):
            require(0 <= e['at'] <= 1 and e['index'] == len(seg['events']) + 1, f'{sid}/{i} event')
            event = {k:e[k] for k in ('type', 'active', 'at', 'ref', 'hitstopMs', 'shape', 'damage') if k in e}
            if e['type'] == 'hitbox':
                event.update(size=[e['sizeW'], e['sizeH']], offset=[e['offsetX'], e['offsetY']])
                if e['active']:
                    local = e['at'] * length
                    expected.append((s['id'], e['index'], local, total + local, e['hitstopMs'],
                                     total + f32(f32(e['at']) * length)))
            seg['events'].append(event)
            events += 1
        definition['segments'].append(seg)
        total += length
    require(events == len(r['events']), sid + ' missing event')
    return dict(animations=animations, skills=[definition]), sorted(expected, key=lambda e:e[3]), r


def check_trace(trace, r, track, hits):
    segments = [s['id'] for s in r['segments']]
    durations = [d for _, _, d, _ in track]
    pauses = {}
    for segment, index, local, t, stop, engine_t in hits:
        pauses[t] = max(pauses.get(t, 0), stop if trace['contact'] else 0)
    stopped = sum(pauses.values())
    end = sum(durations) + stopped
    for name, step in [('fine', 1), ('ticks', f32(1000/120)), ('burst', end)]:
        actual = trace[name]
        label = f"{r['skillId']} contact={trace['contact']} {name}"
        require(abs(actual['wall'] - math.ceil(end / step) * step) < .001, label + ' duration')
        require(abs(actual['paused'] - stopped) < .001, label + ' hitstop')
        if name != 'burst':
            require(actual['segments'] == segments and actual['durations'] == durations, label + ' segments')
        require(len(actual['hits']) == len(hits), label + ' count')
        for got, (phase, index, local, t, stop, engine_t) in zip(actual['hits'], hits):
            require((got['id'], got['index'], got['hitstopMs']) == (phase, index, stop), label + ' order')
            require(abs(got['local'] - local) < .001, label + ' event time')
            wall = engine_t + sum(n for at, n in pauses.items() if at < t)
            observed = max(1, math.ceil(wall / step)) * step
            require(abs(got['wall'] - observed) < .001, label + f" expected {observed}, got {got['wall']}")
    return stopped


def run():
    entries = [s for s in load(PLAN / 'catalog.json')['skills'] if s['batch'] != 'D']
    require(Counter(s['batch'] for s in entries) == {'A':15, 'B':8, 'C':7}, 'unexpected candidate scope')
    tracks = read_tracks()
    require(len(tracks) == len(entries) and set(tracks) == {s['sourceId'] for s in entries}, 'track coverage')
    cases = [prepare(e, tracks[e['sourceId']]) for e in entries]
    proc = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-File', str(HERE / 'probe.ps1')],
                          input=json.dumps([config for config, _, _ in cases]), capture_output=True,
                          encoding='utf-8', timeout=60)
    require(proc.returncode == 0, proc.stderr or proc.stdout)
    raw = json.loads(proc.stdout)
    TEMP.mkdir(exist_ok=True, parents=True)
    (TEMP / 'traces.json').write_text(json.dumps(raw, indent=2) + '\n', encoding='utf-8')
    skills, ignored, hooks = {}, Counter(), Counter()
    for e, (_, hits, r), cast in zip(entries, cases, raw['casts'], strict=True):
        key, sid = e['id'], e['sourceId']
        require(cast['id'] == sid and key not in skills, key + ' wrong result')
        require([t['contact'] for t in cast['traces']] == [False, True], key + ' replay coverage')
        track = tracks[sid]
        window = r['segments'][-1].get('cancelWindowMs', 0)
        require(window == cast['window'] and abs(cast['tick'] - 1000/120) < .001, key + ' units')
        miss, hit = cast['traces']
        check_trace(miss, r, track, hits)
        freeze = check_trace(hit, r, track, hits)
        require(cast['fixture']['cooldownAfterHitMs'] == 1 + freeze, key + ' frozen cooldown')
        unsupported = Counter(x['type'] for x in r['events'] if x['active'] and x['type'] != 'hitbox')
        ignored.update(unsupported)
        hooks.update([r['resourceHook']])
        skills[key] = dict(sourceId=sid, batch=e['batch'], name=e['name'], timelineStatus='PASS',
                           segments=hit['fine']['segments'], events=len(r['events']),
                           hitMs=[round(h[3], 4) for h in hits], hitstopMs=freeze,
                           missObserved1Ms=[a['wall'] for a in miss['fine']['hits']],
                           missObserved120HzMs=[round(a['wall'], 4) for a in miss['ticks']['hits']],
                           contactObserved120HzMs=[round(a['wall'], 4) for a in hit['ticks']['hits']],
                           totalMs=miss['fine']['wall'], contactTotalMs=hit['fine']['wall'],
                           cancelWindowMs=window, unsupportedEvents=dict(sorted(unsupported.items())),
                           resourceHook=r['resourceHook'], resourceStatus='UNBOUND' if r['resourceHook'] != 'none'
                           else 'NO_HOOK', fixtureStatus='PASS',
                           contactStatus='CALLBACK_ONLY' if hits else 'NO_HITBOX')
    summary = dict(candidates=len(skills), segments=sum(len(s['segments']) for s in skills.values()),
                   events=sum(s['events'] for s in skills.values()), hitboxes=sum(len(s['hitMs']) for s in skills.values()),
                   positiveWindows=sum(s['cancelWindowMs'] > 0 for s in skills.values()),
                   unsupportedEvents=dict(sorted(ignored.items())), resourceHooks=hooks,
                   noHitbox=[k for k, s in skills.items() if not s['hitMs']])
    return dict(schema=1, scope='SkillTimeline timing only; no collision, action registration, art or audio',
                fixture='CD and adapter MP use the control pair on isolated objects only',
                battleControl=raw['control'], summary=summary, skills=skills)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh the package report after a successful replay')
    args = parser.parse_args()
    try:
        data = run()
        if args.write:
            REPORT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        require(load(REPORT) == data, 'report.json differs from replay')
        print('PASS SkillTimeline only:', json.dumps(data['summary']))
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as err:
        sys.exit(f'FAIL: {err}')
