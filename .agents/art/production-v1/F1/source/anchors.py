"""Only selected poses are exposed to the renderer. Never re-bake an actor."""
import csv, hashlib, json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[3]
H = ROOT / '.agents/art/swordsman/2026-12-25'
X = H / 'horizontal-draw-v2/action/v05'
NAMES = dict(X='swordsman_basic_attack', A='swordsman_chase', S='swordsman_break', D='swordsman_guard')
KEYS = ('Grip_Main', 'Grip_Off', 'Guard', 'Tip')

def source(p):
    return p.relative_to(ROOT).as_posix()

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def table(p):
    with p.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def save(p, data):
    (OUT/p).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')

def config():
    cfg=ROOT/'Config'
    anim={r['Id']:int(r['FrameMs'])*len(r['Frames'].split('|')) for r in table(cfg/'Animation.csv')}
    phases=table(cfg/'SkillSegment.csv')
    hit=table(cfg/'SkillEvent.csv')
    result={}
    for k,skill in NAMES.items():
        seg=[]
        t=stop=0
        event=None
        for r in phases:
            if r['SkillId']!=skill: continue
            dur=anim[r['Anim']]*float(r['DurationScale'])
            seg.append(dict(id=r['Id'],start=t,end=t+dur))
            for h in hit:
                if (h['SkillId'],h['SegmentIndex'],h['Active'])==(skill,r['Index'],'1'):
                    event=t+float(h['At'])*dur
                    stop=int(h['HitstopMs'])
            t+=dur
        result[k]=dict(skill=skill,segments=seg,event=event,stop=stop,end=t)
    assert [r['event'] for r in result.values()]==[249,128.5,343,None]
    return result

def produce():
    specs=config()
    paths={'X':X/'timing.csv','A':H/'H8/timing.csv','S':H/'H9/frames.csv','D':H/'H10/frames.csv'}
    h7=read(H/'H7/poses/anchors.json')
    scale=read(H/'H7/scale.json')
    assert h7['canvas']==scale['canvas']==[256,192] and h7['ppu']==32
    audit=X/'readback/samples.json'
    xr=read(audit)['samples']
    inputs=[*paths.values(),audit,H/'H7/poses/anchors.json',H/'H7/scale.json',H/'H7/pixel/315.png']
    impact=H/'H9/samples.json'
    inputs.append(impact)
    specs['S']['sweep']={ms:obj['game']['Tip'] for ms,obj in read(impact)['ms'].items() if 256<=int(ms)<=420}
    inputs.extend(ROOT/'Config'/f'{p}.csv' for p in ['Animation','Skill','SkillSegment','SkillEvent'])
    inputs.extend([H/'H8/v02/playback.csv',ROOT/'Assets/Data/CombatConfig.json',ROOT/'Assets/Scripts/Combat/SkillTimeline.cs'])
    allrows=[]
    for k,path in paths.items():
        spec=specs[k]
        rows=spec['poses']=[]
        t=0
        spec['table']=source(path)
        for r in table(path):
            assert t==float(r.get('time_ms',r['source_frame']))
            src=r['source_frame']
            if k=='X':
                pic=X/f'frames/main/{int(t):03}.png'
                pts=[xr[src]['game'][key] for key in KEYS]
                if t==315:
                    assert [list(map(round,p)) for p in pts]==[h7['measured'][key] for key in KEYS]
                if t>=490: assert abs(xr[src]['yaw']-100)<.001
            elif k=='S':
                pic=path.parent/r['file']
                pts=[[float(r[key+'_'+axis]) for axis in 'xy'] for key in KEYS]
            else:
                pic=path.parent/(r['source'].replace('main/','native/') if k=='A' else r['file'])
                cols=('grip_R_xy','grip_L_xy','guard_xy','tip_xy') if k=='A' else ('main_px','off_px','guard_px','tip_px')
                pts=[list(map(float,r[key].split())) for key in cols]
            inputs.append(pic)
            segment=next((s for s in spec['segments'] if s['start']<=t<s['end']),None)
            hold=float(r['hold_ms'])
            row=dict(pose_id=r['pose_id'],source_frame=src,ms=t,hold=hold,
                     segment=segment['id'] if segment else 'end',segment_ms=t-segment['start'] if segment else 0,
                     event=r['event'],root_offset=r['root_offset'],image=source(pic),
                     main=pts[0],off=pts[1],guard=pts[2],tip=pts[3])
            rows.append(row)
            allrows.append(dict(action=k,**row))
            t+=hold
        assert t==spec['end'] and (k=='D' or any(p['ms']==spec['event'] for p in rows))
    with (OUT/'anchors.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=allrows[0].keys())
        w.writeheader(); w.writerows(allrows)
    save('inputs.json',{source(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
    return specs
