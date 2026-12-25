"""Offline, read-only replay of the captured E2 samples. No Unity dependency."""
from collections import defaultdict
from pathlib import Path
from functools import lru_cache
from itertools import combinations
from PIL import Image, ImageChops as C, ImageDraw, ImageFont, ImageOps, ImageFilter
import csv, hashlib, json, math

OUT=Path(__file__).resolve().parent
PACK=OUT.parents[1]; SC=PACK/'scene-trial'; ROOT=PACK.parents[2]
SIZE=(1194,672); A='thrower-1'; B='thrower-2'; SIG={A:'A',B:'B'}
inputs={}; files=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source(p):
    inputs[p.relative_to(ROOT).as_posix()]=sha(p)
    return p
def read(p):return json.loads(source(p).read_text('utf8'))
def table(name):
    with source(SC/(name+'.tsv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f,delimiter='\t'))
def write(path,data):
    p=OUT/path; p.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n','utf8');files.append(p)
def save(path,im):
    p=OUT/path;p.parent.mkdir(exist_ok=True);im.save(p);files.append(p)
@lru_cache(None)
def image(p):
    with Image.open(source(p)) as im:return im.convert('RGBA')
def blank():return Image.new('RGBA',SIZE)
def mask(im):return im.getchannel('A').point(lambda v:255 if v else 0)
def count(m):return sum(m.histogram()[1:])
def diff(a,b):return count(C.difference(a,b))
def union(items):
    m=Image.new('L',SIZE)
    for v in items:m=C.lighter(m,v)
    return m
def both(m,n):return count(C.multiply(m,n))
def box(rect):
    m=Image.new('L',SIZE);m.paste(255,rect);return m
def place(im,x,y):
    a=blank();a.paste(im,(x,y));assert count(mask(a))==count(mask(im)),'screen clipping'
    return a
def point(r):return int(r['x']),int(r['y'])
def lock(s):return float(s['targetX']),float(s['targetY'])
def anchor(s):return tuple(round(v) for v in lock(s))
def group(rows):
    d=defaultdict(list)
    for r in rows:
        if 12<=int(r['id'][:2])<=28:d[r['id']].append(r)
    return d

proof=read(SC/'evidence.json');imports=table('imports');source(SC/'check/stones.png')
catalog={};index=defaultdict(int)
for row in imports:
    row['frame']=index[row['key']];index[row['key']]+=1;catalog[row['uid']]=row
snapshots=group(table('snapshots')); layers=group(table('layers'));events=table('events')
refCross=group(table('crossings'));refArea=group(table('zones'))
atlas=read(PACK/'F3/manifest.json')['clips'];sheet=read(OUT/'signs.json')
hero=ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
source(ROOT/'Assets/Scripts/Training/TrainingSprites.cs');source(ROOT/'Assets/Scripts/Adventure/CombatSliceView.cs')
source(SC/'SceneCheck.cs.in');source(OUT/'signs.mjs');source(OUT/'compose.py')
back=image(PACK/'S1/preview/battle_mountain_pair.png')

def stamp(key,x,y):
    c=sheet['clips'][key];u,v,w,h=c['rect'];dx,dy=c['anchor']
    part=image(OUT/'signs.png').crop((u,v,u+w,v+h));assert count(mask(part))==c['inkPx']
    return place(part,x-dx,y-dy)

def sprite(r):
    if r['owner']=='hero':im=image(hero);ox,oy=64,128
    else:
        rec=catalog[r['uid']];im=image(PACK/rec['file'])
        ox,oy=int(rec['pivotX']),int(rec['h'])-int(rec['pivotY'])
        if rec['key'] in atlas:
            cell=atlas[rec['key']]['frames'][rec['frame']]['frame'];u,v=cell['x'],cell['y']
            im=im.crop((u,v,u+cell['w'],v+cell['h']))
        assert im.size==(int(rec['w']),int(rec['h'])) and not int(r['trim'])
    if r['flip']=='True':im=ImageOps.mirror(im);ox=im.width-ox
    x,y=point(r);return place(im,x-ox,y-oy)

def shadow(s):
    # The player's shadow exists on the original capture but isn't a row in layers.tsv.
    im=Image.new('RGBA',(64,14))
    for y in range(14):
        for x in range(64):
            r=((x-31.5)/32)**2+((y-6.5)/7)**2
            if r<=1:im.putpixel((x,y),(38,15,23,80 if r>.65 else 142))
    return place(im,round(float(s['playerX']))-32,round(float(s['playerY']))-7)

def signals(states):
    groups=defaultdict(list)
    for owner,s in states.items():
        if s['state']=='Warning' and s['attack']=='thrower_stone':groups[lock(s)].append(owner)
    return {p:sorted(owners,key=lambda o:(float(states[o]['duration'])-float(states[o]['stateMs']),o))
            for p,owners in groups.items()}

def pair_layout(states,rows,mm):
    # Reserve both cast silhouettes before moving either shield. Fan vertically close pairs apart.
    origins={o:point(r) for (o,k),r in rows.items() if k=='glyph'}
    dest=origins.copy()
    if len(origins)==2:
        left,right=sorted(origins,key=lambda o:(origins[o][0],o))
        lx,ly=dest[left];rx,ry=dest[right]
        if abs(ly-ry)<51 and rx-lx<48:
            gap=48-(rx-lx);dest[left]=(lx-gap//2,ly);dest[right]=(rx+(gap+1)//2,ry)
    reserved=[]
    for (o,k),m in mm.items():
        if k=='body' and o!='hero':
            # Static reservation avoids a badge trembling against animated hands/arms.
            x,y=point(rows[o,k]);reserved.append((x-54,y-110,x+54,y+1))
        elif k in ('grip','stone','body','thumb','trail') and m.getbbox():reserved.append(m.getbbox())
    def free(rect):
        l,t,r,b=rect
        return l>=0 and t>=0 and r<=SIZE[0] and b<=SIZE[1] and all(
            r+3<=x or l>=u+3 or b+3<=y or t>=v+3 for x,y,u,v in reserved)
    for o,(x,y) in dest.items():
        options=((i*i+2*j*j,i,j) for i in range(-80,81,2) for j in range(-64,65,2))
        for _,i,j in sorted(options):
            rect=x+i-20,y+j-18,x+i+20,y+j+31
            if free(rect):
                dest[o]=(x+i,y+j);reserved.append(rect);break
        else:raise ValueError('no clear shield placement',o)
    return dest

def tether(o,base,rows,mm,avoid):
    """Two-tone stepped string to visible crown. Try near centre before fan-out."""
    x,y=base;y+=28;gx,_=point(rows[o,'body'])
    body=mm[o,'body'];l,t,r,b=body.getbbox();hits=[]
    for u in range(l,r):
        boundary=body.crop((u,t,u+1,b)).getbbox()
        if not boundary:continue
        v=t+boundary[1]-6
        if v-y<12:continue
        hits.append((abs(u-x)+abs(u-gx)+v,u,v))
    for _,u,v in sorted(hits):
        stamps=[];n=max(2,(v-y)//7)
        for j in range(1,n+1):
            a=round(x+(u-x)*j/n);b=round(y+(v-y)*j/n)
            if avoid.crop((a-3,b-3,a+4,b+4)).getbbox():break
            stamps.append((a,b))
        else:
            layer=blank();d=ImageDraw.Draw(layer)
            for a,b in stamps:
                d.rectangle((a-2,b-2,a+1,b+1),'#211a34');d.rectangle((a-1,b-1,a,b),'#84f5ef' if o==A else '#ffbd58')
            return layer
    return blank()

def replay(name,states):
    before=image(SC/'native'/(name+'.png'));assert sha(SC/'native'/(name+'.png'))==proof['hashesSHA256']['native/'+name+'.png']
    rows={(r['owner'],r['role']):r for r in sorted(layers[name],key=lambda r:int(r['order']))}
    parts={k:sprite(r) for k,r in rows.items()};mm={k:mask(a) for k,a in parts.items()}
    for r in refCross[name]:
        k,l=[tuple(r[v].split(':')) for v in ('lower','upper')]
        assert both(mm[k],mm[l])==int(r['pixels']),(name,k,l)
    cast=signals(states);chosen={v[0] for v in cast.values()}
    dest=pair_layout(states,rows,mm)
    assert set(dest)==set(o for v in cast.values() for o in v)
    logic=Image.new('L',SIZE);ground=blank();bars={};times={};glyphs={};contacts={};shifts={}
    for target,owners in cast.items():
        o=owners[0];x,y=anchor(states[o]);assert point(rows[o,'zone'])==(x,y)
        bounds=(x-53,y-40,x+53,y+40);logic.paste(255,bounds)
        ground.alpha_composite(parts[o,'zone'])
        for actor in owners:
            s=states[actor];elapsed=float(s['stateMs']);total=float(s['duration']);assert total==750
            fill=min(23,math.floor(elapsed*24/total)); times[actor]=dict(remainingMs=round(total-elapsed,3),fill=fill)
            bars[actor]=stamp(SIG[actor]+str(fill),x+(-19 if actor==A else 19),y+29)
            assert not count(C.subtract(mask(bars[actor]),box(bounds)))
    assert diff(mask(ground),logic)==0
    assert diff(union(m for (o,k),m in mm.items() if k=='zone'),logic)==0
    for o,bar in bars.items():ground.alpha_composite(bar)
    assert diff(mask(ground),logic)==0
    for o,(x,y) in dest.items():
        old=point(rows[o,'glyph']); shifts[o]=[x-old[0],y-old[1]]
        r=dict(rows[o,'glyph'],x=x,y=y);g=sprite(r);assert count(mask(g))==1148
        tag=stamp(SIG[o],x,y+23);g.alpha_composite(tag);glyphs[o]=g
    avoid=union([m for (o,k),m in mm.items() if k not in ('glyph','shadow')]+[mask(g) for g in glyphs.values()])
    for o,g in glyphs.items():
        if abs(shifts[o][0])>=12:
            link=tether(o,dest[o],rows,mm,avoid)
            g.alpha_composite(link);avoid=C.lighter(avoid,mask(link))
    for o,s in states.items():
        if s['state']=='Attacking':
            x,y=anchor(s);assert point(rows[o,'stone'])==(x,y-10)
            assert mm[o,'stone'].getbbox()[3]==y and s['duration']=='1'
            contacts[o]=stamp(SIG[o],x+(-9 if o==A else 9),y+13)

    def overlap(a,b):return sum(both(m,n) for m in a for n in b)
    def collisions(ms):return sum(both(m,n) for m,n in combinations(ms,2))
    old=[m for (o,k),m in mm.items() if k=='glyph'];new=[mask(g) for g in glyphs.values()]
    actors=[m for (o,k),m in mm.items() if k in ('body','grip','thumb','stone','trail')]
    assert not collisions(new) and not overlap(new,actors)
    marks=[mask(m) for m in [*bars.values(),*contacts.values()]]
    assert not collisions(marks) and not overlap(marks,actors),(name,collisions(marks),overlap(marks,actors))

    # The separating edge replaces only already-visible pixels of the rear model, never its eyes.
    rear,front=sorted((A,B),key=lambda o:int(rows[o,'body']['order']))
    block=union(m for (o,k),m in mm.items() if o==front and k in ('body','grip','thumb'))
    on_back=mm[rear,'body'];touch=both(on_back,mm[front,'body'])
    hidden=union(m for (o,k),m in mm.items() if k not in ('glyph','zone') and int(rows[o,k]['order'])>int(rows[rear,'body']['order']))
    exposed=C.subtract(on_back,hidden);rim=Image.new('L',SIZE)
    if touch:
        rim=C.multiply(exposed,block.filter(ImageFilter.MaxFilter(3)))
    # Match RGB outside modified source masks exactly, including the native hit flash and the hero's shadow.
    clean=back.copy();clean.alpha_composite(shadow(states[A]))
    for key,layer in parts.items():
        if key[1]=='shadow':clean.alpha_composite(layer)
    clean.alpha_composite(ground)
    for key,layer in parts.items():
        if key[1] not in ('zone','shadow','glyph'):clean.alpha_composite(layer)
    result=before.copy();result.paste(clean,(0,0),union(old))
    if len(chosen)<len(bars):
        assert all(s['state']=='Warning' for s in states.values())
        result.paste(clean,(0,0),C.subtract(logic,mm['hero','body']))
    else:
        for bar in bars.values():result.alpha_composite(bar)
    if touch:
        result.paste('#4699b3',(0,0,*SIZE),exposed.point(lambda v:40 if v else 0))
        result.paste('#97e9dd',(0,0,*SIZE),rim)
    for icon in [*contacts.values(),*glyphs.values()]:result.alpha_composite(icon)
    # Keep captured pixels in the hero, projectile and dust untouched.
    protected=union(m for (o,k),m in mm.items() if o=='hero' or k in ('stone','trail','dust'))
    delta=union(C.difference(a,b) for a,b in zip(result.convert('RGB').split(),before.convert('RGB').split()))
    assert both(delta,protected)==0,name
    assert not count(C.subtract(delta,union([logic,rim,exposed,*old,*new,*marks])))
    if refArea[name]:assert int(refArea[name][0]['pixels'])==count(logic)
    save('after/'+name+'.png',result.convert('RGB'))
    return dict(id=name,tick=int(states[A]['tick']),hp=int(states[A]['hp']),
                locks=[dict(x=p[0],y=p[1],leading=v[0],owners=v) for p,v in cast.items()],
                timing=times,contactStamps=list(contacts),shields=dest,offsets=shifts,
                zoneInk=count(logic),alphaDelta=diff(mask(ground),logic),duplicateZoneInk=sum(count(m) for (o,k),m in mm.items() if k=='zone')-count(logic),
                changedPixels=count(delta),heroAndFlyingVfxChanged=both(delta,protected),
                shieldVsBodyBefore=overlap(old,actors),shieldVsBodyAfter=overlap(new,actors),
                shieldVsShieldBefore=collisions(old),shieldVsShieldAfter=collisions(new),
                rearBodyOverlap=touch,rearBodyInk=count(on_back),rearVisibleBefore=count(C.subtract(exposed,union(old))),
                rearVisibleAfter=count(exposed),rimPixels=count(rim),
                overlappingStones=collisions([m for (o,k),m in mm.items() if k=='stone']),
                stoneCenters={o:point(r) for (o,k),r in rows.items() if k=='stone'},
                resolved=[o for o,s in states.items() if s['resolved']=='True'])

def boards(frames):
    names={int(f['id'][:2]):f['id'] for f in frames}
    colors=['#eedaae','#9de4d9','#e8eafa','#a7adc0']
    title=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',23)
    label=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
    def text(x,y,s,c=2,font=label):pen.text((x,y),s,colors[c],font=font)
    def panel(n,x,y,left,top,w,h,before=False,scale=2,mono=False):
        path=(SC/'native' if before else OUT/'after')/(names[n]+'.png')
        im=Image.open(path).crop((left,top,left+w,top+h)).convert('RGB')
        if mono:im=ImageOps.grayscale(im).convert('RGB')
        page.paste(im.resize((w*scale,h*scale),Image.Resampling.NEAREST),(x,y))

    page=Image.new('RGB',(1310,1200),'#1a1b2a');pen=ImageDraw.Draw(page)
    text(22,13,'双抛石   /   同一落点，两次独立投掷',0,title)
    text(732,19,'实测原图与离线合成   ·   最近邻 ×2   ·   左槽空菱 / 右槽双折角',3)
    for i,(n,l,t,w,s) in enumerate([(17,695,282,148,'错时 · 裂盾避开后排'),(17,208,368,144,'错时 · 余 750 / 117 ms'),
            (22,634,303,148,'同步 · 两盾分开指向'),(22,208,368,144,'同步 · 均余 317 ms')]):
        x=22+640*(i%2);y=60+643*(i//2)
        text(x,y,'原图',3);text(x+312,y,s,1)
        for j in range(2):panel(n,x+312*j,y+30,l,t if i!=1 else 330,w,295 if i<2 else 220,before=not j)
    save('compare.png',page)

    page=Image.new('RGB',(1310,705),'#1a1b2a');pen=ImageDraw.Draw(page)
    text(22,14,'触地与结算   /   标记表示石块来源，实际扣血按事件记录',0,title)
    for j,items in enumerate([[(18,'92  前排石落地'),(19,'93  玩家失血 22'),(20,'211  后排石落地'),(21,'212  玩家再失血 22')],
                              [(23,'69  两石在途'),(24,'92  同时落地 · 原图'),(24,'92  同时落地 · 双签'),(25,'93  双结算，仅扣血 22')]]):
        y=63+j*317
        text(22,y,'自然开局   /   HP 100 → 78 → 56，第二轮前排重新锁定 x = 246' if not j else '压力站位   /   HP 100 → 78，同一石心 (280, 490)，落地底缘 y = 500',1)
        for i,(n,s) in enumerate(items):
            x=22+320*i;text(x,y+32,'第 '+s.replace('  ',' 步  '),2)
            panel(n,x,y+63,196 if n in (20,21) else 205,437,150,114,before=n==24 and i==1)
    save('contact.png',page)

    page=Image.new('RGB',(1260,682),'#1a1b2a');pen=ImageDraw.Draw(page)
    text(18,12,'灰度检查   /   空菱与双折角   ·   引线只在横向避让较大时出现',0,title)
    for j,(n,l,t,s) in enumerate([(17,695,282,'错时 / 裂盾'),(22,634,303,'同时 / 裂盾'),(17,208,368,'错时 / 落点'),(28,1018,368,'反向 / 离靶')]):
        text(18+j*310,49,s,1);panel(n,18+j*310,79,l,t if j<2 else t-55,145,294,mono=True)
    save('gray.png',page)

def audit(frames):
    bynum={int(f['id'][:2]):f for f in frames}
    assert set(bynum)==set(range(12,29))
    assert bynum[17]['locks'][0]['leading']==B and bynum[17]['timing'][B]['remainingMs']==116.667
    assert bynum[18]['contactStamps']==[B] and list(bynum[18]['timing'])==[A]
    assert bynum[20]['stoneCenters'][A]==(280,490) and bynum[20]['locks'][0]['x']==246
    assert bynum[24]['contactStamps']==[A,B] and bynum[24]['overlappingStones']==355
    assert bynum[25]['resolved']==[A,B] and not any(bynum[25][k] for k in ('contactStamps','timing','shields'))
    assert bynum[28]['locks'][0]['y']==500 and bynum[28]['locks'][0]['x']==1090
    # Verify both event chains against HP in captured states. Resolution is a snapshot flag, not an event.
    log={}
    for scene,checkpoints in [('pair-spawn',[17,18,19,20,21]),('pair-stress',[23,24,25])]:
        entries=[e for e in events if e['scene']==scene];hurt=[e for e in entries if e['event']=='PlayerHurt']
        assert len(hurt)==(2 if scene=='pair-spawn' else 1)
        for i in checkpoints:
            f=bynum[i];tick=f['tick']; assert f['hp']==100-sum(int(e['damage']) for e in hurt if int(e['tick'])<=tick)
            assert f['contactStamps']==[e['source'] for e in entries if e['event']=='EnemyAttack' and int(e['tick'])==tick]
        log[scene]=dict(events=entries,hp=[bynum[i]['hp'] for i in checkpoints],captures=checkpoints)
    # Negative controls: don't merge targets just because they round to the same display pixel.
    sts={s['enemy']:dict(s) for s in snapshots[bynum[17]['id']]}
    sts[A]['targetX']='280.25';assert len(signals(sts))==2
    for st in ('Staggered','Dead','Recovering'):
        sts[B]['state']=st;assert list(signals(sts).values())==[[A]]
    assert signals({})=={}
    checked=[]
    for path,digest in inputs.items():
        assert digest==sha(ROOT/path),path
        if path in proof['sourceSHA256']:
            assert proof['sourceSHA256'][path]==digest,path
            checked.append(path)
    for path in files:
        if path.suffix=='.png':
            with Image.open(path) as im:im.verify()
    summary={k:sum(f[k] for f in frames) for k in ('shieldVsBodyBefore','shieldVsBodyAfter','shieldVsShieldBefore','shieldVsShieldAfter','alphaDelta','heroAndFlyingVfxChanged')}
    summary.update(samples=len(frames),warningSamples=sum(bool(f['timing']) for f in frames),
                   coTargetSamples=sum(bool(f['duplicateZoneInk']) for f in frames),
                   shields=sum(len(f['shields']) for f in frames),stoneContacts=sum(len(f['contactStamps']) for f in frames))
    print(json.dumps(summary))
    write('audit.json',dict(summary=summary,contexts=log,matchedSceneSourceHashes=checked,
        inputSHA256=inputs,outputSHA256={p.relative_to(OUT).as_posix():sha(p) for p in files}))

if __name__=='__main__':
    frames=[]
    for name,rows in snapshots.items():
        info=replay(name,{r['enemy']:r for r in rows});frames.append(info)
    write('frames.json',frames)
    boards(frames)
    audit(frames)
