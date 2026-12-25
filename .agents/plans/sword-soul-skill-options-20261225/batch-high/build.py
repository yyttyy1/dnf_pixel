"""Build the seven isolated C options. Run from any directory with Python 3.9+."""
from pathlib import Path
import csv
import json
import subprocess
import sys

BASE = Path(__file__).resolve().parent
RULES = BASE / 'rules'
RULES.mkdir(exist_ok=True)

# Segment name, duration, forward displacement, vertical pose at end of segment.
# Each impact has: segment number, local ms, forward offset, width, hitstop ms.
options = [
    ('phantom_sword_dance', '幻影剑舞', '定点连击', '连斩五次后向前推一记终斩', 60,
     [('stance',180,0,0),('flurry',600,0,0),('finish',220,0,0),('recovery',260,0,0)],
     [(2,t,42,84,10) for t in (60,180,300,420,540)]+[(3,100,72,142,55)], []),
    ('meteor_fall', '极·神剑术（流星落）', '定域剑雨', '腾空、三处依次落刃、着地收势', 0,
     [('spring',160,0,56),('rain',480,0,56),('landing',200,0,0),('recovery',180,0,0)],
     [(2,80,45,66,0),(2,240,96,66,0),(2,400,147,66,0),(3,190,48,96,38)],
     [(2,0,'vfx','rain_marks')]),
    ('dragon_breaker', '破军斩龙击', '前冲挑落', '肩撞接升挑，着地独立判定', 80,
     [('brace',180,0,0),('rush',120,84,0),('rise',180,0,32),('land',180,0,0),('recovery',200,0,0)],
     [(2,60,34,70,18),(3,72,40,80,36),(4,162,36,94,44)], [(2,0,'lunge','rush_84')]),
    ('air_break_draw', '破空拔刀斩', '蓄势远斩', '横斩相接后释放一枚独立剑气', 0,
     [('ready',200,0,0),('coil',280,0,0),('hold',220,0,0),('draw',280,0,0),('settle',220,0,0)],
     [(4,129,44,88,45)], [(4,129,'projectile','single_wave')]),
    ('extreme_break_slash', '极·神剑术（破空斩）', '定点蓄爆', '收势后近距聚拢，原地一击，心剑为别名', 80,
     [('focus',280,0,0),('pulse',120,0,0),('break_slash',180,0,0),('recovery',240,0,0)],
     [(3,54,40,192,64)], [(2,0,'vfx','converge')]),
    ('instant_slash', '极·神剑术（瞬斩）', '短距错身', '突进路径单判定，残影无伤害', 60,
     [('ready',110,0,0),('lunge',100,112,0),('brake',100,0,0),('recovery',180,0,0)],
     [(2,50,10,150,46)], [(2,0,'lunge','dash_112'),(3,0,'vfx','echo')]),
    ('formless_cut', '极·神剑术（无形斩）', '交错复斩', '两道错拍斩痕，停顿后同点收束', 0,
     [('aim',150,0,0),('cross',300,0,0),('seal',240,0,0),('recovery',230,0,0)],
     [(2,60,56,100,15),(2,180,88,100,15),(3,144,72,164,55)], [(2,0,'vfx','cross_mark')])
]

def dump_csv(name, heading, rows):
    with (BASE/name).open('w',encoding='utf-8',newline='') as f:
        w = csv.writer(f)
        w.writerow(heading.split(','))
        w.writerows(rows)

summary, mapping, motions, data, paths = [], [], [], [], []
for key, name, role, text, cancel, phases, hits, extra in options:
    skill_id = 'swordsman_' + key
    segments, events, timing = [], [], []
    start = 0
    for i, (phase, ms, dx, height) in enumerate(phases,1):
        last = i == len(phases)
        anim = f'opt_c_{key}_{phase}'
        segments.append(dict(index=i,id=phase,anim=anim,durationScale=1,carrier='actor',
                             chain='end' if last else 'next',cancelWindowMs=cancel if last else 0))
        motions.append((skill_id,i,anim,phase,start,ms,dx,height,cancel if last else 0))
        timing.append(dict(start=start,ms=ms,dx=dx,height=height))
        start += ms
        seq = [(t,dict(type=kind,ref=ref)) for j,t,kind,ref in extra if j == i]
        if i == 1:
            seq.append((0,dict(type='sfx',ref=f'{key}_prepare')))
        for j,t,x,w,stop in hits:
            if j != i:
                continue
            seq.extend([(t,dict(type='hitbox',shape='rect',sizeW=w,sizeH=58,offsetX=x,
                                offsetY=-29,damage=0,hitstopMs=stop)),
                        (t,dict(type='vfx',ref=f'{key}_arc_{i}_{t}')),
                        (t,dict(type='sfx',ref=f'{key}_swing'))])
        for n,(t,event) in enumerate(sorted(seq,key=lambda p:p[0]),1):
            assert 0 <= t < ms
            events.append(dict(segmentIndex=i,index=n,at=t/ms,active=True,**event))
    limits = ['隔离节奏稿；无正式伤害、MP、冷却、完整动画、音效或无敌。']
    if key=='formless_cut':
        limits.append('95 参考，跨版本，无 90 级成长解锁。')
    sources = ['https://seicing.com/html/dnfclass/剑魂.html']
    if key=='air_break_draw':
        sources.append('.agents/art/swordsman/2026-12-25/motion-v06/grand/progress.md')
    if key=='formless_cut':
        sources.append('https://www.dfoneople.com/news/updates/1682/SLAYER%28M%29-NEO%3A-AWAKENING/NEO%3A-BLADE-MASTER')
    rule = dict(skillId=skill_id,name=name,awakeningExcluded=True,placeholder=True,kind='active',
                target='direction',facing='input',moveAllowed=False,interruptible=True,guard=False,
                segments=segments,events=events,resourceHook='on_start_success',sources=sources,limitations=limits)
    path = RULES/(skill_id+'.json')
    path.write_text(json.dumps(rule,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    paths.append(str(path))
    data.append(dict(rule=rule,timing=timing,role=role,note=text,duration=start))
    kinds = '|'.join(sorted({e['type'] for e in events}))
    version = 'CROSS_VERSION_95' if key=='formless_cut' else 'CANDIDATE'
    summary.append(('C',skill_id,name,role,'|'.join(p[0] for p in phases),kinds,
                    f"前移 {sum(p[2] for p in phases)} px",version))
    mapping.append(('P1' if version=='CROSS_VERSION_95' else 'P0',skill_id,name,'active',len(phases),kinds,version,text))

assert len({entry['rule']['skillId'] for entry in data}) == 7
dump_csv('candidates.csv','GroupId,SkillId,Name,Role,Segments,PrimaryEvents,MoveMode,Status',summary)
dump_csv('skills.csv','priority,skill_id,name,kind,segments,event_types,classification,notes',mapping)
dump_csv('motions.csv','SkillId,SegmentIndex,Anim,Id,StartMs,DurationMs,DeltaXPx,EndHeightPx,CancelWindowMs',motions)
subprocess.run([sys.executable,'-B',str(BASE.parent/'sword-soul-skill-rules/verify_rule_candidate.py'),*paths],check=True)
(BASE/'options.js').write_text('const options = '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
print(f'{len(data)} skills / {len(motions)} segments / {sum(len(d["rule"]["events"]) for d in data)} events')
