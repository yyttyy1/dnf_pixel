"""Independent evidence for the exported map. No game process or save file needed."""
from collections import deque
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageOps
import json
from quay import PACK, ROOT, TEMP, RENDER, SPEC, SIZE, PREP, TILED, PLAQUES, digest
from build import rasterize

PROOF=PACK/'evidence'
PROOF.mkdir(exist_ok=True)
J16=ROOT/'.agents/tmp/p4-j16/Project'
P01=PREP/'P01'
P02=PREP/'P02/art'
sites=SPEC['sites']
centers=[tuple(g['center']) for g in sites]
home=centers[-1]
arrivals=[tuple(p) for p in [SPEC['arrival']['solo'],*SPEC['arrival']['duo']]]
W,H=SIZE
def idx(pos):return pos[0]+pos[1]*W
def dist(p,q):return (p[0]-q[0])**2+(p[1]-q[1])**2
def read(name):return Image.open(RENDER/f'bell_quay_{name}.png').convert('RGBA')
def row(path):return json.loads(path.read_text('utf8'))

def verify_files():
    for rel,sha in row(PACK/'source/materials.json').items():assert digest(ROOT/rel)==sha,rel
    copy=TEMP/'roundtrip';rasterize(copy)
    for plane in ('base','state','state_b','foreground','walkmask'):
        image=read(plane)
        assert image.size==SIZE
        alpha=set(image.getchannel('A').tobytes())
        assert alpha==({255} if plane in ['base','walkmask'] else {0,255})
        assert image.tobytes()==Image.open(copy/f'bell_quay_{plane}.png').convert('RGBA').tobytes()
    assert (copy/'bell_quay_walkmask.bytes').read_bytes()==(RENDER/'bell_quay_walkmask.bytes').read_bytes()
    a,b=read('state'),read('state_b')
    assert a.tobytes()!=b.tobytes()
    for area in ((273,41,310,75),(333,41,362,75)):
        assert a.crop(area).tobytes()!=b.crop(area).tobytes()
    for frame in (a,b):
        l,t,r,bottom=frame.getbbox()
        assert l>=273 and r<=362 and t>=41 and bottom<=75
    assert SPEC['states']=={'frames':['bell_quay_state.png','bell_quay_state_b.png'],'frameMs':480,'still':0}

def bindings():
    p1=row(P01/'quay.json');p2=row(P02/'waymarks.json')
    local=p1['maps']['bell_quay'];town=p1['maps']['dusk_town']
    assert p1['pivot']==[40,60] and p1['cell']==[80,80] and p1['columns']==8
    assert local['center']==list(home) and [local['solo'],*local['pair']]==list(map(list,arrivals))
    assert town['solo']==SPEC['returnToTown']['solo']
    assert p2['mapSize']['bell_quay']==SPEC['size'] and p2['origin']==SPEC['origin']=='top-left'
    assert SPEC['interactionRadius']==32 and SPEC['radiusExclusive']
    for g,m in zip(sites,p2['sites'],strict=False):
        assert g['id']==m['id'] and g['label']==m['label'] and g['destination']==m['destination']
        assert g['center']==m['interaction'] and g['marker']==m['markerCenter'] and m['radiusExclusive']==32
        if g['id']=='home_ring':assert m['landings']==[town['solo']] and [g['solo'],*g['duo']]==p2['sites'][-1]['landings']
        else:assert [g['solo'],*g['duo']]==m['landings']
    assert len(sites)==6 and len(p2['sites'])==7
    assert p2['sites'][-1]['interaction']==town['center']
    atlas=Image.open(P02/'waymarks-24.png').convert('RGBA')
    for frame in p2['frames']:
        if frame['size']!=24:continue
        x,y,w,h=frame['rect']
        assert atlas.crop((x,y,x+w,y+h)).tobytes()==Image.open(P02/frame['file']).convert('RGBA').tobytes()

