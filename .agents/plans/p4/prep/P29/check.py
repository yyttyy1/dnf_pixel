"""P29: verify both pinned snapshots, check carrier eligibility, rebuild offline reports."""
import argparse
import csv
import io
import json
import runpy
from copy import deepcopy
from decimal import Decimal
from itertools import product

from budget import budget
from probe import G08, HERE, PINS, V2, digest, ensure, probe

v2 = runpy.run_path(str(V2 / 'check.py'))
require, Invalid, carrier = (v2[k] for k in ('require', 'Invalid', 'CARRIER'))
target = 'swordsman_edge_storm'
slot_id = 'entity:edge_storm_echo'
stone = json.loads((HERE / 'FirstStone.json').read_bytes())


def tables(folder):
    """Read the current campaign schema, not M4's older uppercase/ordinal columns."""
    data = json.loads((folder / 'Assets/Data/Campaign.json').read_bytes())

    def read(key):
        with (folder / f'Config/Campaign/{key}.csv').open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                for k, value in row.items():
                    if k in ('frames', 'unlocks', 'effectIds', 'overrideSlots'):
                        row[k] = v2['split'](value)
                    elif k in ('loop', 'moveAllowed', 'interruptible', 'guard', 'active'):
                        ensure(value in ('true', 'false'), f'{key}/{k}')
                        row[k] = value == 'true'
                    elif k in ('mp', 'cooldown', 'charges', 'frameMs', 'durationScale', 'cancelWindow',
                               'at', 'damage', 'hitstopMs', 'level', 'requiredLevel', 'value', 'cap',
                               'baseHp', 'baseMp', 'baseAttack', 'expToNext'):
                        row[k] = float(value)
                    elif k in ('offset', 'size'):
                        row[k] = list(map(float, v2['split'](value)))
                    elif k == 'baseStats':
                        row[k] = [dict(stat=name, value=float(n)) for name, n in
                                  (pair.split(':') for pair in v2['split'](value))]
                yield row

    for key in ('Animations', 'Progression', 'Items', 'EquipmentSlots', 'Modifiers'):
        ensure(list(read(key)) == data[key[0].lower() + key[1:]], 'export drift ' + key)
    skills = {s['id']: dict(s, segments=[]) for s in read('Skills')}
    parts = {}
    for row in read('SkillSegments'):
        sid = row.pop('skillId')
        key = sid, row['id']
        ensure(key not in parts, 'duplicate segment ' + str(key))
        parts[key] = dict(row, events=[])
        skills[sid]['segments'].append(parts[key])
    for hit in read('SkillEvents'):
        key = hit.pop('skillId'), hit.pop('segmentId')
        parts[key]['events'].append(hit)
    ensure(list(skills.values()) == data['skills'], 'skill/segment/event export drift')
    return data


def eligible(item, skill, seat):
    """Validate the proposed operation without writing to the skill, not even in a test profile."""
    require(item.keys() == {'id','name','class','skill','segment','field','from','to'}, 'EXTRA_FIELD', item)
    require(item['class'] == skill['class'] == seat['job'] == 'swordsman', 'CLASS', item['class'])
    require(item['skill'] == skill['id'] == target, 'SKILL', item['skill'])
    require(item['field'] not in v2['RESERVED'], 'EQUIPMENT_CONFLICT', item['field'])
    require(item['field'] == carrier and carrier in skill['overrideSlots'], 'NOT_WHITELISTED', item['field'])
    require(1 <= seat['level'] <= 50 and seat['level'] >= seat['unlock'] and seat['learned'], 'UNLEARNED', target)
    slots = seat['slots']
    used = [s for s in slots if s is not None]
    require(len(slots) == 3 and len(set(used)) == len(used) and target in used and
            set(used) <= seat['choices'], 'LOADOUT', slots)
    parts = [s for s in skill['segments'] if s['id'] == item['segment']]
    require(item['segment'] == 'wave' and len(parts) == 1, 'SEGMENT', item['segment'])
    wave = parts[0]
    require(item['from'] == wave['carrier'] == 'actor' and item['to'] == slot_id, 'CARRIER', item['to'])
    require(len(wave['events']) == 3 and all(e['active'] and e['type'] == 'hitbox' for e in wave['events']),
            'HITS', target)


