"""Check design contracts here; let the real exporter and SkillTimeline check game data."""
import argparse
import copy
import csv
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TABLES = ('Animation', 'Skill', 'SkillSegment', 'SkillEvent')
PLAN = 'SkillId,Level,NoHiddenRewardId,CompanionUnlock,PreferredEmptySlot,Gate,WindowMs,BufferMs,DurationMs,HitAtMs,DamageSum,HitstopSumMs'
NAMES = {'swordsman_whirlwind': ('旋风', 20), 'swordsman_parry': ('招架', 40),
         'swordsman_skyfall': ('天落', 60), 'swordsman_edge_storm': ('刃风', 80)}
SLOTS = {'reserved.skill.' + key for key in 'fgh'}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def rows(path, expected=None):
    # The four legacy sources still contain BOMs; the new CSV files do not.
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        if expected:
            require(reader.fieldnames == expected, f'{path.name}: header mismatch')
        result = list(reader)
    require(result and all(None not in r and None not in r.values() for r in result),
            f'{path.name}: missing or malformed records')
    return result


def load():
    base = {k: rows(ROOT / 'Config' / (k + '.csv')) for k in TABLES}
    draft = {k: rows(HERE / (k + '.draft.csv'), list(base[k][0])) for k in TABLES}
    draft['Plan'] = rows(HERE / 'SkillPlan.csv', PLAN.split(','))
    draft['Levels'] = rows(HERE.parent / 'progression/CharacterProgression.draft.csv')
    draft['Ledger'] = (rows(HERE.parent / 'chapter-encounters/chapter1-experience-ledger.csv') +
                       rows(HERE.parent / 'regions/experience-ledger.csv'))
    return base, draft


def indexed(records, field):
    by_id = {r[field]: r for r in records}
    require(len(by_id) == len(records) and '' not in by_id, f'duplicate/empty {field}')
    return by_id


def unlock_at(draft, plan):
    # Required ledger rows only, counted in story order, including once-only shared branch keys.
    threshold = sum(int(r['ExpToNext']) for r in draft['Levels'][:int(plan['Level'])-1])
    xp = 0
    for reward in draft['Ledger']:
        if reward['Required'] != '1':
            continue
        after = xp + int(reward['XP'])
        if xp < threshold <= after:
            require(plan['NoHiddenRewardId'] == reward['RewardId'], f'{plan["SkillId"]}: unlock reward shifted')
            return dict(rewardId=reward['RewardId'], trigger=reward['Trigger'], xpBefore=xp, xpAfter=after)
        xp = after
    raise ValueError(f'{plan["SkillId"]}: insufficient required XP')


