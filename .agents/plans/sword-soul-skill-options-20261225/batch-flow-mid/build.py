"""Generate and check isolated B timelines. The source CSV controls IDs and segment order."""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'rules'
# Preview-only timing; impacts: (segment, at, width, height, forward, up, hitstop).
# Movement is a signed offset along the locked facing, applied by the preview only.
BEATS = {
    'li_gui': ((90, 110, 120, 130, 160), 120, {},
               [(2,.8,66,46,35,28,35), (3,.5,72,50,38,31,40), (4,.6,84,54,43,29,55)]),
    'flow_stance': ((90, 220, 90), 80, {}, []),
    'flow_stab': ((100, 130, 150), 90, {2:24}, [(2,.5,106,24,58,30,45)]),
    'flow_leap': ((100, 180, 170, 140), 100, {2:54}, [(2,.8,74,60,39,46,55)]),
    'flow_rise': ((150, 160, 160, 150), 80, {2:12}, [(2,.5,54,88,30,44,60)]),
    'breaker_rising': ((120, 160, 150, 180), 90, {1:76}, [(2,.5,70,78,35,39,70)]),
    'draw_slash': ((110, 139, 160, 170), 120, {}, [(3,0,140,62,78,30,70)]),
    'dragon_dash': ((140, 150, 150, 120, 180), 90, {2:88,3:72},
                    [(2,.8,78,48,40,30,45), (3,.8,84,52,42,30,65)]),
}


def build(row):
    sid = row['SkillId']
    key = sid.removeprefix('swordsman_')
    durations, cancel, moves, hits = BEATS[key]
    segments, events, beats = [], [], []
    names = row['Segments'].split('|')
    assert len(names) == len(durations) and len(names) == len(set(names))
    assert 0 <= cancel <= durations[-1]
    elapsed = 0
    for i, (name, duration) in enumerate(zip(names, durations), 1):
        last = i == len(names)
        anim = key + '_' + name
        seg = dict(index=i, id=name, anim=anim, durationScale=1, carrier='actor',
                   chain='end' if last else 'next')
        if last:
            seg['cancelWindowMs'] = cancel
        segments.append(seg)
        local = []
        if i in moves:
            local.append(dict(at=0, type='lunge', ref=anim))
        if i == 1:
            local.append(dict(at=0, type='sfx', ref='blade.skill.windup.' + sid))
        impacts = []
        for phase, at, w, h, x, y, freeze in hits:
            if i != phase:
                continue
            impacts.append(elapsed + duration * at)
            for effect in ('sfx', 'vfx'):
                local.append(dict(at=at, type=effect, ref='blade.skill.release.' + sid))
            local.append(dict(at=at, type='hitbox', shape='rect', sizeW=w, sizeH=h,
                              offsetX=x, offsetY=-y, damage=0, hitstopMs=freeze))
        for n, e in enumerate(local, 1):
            events.append(dict(segmentIndex=i, index=n, active=True, **e))
        beats.append([sid, i, anim, elapsed, duration, moves.get(i, 0),
                      '|'.join(f'{t:g}' for t in impacts), elapsed + duration - cancel if last else ''])
        elapsed += duration
    assert sum(e['type'] == 'hitbox' for e in events) == len(hits)
    limits = ['节奏占位；伤害为零，未定消耗和冷却。', '动作名仅表示时长，位移与声光仅为候选钩子。']
    return dict(skillId=sid, name=row['Name'], awakeningExcluded=True, placeholder=True,
                kind='active', target='self' if key == 'flow_stance' else 'direction', facing='input',
                moveAllowed=False, interruptible=True, guard=False, segments=segments, events=events,
                resourceHook='none' if key in ('li_gui', 'flow_stance') else 'on_start_success',
                sources=['batch-flow-mid/candidates.csv', 'batch-flow-mid/timelines.csv',
                         'Assets/Scripts/Combat/SkillTimeline.cs'], limitations=limits), beats


def main():
    with (ROOT/'candidates.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(BEATS) == len({row['SkillId'] for row in rows})
    OUT.mkdir(exist_ok=True)
    paths, timetable = [], []
    for row in rows:
        rule, beats = build(row)
        path = OUT/(rule['skillId'] + '.json')
        path.write_text(json.dumps(rule, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        paths.append(path)
        timetable.extend(beats)
    with (ROOT/'timelines.csv').open('w', newline='', encoding='utf-8') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['SkillId','SegmentIndex','Anim','StartMs','DurationMs','ForwardPx','ImpactMs','CancelFromMs'])
        out.writerows(timetable)
    subprocess.run([sys.executable, ROOT.parent/'sword-soul-skill-rules/verify_rule_candidate.py', *paths], check=True)
    print(f'{len(timetable)} phases / {sum(bool(b[6]) for b in timetable)} contact phases')


if __name__ == '__main__':
    main()