def flood(mask,source):
    start=idx(source);assert mask[start],source
    parents=[-1]*(W*H);parents[start]=start;q=deque([start])
    while q:
        current=q.popleft()
        for n in (current+1,current-1,current+W,current-W):
            # There is a closed border (verified before any flood).
            if mask[n] and parents[n]<0:parents[n]=current;q.append(n)
    return parents

def path(parents,target):
    p=idx(target);assert parents[p]>=0,target
    points=[]
    while True:
        points.append((p%W,p//W))
        if parents[p]==p:break
        p=parents[p]
    return points[::-1]

def direct(mask,p,c):
    # Supercover incl. both orthogonal neighbours at grid corner crossings.
    x,y=p;dx,dy=c[0]-x,c[1]-y;sx=1 if dx>0 else -1;sy=1 if dy>0 else -1
    dx,dy=abs(dx),abs(dy);tx=int(sx>0);ty=int(sy>0)
    while (x,y)!=c:
        a=tx*dy if x!=c[0] else float('inf');b=ty*dx if y!=c[1] else float('inf')
        if a<=b and not mask[idx((x+sx,y))]:return False
        if b<=a and not mask[idx((x,y+sy))]:return False
        if a<=b:x+=sx;tx+=1
        if b<=a:y+=sy;ty+=1
        if not mask[idx((x,y))]:return False
    return True

def check_walk(base):
    grid=Image.open(RENDER/'bell_quay_walkmask.png');raw=grid.tobytes()
    assert grid.mode=='L' and grid.size==SIZE and set(raw)=={0,255}
    assert raw==(RENDER/'bell_quay_walkmask.bytes').read_bytes()
    assert not any(raw[:W]+raw[-W:]+raw[::W]+raw[W-1::W])
    assert grid.crop((288,266,353,295)).getextrema()==(255,255)
    assert not ImageChops.multiply(grid,read('foreground').getchannel('A')).getbbox()
    fg=read('foreground').getchannel('A')
    for g,(x,y) in zip(sites,PLAQUES):
        hw=6*len(g['label'])+6;assert not grid.crop((x-hw,y-10,x+hw,y+10)).getbbox()
        assert not fg.crop((x-hw+6,y-8,x+hw-6,y+8)).getbbox(),g['id']
        mx,my=g['marker']
        for state in ('idle','near'):
            icon=Image.open(P02/f"24/{g['id']}_{state}.png").getchannel('A')
            assert not ImageChops.multiply(icon,fg.crop((mx-12,my-12,mx+12,my+12))).getbbox(),g['id']
    result={'open':raw.count(255),'isolated':0,'centers':{},'visits':[],'egress':[]}
    inspection=Image.blend(base,Image.new('RGBA',SIZE,'#10112e'),.57)
    inspection.paste(Image.blend(base,Image.new('RGBA',SIZE,'#38d7a5'),.35),mask=grid)
    draw=ImageDraw.Draw(inspection)
    broad=grid.filter(ImageFilter.MinFilter(49)).tobytes();wide=flood(broad,arrivals[0])
    for g,c in zip(sites,centers):
        cx,cy=c
        near=[(x,y) for y in range(cy-31,cy+32) for x in range(cx-31,cx+32) if dist((x,y),c)<32**2 and raw[idx((x,y))]]
        assert all(direct(raw,p,c) for p in near),g['id']
        best=min((p for p in near if wide[idx(p)]>=0),key=lambda p:dist(p,c))
        draw.line(path(wide,best),fill='#28354d',width=5);draw.line(path(wide,best),fill='#fce681',width=2)
        draw.ellipse((cx-32,cy-32,cx+32,cy+32),outline='#fff1be');draw.ellipse((cx-3,cy-3,cx+3,cy+3),fill='#eb6d5c')
        parents=flood(raw,c)
        result['centers'][g['id']]={'openInRadius':len(near),'widePoint':best,'returnToRingPx':len(path(parents,home))-1}
        for p in map(tuple,[g['solo'],*g['duo']]):
            assert min(dist(p,b) for b in centers)>32**2
            result['egress'].append([g['id'],p,len(path(flood(raw,p),home))-1])
            x,y=p;draw.rectangle((x-2,y-2,x+2,y+2),fill='#95ecff',outline='#242a49')
    for a in arrivals:
        parents=flood(raw,a)
        assert len(parents)-parents.count(-1)==raw.count(255)
        result['visits'].append({'from':a,'steps':[len(path(parents,c))-1 for c in centers]})
    inspection.save(PROOF/'routes.png')
    (PROOF/'routes.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    return result

def previews():
    hero=J16/'Assets/Resources/TownV02/Hero/base.bytes'
    mage=ROOT/'.agents/art/production-v1/summoner-v01/C3-idle-v01/frames'
    layers=[mage/d/'00.png' for d in ('body','spirit','fx')]
    sword=Image.open(hero).convert('RGBA').crop((1536,768,1792,960))
    summoner=Image.open(layers[0]).convert('RGBA')
    for image in layers[1:]:summoner.alpha_composite(Image.open(image).convert('RGBA'))
    actors=[p.resize((112,84),Image.Resampling.NEAREST) for p in (sword,ImageOps.mirror(summoner))]
    light=Image.open(P01/'quay.png').convert('RGBA');assert light.size==(640,640)
    marks=Image.open(P02/'waymarks-24.png').convert('RGBA')
    def fx(im,p,n):
        x=80*(n%8);y=80*(n//8)
        im.alpha_composite(light.crop((x,y,x+80,y+80)),(p[0]-40,p[1]-60))
    def shot(positions=(),near=None,active=False):
        im=read('base');im.alpha_composite(read('state_b' if active else 'state'))
        if active:fx(im,home,29 if near==5 else 3)
        if active and len(positions)==2:
            for p in positions:fx(im,p,57)
        if positions:
            for i,g in enumerate(sites):
                y=24 if i==near else 0;x=i*24
                x0,y0=g['marker'];im.alpha_composite(marks.crop((x,y,x+24,y+24)),(x0-12,y0-12))
        for i,(x,y) in enumerate(positions):
            shadow=Image.new('RGBA',(26,4));d=ImageDraw.Draw(shadow)
            d.rectangle((3,0,22,3),fill='#37232566');d.rectangle((0,1,25,2),fill='#37232566')
            im.alpha_composite(shadow,(x-13,y-2))
            im.alpha_composite(actors[i],(x-56,y-79))
        im.alpha_composite(read('foreground'));return im
    plain=shot();plain.save(PROOF/'still.png')
    shot(arrivals[1:],active=True).resize((1280,720),Image.Resampling.NEAREST).save(PROOF/'arrival.png')
    contact=Image.new('RGB',(4*248,3*170),'#211e32')
    for i,(x,y) in enumerate([(124,96),(124,204),(516,204),(516,96),(320,85),(320,254)]):
        for slot,p in enumerate(((centers[i],),[sites[i]['solo']])):
            image=shot(p,None if slot else i,not slot)
            contact.paste(image.crop((x-124,y-85,x+124,y+85)),(248*(2*(i%2)+slot),170*(i//2)))
    contact.resize((1984,1020),Image.Resampling.NEAREST).save(PROOF/'thresholds.png')
    refs=[hero,*layers,P01/'quay.png',P01/'quay.json',P02/'waymarks.json',P02/'waymarks-24.png']
    (PROOF/'inputs.sha256').write_text(''.join(f'{digest(p)}  {p.relative_to(ROOT).as_posix()}\n' for p in refs),encoding='utf8')
    return plain

if __name__=='__main__':
    verify_files();bindings();result=check_walk(previews())
    print(f"Tiled, P01/P02, walk mask OK; {result['open']} connected; 18 outbound, 6 reverse and {len(result['egress'])} exit paths")
