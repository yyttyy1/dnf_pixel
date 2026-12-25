"""Publish five full parts and masks per drawing, plus the exposure and review files."""
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps
from pathlib import Path
import csv
from keys import OUT, NAMES, anchors, save
from drawing import canvas, draw

CROP = (72,41,213,185)
BG = '#26394f'
MUTED = '#afc6dd'
FXLESS = ['#ffc982','#8ce9dd','#d8e3f1','#c2afef']
fontpath = Path('C:/Windows/Fonts/msyh.ttc')

def text(pic,xy,txt,size=20,fill='white'):
    font=ImageFont.truetype(str(fontpath),size) if fontpath.exists() else ImageFont.load_default(size)
    ImageDraw.Draw(pic).text(xy,txt,fill=fill,font=font)

def silhouette(im):
    s=canvas()
    s.paste('#d3e4f5', (0,0,256,192), im.getchannel('A'))
    return s

def gif(out,frames,durations):
    frames[0].save(OUT/out,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=False)

def onfield(im,n=1,mirror=False,edge=False):
    if mirror: im=ImageOps.mirror(im)
    viewport=CROP if not mirror else (256-CROP[2],CROP[1],256-CROP[0],CROP[3])
    plate=Image.new('RGB',(141,144),BG)
    ImageDraw.Draw(plate).line((0,139,140,139),fill='#415770')
    im=(silhouette(im) if edge else im).crop(viewport)
    plate.paste(im,mask=im)
    return plate.resize((141*n,144*n),0)

def pair(im,n=1):
    box=Image.new('RGB',(282*n,144*n),'#203045')
    box.paste(onfield(im,n,True,True),(0,0))
    box.paste(onfield(im,n,False,True),(141*n,0))
    return box

def build():
    manifest=anchors(); frames=manifest['frames']; pics={}
    for frame in frames:
        full,parts,stack=draw(frame)
        t=frame['source_frame']; p=OUT/frame['parts']; m=OUT/frame['masks']
        m.mkdir(parents=True,exist_ok=True)
        full.save(OUT/frame['file']); pics[t]=full
        owner=Image.new('L',(256,192))
        for idx,im in stack: owner.paste(idx+1,mask=im.getchannel('A'))
        assembled=canvas()
        for idx,(name,part) in enumerate(zip(NAMES,parts,strict=True),1):
            mark=owner.point([255 if k==idx else 0 for k in range(256)])
            mask=canvas(); mask.paste((255,255,255,255),mask=mark)
            part.save(p/f'{name}.png'); mask.save(m/f'{name}.png')
            assembled.paste(part,mask=mark)
        assert assembled.tobytes()==full.tobytes(),t
    save(OUT/'anchors.json',manifest)
    with (OUT/'frames.csv').open('w',encoding='utf8',newline='') as f:
        fields=['pose_id','source_frame','hold_ms','segment','segment_ms','segment_duration_ms','phase',
                'guard','perfect','contacts','event','root_offset','file','parts','masks']
        writer=csv.DictWriter(f,fields,extrasaction='ignore'); writer.writeheader(); writer.writerows(frames)
    active=[f for f in frames if f['hold_ms']]
    durations=[f['hold_ms'] for f in active]
    timing=lambda f: pics[f['source_frame']]
    gif('native.gif',[onfield(timing(f)) for f in active],durations)
    gif('real.gif',[onfield(timing(f),3) for f in active],durations)
    gif('slow.gif',[onfield(timing(f),3) for f in active],[4*d for d in durations])
    gif('left-right.gif',[pair(timing(f),2) for f in active],durations)
    gif('left-right-slow.gif',[pair(timing(f),2) for f in active],[4*d for d in durations])
    stages={0:('抢挡','raise'),80:('立剑','brace'),150:('持守','hold'),270:('稳住','hold'),350:('卸力','yield'),410:('低持交接','return')}
    sheet=Image.new('RGB',(6*292+24,446),'#172638')
    text(sheet,(20,10),'H10  回风守  ·  B1 清稿  /  2×',25)
    text(sheet,(22,46),'0–150 ms 精准　/　150–310 ms 基础　/　310–410 ms 无防护收招　/　410 ms 仅交接',20,MUTED)
    for i,(t,(label,_)) in enumerate(stages.items()):
        x=16+i*292; image=pics[t]
        sheet.paste(onfield(image,2),(x,112))
        tone=FXLESS[0 if t<150 else 1 if t<310 else 2 if t<410 else 3]
        text(sheet,(x+6,83),f'{t:03} ms  {label}',20,tone)
        text(sheet,(x+6,409),f'剑轴 {round(frames[[f["source_frame"] for f in frames].index(t)]["blade_pitch_deg"])}°',15,MUTED)
    sheet.save(OUT/'phases.png')
    sheet=Image.new('RGB',(6*151+24,231),'#172638')
    text(sheet,(14,9),'H10 无特效  /  1×',19)
    for i,(t,(label,_)) in enumerate(stages.items()):
        x=13+i*151
        text(sheet,(x,41),f'{t:03} ms  {label}',15,MUTED)
        sheet.paste(onfield(pics[t]),(x,70))
    sheet.save(OUT/'native.png')
    left_right=Image.new('RGB',(6*289+24,229),'#172638')
    text(left_right,(15,12),'H10  左 / 右剪影  ·  1×',22)
    for i,(t,(label,_)) in enumerate(stages.items()):
        x=14+i*289
        text(left_right,(x,51),f'{t:03} ms  {label}',18,MUTED)
        left_right.paste(pair(pics[t]),(x,75))
    left_right.save(OUT/'left-right.png')
    onion=Image.new('RGB',(5*292+24,404),'#172638')
    text(onion,(18,11),'H10  邻帧差  ·  绿色新增 / 粉色移出 / 共享保留本色',23)
    for i,(a,b) in enumerate([(0,20),(60,80),(130,150),(270,310),(390,410)]):
        first=pics[a]; second=pics[b]; q=first.getchannel('A'); r=second.getchannel('A'); o=second.copy()
        o.paste('#ed728f',(0,0,256,192),ImageChops.subtract(q,r))
        o.paste('#6bdeaf',(0,0,256,192),ImageChops.subtract(r,q))
        x=14+i*292
        onion.paste(onfield(o,2),(x,81))
        text(onion,(x,50),f'{a:03} → {b:03} ms',18,MUTED)
    onion.save(OUT/'onion.png')

if __name__=='__main__': build()
