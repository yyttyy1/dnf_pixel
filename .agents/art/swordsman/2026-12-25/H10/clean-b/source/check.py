"""Check saved files only; does not import the artwork builder."""
from collections import Counter
from hashlib import sha256
import csv, json, math
from PIL import Image, ImageDraw, ImageChops, ImageFilter, ImageSequence
from keys import RIG, BASE, OUT, save

def digest(path): return sha256(path.read_bytes()).hexdigest()
def png(path):
    im=Image.open(path)
    assert im.mode=='RGBA' and im.size==(256,192),path
    assert set(im.getchannel('A').getdata())=={0,255},path
    assert all(a or (r,g,b)==(0,0,0) for r,g,b,a in im.getdata()),path
    return im

def closed_holes(im):
    a=im.getchannel('A'); ImageDraw.floodfill(a,(0,0),127)
    return a.histogram()[0]

def on(im,xy): return im.getpixel(tuple(xy))[3]==255

def check():
    doc=json.loads((OUT/'anchors.json').read_bytes()); frames=doc['frames']; names=doc['layers']
    times=Counter(); data=[]
    config=RIG.parents[4]/'Config/Animation.csv'
    with config.open(encoding='utf-8-sig') as f:
        animation={row['Id']:int(row['FrameMs']) for row in csv.DictReader(f) if row['Id'].startswith('guard_')}
    samples=json.loads((RIG/'samples.json').read_bytes()); clock=0; max_error=0
    for frame in frames:
        t=frame['source_frame']; track=frame['segment']; times[track]+=frame['hold_ms']; assert clock==t,t
        clock+=frame['hold_ms']; assert frame['root_offset']==[0,0],t
        p=frame['measured']; original=samples[t]['screen']
        err=max(math.dist(p[k],original[k]) for k in ('Tip','Guard','Grip_Main','Grip_Off','Pommel'))
        max_error=max(max_error,err); assert err<0.71,t
        result=png(OUT/frame['file']); assert closed_holes(result)==0,t
        owner=Image.new('L',result.size); rebuilt=Image.new('RGBA',result.size)
        parts={}; masks={}
        for name in names:
            part=parts[name]=png(OUT/frame['parts']/f'{name}.png')
            assert name=='Expression' or closed_holes(part)==0,(t,name)
            mask_image=png(OUT/frame['masks']/f'{name}.png')
            mark=masks[name]=mask_image.getchannel('A')
            assert not ImageChops.subtract(mark,part.getchannel('A')).getbbox(),(t,name)
            assert not ImageChops.multiply(owner,mark).getbbox(),(t,name)
            owner=ImageChops.lighter(owner,mark)
            rebuilt.paste(part,mask=mark)
        assert rebuilt.tobytes()==result.tobytes(),t
        for k in ('Grip_Main','Grip_Off'):
            assert on(parts['Weapon'],p[k]) and on(parts['UpperBody'],p[k]),(t,k)
            assert masks['UpperBody'].getpixel(tuple(p[k]))==255,(t,k)
        assert all(on(parts['Weapon'],p[k]) for k in ('Tip','Guard','Pommel')),t
        # Blade has no hidden break through the two palms. Check every pixel on its axis.
        axis=Image.new('1',result.size); ImageDraw.Draw(axis).line([tuple(p['Pommel']),tuple(p['Tip'])],fill=1)
        assert not ImageChops.subtract(axis.convert('L'),parts['Weapon'].getchannel('A')).getbbox(),t
        for k in ('ball.R','ball.L','heel.R','heel.L'):
            x,y=p[k]
            # Rig soles are lower-exclusive; the hand-drawn boot may finish one
            # pixel above the nominal baseline when its toe cap rounds out.
            support=any(on(parts['LowerBody'],(x,y-d)) for d in (1,2))
            clear=all(not on(parts['LowerBody'],(x,y+d)) for d in (0,1))
            assert support and clear,(t,k)
        h=parts['Head'].getchannel('A'); w=parts['Weapon'].getchannel('A')
        assert not ImageChops.multiply(h.filter(ImageFilter.MaxFilter(3)),w).getbbox(),t
        data.append(dict(ms=t,bbox=result.getbbox(),wrist_anchor_max_error=round(err,5),
                         file_sha256=digest(OUT/frame['file']),recomposition_delta_px=0,
                         palette_count=len(result.getcolors(65536))-1))
    assert times=={'perfect':animation['guard_perfect'],'guard':animation['guard_hold'],'recovery':animation['guard_recovery'],'exit':0},times
    assert clock==410 and len(frames)==18
    assert (OUT/'pixel/270.png').read_bytes()==(OUT/'pixel/310.png').read_bytes()
    assert not frames[-1]['guard'] and frames[-1]['segment']=='exit'
    outputs={}
    for name,expected in [('native.gif',410),('real.gif',410),('slow.gif',1640),('left-right.gif',410),('left-right-slow.gif',1640)]:
        gif=Image.open(OUT/name); ds=[f.info['duration'] for f in ImageSequence.Iterator(gif)]
        assert sum(ds)==expected,(name,ds)
        outputs[name]={'stored_frames':len(ds),'durations_ms':ds,'total_ms':sum(ds),'sha256':digest(OUT/name)}
    inputs=[RIG/'samples.json',RIG/'frames.csv',RIG/'ticks.csv',BASE/'B/source/draw.py',BASE/'source/art.py',
            BASE/'palette.csv',config,BASE/'B1/pixel/Head.png',BASE/'B1/pixel/Expression.png']
    save(OUT/'checks.json',dict(recompose='all exact',alpha=[0,255],canvas=doc['canvas'],clip_ms=clock,
         closed_holes_px=0,guard_ms=dict(times),max_weapon_anchor_delta_px=round(max_error,6),
         stored_outputs=outputs,frames=data,source_hashes={str(p.relative_to(RIG.parents[4])).replace('\\','/'):digest(p) for p in inputs}))
    print(f'18 poses; 5+5 parts/masks each; {clock} ms; max anchor delta {max_error:.4f} px; five GIF clocks verified')

if __name__=='__main__': check()