def rejects(data, seat, skill, effects):
    results = {}

    def reject(label, code, test):
        try:
            test()
        except Invalid as exc:
            ensure(exc.code == code, label + ' wrong rejection: ' + str(exc))
            results[label] = code
        else:
            raise AssertionError(label)

    for label, field, value, reason in [
        ('跨职业', 'class', 'summoner', 'CLASS'), ('错技能', 'skill', 'swordsman_parry', 'SKILL'),
        ('错段', 'segment', 'recovery', 'SEGMENT'), ('无变化', 'to', 'actor', 'CARRIER'),
        ('未审实体', 'to', 'entity:pet', 'CARRIER'), ('伪造来源', 'from', slot_id, 'CARRIER'),
        ('改伤害', 'field', 'segments[].events[].damage', 'NOT_WHITELISTED'),
        ('兼改倍率', 'durationScale', 0.5, 'EXTRA_FIELD'), ('兼改事件', 'events', [], 'EXTRA_FIELD')]:
        reject(label, reason, lambda: eligible({**stone, field:value}, skill, seat))
    for label, change, reason in [
        ('召唤师持有剑士表', dict(job='summoner'), 'CLASS'), ('低等级', dict(level=43), 'UNLEARNED'),
        ('超上限', dict(level=51), 'UNLEARNED'), ('未学', dict(learned=False), 'UNLEARNED'),
        ('未装', dict(slots=[None]*3), 'LOADOUT'), ('重复', dict(slots=[target,target,None]), 'LOADOUT'),
        ('四槽', dict(slots=[target,None,None,None]), 'LOADOUT'),
        ('夹带异职', dict(slots=[target,None,'summoner_drive']), 'LOADOUT')]:
        reject(label, reason, lambda: eligible(stone, skill, {**seat, **change}))
    reject('撤销授权', 'NOT_WHITELISTED', lambda: eligible(stone, dict(skill, overrideSlots=[]), seat))
    missing = deepcopy(skill)
    missing['segments'][1]['events'].pop()
    reject('漏一击', 'HITS', lambda: eligible(stone, missing, seat))
    for op in sorted({m['operation'] for m in effects}):
        reject('重复装备.' + op, 'EQUIPMENT_CONFLICT', lambda: eligible(dict(stone, field=op),skill,seat))
    for op, code in [(carrier, 'MODIFIER_SHAPE_CONFLICT'), ('Other', 'UNKNOWN_EFFECT')]:
        bad = deepcopy(data)
        bad['modifiers'][0]['operation'] = op
        reject('装备.' + op, code, lambda: v2['ownership'](bad))
    return results


def gear_rows(data, probe_data):
    # Pass every operation through the same v2 ownership gate. Reverse sides replace the
    # front, and the four seals are alternatives, never an additive full-loadout total.
    rows, all_effects = [], []
    for job in probe_data['jobs']:
        equipment = job['gear']
        catalog = {item['id']:item for item in equipment}
        ordinary = v2['ownership'](dict(data, items=equipment))
        effects = {e['id']:e for e in ordinary}
        sources = [('正面', item['id'], item['slot'], [effects[mid] for mid in item['effectIds']])
                   for item in equipment]
        for kind, label in [('reverse','回响反面'), ('seals','炉印')]:
            for source in probe_data['effects'][kind]:
                item, slot, mods = source['item'], source['slot'], source['effects']
                if kind == 'reverse':
                    ensure(catalog[item]['slot'] == slot, 'reverse slot ' + item)
                virtual = dict(kind='equipment', id=item, effectIds=[e['id'] for e in mods])
                v2['ownership'](dict(items=[virtual], modifiers=mods, skills=[]))
                sources.append((label, item, slot, mods))
        for label, item, slot, mods in sources:
            all_effects.extend(mods)
            for mod in mods or [{}]:
                op = mod.get('operation','')
                trigger = mod.get('trigger','')
                if job['job'] == 'summoner':
                    trigger = {'BasicHit':'本人手击', 'ChaseHit':'火狐追令命中',
                               'PerfectBlock':'精拦后截令'}.get(trigger, trigger)
                rows.append([job['job'], label, item, slot, mod.get('id',''), trigger, mod.get('condition',''),
                             op, mod.get('value',''), mod.get('cap',''), '无直接冲突',
                             '冷却归装备' if 'Cooldown' in op else '禁止复制收益' if op else '仅基础属性'])
    return rows, all_effects


