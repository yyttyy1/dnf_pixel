"""Read-only v2 shape preflight. --write refreshes only this folder's report.json."""
import argparse
import csv
import hashlib
import json
import math
import subprocess
from copy import deepcopy
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
M4 = ROOT / '.agents/plans/m4/data-bridge/candidate'
SCALE = 'segments[].durationScale'
CARRIER = 'segments[].carrier'
ACTIVE = 'segments[].events[].active'
SLOTS = {SCALE, CARRIER, ACTIVE}
# Explicit effect ownership, independent of item name, amount and identifier.
EQUIPMENT = {
    'Build': {'AddMaxHp', 'AddMaxMp', 'AddAttack', 'DamageReduction',
              'DamageTakenPercent', 'CooldownReductionPercent'},
    'BasicHit': {'RestoreMp'}, 'ChaseHit': {'RefundCooldownMs'},
    'PerfectBlock': {'EmpowerNextBreakPercent'},
}
RESERVED = set.union(*EQUIPMENT.values()) | {'cooldown', 'mp', 'charges', 'baseStats'}
TARGET = 'swordsman_edge_storm'


class Invalid(ValueError):
    def __init__(self, code, where):
        self.code = code
        super().__init__(f'{code}: {where}')


def require(ok, code, where):
    if not ok:
        raise Invalid(code, where)


def split(text):
    return [s.strip() for s in text.split('|') if s.strip()]


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def load(base):
    """Check CSV identities/order against the exported runtime projection before replay."""
    files = {}

    def rows(name):
        path = base / f'Config/{name}.csv'
        files[name] = sha(path)
        with path.open(encoding='utf-8-sig', newline='') as stream:
            return list(csv.DictReader(stream))

    export = base / 'Assets/Data/CombatConfig.json'
    data = json.loads(export.read_text(encoding='utf-8-sig'))
    anims = rows('Animation')
    require(data['animations'] == [dict(id=a['Id'], frames=split(a['Frames']),
            frameMs=float(a['FrameMs']), loop=a['Loop'] == '1') for a in anims],
            'ANIMATION_DRIFT', base)
    skills, segments, events = rows('Skill'), rows('SkillSegment'), rows('SkillEvent')
    require([s['id'] for s in data['skills']] == [r['Id'] for r in skills], 'SKILL_IDS', base)
    require(len(set(r['Id'] for r in skills)) == len(skills), 'DUPLICATE_SKILL', base)
    count_s = count_e = 0
    for skill, r in zip(data['skills'], skills):
        sid = r['Id']
        require(skill['overrideSlots'] == split(r['OverrideSlots']) and
                skill['name'] == r['Name'] and skill['class'] == r['Class'] and
                skill['mp'] == float(r['Mp']) and skill['cooldown'] == float(r['Cooldown']),
                'SKILL_DRIFT', sid)
        parts = sorted((s for s in segments if s['SkillId'] == sid), key=lambda s: int(s['Index']))
        require(len(parts) == len(skill['segments']) > 0, 'SEGMENT_COUNT', sid)
        for i, (part, seg) in enumerate(zip(parts, skill['segments']), 1):
            count_s += 1
            loc = f'{sid}#{i}'
            require(int(part['Index']) == i and seg['id'] == part['Id'] and
                    seg['anim'] == part['Anim'] and seg['carrier'] == part['Carrier'] and
                    seg['chain'] == part['Chain'] == ('end' if i == len(parts) else 'next') and
                    seg['durationScale'] == float(part['DurationScale']) and
                    seg['cancelWindow'] == float(part['CancelWindow'] or 0), 'SEGMENT_DRIFT', loc)
            hits = sorted((e for e in events if e['SkillId'] == sid and int(e['SegmentIndex']) == i),
                          key=lambda e: int(e['Index']))
            require(len(hits) == len(seg['events']), 'EVENT_COUNT', loc)
            for j, (e, hit) in enumerate(zip(hits, seg['events']), 1):
                count_e += 1
                require(int(e['Index']) == j and e['Type'] == 'hitbox' and e['Active'] in ('0', '1'),
                        'EVENT_REVIEW', f'{loc}#{j}')
                expected = dict(at=float(e['At']), type=e['Type'], active=e['Active'] == '1',
                                shape=e['Shape'], size=[float(e['SizeW']), float(e['SizeH'])],
                                offset=[float(e['OffsetX']), float(e['OffsetY'])],
                                damage=float(e['Damage']), hitstopMs=float(e['HitstopMs'] or 0))
                if e['Ref']:
                    expected['ref'] = e['Ref']
                require(hit == expected, 'EVENT_DRIFT', f'{loc}#{j}')
    require(count_s == len(segments) and count_e == len(events), 'ORPHAN_ROW', base)
    modifiers = rows('Modifier')
    require(data['modifiers'] == [dict(id=m['Id'], operation=m['Operation'], trigger=m['Trigger'],
            condition=m['Condition'], value=float(m['Value']), cap=float(m['Cap'])) for m in modifiers],
            'MODIFIER_DRIFT', base)
    require([(item['id'], item['kind'], item['effectIds']) for item in data['items']] ==
            [(item['Id'], item['Kind'], split(item['EffectIds'])) for item in rows('Item')],
            'ITEM_EFFECT_DRIFT', base)
    return {key: data[key] for key in ('skills', 'animations', 'items', 'modifiers')}, files


