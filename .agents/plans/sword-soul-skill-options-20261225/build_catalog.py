"""Build the isolated shortlist source; --check validates without writing anything."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = {'A': 'batch-common/skills.csv', 'B': 'batch-flow-mid/candidates.csv',
         'C': 'batch-high/candidates.csv', 'D': 'batch-passive/passive-map.csv'}
SOURCES = {
    'names': 'https://seicing.com/html/dnfclass/%E5%89%91%E9%AD%82.html',
    'neo': 'https://www.dfoneople.com/news/updates/1682/SLAYER%28M%29-NEO%3A-AWAKENING/NEO%3A-BLADE-MASTER',
}
# Row order follows the name crosswalk, section 3; X = the three finishers only.
# Names and levels are reference identifiers, never our progression or unlock values.
REFERENCE = '''
A 1 ghost_slash 鬼斩
D 1 quick_hand 疾影手
A 1 uppercut 上挑
A 5 block 格挡
A 5 thrust 连突刺
A 5 silver_airdrop 银光落刃
A 5 air_combo 空中连斩 空之连刃
A 5 kazan_field 刀魂之卡赞 卡赞
A 10 wave_grab 裂波斩
A 10 crash_strike 崩山击
A 15 triple_slash 三段斩 三段刃
D 15 light_sword_mastery 光剑精通
D 15 katana_mastery 太刀精通
D 15 great_sword_mastery 巨剑精通
D 15 blunt_mastery 钝器精通
D 15 short_sword_mastery 短剑精通
A 15 ground_wave 地裂·波动剑 地裂波动剑
D 15 weapon_essence 武器奥义
D 15 light_license 光剑掌握
A 15 backstep_slash 后跳斩
A 15 cross_cut 十字刃 十字斩
B 15 li_gui 里·鬼剑术 里鬼剑术 里鬼
A 15 moon_slash 月光斩
B 20 flow_stance 流心起式 流心 流心架势
B 20 flow_stab 流心·刺 流心刺
D 20 selfless_qi 无我剑气
D 25 auto_guard 自动格挡
A 25 soul_grip 嗜魂之手
D 25 break_limit_blade 破极兵刃
B 25 flow_leap 流心·跃 流心跃
D 30 reverse_counter 逆转反击
B 30 breaker_rising 破军升龙击 小破军
B 30 flow_rise 流心·升 流心升
D 30 flow_rage 流心·狂 流心狂
B 35 draw_slash 拔刀斩 小拔刀
B 40 dragon_dash 猛龙断空斩 猛龙
C 40 dragon_breaker 破军斩龙击 大破军
C 45 phantom_sword_dance 幻影剑舞 剑舞
D 48 iron_cut 斩铁式 极·鬼剑术（斩铁式）
X 50 - 极·鬼剑术（暴风式） 暴风式
C 60 meteor_fall 极·神剑术（流星落） 流星落
C 70 air_break_draw 破空拔刀斩 大拔刀
D 70 shadow_hand 神影手
D 75 supreme_sword_art 极神剑术（被动） 极·神剑术
C 75 extreme_break_slash 极·神剑术（破空斩） 破空斩 心剑
C 80 instant_slash 极·神剑术（瞬斩） 瞬斩
X 85 - 万剑归宗
D 95 intangible_intent 无形剑意
C 95 formless_cut 极·神剑术（无形斩） 无形斩
X 100 - 万剑极诣·开天斩 开天斩
D - armor_mastery 剑魂轻甲精通
D - reflect_guard 鬼门关
D - light_speed 光速之剑
D - weapon_control 武器节制
D - steel_cut 斩钢式 极·鬼剑术（斩钢式）
'''


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_timelines(skills):
    # The three batches store nominal animation times separately from rule JSON.
    phases = {}
    for row in json.loads((ROOT / 'batch-common/timeline.json').read_text(encoding='utf-8-sig')):
        require(row['skillId'] not in phases, f'duplicate timeline: {row["skillId"]}')
        phases[row['skillId']] = [(p['anim'], p['startMs'], p['durationMs']) for p in row['phases']]
    for name in ['batch-flow-mid/timelines.csv', 'batch-high/motions.csv']:
        with (ROOT / name).open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(stream):
                seq = phases.setdefault(row['SkillId'], [])
                require(int(row['SegmentIndex']) == len(seq) + 1, f'non-contiguous timeline: {row["SkillId"]}')
                seq.append((row['Anim'], int(row['StartMs']), int(row['DurationMs'])))
    counts = Counter()
    for entry in skills:
        if entry['batch'] == 'D':
            continue
        sid = entry['sourceId']
        path = (ROOT / entry['file']).parent / 'rules' / (sid + '.json')
        rule = json.loads(path.read_text(encoding='utf-8-sig'))
        require(rule['skillId'] == sid and rule['placeholder'] and rule['awakeningExcluded'], f'wrong rule: {sid}')
        seq = phases.pop(sid)
        require(len(seq) == len(rule['segments']) > 0, f'wrong number of segments: {sid}')
        elapsed = 0
        for seg, (anim, start, duration) in zip(rule['segments'], seq):
            require(seg['anim'] == anim and start == elapsed and duration > 0, f'timing mismatch: {sid}/{anim}')
            require(0 <= seg.get('cancelWindowMs', 0) <= duration, f'invalid cancel window: {sid}/{anim}')
            elapsed += duration
        counts['segments'] += len(seq)
        counts['events'] += len(rule['events'])
        counts['hits'] += sum(event['type'] == 'hitbox' for event in rule['events'])
    require(not phases, f'unmapped timelines: {list(phases)}')
    return counts


def build():
    raw = {}
    for batch, filepath in FILES.items():
        with (ROOT / filepath).open(encoding='utf-8-sig', newline='') as handle:
            for row in csv.DictReader(handle):
                require(None not in row and None not in row.values(), f'bad csv row: {row}')
                sid = row.get('skill_id') or row.get('SkillId') or row.get('Id')
                require(sid and sid not in raw, f'duplicate or absent ID: {sid}')
                raw[sid] = batch, row
    skills, excluded = [], []
    names, matched = set(), set()
    for index, line in enumerate(REFERENCE.strip().splitlines(), 1):
        batch, level, suffix, name, *aliases = line.split()
        reference_level = None if level == '-' else int(level)
        for key in [name, *aliases]:
            require(key not in names, f'duplicate skill or alias: {key}')
            names.add(key)
        if batch == 'X':
            excluded.append(dict(referenceRow=index, referenceLevel=reference_level, name=name, alias=aliases))
            continue
        sid = 'swordsman_' + suffix
        require(sid in raw and sid not in matched, f'missing or duplicate skill: {sid}')
        matched.add(sid)
        group, row = raw[sid]
        require(group == batch and (row.get('name') or row.get('Name')) in [name, *aliases], f'misplaced/incorrect: {sid}')
        kind = {'li_gui': 'chain', 'flow_stance': 'stance', 'kazan_field': 'state'}.get(suffix, 'action')
        status = 'ungraded' if reference_level is None else ('above_cap' if reference_level > 90 else 'reference')
        if batch == 'D':
            kind = 'state' if row['Kind'] == 'buff' else row['Kind']
            require(row['ReferenceLevel'] == (str(reference_level) if reference_level else '') and row['VersionStatus'] == status,
                    f'level or scope mismatch: {sid}')
            for dependency in filter(None, row['Dependency'].split('|')):
                require(dependency in raw, f'{sid} needs unknown {dependency}')
        skills.append(dict(id='ss_' + suffix, sourceId=sid, batch=batch, name=name, alias=aliases,
                           type=kind, file=FILES[batch], referenceRow=index, referenceLevel=reference_level,
                           scope=status, crossClass=suffix == 'soul_grip'))
    require(not set(raw) - matched, f'unmapped source records: {set(raw) - matched}')
    require([r['referenceLevel'] for r in excluded] == [50, 85, 100], 'wrong exclusions')
    require(Counter(r['batch'] for r in skills) == dict(A=15, B=8, C=7, D=22), 'batch mismatch')
    require(Counter(r['scope'] for r in skills) == dict(reference=45, above_cap=2, ungraded=5), 'scope mismatch')
    return dict(schema=1, sources=SOURCES, excluded=excluded, skills=skills)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    catalog = build()
    target = ROOT / 'catalog.json'
    if args.check:
        require(json.loads(target.read_text(encoding='utf-8')) == catalog, 'catalog.json is stale')
        print(dict(check_timelines(catalog['skills'])))
    else:
        target.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('55 reference rows: 3 excluded; 47 graded + 5 ungraded. A15 B8 C7 D22. No automatic selection.')
