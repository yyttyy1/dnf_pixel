"""Check the saved five slots, their ownership map and the X-to-A transfer."""
import hashlib, math
from collections import Counter
from PIL import Image, ImageDraw, ImageChops
from cels import OUT,X,A,STYLE,FRAMES,NAMES
from anchors import dump

rgba=lambda p:Image.open(p).convert('RGBA')
def diff(a,b):return sum(x!=y for x,y in zip(a.getdata(),b.getdata()))
def holes(alpha):
    mask=alpha.copy();ImageDraw.floodfill(mask,(0,0),128);return mask.histogram()[0]
def largest_component(alpha):
    mask=alpha.copy();groups=[]
    for y in range(mask.height):
        for x in range(mask.width):
            if mask.getpixel((x,y))!=255:continue
            bb=mask.histogram()[1]; ImageDraw.floodfill(mask,(x,y),1);groups.append(mask.histogram()[1]-bb)
    return sorted(groups,reverse=True)

def check(strict):
    stats={}; paths=[]
    for k,p in FRAMES.items():
        dst=OUT/'pixel'/k
        full=rgba(dst/'Full.png'); alpha=full.getchannel('A'); seen=Image.new('L',full.size); rep=Image.new('RGBA',full.size)
        anch=p['measured']; out={}; problems=[]
        for n in NAMES:
            paths.extend([dst/f'{n}.png',dst/'masks'/f'{n}.png'])
            part=rgba(dst/f'{n}.png');mask=rgba(dst/'masks'/f'{n}.png').getchannel('A'); pa=part.getchannel('A')
            for a in [mask,pa]:assert a.size==(256,192) and sum(a.histogram()[1:255])==0
            assert not ImageChops.subtract(mask,pa).getbbox() and not ImageChops.multiply(mask,seen).getbbox(),(k,n)
            seen=ImageChops.lighter(mask,seen);rep.paste(part,mask=mask)
            out[n]=[pa.histogram()[255],mask.histogram()[255]]
            if n in ('UpperBody','Weapon','LowerBody'):
                mc=largest_component(pa)
                if len(mc)>1 and sum(mc[1:])>0:problems.append(f'{n} independent groups {mc[1:]}')
            if n=='UpperBody':
                for j in ('Grip_Main','Grip_Off'):
                    assert mask.getpixel(tuple(anch[j]))==255,(k,j,'occluded grip')
            if n=='Weapon':
                for j in ('Guard','Tip','Pommel','Grip_Main','Grip_Off'):
                    assert pa.getpixel(tuple(anch[j]))==255,(k,j,'sword pixel missing')
                if mask.getpixel(tuple(anch['Tip']))!=255:problems.append('tip occluded in projection')
        assert rep.tobytes()==full.tobytes(),(k,diff(rep,full))
        assert full.height==192 and full.width==256 and not ImageChops.difference(alpha,seen).getbbox() and sum(alpha.histogram()[1:255])==0
        x0,y0,x1,y1=full.getbbox(); assert x0>0 and y0>0 and x1<256 and y1<192
        assert y1==max(anch['ball.R'][1],anch['ball.L'][1]),(k,y1,anch)
        hh=holes(alpha)
        if hh:problems.append(f'{hh} enclosed negative pixels')
        if problems:print(k,':',', '.join(problems))
        stats[k]=dict(parts=out,bbox_exclusive=[x0,y0,x1,y1],transparent_negative_px=hh,notes=problems)
        paths.extend([dst/'Full.png',dst/'Body.png'])
    joined=[]
    for n in [*NAMES,'Full','Body',*['masks/'+s for s in NAMES]]:
        assert (OUT/'pixel/000'/f'{n}.png').read_bytes()==(X/'pixel/300'/f'{n}.png').read_bytes(), n
        joined.append(n)
    assert sum(p['hold_ms'] for p in FRAMES.values())==380 and sum(p['hit_hold_ms'] for p in FRAMES.values())==435
    for phase,len_ in [('dash',90),('strike',110),('recovery',180)]:assert sum(p['hold_ms'] for p in FRAMES.values() if p['segment']==phase)==len_
    assert all(p['root_offset']==[0,0] for p in FRAMES.values())
    if strict:assert all(not any('independent' in n or 'occluded' in n for n in row['notes']) for row in stats.values())
    digest=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
    paths.extend([OUT/'timing.csv',OUT/'poses/anchors.json'])
    dump(OUT/'checks.json',dict(checked_poses=len(stats),verified_join_frame_pngs=joined,frames=stats,
        files={f.relative_to(OUT).as_posix():digest(f) for f in paths},
        inputs={f.relative_to(A.parent).as_posix():digest(f) for f in [A/'readback.json',A/'timing.csv',X/'poses/anchors.json',X/'timing.csv',STYLE/'pixel/Head.png',STYLE/'pixel/Expression.png']}))
    print(len(stats),'poses valid;',len(paths),'hashed; X 300 -> A 0: identical',len(joined),'PNG files')

if __name__=='__main__':
    from sys import argv
    check('--strict' in argv)
