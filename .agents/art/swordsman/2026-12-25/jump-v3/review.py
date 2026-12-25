"""Package H5's rig renders, tick captures and review views. Requires Pillow."""
from pathlib import Path
from math import sin,pi
from PIL import Image, ImageDraw, ImageFont, ImageOps
import csv,json

OUT=Path(__file__).resolve().parent
BG='#1a2335'; INK='#111928'; SOFT='#a5b6c7'; WHITE='#f4f5f5'; MINT='#79e1c4'; GOLD='#f5b567'
FRAMES=list(range(0,701,20))
KEYS={0:'待机',20:'预压',60:'蹬离',100:'伸展',180:'提膝',280:'顶点',400:'下降',480:'展腿',520:'探地',560:'触地',600:'缓冲',700:'回正'}
PHASES={0:'launch',20:'compress',60:'push',100:'extend',180:'tuck',280:'apex',400:'descend',480:'extend_feet',520:'reach',560:'land',600:'absorb',640:'rise',700:'idle'}
PANEL=[0,20,100,180,280,400,480,520,560,600,640,700]
KEYS[640]='起身'
def height(t): return 48*sin(pi*t/560) if 0<t<560 else 0.
def text(canvas,p,txt,size,color=SOFT,bold=False,anchor='lt'):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
    ImageDraw.Draw(canvas).text(p,txt,fill=color,font=font,anchor=anchor)
def blank(size,color=BG): return Image.new('RGBA',size,color)


def load():
    images={}; (OUT/'native').mkdir(exist_ok=True)
    for t in FRAMES:
        with Image.open(OUT/'render'/f'{t:03}.png') as f:
            assert f.size==(1024,768) and f.mode=='RGBA'
            x,y,r,b=f.getbbox(); assert min(x,y,1024-r,768-b)>2
            img=f.resize((256,192),Image.Resampling.BOX)
            x,y,r,b=img.getbbox(); assert min(x,y,256-r,192-b)>0
            assert img.getchannel('A').getextrema()==(0,255)
            img.save(OUT/'native'/f'{t:03}.png')
            images[t]=img
    assert images[0].tobytes()==images[700].tobytes()
    return images


def table():
    sk=json.loads((OUT/'skeleton.json').read_text())
    with (OUT/'samples.csv').open('w',newline='',encoding='utf8') as f:
        rows=csv.writer(f)
        rows.writerow(('pose_id','source_frame','ms','hold_ms','clip','contacts','event','root_offset','rule_lift_px','ankle_R_local_z','ankle_L_local_z','min_heel_world_z','min_ball_world_z'))
        for i,t in enumerate(FRAMES):
            j=sk[str(t)]
            h=height(t)
            clearance=[min(j[k+'.'+s]['xyz'][2] for s in 'RL')+h for k in ['heel','ball']]
            assert min(clearance)>=-.001 and (not 0<t<560 or min(clearance)>0)
            rows.writerow((f'j{t:03d}',i+1,t,20 if t<700 else 0,
                           'jump' if t<560 else ('recovery' if t<700 else 'end'),
                           'both' if t==0 or t>=560 else 'none',PHASES.get(t,''),'0|0',round(h,5),
                           *[j['ankle.'+s]['xyz'][2] for s in 'RL'],*[round(c,5) for c in clearance]))
    with (OUT/'ticks.csv').open(encoding='utf8') as f:
        by_name={}
        for r in csv.DictReader(f):
            line=by_name.setdefault(r.pop('scenario'),[]); line.append({k:float(v) for k,v in r.items()})
    assert len(by_name)==6
    for name,trace in by_name.items():
        assert len(trace)==69
        for i,r in enumerate(trace):
            assert r['tick']==i and r['jumping']==int(0<i<68)
            assert abs(height(r['elapsed_ms'])-r['lift'])<.001
            assert (r['shadow_x'],r['shadow_y'])==(round(r['x']),round(r['y']))
            assert abs(r['y']-r['actor_y']-r['lift'])<=.501
            assert 424<=r['y']<=582 and 68<=r['x']<=1126
            assert r['walking']==int(name!='stand' and i>0)
        assert trace[-1]['actor_y']==trace[-1]['shadow_y']
    assert by_name['turn'][34]['facing']==1 and by_name['turn'][35]['facing']==-1
    assert abs(by_name['turn'][-1]['x']-280)<.001
    assert abs(by_name['forward'][-1]['x']-444.333)<.002
    assert by_name['depth'][-1]['y']==582
    return by_name