def validate(base, draft):
    plans = indexed(draft['Plan'], 'SkillId')
    skills = indexed(draft['Skill'], 'Id')
    require(skills.keys() == plans.keys() == NAMES.keys(), 'skill roster')
    levels = draft['Levels']
    require([int(r['Level']) for r in levels] == list(range(1, 91)), 'level sequence')
    unlocks = [(v[6:], int(r['Level'])) for r in levels for v in r['Unlocks'].split('|')
               if v.startswith('skill.')]
    expected = [(r['Id'], 1) for r in base['Skill']] + [(k, v[1]) for k, v in NAMES.items()]
    require(sorted(unlocks) == sorted(expected), 'skill unlock level, missing or repeated unlock')
    indexed(draft['Ledger'], 'RewardId')
    slots = [r['PreferredEmptySlot'] for r in plans.values() if r['PreferredEmptySlot']]
    require(len(slots) == 3 and set(slots) == SLOTS and not plans['swordsman_edge_storm']['PreferredEmptySlot'],
            'three reserved slots, fourth skill requires a choice')
    for name in ('SkillSegment', 'SkillEvent'):
        require({r['SkillId'] for r in draft[name]} == skills.keys(), f'{name}: foreign or absent skill')
    animations = indexed(draft['Animation'], 'Id')
    references = [s['Anim'] for s in draft['SkillSegment']]
    require(sorted(animations) == sorted(references), 'animation missing, orphaned or reused')
    require(all(a['Loop'] == '0' for a in animations.values()), 'looping skill animation')
    for key, skill in skills.items():
        plan = plans[key]
        level = int(plan['Level'])
        require((skill['Name'], level) == NAMES[key], f'{key}: name/level')
        unlock_at(draft, plan)
        require(plan['CompanionUnlock'].startswith('feature.') and
                plan['CompanionUnlock'] in levels[level-1]['Unlocks'].split('|'), f'{key}: companion unlock')
        parry = key == 'swordsman_parry'
        gate = ('after_perfect_guard', '300') if parry else ('free', '0')
        require((plan['Gate'], plan['WindowMs']) == gate and 0 < int(plan['BufferMs']) <= 180,
                f'{key}: gate/buffer')
        require(0 < int(skill['Mp']) <= int(levels[level-1]['BaseMp']) and float(skill['Cooldown']) > 0,
                f'{key}: cost outside unlock budget')
        require(skill['Class'] == 'swordsman' and skill['Kind'] == 'active' and skill['Charges'] == '1'
                and skill['Target'] == ('self' if key == 'swordsman_whirlwind' else 'direction')
                and skill['Facing'] == 'input' and skill['MoveAllowed'] == '0' and skill['Guard'] == '0'
                and skill['Interruptible'] == '1' and skill['OverrideSlots'] == base['Skill'][0]['OverrideSlots'],
                f'{key}: unsupported cast policy')
        segments = [r for r in draft['SkillSegment'] if r['SkillId'] == key]
        require([(s['Index'], s['Chain']) for s in segments] == [('1', 'next'), ('2', 'next'), ('3', 'end')]
                and all(s['Carrier'] == 'actor' and not s['CancelWindow'] for s in segments),
                f'{key}: broken chain or unsupported segment')
        hits = [r for r in draft['SkillEvent'] if r['SkillId'] == key]
        require(all(h['Index'] == str(i) and h['SegmentIndex'] == '2' and h['Active'] == '1'
                    and h['Type'] == 'hitbox' and h['Shape'] == 'rect' and not h['Ref']
                    and float(h['Damage']) > 0 for i, h in enumerate(hits, 1)), f'{key}: unsupported hit')
        times = [float(h['At']) for h in hits]
        require(times == sorted(set(times)) and 0 <= times[0] <= times[-1] <= 1, f'{key}: event timing')


def run(*args):
    result = subprocess.run(args, capture_output=True, encoding='utf-8', errors='replace', cwd=HERE)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout or f'failed: {args[0]}')
    return result.stdout.strip()


def check_export(base, draft):
    # The unmodified exporter locates both Config and its outputs relative to itself.
    with tempfile.TemporaryDirectory(prefix='check-', dir=HERE) as temp:
        sandbox = Path(temp).resolve()
        require(sandbox.parent == HERE, 'invalid temporary project root')
        for folder in ('Tools', 'Config'):
            (sandbox / folder).mkdir()
        exporter = sandbox / 'Tools/export-config.mjs'
        shutil.copyfile(ROOT / 'Tools/export-config.mjs', exporter)
        for src in (ROOT / 'Config').glob('*.csv'):
            shutil.copyfile(src, sandbox / 'Config' / src.name)
        unity = sandbox / 'Assets/Data/CombatConfig.json'
        run('node', exporter)
        before = json.loads(unity.read_text(encoding='utf-8'))
        for name in TABLES:
            with (sandbox / 'Config' / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, list(base[name][0]), lineterminator='\n')
                writer.writeheader()
                writer.writerows(base[name] + draft[name])
        run('node', exporter)
        merged = json.loads(unity.read_text(encoding='utf-8'))
        for name, data in before.items():
            now = merged[name][:len(data)] if name in ('skills', 'animations') else merged[name]
            require(now == data, f'existing export changed: {name}')
        report = summarize(base, draft, merged)
        write_report(sandbox / 'report.json', report)
        print(run('pwsh', '-NoProfile', '-File', HERE / 'Run-Timelines.ps1', unity, sandbox / 'report.json'))
        return report


