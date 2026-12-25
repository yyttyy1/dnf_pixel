"""Compose only in F3. No writes to the sibling character and background packages."""
from pathlib import Path
import json
import csv
import math
import hashlib
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageOps

D = Path(__file__).resolve().parent
P = D.parent
ROOT = P.parents[2]
OUT = D/'review'
OUT.mkdir(exist_ok=True)
M = json.loads((D/'manifest.json').read_text('utf8'))
C = M['clips']
AT = M['attacks']
watch, stone, gate, slam, wall = AT
inputs = {}

@lru_cache(None)
def img(path):
    if D not in path.parents:
        inputs[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return Image.open(path).convert('RGBA')

@lru_cache(None)
def grab(name,k):
    clip = C[name]
    x,y,w,h = clip['frames'][k]['frame'].values()
    return img(D/clip['image']).crop((x,y,x+w,y+h))

def paste(canvas,sprite,xy,origin,flip=False):
    ox,oy=origin
    if flip:
        sprite=ImageOps.mirror(sprite)
        ox=sprite.width-ox
    canvas.alpha_composite(sprite,(round(xy[0])-ox,round(xy[1])-oy))

def fx(canvas,name,k,xy,flip=False):
    a=grab(name,k)
    if name in AT and AT[name]['travel']:
        data=AT[name]
        available = (xy[0]-68 if flip else 1126-xy[0])-data['radius']
        trim = max(0,data['travel']-round(available))
        if trim:
            # Keep the 16 px forward rail end + 6 px transparent gutter intact.
            cut=a.width-22
            tmp=a.crop((0,0,a.width-trim,a.height))
            tmp.paste(a.crop((cut,0,a.width,a.height)),(cut-trim,0))
            a=tmp
    paste(canvas,a,xy,C[name]['origin'],flip)

@lru_cache(None)
def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)

def text(canvas,x,y,label,size=14,c='#ece5d3',bold=False):
    ImageDraw.Draw(canvas).text((x,y),label,fill=c,font=font(size,bold),anchor='lt')

def first(*paths):
    return next(x for x in paths if x.exists())

