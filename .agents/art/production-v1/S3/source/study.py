"""Offline scene plates; the executable and source assets are only read."""
from pathlib import Path
import csv, json, math
from PIL import Image, ImageDraw, ImageFont, ImageOps
from post import OUT,ROOT,H7,ART,POST,DATA,HUE,CLIPS,NEAREST

REVIEW=OUT/'review'
PLATES=OUT/'plates'
for folder in (REVIEW,PLATES): folder.mkdir(exist_ok=True)
STAGE=(1194,672)
BASE=Image.open(ART/'DuskDojo.png').convert('RGB')
HERO=Image.open(ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png').convert('RGBA')
SCENE=BASE.resize(STAGE,NEAREST).convert('RGBA')
TRACE=json.loads((OUT/'trace.json').read_text(encoding='utf-8-sig'))
TICK={int(r['tick']):r for r in TRACE}
INK='#19182b'; MILK='#ffeecb'; GOLD='#ffd182'; MINT='#88e5ce'; ROSE='#ff9478'

def label(im,x,y,msg,sz=16,color=MILK,anchor='lm',strong=False,edge=0):
    face=ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if strong else '')+'.ttc',sz)
    ImageDraw.Draw(im).text((x,y),msg,font=face,fill=color,anchor=anchor,stroke_width=edge,stroke_fill=INK)

def frames(clip):
    return [Image.open(p).convert('RGBA') for p in sorted((OUT/'frames'/clip).glob('*.png'))]

def plate(size): return Image.new('RGB',size,INK)