def write_report(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def summarize(base, draft, merged):
    animations = indexed(merged['animations'], 'id')
    plans = indexed(draft['Plan'], 'SkillId')
    levels = draft['Levels']
    stats = []
    for skill in merged['skills']:
        key = skill['id']
        plan = plans.get(key)
        duration = 0
        hits, landed = [], []
        damage = stop = 0
        for segment in skill['segments']:
            animation = animations[segment['anim']]
            ms = len(animation['frames']) * animation['frameMs'] * segment['durationScale']
            for event in segment['events']:
                if not event['active'] or event['type'] != 'hitbox':
                    continue
                hit = round(duration + event['at'] * ms, 4)
                hits.append(hit)
                landed.append(hit + stop)
                stop += event['hitstopMs']
                damage += event['damage']
            duration += ms
        if plan:
            require((duration, hits, damage, stop) == (int(plan['DurationMs']),
                    [int(t) for t in plan['HitAtMs'].split('|')], int(plan['DamageSum']),
                    int(plan['HitstopSumMs'])), f'{key}: timing or damage budget mismatch')
        level = int(plan['Level']) if plan else 1
        growth = levels[level-1]
        stats.append(dict(id=key, name=skill['name'], level=level,
                          xp=sum(int(r['ExpToNext']) for r in levels[:level-1]),
                          noHiddenUnlock=unlock_at(draft, plan) if plan else None,
                          baseMp=int(growth['BaseMp']), mp=skill['mp'], cooldownMs=skill['cooldown']*1000,
                          durationMs=duration, hitAtMs=hits, damage=damage,
                          allHitAtMs=landed, allHitDurationMs=duration+stop))
    available = {p.stem for p in (ROOT / 'Assets/Art/Characters').rglob('*.png')}
    missing = {k: sorted({frame for a in group['Animation'] for frame in a['Frames'].split('|')} - available)
               for k, group in [('base', base), ('draft', draft)]}
    counts = {k: {'base': len(base[k]), 'added': len(draft[k]), 'merged': len(base[k]) + len(draft[k])}
              for k in TABLES}
    return dict(scope='Isolated table and timeline checks only', runtimeIntegrated=False,
                exportedProgressionLevels=len(merged['progression']), counts=counts, skills=stats,
                missingPngStems=missing)


def negative_cases(base, draft):
    # Mutate only the in-memory candidate. Match each rejection to the intended rule.
    cases = [
        ('Levels', 19, 'Unlocks', 'feature.mountain_pass', 'skill unlock level'),
        ('Plan', 2, 'NoHiddenRewardId', 'c3_q04_record', 'unlock reward shifted'),
        ('Plan', 3, 'PreferredEmptySlot', 'world.interact', 'three reserved slots'),
        ('Plan', 1, 'Gate', 'free', 'gate/buffer'),
        ('Skill', 0, 'Mp', '197', 'cost outside unlock budget'),
        ('Skill', 2, 'Facing', 'cursor', 'unsupported cast policy'),
        ('SkillSegment', 1, 'Chain', 'end', 'broken chain'),
        ('SkillSegment', 2, 'Anim', 'missing_animation', 'animation missing'),
        ('SkillSegment', 3, 'SkillId', 'swordsman_guard', 'foreign or absent skill'),
        ('SkillEvent', 0, 'At', '1.01', 'event timing'),
        ('SkillEvent', 1, 'At', '0.2', 'event timing'),
        ('SkillEvent', 5, 'Index', '1', 'unsupported hit'),
        ('SkillEvent', 6, 'Active', '0', 'unsupported hit'),
        ('SkillEvent', 3, 'Type', 'projectile', 'unsupported hit'),
    ]
    for table, index, field, value, reason in cases:
        changed = copy.deepcopy(draft)
        changed[table][index][field] = value
        try:
            validate(base, changed)
        except ValueError as e:
            require(reason in str(e), f'{field}: unexpected failure: {e}')
        else:
            raise ValueError(f'{table}[{index}].{field}={value} was accepted')
    print(f'PASS: {len(cases)} negative fixtures rejected')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write-report', action='store_true', help='refresh the local report after all checks')
    parser.add_argument('--strict-art', action='store_true', help='also fail on missing character PNG stems')
    args = parser.parse_args()
    base, draft = load()
    validate(base, draft)
    negative_cases(base, draft)
    report = check_export(base, draft)
    missing = {k: len(v) for k, v in report['missingPngStems'].items()}
    print(f'PASS: isolated export, existing rows unchanged, {len(report["skills"])} skills')
    print(f'PNG names missing: {missing}; runtime integration and gameplay not checked')
    require(not args.strict_art or not any(missing.values()), 'character PNGs missing')
    if args.write_report:
        write_report(HERE / 'report.json', report)
    else:
        require(json.loads((HERE / 'report.json').read_text(encoding='utf-8')) == report,
                'report.json differs; inspect changes before --write-report')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, csv.Error) as exc:
        raise SystemExit(f'FAIL: {exc}') from exc
