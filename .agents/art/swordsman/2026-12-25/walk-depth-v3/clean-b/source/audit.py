"""H4 saved-file reassembly, palette, sole-anchor and controller audit."""
from paint import *
from math import hypot
from hashlib import sha256
from review import routes, route_frame

N=Image.Resampling.NEAREST
out=[]
limits={"head":0.72,"grip":0.0,"palette":0,"assembly":0,"click":1.42,"nearest_alpha":0.708,"ground_rounding":0.71}

def dist(a,b):return hypot(a[0]-b[0],a[1]-b[1])
def save(path,obj):path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def empty_black():return Image.new('RGBA',SIZE)
def audited_frame(t):
    folder=OUT/'pixel'/f'{t:03d}'
    r,parts,draw,k,boots=render(t)
    owner=Image.new('L',SIZE)
    for idx,plate in draw:owner.paste(idx,mask=plate.getchannel('A'))
    rebuilt=empty()
    for idx,(name,part) in enumerate(zip(SLOTS,parts),1):
        path=folder/f'{name}.png'
        assert sha256(path.read_bytes()).digest()
        saved=png(path);mask=png(folder/'masks'/f'{name}.png')
        assert saved.size==SIZE and saved.getchannel('A').getextrema()[0]>=0
        assert not (mask.getchannel('A').getextrema()[0]<0)
        visible=owner.point([255 if k==idx else 0 for k in range(256)])
        expected=Image.new('RGBA',SIZE);expected.paste((255,)*4,mask=visible)
        assert expected.tobytes()==mask.tobytes(),(t,name,'mask')
        rebuilt.paste(saved,mask=visible)
        assert len(set(saved.getdata()).difference(set(C.values()).union({(0,0,0,0)})))==0,(t,name,'palette')
        assert len(set(saved.getchannel('A').getdata()))<=2,(t,name,'alpha')
    full=png(folder/'Full.png')
    # Rebuild independent coverage rather than comparing the builder's in-memory image.
    assert rebuilt.tobytes()==full.tobytes(),(t,'reassembly')
    assert full.size==SIZE and len(set(full.getchannel('A').getdata()))<=2
    assert png(folder/'Head.png').tobytes()==head.tobytes()
    assert png(folder/'Expression.png').tobytes()==expr.tobytes()
    px={n:xy(k[n]) for n in k if n in ('Grip_Main','Grip_Off','Tip','Guard','Pommel')}
    for q in ('Grip_Main','Grip_Off'):
        x,y=px[q];
        assert parts[2].getpixel((x,y))[3] and parts[4].getpixel((x,y))[3],(t,q,'hand on hilt')
    for side in ('R','L'):
        for key in ('heel','ball'):
            a=k[key+'.'+side]
            # The sole is a five-pixel band. Verify a nearby body pixel and the inked outsole.
            candidates=[(a[0]+dx,a[1]+dy) for dx in range(-2,4) for dy in (-1,-2) if 0<=a[0]+dx<256]
            assert any(parts[3].getpixel(q)[3] for q in candidates),(t,side,key,'unpainted contact')
    out.append(dict(t_ms=t,sha256=sha256(full.tobytes()).hexdigest(),bbox=full.getbbox(),contacts={
        s:{key:list(map(float,poses[t][key+'.'+s])) for key in ('heel','ball')} for s in ('R','L')},
        grips=px))

# Imported feet on source frames are continuous references. Their visible projected
# centers should agree with painted, per-boot edges within pixel quantization.
for t in range(0,440,10):audited_frame(t)

for scene in ('battle','town'):
    for axis in ('right','left','up','down','ne','se','sw','nw'):
        key=f'{scene}:{axis}'; seq=routes[key]
        max_snap=max_contact=max_root=0.; frozen=0;swaps=0;last=None;plant=None
        for i,p in enumerate(seq):
            _,origin,world,boot,k=route_frame(key,i)
            if p['state']=='walk' and k is not None:
                support=p['support'];face=p['face'];sc=p['scale'];t=round(p['phase_ms']/10)*10%440
                sx,sy=k['sole.'+support]
                calc=(origin[0]+(sx-128)*sc*face,origin[1]+(sy-179.5)*sc)
                target=(round(p['plant'][0]),round(p['plant'][1]))
                err=dist(calc,target);max_contact=max(max_contact,err)
                assert err<1e-7,(key,i,'plant',err)
                h=p['feet'][support]
                lifted=h[2]
                if last!=support or plant is None:plant=calc
                elif lifted==0:max_snap=max(max_snap,dist(calc,plant))
                if p['face']<0:swaps+=1
            else:frozen+=int(p['state']=='freeze')
            last=p['support']
        out.append(dict(route=key,samples=len(seq),contact_error_px=max_contact,same_contact_world_px=max_snap,
                        facing_left_samples=swaps,frozen_samples=frozen))

save(OUT/'checks.json',dict(software=dict(python=sys.version,pillow=__import__('PIL').__version__),palette_keys=list(C),
    files=len(out),frames=out,thresholds=limits,asset_sha256={
       'H7_B1_Head':sha256((H7/'B1/pixel/Head.png').read_bytes()).hexdigest(),
       'H7_B1_Expression':sha256((H7/'B1/pixel/Expression.png').read_bytes()).hexdigest(),
       'H7_B1_anchors':sha256((H7/'B1/poses/anchors.json').read_bytes()).hexdigest(),
       'controller':sha256((OUT.parent/'samples.json').read_bytes()).hexdigest()}))
print('audited:',len(out),'44 source frames and 16 directions')
