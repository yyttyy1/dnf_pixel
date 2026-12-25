"""Verify the baked scene, presentation and exact 315 ms freeze against H3 v04."""
from pathlib import Path
from hashlib import sha256
from math import dist, sin, cos, radians
from PIL import Image, ImageChops
import json, csv

ROOT=Path(__file__).resolve().parent
OLD=ROOT.parents[2]/'draw-review-v3/v04/readback'
def load(file):return json.loads(file.read_text(encoding='utf8'))
def digest(file):return sha256(file.read_bytes()).hexdigest()
src=load(ROOT/'readback/samples.json')
base=load(OLD/'samples.json')
rows=[src['samples'][str(t)] for t in range(521)]
prev=[base['samples'][str(t)] for t in range(521)]
for f,h in src['inputs'].items():assert digest(ROOT.parent.parent/f)==h,f
assert digest(ROOT.parent/'v04/horizontal-draw.blend')==base['inputs']['action/v04/horizontal-draw.blend']
for f,h in load(ROOT/'readback/fingerprints.json').items():
    assert digest(ROOT/('readback' if f=='samples.json' else '')/f)==h,f
def span(k):return [min(p[k] for p in rows),max(p[k] for p in rows)]
def world(t,k):return rows[t]['world'][k]
def lat(t,s):
    a=radians(rows[t]['chest_yaw'])
    x,y,z=[x-y for x,y in zip(world(t,'hand.'+s),world(t,'Chest'))]
    return y*cos(a)-x*sin(a)
def longest(at):
    windows=[]
    for t in at:
        if not windows or t>windows[-1][-1]+1:windows.append([])
        windows[-1].append(t)
    return [[l[0],l[-1]] for l in windows]
stats={}
for ver,data in [('v04',prev),('v05',rows)]:
    groups={}
    for r in data:
        for p,d in zip(r['body_clashes'],r['body_depths']):
            groups.setdefault(' / '.join(p),[]).append((d,r['ms']))
    stats[ver]=dict(body_ms=sum(bool(p['body_clashes']) for p in data),
        contact_bands={n:dict(peak=max(l)[0],peak_ms=max(l)[1],bands=longest(t for d,t in l)) for n,l in groups.items()},
        weapon_ms=sum(bool(p['intersections']) for p in data),grip_losses_ms=sum(p['held']!=['L','R'] for p in data))
assert stats['v05']==dict(body_ms=0,contact_bands={},weapon_ms=0,grip_losses_ms=0)
assert not any(n.startswith('Elbow.') for r in rows for n in r['upper_attachments'])
assert all(r['sole_R']<.001 and min(r['sole_R'],r['sole_L'])>-.001 for r in rows)
assert all(abs(r['mesh_length']-80)<.08 and r['min_z']>0 and r['face']<5 and r['guard_to_width']<.01 for r in rows)
assert max(max(r['px_L'],r['px_R']) for r in rows)<1
assert max(lat(0,s) for s in 'RL')<0 and world(0,'Tip')[0]<world(0,'Pelvis')[0]
assert min(lat(520,s) for s in 'RL')>0 and world(520,'Sword_CTRL')[2]<world(520,'Chest')[2]-14
assert all(abs(rows[t]['yaw']-100)<.001 and dist(world(t,'Tip'),world(520,'Tip'))<.001 for t in range(490,521))
assert all(rows[t]['yaw']>=rows[t-1]['yaw']-.001 for t in range(146,521))
assert all(dist(world(t,'ball.R'),world(0,'ball.R'))<.001 for t in range(521))
assert all(dist(world(t,'ball.L'),world(0 if t<=115 else 520,'ball.L'))<.001 for t in range(521) if t<=115 or t>=216)
assert 'hit' in src['markers']['249']
assert rows[315]['world']==prev[315]['world']
for k in ('Guard','Tip','Sword_CTRL','hand.R','hand.L'):
    assert dist(world(249,k),prev[249]['world'][k])<.001
for mode in ('main','top','top-clear'):
    old=Image.open(OLD/('clear' if mode=='top-clear' else mode)/'315.png').convert('RGBA')
    new=Image.open(ROOT/'frames'/mode/'315.png').convert('RGBA')
    assert ImageChops.difference(old,new).getbbox(alpha_only=False) is None
    for f in (ROOT/'frames'/mode).glob('*.png'):
        with Image.open(f) as im:
            scale=im.width/256;x,y,u,v=im.getbbox()
            assert 52*scale<x<u<244*scale and (60 if mode=='main' else 0)*scale<y<v<192*scale,f
for f in [*ROOT.glob('*.gif'),ROOT/'attack.apng']:
    with Image.open(f) as im:
        total=0
        for i in range(im.n_frames):
            im.seek(i);total+=im.info['duration']
        assert total==520*(4 if 'slow' in f.name else 1)+800,(f,total)
attachments=load(ROOT/'readback/attachment-centres.json')
for ver,values in attachments.items():
    stats[ver]['centre_extent']={}
    for s in 'RL':
        for part in ('Shirt','Vest','Neck','Collar'):
            p=s+' / '+part
            stats[ver]['centre_extent'][p]=max(((v,int(t)) for t,r in values.items() for n,v in r.items() if n.startswith(p)),default=None)
assert not any(v for n,v in stats['v05']['centre_extent'].items() if 'Neck' in n or 'Collar' in n)
stats.update(blend_sha256=digest(ROOT/'horizontal-draw.blend'),sample_count=len(rows),
  ranges={k:span(k) for k in ('yaw','mesh_length','face','guard_to_width','px_L','px_R','wrist_roll_L','wrist_roll_R','sole_R','sole_L','min_z')},
  freeze_315_world_points=len(rows[315]['world']),freeze_315_rgba_differences=[0,0,0],
  post_315_peak_delta=max(dist(world(t,k),prev[t]['world'][k]) for t in range(315,521) for k in rows[t]['world']),
  pelvic_z=[min(world(t,'Pelvis')[2] for t in range(521)),max(world(t,'Pelvis')[2] for t in range(521))],
  lead_step=world(520,'ball.L')[0]-world(0,'ball.L')[0],
  grip_at_chest_RL={t:[lat(t,s) for s in 'RL'] for t in (0,520)},
  projected_under_1px=longest(r['ms'] for r in rows if r['apparent_blade']<1),
  projected_under_6px=longest(r['ms'] for r in rows if r['apparent_blade']<6),
  visible_RL={t:[rows[t]['visibility']['game.'+s]['percent'] for s in 'RL'] for t in (0,220,249,315,362,520)})
assert stats['post_315_peak_delta']<.001
with (ROOT/'trajectory.csv').open('w',newline='',encoding='utf8') as f:
    fields=['ms','yaw','face','apparent_blade','mesh_length','px_R','px_L','hip_yaw','chest_yaw','sole_L','sole_R','wrist_roll_L','wrist_roll_R']
    w=csv.writer(f);w.writerow(fields+['tip_xyz','grip_xyz','v04_body_pairs','v05_body_pairs','v05_sword_pairs'])
    for t,r in enumerate(rows):w.writerow([r[k] for k in fields]+[world(t,'Tip'),world(t,'Sword_CTRL'),len(prev[t]['body_clashes']),len(r['body_clashes']),len(r['intersections'])])
(ROOT/'checks.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
print('Verified H3 readback, timing, geometry, contacts and 315 ms freeze.')
