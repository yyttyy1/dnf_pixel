"""Read back the exported clocks and pixels; writes checks.json only."""
from pathlib import Path
import csv, json, hashlib, math, sys
from PIL import Image, ImageColor, ImageDraw, ImageChops, ImageStat
sys.dont_write_bytecode=True
from build import OUT, BASE, B1, H7, BOX, BG, poses, body, present, sequence

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as file:
        return list(csv.DictReader(file))

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def audit_preview(name,rows,ims):
    im=Image.open(OUT/name)
    assert len(rows)==im.n_frames and im.size==(760,612)
    clock=0
    for index,r in enumerate(rows):
        im.seek(index)
        stamp=int(r.get('start_ms',r.get('t_ms')))
        ref=int(r.get('reference_ms',stamp))
        assert clock==stamp and im.info['duration']==int(r['hold_ms']),(name,index)
        assert present(ims[ref],4).tobytes()==im.convert('RGB').tobytes(),(name,index,ref)
        clock+=int(im.info['duration'])
    assert clock==900
    return dict(count=im.n_frames,duration_ms=clock,sha256=digest(OUT/name))

def check_early(t,p,parts,witness,ink):
    j=p['joints']
    rear=body.arm(p,'L'); _,_,pants,belt=body.legs(p)
    overlap=ImageChops.multiply(rear.getchannel('A'),pants.getchannel('A'))
    under=ImageChops.subtract(overlap,belt.getchannel('A'))
    if (bounds:=under.getbbox()):
        x,y,r,b=bounds
        assert not any(under.getpixel((u,v)) and ink.getpixel((u,v))==rear.getpixel((u,v))
                       for u in range(x,r) for v in range(y,b)),(t,'visible far elbow under belt')
    source=poses.pose(p['source_frame'])['joints']
    translations=set()
    for name in 'Grip_Main Grip_Off Pommel Guard Tip Sword_CTRL wrist.L wrist.R hand.R hand.L'.split():
        translations.add(tuple(x-y for x,y in zip(j[name],source[name])))
    assert len(translations)==1,(t,'blade and grip lost alignment')
    for name,hand in [('Grip_Main','handR'),('Grip_Off','handL')]:
        q=tuple(j[name])
        assert parts['Weapon'].getpixel(q)[3] and witness[hand].getpixel(q)[3],(t,name)

