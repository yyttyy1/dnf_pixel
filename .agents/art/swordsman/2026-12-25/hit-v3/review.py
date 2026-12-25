"""H6 | Native transparent samples, fixed-camera playback and inspection sheets."""
import csv, json, hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageChops, ImageSequence

OUT=Path(__file__).resolve().parent
RENDER=OUT/'render'
NATIVE=OUT/'native'
NATIVE.mkdir(exist_ok=True)
CHECKS=json.loads((OUT/'checks.json').read_text())
SAMPLES=json.loads((OUT/'samples.json').read_text())['samples']
TICKS=list(csv.DictReader((OUT/'ticks.csv').open(encoding='utf-8')))
BG='#182333'; ALT='#202e40'; FG='#e8edf7'; GOLD='#ffd594'; BLUE='#8ed7dd'; SUB='#98aec5'
TIMES=[0,20,50,80,110,150,190,230,290,330,360]
NAMES=['触发','惊缩','反折','后仰','转折','收腹','压低','稳住','起身','回正','待机']
HOLD=[b-a for a,b in zip(TIMES,TIMES[1:])]
def fn(t): return 'defeat.png' if t is None else f'{t:03d}.png'
def load(path):
    im=Image.open(path).convert('RGBA')
    assert im.width*3==im.height*4 and im.getbbox(),path
    return im
def font(n,bold=False): return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',n)
def label(canvas,xy,text,n=18,fill=FG,bold=False,anchor='lt'):
    ImageDraw.Draw(canvas).text(xy,text,font=font(n,bold),fill=fill,anchor=anchor)
def put(canvas,img,x,y): canvas.paste(img,(x,y),img.getchannel('A'))
def panel(canvas,box,color=ALT): ImageDraw.Draw(canvas).rounded_rectangle(box,10,fill=color)
def resize(src,scale): return src.resize((256*scale,192*scale),Image.Resampling.LANCZOS)
def subject(src,scale):
    # Fixed viewport for review ONLY. The entire 256×192 camera frame remains in native/ and render/.
    return resize(src,scale).crop((72*scale,60*scale,184*scale,192*scale))


def extract():
    frames={}; bboxes={}
    for t in [*sorted(set(TIMES)|set(range(0,361,20))),None]:
        src=load(RENDER/fn(t))
        assert src.size==(1024,768)
        frame=resize(src,1)
        b=frame.getbbox()
        assert b[0]>0 and b[2]<256 and b[1]>0 and b[3]<192
        frame.save(NATIVE/fn(t))
        frames[t]=frame; bboxes[fn(t)]=list(b)
    assert not ImageChops.difference(frames[0],frames[360]).getbbox(alpha_only=False)
    with (OUT/'frames.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['clip','source_ms','hold_ms','stage','path','root_dx','root_dy','ground_x','ground_y',
                    'hand_R_x','hand_R_y','sword_tip_x','sword_tip_y','contacts'])
        for t,hold,stage in zip(TIMES+[None],HOLD+[0,'until_retry'],NAMES+['战败定格']):
            m=next(s for s in SAMPLES if s['t_ms']==t)['evaluated_px']
            w.writerow(['hurt' if t is not None else 'defeat',t,hold,stage,'native/'+fn(t),0,0,128,179.5,
                        *m['hand.R'],*m['Tip'],'heel.R|ball.R|heel.L|ball.L'])
    return frames,bboxes


def gif(file,pictures,delays):
    colors=Image.new('RGB',(192*len(pictures),144),BG)
    for i,f in enumerate(pictures): colors.paste(f.resize((192,144)),(192*i,0))
    swatch=colors.quantize(colors=255)
    indexed=[im.quantize(palette=swatch,dither=Image.Dither.NONE) for im in pictures]
    indexed[0].save(OUT/file,save_all=True,append_images=indexed[1:],duration=delays,loop=0,optimize=False)
    with Image.open(OUT/file) as im:
        actual=[f.info['duration'] for f in ImageSequence.Iterator(im)]
    assert sum(actual)==sum(delays),(file,actual)
    return sum(actual)


