"""Build a self-contained, read-only skill comparison from the catalog and the four owned batches."""
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent
OUT = PLAN.parents[1] / 'tmp' / HERE.name
SOURCES = dict(A='batch-common/skills.csv', B='batch-flow-mid/candidates.csv',
               C='batch-high/candidates.csv', D='batch-passive/passive-map.csv')


def json_file(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def csv_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def load_sources():
    rows = {}
    for group, source in SOURCES.items():
        for r in csv_rows(PLAN / source):
            key = r.get('skill_id') or r.get('SkillId') or r['Id']
            if (group, key) in rows:
                raise ValueError(f'Duplicate source: {group}/{key}')
            rows[group, key] = r
    return rows


def read_motion():
    tracks = {}
    for track in json_file(PLAN / 'batch-common/timeline.json'):
        tracks[track['skillId']] = dict(input=track['gate'], limits=track['branch'], phases=track['phases'])
    for path in ['batch-flow-mid/timelines.csv', 'batch-high/motions.csv']:
        for r in csv_rows(PLAN / path):
            phases = tracks.setdefault(r['SkillId'], {'phases':[]})['phases']
            phases.append(dict(startMs=int(r['StartMs']), durationMs=int(r['DurationMs']), anim=r['Anim']))
    return tracks


TRIGGERS = {'Build':'组装配置时', 'EquipmentCommit':'换装成功时', 'BeforeHit':'受击前',
            'AfterHit':'受击后', 'SkillCommit':'技能释放成功时', 'HitConfirmed':'确认命中时',
            'GuardSuccess':'格挡成功时'}
RESOURCES = {'hitbox':'接触反馈','vfx':'独立特效','sfx':'音效','lunge':'位移轨迹','projectile':'飞行物'}


def assemble(skill, r, tracks, number, names):
    a, sid = skill['batch'], skill['sourceId']
    item = dict(skill, number=f'{a}{number:02d}', status='待联验')
    if a == 'D':
        needs = [names[k] for k in r['Dependency'].split('|') if k]
        if r['RequiredWeapon']:
            needs.append('装备对应武器')
        item.update(input=TRIGGERS.get(r['Trigger'], r['Trigger']), rules=r['UiHint'], timeline=r['Trigger'],
                    resources='、'.join(needs) or '无额外前置', limits='条件触发，不占主动槽。',
                    status={'ungraded':'等级待核','above_cap':'跨版本'}.get(r['VersionStatus'],'待联验'))
        return item
    rule = json_file((PLAN / SOURCES[a]).parent / 'rules' / (sid+'.json'))
    assert rule['skillId'] == sid
    track = tracks[sid]
    phases = track['phases']
    assert len(phases) == len(rule['segments'])
    end = 0
    for phase, seg in zip(phases, rule['segments']):
        assert phase['startMs'] == end and phase['durationMs'] > 0
        phase.update(id=seg['id'], cancelWindowMs=seg.get('cancelWindowMs',0))
        end += phase['durationMs']
    events = rule['events']
    for e in events:
        assert 1 <= e['segmentIndex'] <= len(phases) and 0 <= e['at'] <= 1
    materials = ['动作分帧'] + [label for kind,label in RESOURCES.items() if any(e['type']==kind for e in events)]
    item.update(input=track.get('input') or r['Role'], limits=track.get('limits') or r['MoveMode'],
                timeline=' → '.join(p['id'] for p in phases), phases=phases, events=events, totalMs=end,
                rules=r.get('notes') or r['PrimaryEvents'], resources='、'.join(materials))
    if skill.get('crossClass'):
        item.update(status='跨职待核')
    if (skill.get('referenceLevel') or 0) > 90:
        item.update(status='跨版本')
    return item


def read_dependencies(entries):
    # Capture the bytes once so a changing upstream cannot be stamped as a different build.
    paths = dict(FX='fx-runtime/fx.js', MOTION='motion-runtime/runtime.js',
                 PROBE='skill-timeline-probe/report.json')
    blobs = {k:(PLAN / p).read_bytes() for k,p in paths.items()}
    checksums = {paths[k]:hashlib.sha256(v).hexdigest() for k,v in blobs.items()}
    report = json.loads(blobs.pop('PROBE'))['skills']
    active = {s['id']:s for s in entries if 'phases' in s}
    if len(active)!=30 or set(active)!=set(report):
        raise ValueError('The comparison and timeline probe cover different actions')
    for key, item in active.items():
        r=report[key]
        if (r['timelineStatus']!='PASS' or r['sourceId']!=item['sourceId']
                or r['totalMs']!=item['totalMs'] or r['events']!=len(item['events'])
                or r['segments']!=[p['id'] for p in item['phases']]):
            raise ValueError(f'Timeline mismatch: {key}')
    return blobs, report, checksums


def main():
    data = json.loads((PLAN / 'catalog.json').read_text(encoding='utf-8-sig'))
    rows, tracks = load_sources(), read_motion()
    names = {s['sourceId']:s['name'] for s in data['skills']}
    counts, ids, seen, entries = Counter(), set(), set(), []
    for s in data['skills']:
        key = (s['batch'], s['sourceId'])
        if not re.fullmatch('ss_[a-z0-9_]+', s['id']) or s['id'] in ids or key in seen:
            raise ValueError(f'Invalid or duplicate ID: {s}')
        if any(t in s['name'] for t in ('暴风式', '万剑归宗', '开天斩')):
            raise ValueError(f'Excluded awakening: {s}')
        ids.add(s['id'])
        seen.add(key)
        counts[s['batch']] += 1
        entries.append(assemble(s, rows[key], tracks, counts[s['batch']], names))
    if rows.keys() - seen:
        raise ValueError(f'Batch rows absent from catalog: {rows.keys() - seen}')
    if counts!=Counter(A=15, B=8, C=7, D=22) or len(data['excluded'])!=3:
        raise ValueError('Review coverage before updating the comparison')
    blobs, report, checksums = read_dependencies(entries)
    payload = {'schemaVersion':'sword-soul-comparison-v2', 'excluded':data['excluded'], 'candidates':entries}
    serial = json.dumps(payload, ensure_ascii=False, indent=2)
    template = (HERE / 'template.html').read_text(encoding='utf-8')
    assert template.count('@@DATA@@') == 1
    html = template.replace('@@DATA@@', serial.replace('<', r'\u003c'))
    html = html.replace('@@PROBE@@', json.dumps(report).replace('<', r'\u003c'))
    for key, blob in blobs.items():
        code = blob.decode('utf-8-sig').replace('\r\n','\n')
        if not code.strip() or template.count('@@'+key+'@@')!=1:
            raise ValueError(f'Invalid runtime: {key}')
        html = html.replace('@@'+key+'@@', code.replace('</script', r'<\/script'))
    OUT.mkdir(exist_ok=True, parents=True)
    for path in (HERE, OUT):
        for filename,text in [('candidates.json', serial+'\n'), ('index.html',html)]:
            target=path / filename
            if not target.exists() or target.read_text(encoding='utf-8')!=text:
                target.write_text(text,encoding='utf-8')
    (OUT/'inputs.json').write_text(json.dumps(checksums,indent=2)+'\n',encoding='utf-8')
    print(counts, '=>', OUT / 'index.html')

if __name__ == '__main__':
    main()