def audit():
    rows=read(OUT/'timeline.csv'); dates=read(OUT/'v05-map.csv')
    old=read(poses.V05/'timing.csv'); recovered=read(B1/'timeline.csv')
    assert len(dates)==len(old)==len(recovered)==36
    for row,raw,cel in zip(dates,old,recovered):
        s=int(row['v05_ms']); t=int(row['candidate_ms'])
        assert s==int(raw['source_frame'])==int(float(cel['t_ms']))
        assert row['v05_event']==raw['event']==cel['event']
        assert row['v05_hold_ms']==raw['hold_ms']
        assert int(row['shift_ms'])==t-s and (s<128 or t==s+380)
        assert int(row['mapped_span_ms'])==sum(int(r['hold_ms']) for r in rows if int(r['source_cel_ms'])==s)
    assert [int(r['candidate_ms']) for r in dates if r['v05_event']=='hit']==[629]
    doc=json.loads((OUT/'anchors.json').read_text('utf8'))
    assert not doc['hit_event'] and doc['hitstop_ms']==0
    assert len(rows)==len(doc['frames'])==46
    assert len(list((OUT/'frames').glob('*.png')))==46
    palette={ImageColor.getrgb(r['hex_srgb'])+(255,) for r in read(BASE/'H7/v02/palette.csv')}
    ims={}; eyes=[]; contrast=[]; planted=set(); front=set(); proven=[]
    clock=0
    for row,a,(t,p) in zip(rows,doc['frames'],sequence(),strict=True):
        assert clock==int(row['t_ms'])==a['t_ms']==t
        assert int(row['hold_ms'])==a['hold_ms']
        clock+=a['hold_ms']
        j=a['joints_px']; s=p['source_frame']
        assert j==p['joints'] and s==int(row['source_cel_ms'])
        im=Image.open(OUT/row['frame']); ims[t]=im
        assert im.size==(256,192) and im.mode=='RGBA'
        assert all(c in palette or not c[3] for n,c in im.getcolors(65536))
        alpha=im.getchannel('A')
        assert sum(alpha.histogram()[1:255])==0
        l,u,r,b=im.getbbox(); assert BOX[0]<l<r<BOX[2] and BOX[1]<u<b==180 and b-u>=80
        contrast.append((ImageStat.Stat(im.convert('L'),mask=alpha).mean[0]-Image.new('RGB',(1,1),BG).convert('L').getpixel((0,0)))/255)
        ImageDraw.floodfill(alpha,(0,0),127); assert not alpha.histogram()[0],(t,'hole')
        ImageDraw.floodfill(alpha,tuple(j['Chest']),127); assert not alpha.histogram()[255],(t,'isolated')
        parts,_,_,ink,witness=body.create(p)
        assert ink.tobytes()==im.tobytes(),t
        if t<570:check_early(t,p,parts,witness,ink)
        if row['kind']=='reference':
            for source in [B1,H7]:
                f=source/f'pixel/{s:03}/Full.png'
                assert Image.open(f).tobytes()==im.tobytes(),(t,source)
            proven.append(t)
        for k in ['Grip_Main','Grip_Off']:
            assert parts['UpperBody'].getpixel(tuple(j[k]))[3],(t,k)
        assert len({j[k][1] for k in ['Grip_Main','Grip_Off','Guard','Pommel','Tip']})==1
        assert j['ball.R']==[125,180] and 145<=j['ball.L'][0]<=150
        planted.add(witness['near'].crop((104,174,132,180)).tobytes())
        if t<=500 or t>=600:
            assert j['ball.L']==[145 if t<=500 else 150,179]
            x,y=j['ball.L']
            front.add(witness['far'].crop((x-17,y-6,x+6,y)).tobytes())
        eyes.append(a['art_anchors_px']['near_eye'])
    assert len(planted)==len(front)==1 and min(contrast)>.1 and clock==900
    assert len({ims[t].tobytes() for t in ims if 120<=t<500})==10
    travel=max(math.dist(x,y) for x,y in zip(eyes,eyes[1:]))
    assert travel<=4 and ims[870].tobytes()==ims[900].tobytes()
    assert abs(doc['frames'][-1]['source_blade_yaw_deg']-100)<.001
    gif=read(OUT/'gif.csv'); assert min(int(r['hold_ms']) for r in gif)>=20
    assert next(r for r in gif if int(r['reference_ms'])==629)['start_ms']=='630'
    stats=dict(poses=46,reference_equal=len(proven),redrawn_or_inserted=46-len(proven),
               zero_hold_exit_ms=900,v05_cels=36,distinct_charge_frames=10,
               foot_slide_px=0,visible_rear_arm_below_belt_px_during_edit=0,
               eye_step_max_px=travel,min_mean_value_delta_vs_preview_bg=round(min(contrast),3),
               contact_pose_only_ms=629,empty_swing=True,original_game_clock_modified=False,
               gif=audit_preview('real.gif',gif,ims),apng=audit_preview('real.apng',rows[:-1],ims))
    print(json.dumps(stats,indent=2))
    sources=[poses.V05/'timing.csv',poses.V05/'readback/samples.json',B1/'timeline.csv',H7/'timing.csv',
             poses.B1/'poses/anchors.json',poses.B1/'pixel/Head.png',poses.B1/'pixel/Expression.png',
             poses.B/'source/draw.py',BASE/'H7/v02/source/art.py',BASE/'H7/v02/palette.csv',
             BASE/'H1/palette.csv',*sorted((H7/'source').glob('*.py'))]
    stats['source_sha256']={p.relative_to(BASE).as_posix():digest(p) for p in sources}
    stats['output_sha256']={p.relative_to(OUT).as_posix():digest(p) for p in sorted([*OUT.glob('*'),*(OUT/'frames').glob('*.png')])
                            if p.is_file() and (p.suffix in ('.png','.py','.csv','.gif','.apng') or p.name=='anchors.json')}
    (OUT/'checks.json').write_text(json.dumps(stats,indent=2)+'\n','utf8')

if __name__=='__main__':audit()
