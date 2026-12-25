"""Pillow: H10 fixed-size samples and review boards from Blender readback."""
import csv,json
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont,ImageSequence

OUT=Path(__file__).resolve().parent
samples=json.loads((OUT/'samples.json').read_text())
ts=json.loads((OUT/'source.json').read_text())['stills']
stages=[(0,150,'perfect','立剑抢挡'),(150,310,'guard','持守'),(310,410,'recovery','卸力复位')]
BG='#142235';PANEL='#1e3249';TEXT='#f3f5fa';MUTED='#afc5db';GOLD='#ffd183';ICE='#83e0dd'
for d in ('native','segments','silhouettes'):(OUT/d).mkdir(exist_ok=True)
N=Image.Resampling.NEAREST
@lru_cache(None)
def font(sz,bold):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',sz)
def label(im,xy,txt,color=TEXT,size=18,strong=False,anchor='lt'):
    ImageDraw.Draw(im).text(xy,txt,fill=color,font=font(size,strong),anchor=anchor)
def native(t):
    im=Image.open(OUT/f'render/game/{t:03}.png').convert('RGBA')
    return im.resize((256,192),Image.Resampling.BOX)
def shape(im,rgb=TEXT):
    s=Image.new('RGBA',im.size,rgb);s.putalpha(im.getchannel('A'));return s
def flat(im):
    c=Image.new('RGB',im.size,BG);c.paste(im,mask=im);return c
def place(im,sprite,pos):im.paste(sprite,pos,mask=sprite)
def key(t):return 'perfect' if t<150 else ('guard' if t<310 else ('recovery' if t<410 else 'exit'))
frames={t:native(t) for t in ts}
with (OUT/'frames.csv').open('w',newline='',encoding='utf-8') as stream:
    csvout=csv.writer(stream);csvout.writerow(['pose_id','source_frame','hold_ms','segment','contacts','event','root_offset','foot_anchor','main_px','off_px','guard_px','tip_px','pitch_deg','file'])
    for i,t in enumerate(ts):
        im=frames[t];l,u,r,b=im.getbbox();assert min(l,u,256-r,192-b)>0
        im.save(OUT/f'native/{t:03}.png')
        for face,rev in [('R',False),('L',True)]:
            shape(ImageOps.mirror(im) if rev else im).save(OUT/f'silhouettes/{face}-{t:03}.png')
        s=samples[t]
        csvout.writerow([f'D-{i:02}',t,ts[i+1]-t if t<410 else 0,key(t),'R+L heel/ball; R main/L off',
            {0:'perfect start',150:'basic start',310:'guard end',410:'handoff'}.get(t,''),'0 0','128 179.5',
            *[' '.join(f'{x:.4f}' for x in s['screen'][n]) for n in ['Grip_Main','Grip_Off','Guard','Tip']],
            round(s['blade_pitch'],4),f'native/{t:03}.png'])
def pair(t):
    src=shape(frames[t]);out=Image.new('RGB',(320,162),BG)
    mid=src.crop((72,30,232,192));place(out,mid,(0,0));place(out,ImageOps.mirror(mid),(160,0))
    return out.resize((640,324),N)
def play(t):return flat(frames[t]).resize((512,384),N)
report={}
def gif(name,a,b,scale,fn):
    seq=[(t,(u-t)*scale) for t,u in zip(ts,ts[1:]) if a<=t<b]
    imgs=[fn(t) for t,d in seq];dur=[d for t,d in seq]
    path=OUT/name
    imgs[0].save(path,save_all=True,append_images=imgs[1:],loop=0,disposal=2,duration=dur,optimize=False)
    with Image.open(path) as gif:
        actual=[i.info['duration'] for i in ImageSequence.Iterator(gif)]
    report[name]=dict(frame_ms=actual,total_ms=sum(actual))
    assert sum(actual)==(b-a)*scale
for a,b,k,txt in stages:
    gif(f'segments/{k}.gif',a,b,1,play);gif(f'segments/{k}-slow.gif',a,b,4,play)