def observed_gear(sample, skill, data):
    """Cross-check the G09 same-snapshot exported build evidence, not hypothetical stacks."""
    base = HERE.parents[1] / 'next/G09/J25'
    hashes = {'summary.json':'98a66620efee6f9bd217882d24b2e2e02715c4c9081b8973f8215bb4213ab11b',
              'faces.csv':'83db734715857ba0f02b2accff0e0d5afcd57b5740241772634c11c428e4788d',
              'routes.csv':'bfbe7af3c0e71b4854a46559e0fa81a3f993706c2916d6e956b0bdd88fa3fdd6'}
    for name, sha in hashes.items():
        ensure(digest((base/name).read_bytes()) == sha, 'G09 evidence changed: ' + name)
    summary = json.loads((base/'summary.json').read_bytes())
    ensure(summary['sha256'] == PINS['j25'], 'G09 candidate mismatch')
    routes = list(csv.DictReader((base/'routes.csv').read_text(encoding='utf-8-sig').splitlines()))
    expected = set(product(('swordsman','summoner'), ('standard','bridge','clock'), ('build_a','build_b','build_c')))
    for row in routes:
        ensure(row['status'] == 'FULL_ACCOUNT' and row['observedLevel'] == '50' and row['observedPatterns'] == '7', 'route')
        expected.remove((row['job'],row['lane'],row['plan']))
    ensure(not expected, 'missing G09 route')
    rows = list(csv.DictReader((base/'faces.csv').read_text(encoding='utf-8-sig').splitlines()))
    by_job = {j['job']:{} for j in sample['jobs']}
    items = {e['item'] for e in sample['effects']['reverse']}
    cd = set()
    for row in rows:
        ensure(row['before'] == row['restored'] and row['activeOnly'] == 'yes', 'failed restoration')
        key = (row['lane'],row['plan'],row['preset'],row['item'])
        job = by_job[row['job']]
        ensure(key not in job and row['item'] in items, 'invalid face row')
        job[key] = row['before'], row['reverse']
        for panel in job[key]:
            scale = Decimal(panel.split('|')[1])
            if row['job'] == 'swordsman':
                cd.add(round(scale * skill['cooldown'] * 1000))
    ensure(by_job['swordsman'] == by_job['summoner'] and len(rows) == 378, 'G09 parity')
    return dict(sha256=hashes, routes=len(routes), faceRows=len(rows),
                derivedSwordCdMs=sorted(cd), maxUnintendedCdGainMs=v2['timeline'](data, skill, True)['paused'])


def skill_rows(data, current, previous):
    rows, windows = [], {}
    source = {s['id']:s for s in data['skills']}
    for job, old in zip(current['jobs'], previous['jobs']):
        old_map = {s['id']:s for s in old['skills']}
        for s in job['skills']:
            sid = s['id']
            ensure(sid not in old_map or s == old_map[sid], 'review changed skill ' + sid)
            common = [job['job'], sid, s['name'], '原有' if sid in old_map else 'J25新增', s['level'],
                      'F/G/H' if s['choice'] else '固定', s['preferred'], s['initial'] or '',
                      s['mp'], round(s['cooldown']*120)]
            if job['job'] == 'summoner':
                ensure(s['kind'] == 'command' and not s['segments'] and not s['overrideSlots'], sid)
                rows.append(common + ['', '', '', '', '', '无段指令，拒绝载体改造'])
                continue
            skill = source[sid]
            ensure(s['segments'] == len(skill['segments']) and s['overrideSlots'] == skill['overrideSlots'], sid)
            timeline = v2['timeline'](data, skill, False)
            for segment in timeline['segments']:
                pid = segment['id']
                declared = carrier in skill['overrideSlots']
                candidate = sid == target and pid == 'wave'
                reason = ('仅载体提案' if candidate else '其他命中段，未授权' if segment['events'] else '本体段，保留')
                rows.append(common + [pid,segment['carrier'],segment['durationMs'],len(segment['events']),
                                      '|'.join(skill['overrideSlots']),reason if declared else '无载体授权'])
            if sid == target:
                ensure(s['choice'] and s['level'] == 44 and s['preferred'] == 'None' and s['initial'] == 'Ready', sid)
                seat = dict(job=job['job'], unlock=s['level'], learned=True, level=50,
                            slots=[sid,None,None], choices={x['id'] for x in job['skills'] if x['choice']})
                for slot in range(3):
                    eligible(stone, skill, dict(seat, level=s['level'], slots=[None]*slot+[sid]+[None]*(2-slot)))
                a, wave, z = timeline['segments']
                for connect in (False, True):
                    t = v2['timeline'](data, skill, connect)
                    windows['allHit' if connect else 'allMiss'] = {
                        'baselineCallbacksMs':[h['wall'] for h in t['events']], 'baselineFinishMs':t['wall'],
                        'hitstopMs':t['paused'], 'proposedOwnerFreeMs':a['durationMs']+z['durationMs'],
                        'proposedEntityFinishMs':a['durationMs']+wave['durationMs']+t['paused']}
    return rows, windows, seat


