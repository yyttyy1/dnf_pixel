"""Build a detached geometry replay from fresh EventBridge deliveries, without writing upstream."""
import argparse
import importlib.util
import json
from collections import Counter
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
TMP = PLAN.parents[1] / 'tmp/sword-spatial-preview'
BRIDGE = PLAN / 'event-bridge'
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('bridge', BRIDGE / 'check.py')
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)
load, require = bridge.load, bridge.require


def run(command, payload=None):
    proc = subprocess.run(command, input=json.dumps(payload) if payload is not None else None,
                          encoding='utf-8', capture_output=True, timeout=55, cwd=HERE)
    require(proc.returncode == 0, proc.stderr or proc.stdout)
    return json.loads(proc.stdout)


def build():
    fixture = load(HERE / 'fixtures.json')
    require(fixture['scope'] == 'EXTERNAL_TEST_ONLY', 'external fixtures required')
    prior = bridge.prior
    entries = [s for s in load(PLAN / 'catalog.json')['skills'] if s['batch'] in prior.TABLES]
    tracks = prior.read_tracks()
    hints = bridge.movement_hints()
    reference = load(BRIDGE / 'report.json')['skills']
    art = {row['group_id']: row['contacts'] for row in load(PLAN / 'motion-runtime/motion.json')['groups']}
    cases = [prior.prepare(s, tracks[s['sourceId']]) for s in entries]
    raw = run(['pwsh', '-NoProfile', '-NonInteractive', '-File', str(BRIDGE / 'replay.ps1')],
              [cfg for cfg, _, _ in cases])
    counts, used, profiles = Counter(), set(), []
    for entry, (_, _, rule), replay in zip(entries, cases, raw, strict=True):
        sid, key = entry['sourceId'], entry['id']
        track = tracks[sid]
        bridge.verify(replay, rule, track)
        miss, hit = replay['samples'][0], replay['samples'][3]
        rows = []
        require(reference[key]['sourceId'] == sid, key)
        for event, contact, saved in zip(miss['full'], hit['full'], reference[key]['events'], strict=True):
            i, j, kind = event['segmentIndex'], event['index'], event['type']
            tag = f'{key}/{i}/{j}'
            require(all(event[k] == saved[k] for k in ('segmentIndex', 'index', 'type', 'ref', 'activeMs'))
                    and contact['wallMs'] == saved['contactMs'], tag + ' stale bridge report')
            counts[kind] += 1
            if kind not in ('lunge', 'projectile', 'hitbox'):
                continue
            row = dict(slot=f'{i}/{j}', kind=kind, ms=event['activeMs'], ref=event['ref'])
            if kind == 'lunge':
                hint = hints.get((sid, i))
                require(saved['motionHint'] == hint, tag + ' hint differs')
                _, start, duration, _ = track[i-1]
                row['endMs'] = start + duration
                require(row['ms'] < row['endMs'], tag + ' no motion interval')
                if hint is None:
                    require(entry['batch'] == 'A', tag + ' no table value')
                    row.update(dx=fixture['deltaByEvent'][tag], source=fixture['scope'])
                    used.add(tag)
                else:
                    field = {'B': 'ForwardPx', 'C': 'DeltaXPx'}[entry['batch']]
                    row.update(dx=hint[field], source=field)
            elif kind == 'projectile':
                row.update(fixture['waves'][tag])
                used.add(tag)
            else:
                src = next(e for e in rule['events'] if (e['segmentIndex'], e['index']) == (i, j))
                require(src['damage'] == 0 and src['shape'] in ('circle', 'rect'), tag + ' unexpected hitbox')
                row.update({k: src[k] for k in ('shape', 'offsetX', 'offsetY', 'sizeW', 'sizeH')})
            rows.append(row)
        if any(e['kind'] != 'hitbox' for e in rows):
            feet = art[key]
            profiles.append(dict(id=key, batch=entry['batch'], name=rule['name'], events=rows,
                                 duration=miss['end'], visualFootDelta=feet[-1][3] - feet[0][3]))
    require(len(entries) == len(reference) == 30 and len(profiles) == 12, 'scope')
    require(counts == dict(hitbox=47, lunge=13, projectile=2, vfx=40, sfx=45), 'source counts')
    require(used == set(fixture['deltaByEvent']) | set(fixture['waves']), 'unused fixture')
    return dict(pointY=fixture['pointY'], depth=fixture['depthTolerance'], profiles=profiles,
                bridge=dict(skills=len(raw), runs=sum(len(r['samples']) for r in raw), counts=dict(counts)))


def check(write, browser):
    data = build()
    TMP.mkdir(exist_ok=True, parents=True)
    result = run(['node', 'verify.cjs'], data)
    files = {'samples.js': 'const spatialSamples = ' + json.dumps(data, ensure_ascii=False, indent=2) + ';\n',
             'report.json': json.dumps(result, ensure_ascii=False, indent=2) + '\n'}
    for name, text in files.items():
        dest = HERE / name
        if write:
            dest.write_text(text, encoding='utf-8')
        require(dest.read_text(encoding='utf-8') == text, f'stale {name}')
    print('PASS geometry', result['summary'])
    if browser:
        print('PASS browser', run(['node', 'browser.cjs']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh local samples and report after verification')
    parser.add_argument('--browser', action='store_true', help='also test the offline viewer in Edge')
    args = parser.parse_args()
    try:
        check(args.write, args.browser)
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as err:
        sys.exit(f'FAIL: {err}')
