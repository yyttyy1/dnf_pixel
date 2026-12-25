"""Read saved frames independently of the playback export."""
import csv, hashlib, json, math, sys
from PIL import Image, ImageDraw, ImageColor
sys.dont_write_bytecode=True
from build import OUT, DRAW, cut, samples, render, poses

def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def decode(name,table,pictures):
    im=Image.open(OUT/name);t=0
    assert im.n_frames==len(table) and im.size==(760,612)
    for i,r in enumerate(table):
        im.seek(i);delay=int(r['hold_ms'])
        assert t==int(r['t_ms']) and delay==im.info['duration']
        if name.endswith('gif'):assert delay>=20
        assert im.convert('RGB').tobytes()==cut.present(pictures[int(r.get('exact_ms',t))],4).tobytes()
        t+=delay
    assert t==1200
    return dict(frames=im.n_frames,total_ms=t,sha256=digest(OUT/name))

def audit():
    anchors=json.loads((OUT/'anchors.json').read_text('utf8'))
    assert not anchors['hit_event']
    data=rows(OUT/'timeline.csv');snap=rows(DRAW/'snap/timeline.csv')
    assert len(data)==len(list((OUT/'frames').glob('*.png')))==49
    palette={ImageColor.getrgb(row['hex_srgb'])+(255,) for row in rows(cut.BASE/'H7/v02/palette.csv')}
    previous=0; pictures={}; boot1=set();boot2=set();chest=[];tip=[];joint={}
    for i,(r,a,(t,p)) in enumerate(zip(data,anchors['frames'],samples(),strict=True)):
        assert int(r['t_ms'])==previous==t==a['t_ms']
        assert int(r['hold_ms'])==a['hold_ms'] and (a['hold_ms']==0)==(t==1200)
        previous+=int(r['hold_ms'])
        im=Image.open(OUT/r['frame']);pictures[t]=im
        assert im.size==(256,192) and im.mode=='RGBA'
        assert all(rgb in palette or not rgb[3] for _,rgb in im.getcolors(65536))
        l,u,g,b=im.getbbox();assert cut.BOX[0]<l<g<cut.BOX[2] and cut.BOX[1]<u<b==180 and b-u>=80
        j=a['joints_px'];joint[t]=j
        alpha=im.getchannel('A');assert not sum(alpha.histogram()[1:255])
        ImageDraw.floodfill(alpha,(0,0),127);assert not alpha.histogram()[0],(t,'hole')
        ImageDraw.floodfill(alpha,tuple(j['Chest']),127);assert not alpha.histogram()[255],(t,'island')
        if t<=200:
            assert int(snap[i]['t_ms'])==t
            assert im.tobytes()==Image.open(DRAW/'snap'/snap[i]['frame']).tobytes()
        expected,parts=render(t,p);assert expected.tobytes()==im.tobytes()
        for k,h in [('Grip_Main','handR'),('Grip_Off','handL')]:assert parts[h].getpixel(tuple(j[k]))[3]
        source=poses.pose(int(r['v05_cel_ms']))['joints']
        fixed='Grip_Main Grip_Off Guard Pommel Tip Sword_CTRL hand.L hand.R wrist.L wrist.R'.split()
        assert len({(j[k][0]-source[k][0],j[k][1]-source[k][1]) for k in fixed})==1
        assert len({j[k][1] for k in fixed[:5]})==1
        for k in fixed[:5]:assert im.getpixel(tuple(j[k]))[3] and json.loads(r[k])==j[k]
        chest.append(j['Chest']);tip.append(j['Tip'][0])
        assert j['ball.R']==[125,180] and 145<=j['ball.L'][0]<=150
        boot1.add(parts['near'].crop((104,174,132,180)).tobytes())
        if t<=700 or t>=800:
            x,y=j['ball.L'];assert y==179 and x==(145 if t<=700 else 150)
            boot2.add(parts['far'].crop((x-17,y-6,x+6,y)).tobytes())
    assert len(boot1)==len(boot2)==1
    assert [int(r['t_ms']) for r in data if r['v05_event']=='hit']==[829]
    assert pictures[1140].tobytes()==pictures[1200].tobytes()==Image.open(cut.B1/'pixel/520/Full.png').tobytes()
    assert abs(anchors['frames'][-1]['source_blade_yaw_deg']-100)<.001
    eye=max(math.dist(a,b) for a,b in zip(chest,chest[1:]));assert eye<=4
    audit=dict(poses=len(data),matched_snap_opening=11,tip_bounds_px=[min(tip),max(tip)],
               grip_main_px={t:joint[t]['Grip_Main'] for t in [200,480,700,829,1040,1140]},
               blade_relative_to_hands_delta_px=0,eye_step_max_px=round(eye,3),foot_slide_px=0,
               holes_px=0,isolated_px=0,contact_pose_only_ms=829,exit_ms=1200,
               gif=decode('real.gif',rows(OUT/'gif.csv'),pictures),apng=decode('real.apng',data[:-1],pictures))
    print(audit)
    audit['inputs']={f.relative_to(cut.BASE).as_posix():digest(f) for f in [DRAW/'build.py',DRAW/'checks.json',DRAW/'snap/timeline.csv',poses.V05/'timing.csv',poses.V05/'readback/samples.json']}
    audit['output_sha256']={f.relative_to(OUT).as_posix():digest(f) for f in sorted(OUT.rglob('*')) if f.is_file() and f.suffix!='.md' and f.name!='checks.json'}
    (OUT/'checks.json').write_text(json.dumps(audit,indent=2)+'\n','utf8')

if __name__=='__main__':audit()