def movies(frames):
    totals={}
    native=[]; big=[]; world=[]
    stand=[r for r in TICKS if r['case']=='stand']
    delta=round(float(stand[0]['x'])-float(stand[0]['x_before']))
    for t in TIMES[:-1]:
        n=Image.new('RGB',(256,192),BG); put(n,frames[t],0,0);native.append(n)
        im=Image.new('RGB',(448,528),BG); put(im,subject(load(RENDER/fn(t)),4),0,0);big.append(im)
    totals['hit.gif']=gif('hit.gif',native,HOLD)
    totals['hit-4x.gif']=gif('hit-4x.gif',big,HOLD)
    totals['slow.gif']=gif('slow.gif',big,[4*d for d in HOLD])
    for x,t in [(0,0)]+[(delta,t) for t in TIMES]:
        im=Image.new('RGB',(720,396),BG)
        actor=subject(load(RENDER/fn(t)),3)
        put(im,actor,58+x*3,0)
        put(im,ImageOps.mirror(actor),326-x*3,0)
        world.append(im)
    totals['rule.gif']=gif('rule.gif',world,[300,*HOLD,640])
    return totals


def poses():
    cols=[0,20,50,80,150,190,290,360]
    canvas=Image.new('RGB',(1616,446),BG)
    label(canvas,(27,22),'受击与回正',28,FG,True)
    label(canvas,(219,31),'H6   /   360 ms     ·     身体反折 → 屈膝承重 → 回到待机',17,BLUE)
    label(canvas,(1584,31),'固定镜头    /    右手持剑    /    双脚接地',16,SUB,anchor='rt')
    for i,t in enumerate(cols):
        x=16+i*198
        panel(canvas,(x,81,x+190,408))
        label(canvas,(x+95,103),NAMES[TIMES.index(t)],19,GOLD if t in (50,190) else FG,True,'mt')
        put(canvas,subject(load(RENDER/fn(t)),2),x-5,119)
        label(canvas,(x+95,375),f'{t} ms',16,SUB,anchor='mt')
    canvas.save(OUT/'poses.png')


def onion():
    canvas=Image.new('RGB',(1432,450),BG)
    label(canvas,(26,24),'邻帧叠图',26,FG,True)
    label(canvas,(196,28),'前一姿势',17,BLUE)
    label(canvas,(303,28),'后一姿势',17,GOLD)
    label(canvas,(1404,28),'十字为脚底原点；同一时刻左右脚均锁定',17,SUB,anchor='rt')
    for i,(a,b) in enumerate([(0,20),(20,50),(80,110),(150,190),(230,290),(330,360)]):
        x=16+i*234
        panel(canvas,(x,80,x+226,421))
        for t,color in [(a,BLUE),(b,GOLD)]:
            alpha=subject(load(RENDER/fn(t)),2).getchannel('A').point(lambda n:int(n*.65))
            canvas.paste(color,(x+1,95,x+225,359),alpha)
        draw=ImageDraw.Draw(canvas)
        draw.line((x+106,334,x+120,334),FG,1);draw.line((x+113,327,x+113,341),FG,1)
        label(canvas,(x+113,375),f'{a}  →  {b} ms',16,FG,anchor='mt')
    canvas.save(OUT/'onion.png')