def frame(img,mode='rule',lift=0,dx=0,dy=0,facing=1):
    w,h=(360,286) if mode=='moving' else (192,192)
    canvas=blank((w,h)); pen=ImageDraw.Draw(canvas)
    x=(96 if mode=='moving' else w//2)+dx; ground=176+dy
    if mode!='local':
        pen.rectangle((0,176,w,h),fill='#212e40'); pen.line((0,176,w,176),fill='#354257')
        pen.ellipse((x-22,ground-3,x+22,ground+4),fill=INK)
    src=img if facing>0 else ImageOps.mirror(img)
    shift=(x-128,ground-180-lift); l,t,r,b=src.getbbox()
    assert l+shift[0]>0 and r+shift[0]<w and t+shift[1]>0 and b+shift[1]<h
    canvas.alpha_composite(src,shift)
    return canvas.convert('RGB')


def gif(images,durations,path,scale=1,slow=1):
    sample=Image.new('RGB',(images[0].width*5,images[0].height*4))
    for i in range(20):
        sample.paste(images[i*len(images)//20],(images[0].width*(i%5),images[0].height*(i//5)))
    palette=sample.quantize(colors=256,dither=Image.Dither.NONE)
    parts=[]
    for img in images:
        p=img.quantize(palette=palette,dither=Image.Dither.NONE)
        parts.append(p.resize((img.width*scale,img.height*scale),Image.Resampling.NEAREST))
    parts[0].save(OUT/path,save_all=True,append_images=parts[1:],duration=[d*slow for d in durations],loop=0,optimize=False)
    with Image.open(OUT/path) as f:
        total=0
        for i in range(f.n_frames):
            f.seek(i); total+=f.info['duration']
        assert total==sum(durations)*slow


def animate(src,tracks):
    for mode in ('local','rule'):
        frames=[frame(src[t],mode,round(height(t)) if mode=='rule' else 0) for t in FRAMES]
        durations=[20]*35+[420]
        gif(frames,durations,mode+'.gif')
        gif(frames,durations,mode+'-4x.gif',4)
        if mode=='rule': gif(frames,durations,'slow-4x.gif',4,3)
    # Use the true fixed-tick positions, subsampled at 60Hz. No extra displacement via local frames.
    for name in ('forward','diagonal','turn'):
        frames=[]; duration=[]; ticks=tracks[name][::2]
        for i,r in enumerate(ticks):
            t=min(560,20*round(r['elapsed_ms']/20))
            frames.append(frame(src[t],'moving',round(r['shadow_y']-r['actor_y']),
                                round(r['shadow_x']-280),round(r['shadow_y']-500),r['facing']))
            duration.append(10*(round((i+1)*100/60)-round(i*100/60)) if i<len(ticks)-1 else 320)
        gif(frames,duration,'move-'+name+'.gif',2,2)


def board(src):
    result=blank((1512,908),INK)
    text(result,(34,28),'单跳   /   剑士  H5',30,WHITE,True)
    text(result,(1478,37),'原地骨架  ×2     ·     560 ms 单跳     +     140 ms 可中断回正',19,MINT,anchor='rt')
    for i,t in enumerate(PANEL):
        x=24+244*(i%6); y=86+362*(i//6)
        ImageDraw.Draw(result).rounded_rectangle((x,y,x+236,y+353),radius=10,fill=BG)
        text(result,(x+13,y+16),KEYS[t],20,MINT if t in (280,560,700) else WHITE,True)
        text(result,(x+222,y+20),f'{t} ms',16,SOFT,anchor='rt')
        ImageDraw.Draw(result).line((x+14,y+299,x+222,y+299),fill='#3d4d62')
        crop=src[t].crop((56,58,172,190)).resize((232,264),Image.Resampling.NEAREST)
        result.alpha_composite(crop,(x+2,y+55))
        text(result,(x+14,y+322),f'规则高度    {height(t):04.1f} px',16,MINT if 0<t<560 else GOLD)
    text(result,(32,840),'脚底锚点固定。高度由战斗规则单独叠加，图中只展示姿势变化。',20,SOFT)
    text(result,(1480,842),'v03   /   3D 姿势研究稿',18,SOFT,anchor='rt')
    result.convert('RGB').save(OUT/'poses.png')


def overlays(src):
    result=blank((1504,600),INK)
    text(result,(26,24),'落地与回正   /   邻帧叠图',26,WHITE,True)
    text(result,(1476,31),'前 20 ms     /     当前     /     后 20 ms',18,SOFT,anchor='rt')
    for i,t in enumerate([20,100,280,480,560,600]):
        x=24+i*244
        panel=blank((236,410)); pen=ImageDraw.Draw(panel)
        pen.line((6,368,230,368),fill='#485974'); pen.line((144,359,144,377),fill='#708396')
        for off,col in [(-20,'#eaab62'),(20,'#4ad5bf'),(0,WHITE)]:
            img=src[t+off]
            if off:
                mask=img.getchannel('A').point(lambda p:int(p*.8))
                img=blank(img.size,col); img.putalpha(mask)
            panel.alpha_composite(img.resize((512,384),Image.Resampling.NEAREST),(-112,8-2*round(height(t+off))))
        result.alpha_composite(panel,(x,82))
        text(result,(x+8,508),KEYS[t]+'   /   '+str(t)+' ms',18,WHITE)
    text(result,(30,558),'橙：前帧      绿：后帧      地平线保留于脚下。540 → 560 → 580 ms 从空中转为双脚支撑。',17,SOFT)
    result.convert('RGB').save(OUT/'onion.png')


def path_strip(src):
    times=[0,60,140,220,280,380,460,520,560,600,700]
    result=blank((1540,340),INK)
    text(result,(23,18),'单跳   /   规则轨迹',24,WHITE,True)
    text(result,(1514,24),'固定地面阴影    ·    48 px    ·    1×',17,MINT,anchor='rt')
    for i,t in enumerate(times):
        x=17+i*137
        part=frame(src[t],lift=round(height(t))).crop((24,0,161,192))
        result.paste(part,(x,69))
        text(result,(x+75,277),f'{t} ms',16,GOLD if t==560 else WHITE,anchor='mt')
        text(result,(x+75,304),f'{height(t):.1f} px',14,MINT,anchor='mt')
    result.convert('RGB').save(OUT/'trajectory.png')


if __name__=='__main__':
    src=load(); tracks=table()
    board(src); overlays(src); path_strip(src)
    animate(src,tracks)
    print('PASS · 36 local RGBA frames, 6 × 69 rule samples, timings, margins, contacts, closure')