gif('guard.gif',0,410,1,play);gif('slow.gif',0,410,4,play)
gif('native.gif',0,410,1,lambda t:flat(frames[t]))
gif('silhouettes.gif',0,410,1,pair);gif('silhouettes-slow.gif',0,410,4,pair)
(OUT/'playback.json').write_text(json.dumps(report,indent=2))

def board(title,sub,h):
    canvas=Image.new('RGB',(1640,h),BG)
    label(canvas,(35,30),'D    回风守    /    '+title,TEXT,30,True)
    label(canvas,(1604,41),'H10     ·     SWORDSMAN   03',ICE,17,True,'rt')
    label(canvas,(36,84),sub,MUTED,17)
    return canvas

times=[0,80,150,270,350,410]
def tile(im,x,y,w,h,color=PANEL):ImageDraw.Draw(im).rounded_rectangle((x,y,x+w,y+h),radius=12,fill=color)
poses=board('立剑与卸力','原始正交镜头    /    0–150 ms 精准格挡    ·    150–310 ms 基础格挡    ·    310–410 ms 无防护收招',857)
sil=board('双向剪影','右向与左向使用同一整帧镜像。下排保持相同时序，不倒放。',805)
for i,t in enumerate(times):
    x=33+264*i
    tile(poses,x,138,254,405)
    for canvas in (poses,sil):
        label(canvas,(x+14,155),f'{t:03} ms',GOLD if t<150 else (ICE if t<310 else MUTED),19,True)
    label(poses,(x+14,190),['抢挡','立剑','持守','稳住','卸力','低持'][i],TEXT,21,True)
    pic=frames[t].crop((91,37,218,192))
    place(poses,pic.resize((pic.width*2,pic.height*2),N),(x,217))
    label(poses,(x+14,553),f"剑轴仰角  {samples[t]['blade_pitch']:.0f}°",MUTED,16)
    for rev in (False,True):
        col=sil; p=shape(pic); p=ImageOps.mirror(p) if rev else p
        place(col,p.resize((pic.width*2,pic.height*2),N),(x,173+int(rev)*302))
for i,(a,b,k,txt) in enumerate(stages):
    x=33+528*i;tile(poses,x,610,518,188)
    label(poses,(x+25,638),f'{txt}     {b-a} ms',GOLD if i==0 else ICE if i==1 else TEXT,22,True)
    label(poses,(x+25,697),['起手剑已抬起，重心降 2 个单位。','双脚定住，双肘回收，剑身仍在前。','松肩降柄，回到双手低持。'][i],TEXT,17)
    label(poses,(x+25,744),['正面来袭可触发精准格挡','正面来袭可触发基础格挡','收招遇袭按受击规则处理'][i],MUTED,16)
poses.save(OUT/'poses.png');sil.save(OUT/'silhouettes.png')
views=board('握柄检查','上：游戏主视    /    中：隐藏头部俯视    /    下：从角色正前方回看。检查姿势均来自同一骨架。',954)
for i,t in enumerate(times):
    x=33+264*i;tile(views,x,132,254,784)
    label(views,(x+14,150),f'{t:03} ms',ICE,18,True)
    for view,y,crop in [('game',175,(91,37,218,192)),('top',496,(91,56,218,136)),('side',645,(65,48,192,182))]:
        pic=Image.open(OUT/f'render/{view}/{t:03}.png').convert('RGBA')
        if view=='game':pic=pic.resize((512,384),Image.Resampling.LANCZOS)
        place(views,pic.crop(tuple(v*2 for v in crop)),(x,y))
views.save(OUT/'views.png')
strip=board('邻帧叠图','蓝色为前一采样，白色为当前采样。脚底坐标始终固定。',541)
for i,t in enumerate([20,80,150,240,350,410]):
    prev=ts[ts.index(t)-1];x=33+264*i
    tile(strip,x,134,254,370)
    label(strip,(x+14,149),f'{prev:03} → {t:03} ms',ICE,18,True)
    for j,c,alpha in [(prev,'#46afff',.85),(t,TEXT,.75)]:
        pic=shape(frames[j].crop((91,37,218,192)),c).resize((254,310),N)
        pic.putalpha(pic.getchannel('A').point(lambda v:v*alpha))
        place(strip,pic,(x,180))
strip.save(OUT/'onion.png')
