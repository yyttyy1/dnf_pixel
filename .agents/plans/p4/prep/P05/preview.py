"""Compose J16 source pixels offline at world scale, plus a HUD clearance proof."""
from functools import lru_cache
from PIL import Image, ImageDraw, ImageChops, ImageFont
import json, math
from bake import PROJECT, BASE, OUT

P4=PROJECT/'Assets/Resources/P4'
DATA=json.loads((OUT/'rift.json').read_bytes())
CLIPS={c['id']:c for c in DATA['clips']}
POSES=json.loads((P4/'hero/poses.json').read_bytes())['frames']
GOLD='#ffd67e'
MINT='#82f2ca'
TEXT='#fff5d8'

@lru_cache(None)
def image(path):
    return Image.open(path).convert('RGBA')

def tile(sheet,w,h,i,cols):
    x,y=(i%cols)*w,(i//cols)*h
    return sheet.crop((x,y,x+w,y+h))

def mirror(pic): return pic.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
def tint(pic,c): return ImageChops.multiply(pic,Image.new('RGBA',pic.size,(*c,255)))

@lru_cache(None)
def font(n,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if bold else 'msyh.ttc'),n)

def text(pic,xy,s,n=16,color=TEXT,anchor='lm',bold=False):
    ImageDraw.Draw(pic).text(xy,s,font=font(n,bold),fill=color,anchor=anchor)

def rect(pic,x,y,w,h,rgba):
    pic.alpha_composite(Image.new('RGBA',(w,h),rgba),(x,y))

def fx(pic,id,ms,x,y,right=True):
    clip=CLIPS[id]
    frame=int(ms*clip['fps']/1000)
    if frame>=clip['count']: return
    spr=tile(image(OUT/'rift.png'),DATA['frameWidth'],DATA['frameHeight'],clip['start']+frame,DATA['columns'])
    if not right and clip['mirrorByFacing']: spr=mirror(spr)
    pic.alpha_composite(spr,(x-clip['pivotX'],y-clip['pivotY']))

