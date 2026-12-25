"""Publish the last fully successful run. Compare native camera captures to source masks."""
from run import ROOT,TMP,OUT,PACK,RES,sha,write
from PIL import Image, ImageChops, ImageOps, ImageDraw, ImageFont
import csv,json,re,shutil
from collections import defaultdict

run=TMP/(TMP/'latest.txt').read_text('utf8')
log=(run/'unity.log').read_text('utf8',errors='replace')
assert 'SCENE_CHECK_PASS' in log
inputs=json.loads((TMP/'inputs.json').read_text('utf8'))
for path,h in inputs['source'].items():assert sha(ROOT/path)==h,path
clips={r['uid']:r for r in inputs['clips']}

def rows(n):
    return list(csv.DictReader((run/(n+'.tsv')).open(encoding='utf-8-sig'),delimiter='\t'))
def table(n,values):
    with (OUT/(n+'.tsv')).open('w',encoding='utf8',newline='') as fp:
        out=csv.DictWriter(fp,values[0].keys(),delimiter='\t',lineterminator='\n')
        out.writeheader();out.writerows(values)
def count(im):return sum(im.histogram()[1:])
def mask(im):return im.point(lambda v:255 if v else 0)

def rgbdiff(a,b):
    r,g,b=ImageChops.difference(a.convert('RGB'),b.convert('RGB')).split()
    return ImageChops.lighter(ImageChops.lighter(r,g),b)