def place(dst,src,x,y,anchor=None):
    u,v=anchor or (src.width//2,src.height)
    dst.alpha_composite(src,(round(x)-u,round(y)-v))

def quiet_floor():
    # Only soften the fighting surface. Retain the exact original steps of the rail and the apron.
    new=BASE.copy()
    for y in range(207,302):
        for x in range(600):
            r,g,b=BASE.getpixel((x,y))
            k=max(0, 1-abs(x-344)/189)
            warmth=(76+46*k,49+18*k,62+8*k)
            blend=.86 if r<161 else .86-.44*min(1,(r-161)/52)
            new.putpixel((x,y),tuple(round(base+(c-base)*blend) for base,c in zip(warmth,(r,g,b))))
    return new

FLOOR=quiet_floor()
PROPOSAL=FLOOR.resize(STAGE,NEAREST).convert('RGBA')

def oval(w,h,warn=False):
    out=Image.new('RGBA',(w,h))
    for x in range(w):
        for y in range(h):
            r=((x+.5-w/2)/(w/2))**2+((y+.5-h/2)/(h/2))**2
            if r>1: continue
            c=(38,15,23,80 if r>.65 else 142)
            if warn: c=(255,174,65,255) if r>.95 else (255,50,23,245) if r>.87 else (255,19,40,96)
            out.putpixel((x,y),c)
    return out

SHADOW=oval(64,14)
AREA=oval(248,88,True)

def fade(im,k):
    faded=im.copy()
    faded.putalpha(im.getchannel('A').point(lambda a: round(a*k)))
    return faded

def pulse(im,x,y,k):
    place(im,AREA,x,y,(124,44))
    inner=fade(AREA.resize((max(1,round(248*k)),max(1,round(88*k))),NEAREST),.7 if k<1 else 1)
    place(im,inner,x,y,(inner.width//2,inner.height//2))

def reel():
    proof=plate((1728,760)); onion=plate((1728,760))
    titles=['向右受力','向左受力','重练 · 满血']
    clips=[frames(c) for c in CLIPS]
    for strip,title in ((proof,'木桩   /   主动时间 · 毫秒'),(onion,'邻帧叠图   /   玫红为上一帧 · 青色为当前帧')):
        label(strip,25,25,title,19,GOLD,strong=True)
    for row,(name,(seq,_)) in enumerate(CLIPS.items()):
        y=row*236+45
        for strip in (proof,onion): label(strip,23,y+82,titles[row],15,MINT,strong=True)
        now=0
        for i,img in enumerate(clips[row]):
            x=134+198*i
            prev=clips[row][i-1]
            p=Image.new('RGBA',img.size,'#333246')
            p.alpha_composite(img)
            q=Image.new('RGBA',img.size,'#333246')
            for src,color in ((prev,'#ed597e'),(img,'#51f4da')):
                ghost=Image.new('RGBA',img.size,color)
                ghost.putalpha(src.getchannel('A').point(lambda v:v*.65))
                q.alpha_composite(ghost)
            for strip,sprite in ((proof,p),(onion,q)):
                strip.paste(sprite.resize((192,192),NEAREST),(x,y))
                label(strip,x+96,y+209,f'{now}  ·  {seq[i][1]} ms',14,MILK,'mm')
            now+=seq[i][1]
    proof.save(REVIEW/'poses.png'); onion.save(REVIEW/'neighbors.png')

def zoom():
    strip=plate((384*4,384))
    for i,im in enumerate((frames('reset')[-1],*frames('hit_right')[:2],frames('reset')[1])):
        strip.paste(im.resize((384,384),NEAREST),(384*i,0),im.getchannel('A').resize((384,384),NEAREST))
    strip.save(REVIEW/'edges-4x.png')

def hud(im,x,y,hp,flash=0):
    d=ImageDraw.Draw(im)
    if hp>0:
        d.rectangle((x-38,y-105,x+37,y-96),'#231427')
        d.rectangle((x-36,y-103,x-37+round(72*hp),y-98),'#ff6747')
    if flash>0:
        fy=y-159+round(flash/13)
        label(im,x,fy+2,'12',26,'black','mm',True)
        label(im,x,fy,'12',26,'#ffe683','mm',True)

def room(bg,hero,targets,bars=True):
    im=bg.copy()
    for x,y in [hero,*[r[:2] for r in targets]]: place(im,SHADOW,x,y,(32,7))
    for x,y,warning in targets:
        if warning: pulse(im,x,y,warning)
    objects = [(y*2,POST,(x,y),None) for x,y,_ in targets]
    objects.append((hero[1]*2+1,HERO,hero,(64,115)))
    for _,art,(x,y),anchor in sorted(objects,key=lambda v:v[0]): place(im,art,x,y,anchor)
    if bars:
        for x,y,_ in targets: hud(im,x,y,1)
    return im

def scene_export():
    FLOOR.save(PLATES/'dojo-floor-test.png')
    FLOOR.quantize(256,dither=Image.Dither.NONE).save(REVIEW/'palette-test.png')
    layer=Image.new('RGBA',BASE.size)
    layer.paste(FLOOR.crop((0,207,600,302)),(0,207))
    layer.save(PLATES/'floor-only.png')
    for bg,name in ((SCENE,'original'),(PROPOSAL,'sample')):
        room(bg,(470,502),[(682,502,0)]).save(PLATES/f'{name}-spawn.png')
        r=TICK[566]
        room(bg,tuple(map(round,r['hero'])),[(398,446,r['warning'])]).save(PLATES/f'{name}-warning.png')
        room(bg,(710,556),[(795,556,.68),(258,498,0)]).save(PLATES/f'{name}-wave3.png')
    for wh in [(960,540),(1280,720)]:
        image=Image.open(PLATES/'sample-wave3.png')
        image.resize(wh,NEAREST).save(REVIEW/f'fit-{wh[0]}.png')

def guides():
    im=PROPOSAL.copy()
    d=ImageDraw.Draw(im,'RGBA')
    d.rectangle((0,0,1193,96),INK)
    label(im,24,26,'暮铃道场    /    行动区与机关边界',22,GOLD,strong=True)
    label(im,24,66,'1194 × 672    ·    32 PPU     /     绿线为脚点边界     /     珊瑚线为命中椭圆     /     三波位置合并标示',16)
    d.rectangle((0,611,1193,671),INK)
    label(im,25,640,'下栏  y = 611     /     最近可行脚点还余 29 px     /     第三波机关最下沿 y = 600，余 11 px',16,GOLD)
    d.rectangle((68,424,1126,582),outline=MINT,width=2)
    for x,y in [(68,424),(1126,424),(68,582),(1126,582)]:
        place(im,SHADOW,x,y,(32,7)); place(im,HERO,x,y,(64,115))
        label(im,x,y-135,f'{x} , {y}',14,MINT,'mm',True,2)
    for name,x,y in [('01',682,502),('02',398,446),('03a',795,556),('03b',258,498)]:
        if name!='01': d.ellipse((x-124,y-44,x+124,y+44),outline=ROSE,width=2)
        place(im,POST,x,y)
        d.rectangle((x-18,y-82,x+17,y-1),outline=GOLD)
        label(im,x,y-113,f'{name}  /  {x}, {y}',15,GOLD,'mm',True,2)
    im.save(REVIEW/'lanes.png')

def feedback():
    comparison=plate((1252,778))
    label(comparison,28,29,'训练反馈    /    同一机位 2×',21,GOLD,strong=True)
    label(comparison,32,75,'旧图与现有 HUD 坐标',17,MILK,strong=True)
    label(comparison,654,75,'试片：压低地板反光，近身提示避开白发',17,MINT,strong=True)
    for i,bg in enumerate((SCENE,PROPOSAL)):
        x=26+i*620
        im=room(bg,(366,445),[(398,446,TICK[566]['warning'])],False)
        hud(im,398,446-22*i,1)
        comparison.paste(im.crop((248,288,538,504)).resize((580,432),NEAREST),(x,100))
        im=room(bg,(710,556),[(795,556,.68)],False)
        comparison.paste(ImageOps.grayscale(im.crop((644,498,934,606))).resize((580,216),NEAREST),(x,542))
    comparison.save(REVIEW/'feedback.png')

def scale():
    out=plate((1194,717))
    label(out,24,26,'主角与木桩    /    1194 × 672 画面局部 · 原尺寸 1×',20,GOLD,strong=True)
    src=Image.open(PLATES/'original-spawn.png')
    out.paste(src.crop((0,256,1194,604)),(0,54))
    label(out,26,432,'IdleV2     /     57 × 112 px',16,MINT,strong=True)
    label(out,322,432,'H7    /    315 ms 比例稿',16,MINT,strong=True)
    label(out,617,432,'道场落脚与动作标尺',16,MINT,strong=True)
    target=Image.open(H7/'review/actual.png').convert('RGB')
    back=Image.new('RGBA',target.size,target.getpixel((0,0)))
    place(back,HERO,86,180,(64,116)); place(back,POST,175,180)
    out.paste(back,(26,456)); out.paste(target,(322,456))
    for x in (26,322): ImageDraw.Draw(out).line((x,636,x+255,636),MINT)
    for i,msg in enumerate([
        '脚点：主角 (470,502)    木桩 (682,502)    相距 212 px',
        '木桩可见高 88 px，占主角可见高 78.6%。',
        '原站姿：近鞋 y116、远鞋 y115；y120 为剑尖下界。',
        '旧入口补偿 +13 后近鞋低 1 px。下方改按近鞋对齐。',
        'H7 在 256 × 192 画布，接地线 y180，不是 y192。',
        '此帧距名义命中已过 66 ms，仅比较比例。']):
        label(out,617,470+34*i,msg,16)
    label(out,26,681,'薄荷线为近鞋落点。H7 保留原检查底色。两图均不替换旧场景。',15,MILK)
    out.save(REVIEW/'scale.png')

def clear():
    out=plate((1300,511))
    label(out,22,27,'清场与重练    /    真实规则采样 · 2× 木桩局部',19,GOLD,strong=True)
    for idx,(tick,label1,label2) in enumerate([(91,'命中，24 / 36','血量扣 12 · 顿帧'),(271,'末击，0 / 36','靶身与影开始退场'),(312,'清场 · 原 HUD','靶消失，数字停留'),(312,'清场 · 建议','同时收掉伤害字'),(0,'重练 · 第一波','满血站定，布尾回落')]):
        r=TICK[tick]; x=18+idx*257
        im=PROPOSAL.copy(); px,py=682,502
        if idx in (0,1,4):
            place(im,SHADOW,px,py,(32,7))
            place(im,frames('reset' if idx==4 else 'hit_right')[0],px,py)
        hud(im,px,py,r['hp']/36,r['flash'] if idx!=3 else 0)
        out.paste(im.crop((621,327,743,514)).resize((244,374),NEAREST),(x,55))
        label(out,x+122,452,label1,16,GOLD,'mm',True)
        label(out,x+122,483,label2,15,MILK,'mm')
    out.save(REVIEW/'clear.png')

def comparison():
    out=plate((1508,495))
    label(out,28,26,'底座与回弹   /   相同脚点，局部 3×',19,GOLD,strong=True)
    for i,title in enumerate(['原始木桩','旧处理 · 整体后仰','试片 · 命中','试片 · 最大受力','试片 · 反弹']):
        px=24+292*i
        region=PROPOSAL.crop((634,394,730,518))
        place(region,SHADOW,48,108,(32,7))
        if i==1:
            old=Image.new('RGBA',region.size)
            place(old,POST,48,108)
            flash=(TICK[91]['flash']-300)/120
            old=old.rotate(-9*flash,NEAREST,center=(48,108))
            old=Image.merge('RGBA',[channel.point(lambda val: round(val*mult)) for channel,mult in zip(old.split(),(1,1-.60*flash,1-.68*flash,1))])
            region.alpha_composite(old)
        else:
            place(region,POST if i==0 else frames('hit_right')[[0,1,4][i-2]],48,108)
        img=region.resize((288,372),NEAREST)
        ImageDraw.Draw(img).line((0,324,287,324),MINT)
        out.paste(img,(px,55))
        label(out,px+144,455,title,16,MILK,'mm',True)
    out.save(REVIEW/'impact.png')

def motion():
    # Only animate the prop; no fake swing. A single global palette keeps the board stable.
    right,left,reset=[frames(clip) for clip in CLIPS]
    idle=reset[-1]
    strip=[]; delays=[]
    def show(sprites,ms):
        preview=plate((384,128))
        for n,(img,title) in enumerate(zip(sprites,['向右受力','向左受力','重练回位'])):
            region=PROPOSAL.crop((620,383,748,511))
            place(region,SHADOW,64,119,(32,7))
            place(region,img,64,119)
            ImageDraw.Draw(region).rectangle((0,0,127,18),INK)
            label(region,64,9,title,12,MILK,'mm')
            preview.paste(region,(128*n,0))
        strip.append(preview); delays.append(ms)
    show([idle,idle,idle],400)
    hit_times=[0,100,140,190,230,280,330,390]
    reset_times=[0,40,90,150,220]
    timeline=sorted({*hit_times,*reset_times,490})
    for a,b in zip(timeline,timeline[1:]):
        i=sum(t<=a for t in hit_times)-1; j=sum(t<=a for t in reset_times)-1
        show([right[i],left[i],reset[j]],b-a)
    palette=Image.frombytes('RGB',(384,128*len(strip)),b''.join(im.tobytes() for im in strip)).quantize(256)
    gifs=[im.quantize(palette=palette,dither=Image.Dither.NONE).resize((1152,384),NEAREST) for im in strip]
    for k,name in ((1,'speed'),(4,'slow')):
        gifs[0].save(REVIEW/f'{name}.gif',save_all=True,append_images=gifs[1:],loop=0,duration=[k*v for v in delays],optimize=False)

if __name__=='__main__':
    reel(); zoom(); scene_export(); guides(); feedback()
    motion(); scale(); clear(); comparison()
