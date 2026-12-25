"""Validate exported PNGs and APNG timing; read saved artifacts independently."""
from hashlib import sha256
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops
from poses import OUT,TIMES,B1,V05,NAMES
from poses import B
import csv,json,math

def digest(path):return sha256(path.read_bytes()).hexdigest()
def png(path):
    im=Image.open(path)
    assert im.size==(256,192) and im.mode=='RGBA' and sum(im.getchannel('A').histogram()[1:255])==0,path
    assert im.getbbox() is not None,path
    return im

def opaque(im):return im.getchannel('A').histogram()[-1]

def nearby(im,x,y):
    return any(im.getpixel((x,y+j))[3] for j in range(-1,2))

def run():
    anchors=json.loads((OUT/'poses/anchors.json').read_text('utf8'))['frames']
    palette={tuple(bytes.fromhex(row['hex_srgb'][1:]))+(255,) for row in csv.DictReader((OUT.parent/'v02/palette.csv').read_text('utf8').splitlines())}
    geometry={}; refs={}
    for t,data in TIMES.items():
        parent=OUT/'pixel'/f'{t:03}'; p=anchors[str(t)]
        assert int(data['hold_ms'])==p['hold_ms'] and p['hit_hold_ms']-p['hold_ms']==70*(t==249)
        assert p['root_offset']==[0,0]
        full,body=map(png,[parent/'Full.png',parent/'Body.png'])
        rebuilt=Image.new('RGBA',full.size); owner=Image.new('L',full.size)
        hidden={}
        for i,k in enumerate(NAMES,1):
            im=png(parent/f'{k}.png'); mask=png(parent/'masks'/f'{k}.png').getchannel('A')
            assert all(color in palette or not color[3] for _,color in im.getcolors(65536)),(t,k)
            assert not ImageChops.subtract(mask,im.getchannel('A')).getbbox(),(t,k,'mask outside slot')
            assert not ImageChops.multiply(owner.point([0]+[255]*255),mask).getbbox(),(t,k,'mask overlaps another slot')
            owner.paste(i,mask=mask); rebuilt.paste(im,mask=mask)
            hidden[k]=opaque(im)-mask.histogram()[255]
        assert rebuilt.tobytes()==full.tobytes(),t
        assert body.getbbox()[3]==180,t
        alpha=full.getchannel('A');ImageDraw.floodfill(alpha,(0,0),127)
        assert alpha.histogram()[0]==0,(t,alpha.histogram()[0])
        assert 0<full.getbbox()[0]<full.getbbox()[2]<full.width
        assert 0<full.getbbox()[1]<full.getbbox()[3]<full.height
        measured=p['measured']; upper=png(parent/'UpperBody.png'); sword=png(parent/'Weapon.png'); lower=png(parent/'LowerBody.png')
        assert max(p['dist_to_projection_px'].values())<=math.sqrt(.5)
        assert all(full.getpixel(tuple(measured[k]))[3] for k in ['Grip_Main','Grip_Off','Guard','Pommel','Tip']),t
        for k in ['Grip_Main','Grip_Off']:assert upper.getpixel(tuple(measured[k]))[3],(t,k)
        x,y=measured['Guard']
        for end in (measured['Tip'],measured['Pommel']):
            x0,x1=sorted([end[0],x])
            assert all(nearby(full,m,y) for m in range(x0,x1+1)),(t,end)
        for k in ('ball.R','ball.L'):
            x,y=measured[k]; assert lower.getpixel((x,y-1))[3],(t,k)
        assert p['measured']['ball.R']==[125,180]
        geometry[t]=dict(bbox_exclusive=full.getbbox(),visible_px=opaque(full),hidden_slot_px=hidden,
            max_anchor_error_px=max(p['dist_to_projection_px'].values()),tip=measured['Tip'],guard=measured['Guard'])
        for path in sorted(parent.rglob('*.png')):refs[path.relative_to(OUT).as_posix()]=digest(path)
    assert png(OUT/'pixel/315/Full.png').tobytes()==png(B1/'pixel/315.png').tobytes()
    assert png(OUT/'pixel/490/Full.png').tobytes()==png(OUT/'pixel/520/Full.png').tobytes()
    assert sum(v['hold_ms'] for v in anchors.values())==520
    assert sum(v['hit_hold_ms'] for v in anchors.values())==590
    assert next(k for k,v in anchors.items() if v['hold_ms']!=v['hit_hold_ms'])=='249'
    assert all(anchors[str(t)]['measured']['ball.L']==[150,179] for t in TIMES if t>=220)
    previews={}
    for k,duration,scale in [('empty',520,1),('hit',590,1),('hit-slow',590,4),('empty-slow-left',520,4)]:
        path=OUT/'review'/f'{k}.apng';im=Image.open(path)
        durations=[]
        for i,t in enumerate(v for v in TIMES if v<520):
            im.seek(i);durations.append(int(im.info['duration']))
            p=anchors[str(t)]; assert durations[-1]==scale*p['hit_hold_ms' if k.startswith('hit') else 'hold_ms'],(k,t)
        assert im.n_frames==35 and sum(durations)==duration*scale
        previews[k]=dict(frames=im.n_frames,total_ms=sum(durations),sha256=digest(path))
    evidence=dict(cels=len(anchors),visible_recompose_errors=0,holes_px=0,max_anchor_error_px=max(v['max_anchor_error_px'] for v in geometry.values()),
        original_315_rgba_delta_px=0,exit_490_520_rgba_delta_px=0,
        source_hashes={'B1/315':digest(B1/'pixel/315.png'),'B1/Head':digest(B1/'pixel/Head.png'),
                       'B1/Expression':digest(B1/'pixel/Expression.png'),'B/body-draw':digest(B/'source/draw.py'),
                       'B/color-map':digest(B/'source/art.py'),'palette':digest(B/'palette.csv'),
                       'v05/readback':digest(V05/'readback/samples.json'),'v05/timing':digest(V05/'timing.csv'),
                       **{f'clean-b/{p.name}':digest(p) for p in sorted((OUT/'source').glob('*.py'))}},
        manifest={'poses':digest(OUT/'poses/anchors.json'),'timing':digest(OUT/'timing.csv')},
        file_sha256=refs,previews=previews,metrics=geometry)
    (OUT/'checks.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False)+'\n','utf8')
    print(f"{len(geometry)} cels, {len(refs)} PNG, {len(previews)} APNG; all checks passed; anchor error ≤ {evidence['max_anchor_error_px']} px")

if __name__=='__main__':run()