def ownership(data):
    owners = {m['id']: [] for m in data['modifiers']}
    require(len(owners) == len(data['modifiers']), 'DUPLICATE_MODIFIER', 'Modifier')
    for item in data['items']:
        for mid in item['effectIds']:
            require(item['kind'] == 'equipment' and mid in owners, 'ITEM_EFFECT', item['id'])
            owners[mid].append(item['id'])
    for m in data['modifiers']:
        op = m['operation']
        require(op not in SLOTS, 'MODIFIER_SHAPE_CONFLICT', m['id'])
        require(op in EQUIPMENT.get(m['trigger'], set()), 'UNKNOWN_EFFECT', m['id'] + ':' + op)
        require(owners[m['id']], 'UNUSED_EFFECT', m['id'])
    for skill in data['skills']:
        slots = skill['overrideSlots']
        require(len(set(slots)) == len(slots), 'DUPLICATE_SLOT', skill['id'])
        for field in slots:
            require(field not in RESERVED, 'EQUIPMENT_CONFLICT', skill['id'] + ':' + field)
            require(field in SLOTS, 'UNKNOWN_SLOT', skill['id'] + ':' + field)
    return [{**m, 'equipment': owners[m['id']]} for m in data['modifiers']]


def sample(skill, field=SCALE, factor=0.5):
    """One in-memory test item. Its only operation is scaling one existing segment."""
    require(field not in RESERVED, 'EQUIPMENT_CONFLICT', field)
    require(field in skill['overrideSlots'], 'NOT_WHITELISTED', field)
    require(field == SCALE, 'NOT_PROBED', field)
    require(math.isfinite(factor) and factor > 0, 'SCALE', factor)
    result = deepcopy(skill)
    wave, = [seg for seg in result['segments'] if seg['id'] == 'wave']
    wave['durationScale'] *= factor
    return result


def verify_delta(before, after):
    # Compare by segment and stable event index. A duration-only patch cannot drop,
    # disable, retime, reorder or silently compensate the damage of any event.
    require([s['id'] for s in before['segments']] == [s['id'] for s in after['segments']],
            'SEGMENT_ORDER', before['id'])
    for old, new in zip(before['segments'], after['segments']):
        require(len(old['events']) == len(new['events']), 'EVENT_LOST', old['id'])
        for i, (a, b) in enumerate(zip(old['events'], new['events']), 1):
            for key in ('active', 'at', 'hitstopMs'):
                require(a[key] == b[key], 'EVENT_' + key.upper(), f"{old['id']}#{i}")
    restored = deepcopy(after)
    for old, new in zip(before['segments'], restored['segments']):
        if new['id'] == 'wave':
            require(new['durationScale'] * 2 == old['durationScale'], 'SCALE_DRIFT', old['id'])
            new['durationScale'] = old['durationScale']
    require(restored == before, 'UNAUTHORIZED_CHANGE', before['id'])


