"""Read-only bridge to the selected v05 poses. Screen y increases downward."""
import csv, json, math, sys
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parents[1]
V05=OUT.parents[1]/'horizontal-draw-v2/action/v05'
B=OUT.parent/'v02/B'
B1=OUT.parent/'v02/B1'
SAMPLES=json.loads((V05/'readback/samples.json').read_text('utf8'))['samples']
REF=json.loads((B1/'poses/anchors.json').read_text('utf8'))
TIMES={int(r['source_frame']):r for r in csv.DictReader((V05/'timing.csv').read_text('utf8').splitlines())}
NAMES=('Head','Expression','UpperBody','LowerBody','Weapon')

def pose(t):
    f=TIMES[t]; src=SAMPLES[str(t)]; projection=src['game']
    joints={k:list(map(round,v)) for k,v in projection.items()}
    measured={k:joints[k] for k in REF['measured']}
    head=[a-b for a,b in zip(joints['Chest'],[136,123])]
    waist=[a-b for a,b in zip(joints['Pelvis'],[131,145])]
    art={k:[a+b for a,b in zip(v,waist if k in ('waist','buckle') else head)] if v else None
         for k,v in REF['art_anchors'].items()}
    return dict(pose_id='H7_B1_%03d'%t, source_frame=t, time_ms=t, hold_ms=int(f['hold_ms']),
        hit_hold_ms=int(f['hold_ms'])+(70 if t==249 else 0),event=f['event'],contacts=f['contacts'],
        canvas=REF['canvas'],ppu=32,pivot=REF['pivot'],root_offset=[0,0],
        source_root_3d=json.loads(f['root_offset']),yaw_deg=src['yaw'],chest_yaw=src['chest_yaw'],
        hip_yaw=src['hip_yaw'],blade_length_px=src['apparent_blade'],measured=measured,
        art_anchors=art,joints=joints,projection=projection,head_delta=head,waist_delta=waist,
        dist_to_projection_px={k:round(math.dist(v,projection[k]),5) for k,v in measured.items()})

def write(o):
    folder=OUT/'poses';folder.mkdir(exist_ok=True)
    data=dict(convention=REF['convention'],duration_ms=520,hit_ms=249,hit_stop_ms=70,
        clock='exclusive end; 520 = exit only; root motion is already in the pixels',frames=o)
    (folder/'anchors.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n','utf8')
    with (OUT/'timing.csv').open('w',encoding='utf8',newline='') as fh:
        tab=csv.writer(fh); tab.writerow(['pose_id','source_frame','hold_ms','hit_hold_ms','event','contacts',
                'yaw_deg','chest_yaw','hip_yaw','blade_length_px',*REF['measured'],'full','body'])
        for t,p in o.items():
            tab.writerow([p[k] for k in ('pose_id','source_frame','hold_ms','hit_hold_ms','event','contacts',
                'yaw_deg','chest_yaw','hip_yaw','blade_length_px')]+list(p['measured'].values())+
                ['pixel/%03d/%s.png'%(t,n) for n in ('Full','Body')])

if __name__=='__main__':
    write({t:pose(t) for t in TIMES})
