"""Contact sheets & animations from actual Blender renders. No image-space posing."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys, json, hashlib
sys.dont_write_bytecode=True
from pose import *

LANCZOS=Image.Resampling.LANCZOS
BG='#182338';CARD='#233149'; HIT='#1d4051';GOLD='#ffd08d';ICE='#daf0ff'
CROP=(52,60,244,192)
STILLS=[t for t,_ in SAMPLE_IDS]

def font(size,bold=False):
    f=Path('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc')
    return ImageFont.truetype(str(f),size) if f.exists() else ImageFont.load_default(size)

def frame(t,mode='main',scale=3):
    f=Image.open(OUT/'frames'/mode/f'{t:03}.png').convert('RGBA')
    ratio=f.width//256
    box=(52,0,244,192) if mode.startswith('top') else (32,60,224,192) if mode=='profile' else CROP
    return f.crop(tuple(q*ratio for q in box)).resize(((box[2]-box[0])*scale,(box[3]-box[1])*scale),LANCZOS)

def paste(im,f,x,y):im.paste(f,(x,y),f)

def animation(times,mode='main'):
    stem={'main':'attack','top':'top','top-clear':'top-clear'}[mode]
    shots=[]
    for t in times:
        clip=frame(t,mode,scale=3 if mode=='main' else 2)
        im=Image.new('RGB',clip.size,CARD)
        paste(im,clip,0,0);shots.append(im)
    # GIF has 10 ms ticks. Quantize cumulative time, and hold the low stop after 520.
    for rate,name in [(1,stem),(4,'slow' if mode=='main' else stem+'-slow')]:
        # Keep each GIF hold >=20 ms; many viewers clamp a 10 ms hold to 100 ms.
        indices=list(range(len(times))) if rate>1 else [i for i,t in enumerate(times) if t in [0,32,56,80,104,145,160,190,220,249,270,300,328,368,392,420,448,490,520]]
        ticks=[round(times[i]*rate/10)*10 for i in indices]
        duration=[b-a for a,b in zip(ticks,ticks[1:])]+[800]
        assert min(duration)>=20
        clips=[shots[i] for i in indices]
        clips[0].save(OUT/(name+'.gif'),save_all=True,append_images=clips[1:],duration=duration,loop=0,optimize=True,disposal=1)
    if mode=='main':shots[0].save(OUT/'attack.apng',save_all=True,append_images=shots[1:],duration=[b-a for a,b in zip(times,times[1:])]+[800],loop=0)

def sheet(mode='main'):
    rows=[(0,'左腰持剑'), (145,'蓄势'),(190,'转胯'),(220,'横拔'),(249,'命中'),(270,'过身'),(315,'过身转腰'),(520,'右收 100°')]
    w,h=401,426 if mode.startswith('top') else 305
    im=Image.new('RGB',(4*w+16,h*2+18),BG);d=ImageDraw.Draw(im)
    for i,(t,title) in enumerate(rows):
        x=i%4*w+12;y=i//4*h+12
        d.rounded_rectangle((x,y,x+w-8,y+h-8),9,HIT if t==249 else CARD)
        d.text((x+17,y+10),title,ICE,font(18,True))
        d.text((x+w-30,y+13),f'{t:03} ms',GOLD,font(16),anchor='rt')
        paste(im,frame(t,mode,scale=2),x+4,y+30)
    im.save(OUT/('sheet.png' if mode=='main' else 'sheet-'+mode+'.png'))

def compare():
    ref=Image.open(OUT.parent/'old-249-reference.png').convert('RGB')
    old=Image.new('RGB',(192,162),ref.getpixel((1,1)));old.paste(ref.crop((0,0,181,129)),(0,30))
    new=Image.new('RGB',old.size,ref.getpixel((1,1)))
    src=Image.open(OUT/'frames/main/249.png').convert('RGBA')
    # Align the user's gameplay crop with the new camera by soles and blade scale.
    src=src.crop((90*3,60*3,250*3,195*3)).resize((192,162),LANCZOS)
    paste(new,src,0,0)
    im=Image.new('RGB',(790,374),BG);d=ImageDraw.Draw(im)
    for i,(f,text) in enumerate([(old,'此前 · 249 ms'),(new,'平刃小步 · 249 ms')]):
        d.text((14+394*i,10),text,ICE,font(18,True));im.paste(f.resize((384,324),Image.Resampling.NEAREST),(6+394*i,42))
    im.save(OUT/'compare-249.png')

def angle_sheet():
    # Separate diagnostic: illustrations use the exact top camera with the head hidden.
    im=Image.new('RGB',(1290,532),BG);d=ImageDraw.Draw(im)
    d.text((24,12),'横扫方向   /   俯视',ICE,font(23,True))
    d.text((1266,18),'固定脚下前向为 0°   ·   向自身右侧为正   ·   俯视隐藏头部检查双手',ICE,font(17),anchor='rt')
    for i,(t,caption) in enumerate([(0,'左侧起手'),(249,'正面命中'),(520,'右侧制动')]):
        x=15+i*424;y=58; p=pose(t);a=p['blade_yaw']
        d.rounded_rectangle((x,y,x+414,y+456),10,HIT if i==1 else CARD)
        d.text((x+17,y+12),f'{t:03} ms   {caption}',ICE,font(19,True))
        d.text((x+397,y+9),f'{a:+.0f}°',GOLD,font(23,True),anchor='rt')
        ox=x+15;oy=y+40
        gx,gy,_=project(p['grip'],'top');cx=ox+(gx-52)*2; cy=oy+2*gy
        def ray(angle,r):return (cx+r*cos(radians(angle)),cy+r*sin(radians(angle)))
        for angle in (0,90):
            for k in range(12,135,9):d.line([ray(angle,k),ray(angle,k+5)],'#7993ac',2)
        d.text(ray(0,144),'0°',ICE,font(15),anchor='mm')
        if i<2:d.text(ray(90,153),'90°',ICE,font(15),anchor='mm')
        else:d.text((cx+9,cy+116),'90°',ICE,font(15))
        start=-166 if i<2 else 0;end=-135 if i==0 else a
        r=91;d.arc((cx-r,cy-r,cx+r,cy+r),start,end,GOLD,3)
        d.polygon([ray(end,91),ray(end-7,86),ray(end-7,96)],fill=GOLD)
        paste(im,frame(t,'top-clear',2),ox,oy)
        d.text((x+17,y+419),('剑尖朝后，双手在左侧','腰胯先转，剑刃平扫','越过正右 10°，收住')[i],ICE,font(16))
    im.save(OUT/'direction.png')

if __name__=='__main__':
    report=json.loads((OUT/'rig-check.json').read_text(encoding='utf8'))
    assert report['pose_sha256']==hashlib.sha256((OUT/'pose.py').read_bytes()).hexdigest()
    times=[0,32,56,80,104,128,145,160,176,190,200,210,220,235,249,260,270,285,300,315,328,340,350,362,368,373,392,420,448,472,490,520]
    for mode in ('main','top','top-clear'):
        assert all((OUT/'frames'/mode/f'{t:03}.png').stat().st_mtime >= (OUT/'pose.py').stat().st_mtime for t in times)
        animation(times,mode);sheet(mode)
    compare();angle_sheet()