def timeline(data, skill, connect):
    durations = {a['id']: len(a['frames']) * a['frameMs'] for a in data['animations']}
    wall = paused = 0
    hits, segments = [], []
    for s in skill['segments']:
        ms = durations[s['anim']] * s['durationScale']
        require(0 < ms < math.inf and 0 <= s['cancelWindow'] * 1000 <= ms, 'DURATION', s['id'])
        require(s['carrier'] == 'actor', 'CARRIER_REVIEW', s['id'])
        segments.append(dict(id=s['id'], durationMs=ms, carrier=s['carrier'],
                             cancelMs=s['cancelWindow'] * 1000, events=s['events']))
        events = sorted(enumerate(s['events'], 1), key=lambda e: e[1]['at'])
        for at, group in groupby(events, key=lambda e: e[1]['at']):
            freeze = 0
            for i, hit in group:
                require(0 <= at <= 1 and hit['hitstopMs'] >= 0, 'EVENT_RANGE', s['id'])
                if hit['active']:
                    hits.append(dict(segment=s['id'], index=i, duration=ms, local=at * ms,
                                     wall=wall + at * ms, hitstopMs=hit['hitstopMs']))
                    if connect:
                        freeze = max(freeze, hit['hitstopMs'])
            wall += freeze
            paused += freeze
        wall += ms
    return dict(wall=wall, paused=paused, events=hits, segments=segments)


def run_probe(configs):
    cases = [{k: data[k] for k in ('skills', 'animations')} for data in configs]
    proc = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-File', str(HERE / 'probe.ps1')],
                          input=json.dumps(cases), capture_output=True, text=True, encoding='utf8', timeout=60)
    require(proc.returncode == 0, 'CSHARP', proc.stderr)
    results = json.loads(proc.stdout)
    require(len(results) == 2 * sum(len(c['skills']) for c in cases), 'PROBE_COUNT', len(results))
    return iter(results)


def verify_run(expected, run, sid, connect):
    require((run['id'], run['connect']) == (sid, connect), 'PROBE_CASE', sid)
    require(len(run['events']) == len(expected['events']), 'CALLBACK_COUNT', sid)
    order = [f"{h['segment']}:{h['index']}" for h in expected['events']]
    require(run['order'] == order, 'BURST_ORDER', sid)
    for old, new in zip(expected['events'], run['events']):
        for k in ('segment', 'index', 'hitstopMs'):
            require(old[k] == new[k], 'CALLBACK_' + k.upper(), sid)
        for k in ('duration', 'local', 'wall'):
            require(abs(old[k] - new[k]) <= (0.1251 if k == 'wall' else 0.001), 'TIME_' + k, sid)
    require(abs(expected['paused'] - run['paused']) < 0.001, 'FREEZE', sid)
    require(abs(expected['wall'] - run['wall']) <= 0.1251, 'FINISH', sid)


def inspect(data, runs):
    effects = ownership(data)
    coverage = []
    for skill in data['skills']:
        row = {k: skill[k] for k in ('id', 'name', 'overrideSlots')}
        for connect in (False, True):
            expected = timeline(data, skill, connect)
            actual = next(runs)
            verify_run(expected, actual, skill['id'], connect)
            row['allHit' if connect else 'allMiss'] = dict(
                wallMs=actual['wall'], freezeMs=actual['paused'],
                callbackMs=[e['wall'] for e in actual['events']], burstOrder=actual['order'])
        row['segments'] = expected['segments']
        row['declaredTargets'] = {s: (sum(len(seg['events']) for seg in row['segments'])
                                  if s == ACTIVE else len(row['segments'])) for s in skill['overrideSlots']}
        coverage.append(row)
    segments = [s for row in coverage for s in row['segments']]
    counts = dict(skills=len(coverage), segments=len(segments),
                  events=sum(len(s['events']) for s in segments),
                  multiHitSegments=sum(len(s['events']) > 1 for s in segments),
                  equipment=sum(item['kind'] == 'equipment' for item in data['items']),
                  modifiers=len(effects),
                  declaredTargets={slot: sum(row['declaredTargets'].get(slot, 0) for row in coverage)
                                   for slot in sorted(SLOTS)})
    return dict(counts=counts, skills=coverage, equipmentEffects=effects, conflicts=[])