size=(1194,672)
byid=defaultdict(list);layers=defaultdict(list)
for r in rows('snapshots'):byid[r['id']].append(r)
for r in rows('layers'):layers[r['id']].append(r)
backs={f['key']:Image.open(PACK/f['path']).convert('RGB') for f in clips.values() if f['key'] in {r[0]['stage'] for r in byid.values()}}
hero=Image.open(ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png').convert('RGBA')
assert hero.crop((50,108,60,120)).getbbox()[3]+108==116

def layer(r):
    if r['uid']=='hero_idle_0':a=hero;ox,oy=64,128
    else:
        f=clips[r['uid']];a=Image.open(RES/(r['uid']+'.png')).convert('RGBA');ox,oy=f['ox'],f['oy']
    trim=int(r['trim'])
    if trim:
        w,h=a.size;b=a.crop((0,0,w-trim,h));b.paste(a.crop((w-22,0,w,h)),(w-trim-22,0));a=b
    if r['flip']=='True':ox=a.width-ox;a=ImageOps.mirror(a)
    pos=int(r['x'])-ox,int(r['y'])-oy
    return a,pos

def mk_zone(st):
    k=st['attack'];z=Image.new('L',size);d=ImageDraw.Draw(z)
    x,y=[round(float(st[t])) for t in ('x','y')]
    if k in ('thrower_stone','gate_slam'):
        x,y=[round(float(st[t])) for t in ('targetX','targetY')]
        if k=='gate_slam':
            for dx in range(-87,87):
                for dy in range(-47,47):
                    if ((dx+.5)/87)**2+((dy+.5)/47)**2<=1:z.putpixel((x+dx,y+dy),255)
        else:d.rectangle((x-53,y-40,x+52,y+39),fill=255)
    else:
        travel,r,dy={'watcher_charge':(260,24,38),'gate_charge':(280,38,41),'gate_wall_charge':(310,38,43)}[k]
        end=x+int(st['dir'])*travel
        d.rectangle((max(68,min(x,end)-r),y-dy,min(1126,max(x,end)+r)-1,y+dy-1),fill=255)
    return z

stats=[];checks=[];overlap=[];warnings=[];evidence={}
for folder in ('native','compare','check'):(OUT/folder).mkdir(exist_ok=True)
for name,states in byid.items():
    snap=states[0];bg=backs[snap['stage']];scene=Image.open(run/(name+'.png')).convert('RGB');assert scene.size==size
    front=Image.new('L',size);blocks={};zones=Image.new('L',size)
    for r in sorted(layers[name],key=lambda r:int(r['order']),reverse=True):
        a,(x,y)=layer(r);alpha=Image.new('L',size);alpha.paste(a.getchannel('A'),(x,y));ink=mask(alpha)
        blocked=count(ImageChops.multiply(ink,front));total=count(ink)
        owner,role=r['owner'],r['role'];key=owner+':'+role
        for part,m in blocks.items():
            if part.split(':')[0]==owner:continue
            n=count(ImageChops.multiply(ink,m))
            if n:overlap.append(dict(id=name,lower=key,upper=part,pixels=n))
        if role=='zone':zones=ImageChops.lighter(zones,ink)
        solid=alpha.point(lambda p:255 if p==255 else 0)
        visible=ImageChops.subtract(solid,front)
        ref=Image.new('RGB',size);ref.paste(a,(x,y))
        diff=ImageChops.multiply(rgbdiff(scene,ref),visible)
        stats.append(dict(id=name,owner=owner,role=role,ink=total,covered=blocked,pct=round(100*blocked/total,2) if total else None,
            visibleOpaque=count(visible),errorGT2=sum(diff.histogram()[3:]),screenBounds=ink.getbbox(),clipped=count(a.getchannel('A'))-total))
        blocks[key]=ink;front=ImageChops.lighter(front,ink)
    if zones.getbbox():
        logic=Image.new('L',size)
        for st in states:
            if st['state']=='Warning':logic=ImageChops.lighter(logic,mk_zone(st))
        actual=rgbdiff(Image.open(run/(name+'-zone.png')),bg).point(lambda t:255 if t>2 else 0)
        warnings.append(dict(id=name,attack=next(st['attack'] for st in states if st['state']=='Warning'),pixels=count(logic),
            bounds=logic.getbbox(),alphaDelta=count(ImageChops.difference(logic,zones)),cameraDelta=count(ImageChops.difference(logic,actual))))
    checks.append(dict(id=name,heroRootY=layers[name][0]['y'],heroSoleY=int(layers[name][0]['y'])-12,shadowY=round(float(snap['playerY'])),jump=snap['jump']))
for n,data in [('visibility',stats),('crossings',overlap),('feet',checks),('zones',warnings)]:table(n,data)
print('zone err',[(r['id'],r['alphaDelta'],r['cameraDelta']) for r in warnings if r['alphaDelta'] or r['cameraDelta']]);print('clips',[(r['id'],r['role'],r['clipped']) for r in stats if r['clipped']]);print('RGB errors',[(r['id'],r['owner'],r['role'],r['errorGT2']) for r in stats if r['errorGT2']][:8]);print('total',sum(t['visibleOpaque'] for t in stats))
assert all(r['alphaDelta']==r['cameraDelta']==0 for r in warnings)
assert not any(t['clipped'] for t in stats)
flashed={'07-hit','19-dust','21-second-dust','25-overlap-dust'}
assert {(t['id'],t['owner']) for t in stats if t['errorGT2']}=={(id,'hero') for id in flashed}
for p in sorted(run.glob('*.png')):
    assert Image.open(p).size==size
    dest='compare' if p.stem.endswith(('-zone','-stock')) else 'native'
    out=OUT/dest/p.name
    shutil.copyfile(p,out)
    evidence[out.relative_to(OUT).as_posix()]=sha(p)
for p in run.glob('*.tsv'):shutil.copyfile(p,OUT/p.name)
write(OUT/'evidence.json',dict(unity=re.findall('^SCENE_.*$',log,re.M),run=run.name,logSHA256=sha(run/'unity.log'),startupHRAssertions=log.count("Assertion failed on expression: 'SUCCEEDED(hr)'"),
    imported=len(clips),samples=len(byid),warningChecks=len(warnings),unshadedSamples=sum(t['visibleOpaque'] for t in stats if t['id'] not in flashed or t['owner']!='hero'),
    heroFlash=sorted(flashed),hashesSHA256=evidence,sourceSHA256={k:v for k,v in inputs['source'].items() if not k.endswith('.meta')}))

# Native crops only. Coordinates are screen pixels, not rescaled from a storyboard.
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
large=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',21)
def board(filename,title,panels,w,h,n,scale=1):
    stride=w*scale+12;high=h*scale+42
    page=Image.new('RGB',(stride*n+12,high*((len(panels)+n-1)//n)+53),'#21202c');d=ImageDraw.Draw(page)
    d.text((14,10),title,font=large,fill='#ffde9c')
    for j,(pre,x,y,text) in enumerate(panels):
        path,=run.glob(pre+'.png');im=Image.open(path).crop((x,y,x+w,y+h)).convert('RGB')
        if pre=='04-horn-miss' and j==1:
            r=next(r for r in layers[pre] if r['owner']=='watcher-1' and r['role']=='body')
            a,(ax,ay)=layer(r);im.paste(a,(ax-x,ay-y),a)
            pen=ImageDraw.Draw(im)
            for xx,c in [(261,'#ffa843'),(280,'#ffffff'),(286,'#37f8ea')]:pen.line((xx-x,7,xx-x,h-7),fill=c)
        xpos=12+j%n*stride;ypos=48+j//n*high
        d.text((xpos,ypos),text,font=font,fill='#e5e6fc')
        page.paste(im.resize((w*scale,h*scale),Image.Resampling.NEAREST),(xpos,ypos+29))
    page.save(OUT/'check'/(filename+'.png'))
board('edge','巡山偶　/　同深度末段对照 · ×2　　橙 盔角　白 玩家脚点　青 判定前沿',[
 ('04-horn-miss',195,374,'A　实际 491.67 ms，玩家在前'),('04-horn-miss',195,374,'A　仅检查图：前置本体，x 261 / 280 / 286'),
 ('06-missed',195,374,'A　终点 306，未中 · HP 100'),('07-hit',195,374,'B　起点左移 3 px，命中 · HP 76')],182,150,2,2)
board('stones','双抛石　/　左三列为自然开局，右列为重叠压力样本 · ×2',[
 ('13-grip',687,435,'441.67 ms　握石'),('14-release-tick54',687,435,'450.00 ms　松手'),('15-release-tick55',687,435,'458.33 ms　飞出'),('22-overlap-grip',638,366,'重叠　同时握石'),
 ('17-two-zones',718,286,'裂盾盖到另一只'),('17-two-zones',215,388,'自然同靶，倒数不同'),('18-stone-land',215,388,'落点 (280,500)'),('24-overlap-contact',215,388,'同刻双石完全重合')],142,194,4,2)
board('walls','守门人　/　同样 248 px，左侧比右侧晚一个逻辑步撞晕 · 1:1',[
 ('33-left-rail',0,289,'钟路 · 裁短 62，终点 x68'),('33-right-rail',738,289,'哨塔 · 裁短 62，终点 x1126'),
 ('35-left-contact',0,289,'撞晕 x106，盾左余 3 px'),('35-right-contact',738,289,'撞晕 x1088，盾右余 3 px'),
 ('37-left-stun',0,289,'撞后 508 ms，地标和冲击均撤掉'),('37-right-stun',738,289,'撞后 508 ms，同一套镜像')],456,294,2)
board('warning','五招预警　/　左：原占位　右：候选　· 同一拍，1:1',[(name+s,x,y,text+suffix) for name,x,y,text in [
    ('02-watch',220,342,'巡山'),('17-two-zones',106,342,'同靶投石'),('29-gate',218,302,'哨塔冲撞'),('31-slam',124,243,'砸击（预设选招）'),('33-left-rail',0,293,'二阶段冲墙')]
    for s,suffix in [('-stock',' · 旧显示'),('',' · F3')]],555,310,2)
