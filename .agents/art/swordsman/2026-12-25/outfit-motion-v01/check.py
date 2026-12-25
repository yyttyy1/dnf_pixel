"""Independent disk check: masks, layer visibility, source correspondence, contact and sampling."""
from poses import *
from collections import defaultdict
from functools import lru_cache
from PIL import ImageOps

def small(im):
    r=1/.44
    return im.transform((114,86),Image.Transform.AFFINE,(r,0,128-57*r,0,r,192-86*r),Image.Resampling.NEAREST)

def cell(im,num):
    x=num%8*256;y=(num%64)//8*192
    return im.crop((x,y,x+256,y+192))

def measure():
    data=R.read(OUT/'manifest.json');colors={};totals=defaultdict(list);counts=defaultdict(int)
    link=R.read(LINK/'sha256.json');assert set(link)==set(data['frames'])
    index=-1;records={};issues=defaultdict(list);recomposed=0
    for uid,q in data['frames'].items():
        num=q['slot'];a=q['anchors'];g=tuple(a['Grip_Main']);gx,gy=g
        kind={'w':'walk','r':'run','i':'idle'}.get(uid[0],'link')
        if num//64!=index:
            index=num//64
            suf=f'-{index}.png' if index else '.png'
            sheets={k:R.load(OUT/p) for k,p in data['pages'][index].items()}
            layers={k:R.load(OUT/'parts'/(k+suf)) for k in (*R.PARTS,*ALT.values())}
            matte={k:R.load(OUT/'masks'/(k+suf)) for k in layers}
            assert all(i.mode=='RGBA' and R.binary(R.mask(i)) for i in [*sheets.values(),*layers.values()])
            assert all(m.mode=='L' and R.binary(m) for m in matte.values())
        raw={k:cell(pic,num) for k,pic in layers.items()}
        masks={k:cell(pic,num) for k,pic in matte.items()}
        pics={k:cell(pic,num) for k,pic in sheets.items()}
        orig=pics['base'];origin=LINK/'frames'/f'{uid}.png'
        if orig.tobytes()!=R.load(origin).tobytes() or R.digest(origin)!=link[uid]:issues['link mismatch'].append(uid)
        assert a['Grip_Off'] is None
        for k in raw:
            assert not C.subtract(masks[k],R.mask(raw[k])).getbbox(),(uid,k)
            if not masks[k].getbbox():issues['empty '+k].append(uid)
        for k in (U,W):
            assert not C.subtract(masks[k],masks[ALT[k]]).getbbox()
            assert not C.subtract(R.mask(raw[k]),R.mask(raw[ALT[k]])).getbbox()
        for k in (W,ALT[W]):
            for label in ('Grip_Main','Guard','Pommel','Tip'):
                if raw[k].getpixel(tuple(a[label]))[3]!=255:issues['missing '+label+' '+k].append(uid)
        for k in (U,ALT[U]):
            if not masks[k].getpixel(g):issues['fist '+k].append(uid)
        for contact in q['contacts']:
            x,y=a[contact]
            if not raw[L].getpixel((x,y-1))[3]:issues['sole '+contact].append(uid)
            counts['contacts']+=1
        holes={p for group in R.holes(orig) for p in group}
        row={}
        for key,selection in data['combinations'].items():
            full=walk.empty();used=Image.new('L',R.S)
            for k in selection:
                assert not C.multiply(used,masks[k]).getbbox(),(uid,key,k)
                used=C.lighter(used,masks[k]);full.paste(raw[k],mask=masks[k])
            assert full.tobytes()==pics[key].tobytes(),(uid,key)
            assert not C.subtract(R.mask(orig),used).getbbox()
            recomposed+=1
            if key=='base':continue
            box=(gx-5,gy-5,gx+6,gy+6)
            if R.diff(full.crop(box),orig.crop(box)):issues['grip vicinity '+key].append(uid)
            if any(pt not in holes for group in R.holes(full) for pt in group):issues['gap '+key].append(uid)
            diff=R.diff(full,orig);sample=R.diff(small(full),small(orig))
            if not min(diff,sample):issues['invisible '+key].append(uid)
            row[key]=[diff,sample]
            for scale,n in [('native',diff),('town',sample)]:totals[kind+'_'+key+'_'+scale].append(n)
            if R.diff(small(ImageOps.mirror(full)),ImageOps.mirror(small(full))):issues['mirror '+key].append(uid)
        records[uid]=row
    assert len(records)==296 and recomposed==1184
    for kind,prefix in [('walk','w'),('run','r'),('idle','i')]:
        t=0
        for uid,q in data['frames'].items():
            if uid.startswith(prefix):
                assert q['start_ms']==t
                t+=q['hold_ms']
        assert t==data['cycles'][kind]
    counts.update(poses=len(records),recompositions=recomposed)
    ranges={k:[min(v),max(v)] for k,v in totals.items()}
    print(dict(counts),ranges,{k:(len(v),v[:8]) for k,v in issues.items()})
    R.write(OUT/'checks.json',dict(counts=counts,issues=issues,changed_px_min_max=ranges,
        delta_unit=['1x','0.44x'],delta=records,link_sha256=R.digest(LINK/'sha256.json'),
        png_sha256={f.relative_to(OUT).as_posix():R.digest(f) for folder in ('','parts','masks')
            for f in (OUT/folder).glob('*.png') if f.stem.split('-')[0] in [*COMBOS,*R.PARTS]}))
    assert not issues

if __name__=='__main__':measure()