def counterexamples(data, skill, changed):
    results = {}

    def reject(label, code, test):
        try:
            test()
        except Invalid as exc:
            require(exc.code == code, 'WRONG_REJECTION', str(exc))
            results[label] = str(exc)
        else:
            raise Invalid('BAD_CASE_ACCEPTED', label)

    reject('改伤害', 'NOT_WHITELISTED', lambda: sample(skill, 'segments[].events[].damage'))
    restricted = {**skill, 'overrideSlots': [ACTIVE]}
    reject('缺目标技能授权', 'NOT_WHITELISTED', lambda: sample(restricted))
    reject('段时长清零', 'SCALE', lambda: sample(skill, factor=0))
    reject('用护石返还冷却', 'EQUIPMENT_CONFLICT', lambda: sample(skill, 'RefundCooldownMs'))
    conflict = deepcopy(data)
    conflict['skills'][0]['overrideSlots'].append('RestoreMp')
    reject('白名单越权放行回蓝', 'EQUIPMENT_CONFLICT', lambda: ownership(conflict))
    conflict = deepcopy(data)
    conflict['modifiers'][0]['operation'] = SCALE
    reject('装备直接改段时长', 'MODIFIER_SHAPE_CONFLICT', lambda: ownership(conflict))
    conflict['modifiers'][0]['operation'] = 'NewUnknownOperation'
    reject('未审新效果', 'UNKNOWN_EFFECT', lambda: ownership(conflict))
    broken = deepcopy(changed)
    wave = next(s for s in broken['segments'] if s['id'] == 'wave')
    wave['events'].pop(1)
    reject('删除第二击', 'EVENT_LOST', lambda: verify_delta(skill, broken))
    for key, value in [('active', False), ('at', 0), ('hitstopMs', 0), ('damage', 0)]:
        broken = deepcopy(changed)
        wave = next(s for s in broken['segments'] if s['id'] == 'wave')
        wave['events'][1][key] = value
        code = 'UNAUTHORIZED_CHANGE' if key == 'damage' else 'EVENT_' + key.upper()
        reject('仅加速却改写 ' + key, code, lambda: verify_delta(skill, broken))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='write the validated local report')
    parser.add_argument('--compare-play', action='store_true', help='also check the optional M4 play snapshot')
    args = parser.parse_args()
    official, hashes = load(ROOT)
    candidate, m4_hashes = load(M4)
    if args.compare_play:
        path = ROOT / '.agents/tmp/m4-play-world-join/Project/Assets/Data/CombatConfig.json'
        play = json.loads(path.read_text(encoding='utf-8-sig'))
        for k, value in candidate.items():
            require(play[k] == value, 'M4_PLAY_DRIFT', k)
        print('PASS play snapshot:', ', '.join(candidate))

    before, = [s for s in candidate['skills'] if s['id'] == TARGET]
    after = sample(before)
    verify_delta(before, after)
    rejected = counterexamples(candidate, before, after)
    modified = {**candidate, 'skills': [after]}
    runs = run_probe([official, candidate, modified])
    report = {
        'scope': '只读预检。白名单不等于已支持；无装备/存档冻结、数值提案或游戏接入。',
        'sha256Lf': {'Config': hashes, 'm4/candidate/Config': m4_hashes,
                     'SkillTimeline.cs': sha(ROOT / 'Assets/Scripts/Combat/SkillTimeline.cs')},
        'official': inspect(official, runs), 'm4Candidate': inspect(candidate, runs),
        'fixture': {'source': 'm4Candidate', 'skill': TARGET, 'segment': 'wave',
                    'slot': SCALE, 'testFactor': 0.5, 'after': inspect(modified, runs)['skills'][0]},
        'rejections': rejected,
    }
    for key in ('official', 'm4Candidate'):
        print(key, report[key]['counts'])
    print('PASS C# timelines, one test item, rejected cases:', len(rejected))
    output = HERE / 'report.json'
    text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if args.write:
        output.write_text(text, encoding='utf-8', newline='\n')
        print('Wrote', output)
    else:
        require(output.read_text(encoding='utf-8') == text, 'REPORT_DRIFT', 'inspect before refreshing')
        print('PASS report.json')


if __name__ == '__main__':
    main()