def transitions():
    """Compare actual clock branches, never imply that damage canceled another action."""
    canvas=Image.new('RGB',(1424,1052),BG)
    label(canvas,(26,21),'受击时的动作衔接',27,FG,True)
    label(canvas,(1390,30),'抛石房实测    /    120 Hz    /    从首次受击或致命一击开始计时',16,BLUE,anchor='rt')
    action=OUT.parent/'horizontal-draw-v2'/'action'/'frames'/'main'
    jump=OUT.parent/'jump-v3'/'render'
    walk=OUT.parent/'walk-v3'/'render'
    sources={}
    def picture(path,tag,lift=0):
        sources[str(path.relative_to(OUT.parent)).replace('\\','/')]=hashlib.sha256(path.read_bytes()).hexdigest()
        return (resize(load(path),1),tag,lift)
    def sample(t,tag): return picture(RENDER/fn(t),tag)
    def air(t,tick):
        q=next(r for r in TICKS if r['case']=='jump' and int(r['tick'])==tick)
        h=float(q['jump_height'])
        return picture(jump/fn(t),f'跳跃约 {t} ms · 高 {h:.1f} px',round(h))
    pre_hp=next(r['hp_before'] for r in TICKS if r['case']=='defeat')
    rows=[
        ('地面受击','非致命 · 无其他动作','即刻击退 34 px，贴墙时钳制。','第 44 个后续 tick 硬直清零。',
         [sample(0,'触发 · X 280 → 246'),sample(50,'反折 · 50 ms'),sample(190,'压低 · 190 ms'),picture(walk/'start-000.png','走路起点 · 同待机')]),
        ('战败与重试','致命 · 同一 tick 战败','战败后 HurtMs 保持 360。','重试直接复位，不播起身。',
         [sample(0,f'受击前 · HP {pre_hp}'),sample(None,'战败 · HP 0'),sample(None,'冻结 · X 110'),sample(0,'重试 · X 280，HP 100')]),
        ('普攻中受击','原技能继续计时','展示技能时间轴上的邻近姿势。','保留命中动作，混合方式待评审。',
         [picture(action/fn(104),'普攻前摇 · 约 100 ms'),picture(action/fn(249),'斩击 · 249 ms'),picture(action/fn(340),'收招起点 · 340 ms'),picture(action/fn(472),'硬直结束 · 约 467 ms')]),
        ('跳跃中受击','高度继续由规则提供','此行按实测高度摆放跳跃底稿。','硬直结束时双脚仍未落地。',
         [air(140,0),air(280,18),air(360,27),air(500,44)])]
    for r,(heading,sub,detail1,detail2,cells) in enumerate(rows):
        y=76+232*r
        panel(canvas,(20,y,1404,y+222))
        label(canvas,(46,y+35),heading,24,FG,True)
        label(canvas,(46,y+80),sub,17,BLUE)
        label(canvas,(46,y+124),detail1,16,SUB)
        label(canvas,(46,y+154),detail2,16,SUB)
        for i,(img,caption,lift) in enumerate(cells):
            x=488+254*i
            put(canvas,img,x-128,y-3-lift)
            label(canvas,(x,y+190),caption,15,GOLD if i==3 else FG,anchor='mt')
            if i<3: label(canvas,(x+128,y+114),'→',20,SUB,anchor='mm')
    label(canvas,(32,1014),'成功格挡与精准格挡均无受击事件。下两行仅显示仍在进行的动作，不代表已完成混合动画或运行时接入。',16,SUB)
    canvas.save(OUT/'transitions.png')
    return sources


def views():
    im=Image.new('RGB',(1552,950),BG)
    label(im,(24,22),'同一姿势的三视图',25,FG,True)
    label(im,(1520,27),'主镜头   /   侧面   /   俯视',17,BLUE,anchor='rt')
    for i,t in enumerate((0,50,80,190,290,None)):
        x=20+i*252
        panel(im,(x,76,x+243,928))
        label(im,(x+121,95),'战败定格' if t is None else f'{t} ms',17,GOLD,anchor='mt')
        for n,prefix in enumerate(('','side-','top-')):
            src=resize(load(RENDER/(prefix+fn(t))),2)
            if n<2:
                left=136 if n==0 else 86
                crop=src.crop((left,120,left+240,384))
                box=src.getbbox()
                assert box[0]>=left and box[2]<=left+240 and box[1]>=120, (prefix,t,box)
            else: crop=src.resize((240,180),Image.Resampling.LANCZOS)
            put(im,crop,x+2,128+n*282)
    im.save(OUT/'views.png')


if __name__=='__main__':
    frames,bboxes=extract()
    totals=movies(frames)
    poses();onion();views()
    sources=transitions()
    report=dict(gif_duration_ms=totals,transparent_boxes=bboxes,identical_first_last_rgba=True,
                model_sha256=CHECKS['model_sha256'],transition_inputs=sources)
    (OUT/'review-checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('Verified GIF durations',totals)