def mob(pic,id,row,progress,x,y,right=False):
    sheet=image(P4/f'beast3/rift_{id}.png')
    w,h=sheet.width//8,sheet.height//6
    spr=tile(sheet,w,h,row*8+min(7,int(progress*8)),8)
    pic.alpha_composite(mirror(spr) if right else spr,(x-w//2,y-h+12))

def hero(pic,x,y,ms=0,hurt=False,right=True):
    pose='hurt' if hurt and ms<360 else 'idle'
    f=[p for p in POSES if p['clip']==pose and p['ms']<=ms][-1]
    sheet=image(P4/'hero/base.png')
    u,v,w,h=f['x'],sheet.height-f['y']-f['h'],f['w'],f['h']
    spr=sheet.crop((u,v,u+w,v+h))
    if pose=='hurt' and int((360-ms)/80)%2==0: spr=tint(spr,(255,122,102))
    pic.alpha_composite(spr if right else mirror(spr),(x-(f['px'] if right else w-f['px']),y-h+f['py']))

def surge(pic,ms,x,y,kind='reflux'):
    if not 0<=ms<600: return
    spr=tile(image(P4/'beast3/rift-surge.png'),192,96,int(ms/50),3)
    scale={'post':.8,'rebound':1.25,'hammer':.65}.get(kind,1)
    if kind=='rebound': spr=tint(spr,(128,255,173))
    elif kind in ('post','reflux'): spr=tint(spr,(226,154,255))
    w,h=round(192*scale),round(96*scale)
    pic.alpha_composite(spr.resize((w,h),Image.Resampling.NEAREST),(x-w//2,y-5-round(78*scale)))

def bank(pic):
    rect(pic,68,548,1058,34,(44,147,102,110))
    rect(pic,68,548,1058,2,(167,255,174,240))
    rect(pic,964,553,156,24,(19,53,52,238))
    text(pic,(1042,565),'下岸 · 仅免汲能',17,'#b6ffbe','mm')

def panel(pic,x,y,label,t,good=False):
    col=MINT if good else GOLD
    rect(pic,x-63,y-13,126,29,(19,27,50,242))
    rect(pic,x-63,y+12,math.ceil(126*(1-t)),4,col)
    text(pic,(x,y),label,17,col,'mm')

def mask(pic,x,y,rx,ry,progress,dry=True):
    top=max(424,y-ry); bottom=min(582,y+ry)
    a=Image.new('RGBA',pic.size)
    for j in range(top,bottom):
        if dry and j>=548: continue
        for i in range(x-rx,x+rx):
            d=math.hypot((i-x+.5)/rx,(j-y+.5)/ry)
            if d>1: continue
            edge=j<top+3 or j>=bottom-3 or (dry and j>=545) or (1-d)*ry<3
            r,g,b,o=(255,229,173,255) if edge else (170,142,249,146) if (i+j)%24<3 else (84,83,213,89)
            a.putpixel((i,j),(r,round(g*(1-.45*progress)),round(b*(1-.47*progress)),o))
    pic.alpha_composite(a)

def scene(kind,ms):
    pic=image(P4/('rift/field.png' if kind in ('ebb','hammer','flood') else 'rift/boss.png')).copy()
    if kind!='ebb': bank(pic)
    if kind in ('ebb','flood'):
        flood=kind=='flood'
        x,y=(606,484) if flood else (422,500)
        px,py=(815,518) if flood else (246,500)
        fx(pic,'rill_draw',ms,px,py)
        hero(pic,px,py,ms,True,not flood)
        age=ms+1000/120
        mob(pic,'siphon_flood' if flood else 'siphon',3 if age<80 else 4,
            age/80 if age<80 else (age-80)/1100,x,y,flood)
        surge(pic,ms,x,y,'post')
    elif kind=='hammer':
        x=round(703-.76*min(300,ms)); y=526
        fx(pic,'brine_ram',ms,x,y,False)
        # A nearby post is still warning while the ram sweeps behind it.
        progress=(440+ms)/1350
        mask(pic,424,500,160,112,progress)
        mob(pic,'siphon',2,progress,424,500,True)
        mob(pic,'warden',3 if ms<300 else 4,ms/300 if ms<300 else (ms-300)/930,x,y)
        hero(pic,503,580)
        panel(pic,424,375,'浅潮 · 可破',progress)
        if ms>=300: surge(pic,ms-300,x,y,'hammer')
    elif kind in ('palm','leap'):
        leap=kind=='leap'; x,y=626,511
        fx(pic,'pearl_cut',ms,x,y,leap)
        mob(pic,'lockmaster_p2' if leap else 'lockmaster',3 if ms<70 else 4,
            ms/70 if ms<70 else (ms-70)/240,x,y,leap)
        hero(pic,737 if leap else 486,575,0,False,not leap)
        surge(pic,ms-1000/120,x+44 if leap else x,y,'flash')
    elif kind in ('miss','rebound','locked','break'):
        x,y=641,509
        if kind=='rebound': fx(pic,'lock_reverse',ms,x,y)
        if kind=='locked':
            mask(pic,610,506,104,49,.85)
            rect(pic,605,501,10,10,'#ff7d61')
            for i in range(48):
                a=math.tau*i/48
                u,v=round(610+104*math.cos(a)),round(506+49*math.sin(a))
                rect(pic,u-2,v-2,5,3 if v>=548 else 5,'#ffefac' if v>=548 else '#ff7d61')
            mob(pic,'lockmaster_p2_reflux',2,.85,x,y)
            panel(pic,x,y-210,'反流已成',.68,True)
        elif kind=='miss':
            age=ms+1000/120
            mob(pic,'lockmaster_p2_reflux',3 if age<100 else 4,
                age/100 if age<100 else (age-100)/1800,x,y)
        else:
            success=kind=='rebound'
            t=ms/(2350 if success else 1800)
            mob(pic,'lockmaster_p2',5,t,x,y)
            panel(pic,x,y-210,'潮反 · 追击' if success else '破绽 · 追击',t,True)
        hero(pic,383 if kind=='miss' else 536,580)
        if kind=='miss': surge(pic,ms,490,506)
        if kind=='rebound': surge(pic,ms,x,y,'rebound')
    else: raise ValueError(kind)
    return pic

def proof():
    rows=[('ebb',160,330,'浅滩汲能 · 抽出双珠'),('flood',240,712,'深滩汲能 · 向上合拢'),('hammer',125,582,'截潮突槌 · 水尾向后'),
          ('palm',34,600,'拍浪 · 朝左'),('leap',42,646,'飞扑 · 朝右'),('locked',0,617,'潮印锁定 · 已离圈，尚未结算'),
          ('miss',148,550,'潮印扑空 · 原落点水花'),('break',160,601,'破势打断 · 常规破绽'),('rebound',160,627,'反噬成功 · 双闸倒卷')]
    out=Image.new('RGBA',(1384,1240),'#0f1826')
    text(out,(20,35),'逆潮裂谷   /   战斗特效',26,TEXT,bold=True)
    text(out,(1364,35),'P05    ·    J16  角色与地图    /    1 : 1  离线试摆',17,MINT,'rm')
    for i,(kind,ms,x,label) in enumerate(rows):
        a=20+i%3*452; b=68+i//3*384
        rect(out,a,b,440,378,'#1c2a3a')
        text(out,(a+11,b+21),label,17,MINT if i==8 else TEXT,bold=True)
        text(out,(a+427,b+21),f'{ms:03} ms' if ms else '预警期',15,GOLD,'rm')
        out.alpha_composite(scene(kind,ms).crop((x-220,266,x+220,602)),(a,b+42))
    out.convert('RGB').save(BASE/'proof.png')

def clearance():
    # 1280x720 HUD units laid over 1194x672 battle pixels. No screen capture.
    pic=scene('hammer',120).resize((1280,720),Image.Resampling.NEAREST)
    def bar(x,y,w,h):
        rect(pic,x,y,w,h,(29,28,43,241)); rect(pic,x,y,w,2,GOLD)
    bar(22,18,1236,124)
    text(pic,(45,54),'逆潮裂谷   /   潮眼',25,TEXT,bold=True)
    text(pic,(45,105),'守堤者   ·   截潮突槌                         汲能桩   ·   浅滩汲能',20,GOLD)
    text(pic,(1230,54),'下岸与技能栏净空检查    /    离线合成',17,MINT,'rm')
    bar(198,150,884,48)
    text(pic,(216,174),'已到下方干岸　·　汲能无效，留意突槌',21,MINT)
    rect(pic,198,194,518,4,MINT)
    bar(22,634,1236,36)
    for i,key in enumerate('FGH'): text(pic,(46+396*i,652),key+'     空槽',18,MINT)
    bar(22,670,1236,43)
    text(pic,(46,692),'X 普攻      A 追斩      S 破势      D 回风守      C 跳跃      Esc 暂停',18,MINT)
    pic.convert('RGB').save(BASE/'shore.png')

if __name__=='__main__':
    proof()
    clearance()