mountain=img(first(P/'S1/preview/battle_mountain.png',P/'S1/work.png',ROOT/'Assets/Art/World/DuskTown/battle_mountain.png'))
pair=img(first(P/'S1/preview/battle_mountain_pair.png',P/'S1/preview/battle_mountain.png',P/'S1/work.png',ROOT/'Assets/Art/World/DuskTown/battle_mountain.png'))
sentry=img(first(P/'S1/preview/battle_mountain_sentry.png',P/'S1/preview/battle_mountain.png',P/'S1/work.png',ROOT/'Assets/Art/World/DuskTown/battle_mountain.png'))
oldgate=img(first(P/'S2/preview/available.png',ROOT/'Assets/Art/World/DuskTown/battle_tower.png'))
used=img(first(P/'S2/preview/used.png',ROOT/'Assets/Art/World/DuskTown/battle_tower.png'))
assert mountain.size==oldgate.size==used.size==(1194,672)
hero=img(ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png')

def gauge():
    board=Image.new('RGBA',(1060,900),'#231e31')
    text(board,24,18,'暮铃镇    /    五招范围',25,'#ffe6ad',True)
    text(board,24,59,'脚底为原点　右向母版　白刻度 = 32 px　实色端线 = 外沿　地面 1∶1',15)
    text(board,674,23,'暖色预警',16,'#ffd16a',True)
    text(board,674,55,'裂盾  ·  破势可断',15)
    fx(board,'break_window',0,(815,61))
    text(board,864,55,'整盾  ·  破势无效',15)
    fx(board,'armor',0,(1004,61))
    for j,(name,a) in enumerate(AT.items()):
        y=100+j*158
        x0,y0,x1,y1=a['bounds']
        text(board,24,y+11,a['name'],19,'#ffe6ad',True)
        text(board,24,y+42,name,14,'#c6b9cd')
        text(board,24,y+79,f"{a['warning']} / {a['active']} / {a['recovery']} ms",15)
        text(board,24,y+110,f"{x1-x0} × {y1-y0} px",16,'#faca82',True)
        for col,back in enumerate([mountain,oldgate]):
            x=200+420*col
            panel=back.crop((390,435,806,577))
            z,b=208-(x1+x0)//2,70
            fx(panel,name,8,(z,b))
            d=ImageDraw.Draw(panel)
            for xx in range(x0,x1+1):
                if xx%32==0: d.line((z+xx,10,z+xx,15),fill='white')
            d.line((z+x0,8,z+x1,8),fill='#312637',width=2)
            for v in (x0,x1): d.line((z+v,4,z+v,17),fill='#312637',width=2)
            for v in (y0,y1): d.line((z+x1+2,b+v,z+x1+10,b+v),fill='#312637',width=2)
            d.line((z,3,z,17),fill='#fff2b2',width=3)
            d.polygon([(z,119),(z-4,126),(z+4,126)],fill='#fff1b3',outline='#25172a')
            if col: panel=ImageOps.grayscale(panel).convert('RGBA')
            board.alpha_composite(panel,(x,y))
    board.save(OUT/'range.png')

def rows(file):
    with file.open(encoding='utf-8-sig') as f: return list(csv.DictReader(f))

rock=[r for r in rows(P/'E2/timing.csv') if r['clip']=='attack']
boss=rows(P/'E3/anchors.csv')

def frame_id(times,t):
    for j,d in enumerate(times):
        if t<d:return j
        t-=d
    return j

def draw_stone(canvas,source,dest,t):
    row=next((r for r in rock if float(r['end_ms'])>t),rock[-1])
    def prop(k):return img(P/f'E2/props/stone_{k%8:02}.png')
    actor=img(P/'E2'/row['source_frame']).copy()
    if row['rock']=='in_hand':
        paste(actor,prop(0),(int(row['rock_x']),int(row['rock_y'])),(14,14))
        actor.alpha_composite(img(P/'E2'/row['thumb']))
    paste(canvas,actor,source,(64,116))
    if 450<=t<=750:
        u=(t-450)/300
        x=(1-u)*(source[0]-37)+u*dest[0]
        y=(1-u)*(source[1]-73)+u*(dest[1]-10)-280*u*(1-u)
        if t<750:fx(canvas,'stone_flight',int(u*12),(x,y),True)
        paste(canvas,prop(math.floor(u*8)),(x,y),(14,14))
    if 751<=t<1051:fx(canvas,'stone_dust',int((t-751)*9/300),dest)

def enemy(canvas,name,xy,t,interrupt=False,crash=False,flip=False):
    if name==watch:
        if t<900: key='warning_%02d'%frame_id([100,130,170,200,180,120],t)
        elif t<1400: key='active_%02d'%int((t-900)/50)
        else: key='recover_%02d'%frame_id([80,110,170,230,170,140,110,90],t-1400)
        paste(canvas,img(P/f'E1/frames/{key}.png'),xy,(64,116),flip)
    else:
        clip='p2_wall_stun' if crash else 'p1_bell' if interrupt else ('p2_' if name==wall else 'p1_')+name
        timeline=[r for r in boss if r['clip']==clip]
        row=next((r for r in timeline if int(r['clip_ms'])+int(r['hold_ms'])>t), timeline[-1])
        paste(canvas,img(P/'E3'/row['file']),xy,(128,212),flip)

def test_frame(name,t,bell=False,flip=False,stage=None):
    # Posed examples are isolated from gameplay. Tests exercise both walls without moving any hitbox.
    config=AT[name]
    width=config['warning']
    alert=t<width and not (bell and t>=360)
    rung=bell and t>=360
    if stage is None: stage=mountain if name==watch else pair if name==stone else used if rung else oldgate
    scene=stage.copy()
    source={watch:740,stone:790,gate:730,slam:638,wall:354}[name]
    target={watch:550,stone:455,gate:553,slam:537,wall:150}[name]
    # Use a 248 px path for an exact 400 ms wall touch. The hero has sidestepped before contact.
    x=source-min(1,max(0,(t-width)/500))*config['travel']
    x=max(106,x)
    if flip: x=1194-x;target=1194-target
    hero_pos=(target,500+(56 if name==wall else 0))
    actor=(x,500)
    dest=(target,500) if name==stone else actor
    if alert:
        k=min(11,int(t*12/width)); fx(scene,name,k,dest,config['travel'] and not flip)
        if name==wall: fx(scene,'wall_target',k,(1126 if flip else 68,500),not flip)
    if rung and t<960:
        k=int((t-360)*18/600);fx(scene,'bell_source',k,(597,202));fx(scene,'bell_break',k,actor)
    if name==stone: draw_stone(scene,actor,dest,t)
    elif name==wall and t>=1120:
        enemy(scene,name,actor,t-1120,crash=True,flip=flip)
        if t<1520:fx(scene,'wall_crash',int((t-1120)*12/400),(1126 if flip else 68,500),not flip)
    else: enemy(scene,name,actor,t-360 if rung else t,rung,flip=flip)
    # Static hero probe at the depth edge; it is a scale reference, not a gameplay replay.
    if name in (watch,gate): hero_pos=(target,552)
    if name==stone: hero_pos=(target-76,500)
    paste(scene,hero,hero_pos,(64,116),flip)
    if alert:
        height={watch:134,stone:149,gate:175,slam:232,wall:183}[name]
        fx(scene,'break_window' if config['breakable'] else 'armor',0,(x,500-height))
    return scene

def contacts():
    board=Image.new('RGBA',(1104,1120),'#211d2b')
    samples=[(watch,600,380,False,'01    巡山冲撞　 /　单箭头'),(stone,600,306,False,'02    飞石　 /　矩形落区 · 内靶计时'),
            (gate,560,380,False,'03    守门冲撞　 /　双箭头'),(slam,350,380,False,'04    砸击　 /　齿圈 · 破势无效'),
            (wall,600,0,False,'05    撞墙冲锋　 /　三箭头 · 触墙标'),(wall,1185,658,False,'06    触墙　 /　撞晕反馈')]
    text(board,16,16,'暮铃镇    /    原寸叠放',22,'#ffe6ad',True)
    text(board,708,22,'独立预警与瞬时反馈    /    E1–E3    S1 · S2',15)
    for j,(name,t,x,bell,label) in enumerate(samples):
        scene=test_frame(name,t,bell,j==5)
        if j<5:scene.save(OUT/(name+'.png'))
        xx,yy=12+(j%2)*544,58+(j//2)*354
        text(board,xx,yy,label,15,'#ffe6ad')
        board.alpha_composite(scene.crop((x,246,x+536,568)),(xx,yy+22))
    board.save(OUT/'contacts.png')
    test_frame(slam,545,True).save(OUT/'bell.png')
    test_frame(wall,510,flip=True,stage=sentry).save(OUT/'sentry.png')

def onion():
    board=Image.new('RGBA',(1170,724),'#211d2b')
    text(board,16,17,'邻帧对照    /    前帧青 · 后帧粉 · 叠合白',19,'#ffe6ad',True)
    entries=[(watch,12,60),(gate,390,60),(wall,752,60),(stone,12,220),(slam,180,220),
             ('wall_target',411,220),('stone_flight',535,220),('stone_dust',665,220),
             ('wall_crash',838,220),('bell_break',12,455),('bell_source',324,455)]
    for name,x,y in entries:
        n=len(C[name]['frames']); k=n//3
        text(board,x,y,f'{name}   {k} · {k+1}',13)
        a=grab(name,k).getchannel('A'); b=grab(name,k+1).getchannel('A')
        from PIL import ImageChops
        out=Image.merge('RGB',(b,a,ImageChops.lighter(a,b)))
        board.paste(out,(x,y+25))
    board.save(OUT/'onion.png')

def movies():
    views=[(watch,380,False),(stone,306,False),(gate,380,False),(slam,380,False),
           (wall,0,False),(slam,380,True)]
    frames=[]
    for t in range(0,1600,25):
        page=Image.new('RGB',(1078,986),'#211d2b')
        for j,(name,x,bell) in enumerate(views):
            scene=test_frame(name,t,bell)
            tile=scene.crop((x,245,x+536,569))
            if bell: tile.paste(scene.crop((460,128,734,254)).resize((137,63),Image.Resampling.NEAREST),(3,3))
            page.paste(tile,(542*(j%2),330*(j//2)))
        frames.append(page)
    for stem,ms in [('native',25),('slow',75)]:
        path=OUT/(stem+'.apng')
        frames[0].save(path,format='PNG',save_all=True,append_images=frames[1:],loop=0,duration=ms,compress_level=4)
        im=Image.open(path)
        assert sum(im.seek(i) or im.info['duration'] for i in range(im.n_frames))==64*ms

def accessibility():
    # Functional stress tests: remove chroma, or collapse a pair of channels; no clinical claims.
    board=Image.new('RGB',(1360,785),'#211d2b')
    text(board,16,14,'仅靠形状　 /　预警识别',20,'#ffe6ad',True)
    for i,title in enumerate(('原色','灰度','红绿通道合并','蓝绿通道合并')):
        x=16+i*335
        text(board,x,57,title,15)
        for j,(name,t,xx) in enumerate([(watch,600,438),(stone,598,354),(gate,560,410),(slam,350,469),(wall,600,28),('bell',545,469)]):
            panel=test_frame(slam if name=='bell' else name,t,name=='bell').crop((xx,447,xx+320,553)).convert('RGB')
            if name!='bell':
                fxname='break_window' if AT[name]['breakable'] else 'armor'
                x0=grab(fxname,0);panel.paste(x0,(275,4),x0)
            r,g,b=panel.split()
            rg=Image.blend(r,g,.5);gb=Image.blend(g,b,.5)
            filtered=[panel,ImageOps.grayscale(panel),Image.merge('RGB',(rg,rg,b)),Image.merge('RGB',(r,gb,gb))][i]
            board.paste(filtered,(x,86+j*112))
    board.save(OUT/'shapes.png')

def audit():
    metrics={}
    for name,a in AT.items():
        # Compare the exported alpha of every key to the C# regions sampled at pixel centres.
        x,y=C[name]['origin']
        w,h=C[name]['size']
        bounds={watch:(-24,-38,284,38),stone:(-53,-40,53,40),gate:(-38,-41,318,41),
                slam:(-87,-47,87,47),wall:(-38,-43,348,43)}[name]
        assert list(bounds)==a['bounds']
        l,t,r,b=bounds
        pixels=Image.new('L',(w,h))
        for dy in range(t,b):
            for dx in range(l,r):
                if name!=slam or ((dx+.5)/87)**2+((dy+.5)/47)**2<=1:
                    pixels.putpixel((x+dx,y+dy),255)
        for k in range(12):
            actual=grab(name,k).getchannel('A').point(lambda alpha:255 if alpha else 0)
            assert actual.tobytes()==pixels.tobytes(),(name,k)
        assert sum(row['duration'] for row in C[name]['frames'])==a['warning']
        metrics[name]={'pixels':pixels.histogram()[255], 'alphaMaskDifferingPixelsOver12Keys':0}
        if not a['travel']: continue
        checks=0
        for dx in (0,1,25,119,220,a['travel']-1,a['travel'],a['travel']+1):
            for flip in [False,True]:
                x=68+a['radius']+dx if flip else 1126-a['radius']-dx
                for k in range(12):
                    frame=Image.new('RGBA',(1194,120))
                    fx(frame,name,k,(x,60),flip)
                    expected=(max(68,x-r),60+t,x-l,60+b) if flip else (x+l,60+t,min(x+r,1126),60+b)
                    assert frame.getbbox()==expected,(name,dx,k,flip)
                    checks+=1
        metrics[name]['bothWallChecks']=checks
    for name in ['Config/Enemy.csv','Config/EnemyAttack.csv','Assets/Scripts/Adventure/CombatSliceView.cs',
                 'Assets/Scripts/Combat/CombatActor.cs','Assets/Scripts/Combat/EnemyBrain.cs',
                 'Assets/Scripts/Combat/BattleSimulation.cs','Assets/Scripts/Progression/AdventureSession.cs',
                 '.agents/art/swordsman/2026-12-25/H7/scale.json','.agents/art/swordsman/2026-12-25/H7/palette.csv',
                 '.agents/art/production-v1/E1/source/poses.py','.agents/art/production-v1/E2/timing.csv',
                 '.agents/art/production-v1/E3/anchors.csv']:
        inputs[name]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    out={'geometry':metrics,'inputSha256':dict(sorted(inputs.items()))}
    (D/'audit.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n','utf8')
    print(metrics)

if __name__=='__main__':
    gauge()
    contacts()
    onion()
    accessibility()
    movies()
    audit()