def csv_text(header, rows):
    text = io.StringIO()
    writer = csv.writer(text, lineterminator='\n')
    writer.writerow(header.split())
    for row in rows:
        ensure(len(row) == len(header.split()), 'CSV column count')
        writer.writerow(row)
    return text.getvalue()


def run():
    report = {'scope':'只读原招验证；载体时刻为提案，未实装；保底与转换仅用合成状态。',
              'toolsSha256':{f.name if f.parent == HERE else f.relative_to(HERE.parents[2]).as_posix():
                             digest(f.read_bytes().replace(b'\r\n',b'\n')) for f in
                             [V2/'check.py', V2/'Probe.cs', G08, HERE/'Check.cs', HERE/'FirstStone.json',
                              HERE/'probe.py', HERE/'budget.py', HERE/'check.py']}}
    snapshots, manifests = {}, {}
    for key in PINS:
        work, files, sample = probe(key)
        manifests[key] = files
        snapshots[key] = sample
        data = tables(work)
        base = v2['inspect'](data, iter(sample['runs']))
        report[key] = {'manifestSha256':PINS[key], 'verifiedFiles':len(files), 'base':base['counts'],
                       'cast120Hz':sample['originalCast'], 'jobs':[
                           dict(job=j['job'], skills=len(j['skills']), gear=len(j['gear']),
                                levelSlotChecks=j['gates'], legalLayouts=j['sets']) for j in sample['jobs']]}
    j23, j25 = snapshots['j23'], snapshots['j25']
    for field in ('effects', 'runs', 'originalCast'):
        ensure(j23[field] == j25[field], 'J25 drift ' + field)
    ensure([j['sets'] for j in j23['jobs'] + j25['jobs']] == [73,1,73,73], 'choices changed')
    ensure([j['gear'] for j in j23['jobs']] == [j['gear'] for j in j25['jobs']], 'equipment drift')
    changed = [path for path in sorted(manifests['j25']) if manifests['j23'].get(path) != manifests['j25'][path]]
    ensure(all(path.endswith('.cs') for path in changed), 'campaign data changed')
    report['reviewedRuntimeDeltaSha256'] = {path:manifests['j25'][path] for path in changed
        if any(k in path for k in ('/Combat/', '/Progression/', '/SoloTrial/'))}
    report['sharedDataSha256'] = {p:h for p,h in manifests['j25'].items() if not p.endswith('.cs')}
    rows, windows, seat = skill_rows(data, j25, j23)
    equipment, effects = gear_rows(data, j25)
    skill, = [s for s in data['skills'] if s['id'] == target]
    eligible(stone, skill, seat)
    report['first'] = dict(proposal=stone, level=seat['unlock'], mp=skill['mp'], cdSeconds=skill['cooldown'],
                           comparisonMs=windows, carrierRuntime='unsupported')
    report['equipment'] = dict(sourceRows=len(equipment), modifiersAcrossJobs=len(effects), directConflicts=[],
                               G09=observed_gear(j25, skill, data))
    report['rejected'] = rejects(data, seat, skill, effects)
    report['budget'] = budget()
    print(f"PASS {len(rows)} skill/segment rows, {len(equipment)} gear rows, {len(report['rejected'])} denied cases")
    return {
        'segments.csv':csv_text('职业 技能ID 名称 来源 等级 技能槽 首选空槽 初始可用性 表列MP 基础CD拍 段ID 载体 毫秒 事件数 字段白名单 首件判定', rows),
        'conflicts.csv':csv_text('职业 来源 装备或印片 部位 效果ID 触发 条件 操作 值 上限 与首件对照 护石边界', equipment),
        'report.json':json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh only the three P29 reports')
    args = parser.parse_args()
    for name, text in run().items():
        path = HERE / name
        if args.write:
            path.write_text(text, encoding='utf8', newline='\n')
        else:
            ensure(path.read_text(encoding='utf8') == text, 'review drift in ' + name)
        print('wrote' if args.write else 'verified', name)
