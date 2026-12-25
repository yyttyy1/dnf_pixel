"""Read back saved PNGs, never regenerate them. Stop on any new grip or seam loss."""
from fit import *
from review import small, town_path
from collections import Counter
from PIL import ImageFilter

def audit(layers):
    canvas=Image.new('RGBA',S);taken=Image.new('L',S)
    for name,(part,vis) in layers.items():
        assert part.mode=='RGBA' and vis.mode=='L' and part.size==vis.size==S
        assert R.binary(vis) and R.binary(R.mask(part))
        assert not C.multiply(taken,vis).getbbox(),name
        assert not C.subtract(vis,R.mask(part)).getbbox(),name
        taken=C.lighter(taken,vis);canvas.paste(part,mask=vis)
    assert taken.tobytes()==R.mask(canvas).tobytes()
    x,y,r,b=taken.getbbox();assert 0<x<r<256 and 0<y<b<192
    return canvas

def seam(a,b):
    return C.multiply(a.filter(ImageFilter.MaxFilter(3)),b)

def voids(im): return {xy for group in R.holes(im) for xy in group}

def check(i,q):
    t=q['t'];p=q['points'];d,ref,new=files(i,t)
    original={k:slot(d,k) for k in SLOTS};swaps={k:slot(new,k) for k in (U,W)}
    baseline=audit(original);assert R.diff(baseline,R.load(ref).convert('RGBA'))==0
    oldvoids=voids(baseline); notes=[]
    for k,(raw,mask) in swaps.items():
        old,vis=original[k]
        assert not C.subtract(vis,mask).getbbox(),(i,t,k,'mask eroded')
        assert not C.subtract(R.mask(old),R.mask(raw)).getbbox(),(i,t,k,'part eroded')
        for x,y in grips(i,p):
            box=x-5,y-5,x+6,y+6
            assert R.diff(raw.crop(box),old.crop(box))==R.diff(mask.crop(box),vis.crop(box))==0,(i,t,k,'hand area')
    for x,y in grips(i,p):
        if not swaps[W][0].getpixel((x,y))[3]: notes.append('weapon-empty')
        if not swaps[U][1].getpixel((x,y)): notes.append('hand-occluded')
        assert swaps[U][0].getpixel((x,y))[3],(i,t,'no upper at grip')
    for label in ('Pommel','Guard','Tip'):
        xy=tuple(p[label]);a=original[W][0].getpixel(xy);b=swaps[W][0].getpixel(xy)
        assert a==b,(i,t,label,xy,a,b)
        if not b[3]:notes.append('empty-'+label)
    tiny=small(baseline); newvoids=[];smallchanges=[];changes=[]
    for keys in [(U,),(W,),(U,W)]:
        combo={**original,**{k:swaps[k] for k in keys}}; im=audit(combo)
        if len(keys)==2: assert R.diff(im,R.load(new/'Full.png'))==0
        for a,b in [('Head','Expression'),('Head',U),('LowerBody',U)]:
            before=seam(original[a][1],original[b][1]); after=seam(combo[a][1],combo[b][1])
            assert not C.subtract(before,after).getbbox(),(i,t,a,'seam loss')
        assert not C.subtract(R.mask(baseline),R.mask(im)).getbbox(),(i,t,'silhouette eroded')
        newvoids.append(len(voids(im)-oldvoids));changes.append(R.diff(im,baseline));smallchanges.append(R.diff(small(im),tiny))
        assert newvoids[-1]==0,(i,t,keys,'air gap closed')
    return dict(group=i,ms=t,hold_ms=q['hold'],grips=grips(i,p),guard=p['Guard'],tip=p['Tip'],pommel=p['Pommel'],
                source_notes=notes,old_enclosed_px=len(oldvoids),newly_enclosed_px=newvoids,
                changed_px=changes,town_changed_px=smallchanges,town_weapon_visible=R.nz(small(swaps[W][1])),
                source_town_weapon_visible=R.nz(small(original[W][1])),battle_weapon_visible=R.nz(swaps[W][1]),
                town_height=small(im).getbbox()[3]-small(im).getbbox()[1],sha256=R.digest(new/'Full.png'))

if __name__=='__main__':
    rows=[]
    for i in (4,7,5,6,8,9,10):
        current=[check(i,q) for q in poses(i)];rows+=current
        print(i,len(current),Counter(n for r in current for n in r['source_notes']),
              'newly enclosed background pixels',sum(r['newly_enclosed_px'][2] for r in current),
              'town weapon min', min(r['town_weapon_visible'] for r in current),flush=True)
    clocks={}
    for i,name in [(4,'walk'),(7,'slash')]:
        for suffix,factor,stop in [('.gif',1,False),('.apng',1,False),('-slow.apng',4,False)]+([('-hit.apng',1,True)] if i==7 else []):
            ms=[factor*(q['hold']+(q['stop'] if stop else 0)) for q in poses(i) if q['t']<DUR[i]]
            track=R.clock(OUT/(name+suffix),sum(ms));clocks[name+suffix]=track
            if suffix.endswith('.apng'):assert ms==track['delays_ms']
    R.write(OUT/'checks.json',dict(pose_count=len(rows),combinations=4*len(rows),clocks=clocks,town_background=R.digest(town_path),
            order=['sleeve','blade','both'],zero=['recompose_delta','lost_seam','grip_area_delta','lost_silhouette','overlap','mask_outside_part'],frames=rows))
