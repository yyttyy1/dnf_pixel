"""Bake H8's reopened Blender samples into edit-space timing. Never write to H8 or H7 inputs."""
import csv, json, sys, math
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parents[1]
A=OUT.parent
X=A.parent/'H7/clean-b'
STYLE=X.parent/'v02/B1'
read=lambda p: json.loads(p.read_text(encoding='utf-8'))
def dump(p,o):p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def key(t):return f'{int(t):03}' if int(t)==float(t) else f'{t:g}'

def export():
    sys.path.insert(0,str(A))
    from chase import controls
    (OUT/'poses').mkdir(exist_ok=True)
    samples=read(A/'readback.json')['poses']
    face=read(STYLE/'poses/anchors.json')['art_anchors']
    x300=read(X/'poses/anchors.json')['frames']['300']
    pts={}; rows=[]
    joint_names={'UpperArm':'shoulder','Forearm':'elbow','Hand':'wrist','Thigh':'hip','Shin':'knee','Foot':'ankle','Toe':'toe','Ball':'ball','Heel':'heel'}
    def joint(s):return joint_names[s.split('.')[0]]+s[-2:] if '.' in s else s
    for rec in csv.DictReader((A/'timing.csv').read_text(encoding='utf8').splitlines()):
        t=float(rec['time_ms']); k=key(t); p=samples[rec['time_ms']]; d=float(rec['hold_ms']); stop=55 if t==128.5 else 0
        controls_at_t=controls(t); proj={joint(j):v for j,v in p['image'].items()}
        joints={j:list(map(round,v)) for j,v in proj.items()}
        measured={j:joints[j].copy() for j in x300['measured']}
        for side,ground in [('R',180),('L',179)]:
            if side not in rec['contacts']: measured['ball.'+side][1]=min(ground-1,measured['ball.'+side][1])
        dx,dy=joints['Chest'][0]-136,joints['Chest'][1]-123
        hx,hy=joints['Pelvis'][0]-131,joints['Pelvis'][1]-145
        art={j:None if xy is None else [xy[0]+(hx if j in ('waist','buckle') else dx),xy[1]+(hy if j in ('waist','buckle') else dy)] for j,xy in face.items()}
        if t==0:assert measured==x300['measured'] and art==x300['art_anchors']
        item=dict(pose_id='H8_B1_'+k,source_frame=p['frame'],time_ms=t,segment=rec['segment'],hold_ms=d,hit_hold_ms=d+stop,event=rec['event'],contacts=rec['contacts'],canvas=[256,192],ppu=32,pivot=[128,192],root_offset=[0,0],yaw_deg=round(p['yaw'],6),chest_yaw=round(controls_at_t[3],6),hip_yaw=round(controls_at_t[2],6),blade_length_px=round(math.dist(proj['Guard'],proj['Tip']),6))
        rows.append({**{j:v for j,v in item.items() if j not in ('canvas','ppu','pivot')},**measured,'full':f'pixel/{k}/Full.png','body':f'pixel/{k}/Body.png'})
        pts[k]={**item,'measured':measured,'art_anchors':art,'joints':joints,'projection':proj,'head_delta':[dx,dy],'waist_delta':[hx,hy],'dist_to_projection_px':{j:round(math.dist(v,proj[j]),5) for j,v in measured.items()}}
    dump(OUT/'poses/anchors.json',dict(convention='x right, y down, integer weapon pixels, ball = exclusive lower shoe edge. Face left via x=255-x for artwork. Ground offset from y192: R=-12, L=-13. During flight enforce at least 1px lift.',duration_ms=380,hit_ms=128.5,hit_stop_ms=55,clock='source_frame at 2000 fps; rule displacement only on entry to strike; all art in place',frames=pts))
    with (OUT/'timing.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    print(len(rows),'poses,',sum(p['hold_ms'] for p in rows),'ms; hit',pts['128.5']['measured'])
if __name__=='__main__':export()
