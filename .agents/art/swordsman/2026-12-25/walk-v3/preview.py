"""Compile the v03 Blender captures at native scale. Background and labels are QA only."""
import json
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'AGENTS.md').is_file())
RAW = OUT/'render'
FRAME = OUT/'frames'
FRAME.mkdir(exist_ok=True)
DEEP = '#192539'
SLATE = '#24354d'
TEXT = '#e5eff9'
MUTED = '#8babc8'
RIGHT = '#5fe7c7'
LEFT = '#ffa46c'
ACCENT = '#f2d284'
NN = Image.Resampling.NEAREST
sheet = json.loads((OUT/'samples.json').read_text())
rows = {(r['clip'],r['t_ms']): r for r in sheet['samples']}
phases = [0,110,220,330]
PAD = (80,56,224,192)
TAGS = ['R  /  CONTACT','R  /  PASSING','L  /  CONTACT','L  /  PASSING']


@lru_cache(None)
def font(size):
    p = Path('C:/Windows/Fonts/consola.ttf')
    return ImageFont.truetype(str(p),size) if p.exists() else ImageFont.load_default(size)


def txt(im, xy, text, color=TEXT, size=13):
    ImageDraw.Draw(im).text(xy,text,fill=color,font=font(size))


@lru_cache(None)
def native(clip,t):
    with Image.open(RAW/f'{clip}-{t:03d}.png') as src:
        rgba = src.convert('RGBA').resize((256,192),Image.Resampling.BOX)
    l,u,r,b = rgba.getbbox()
    assert l>=PAD[0] and u>PAD[1] and r<PAD[2] and b<PAD[3], (clip,t,l,u,r,b)
    return rgba


def flat(art, color=DEEP):
    dst = Image.new('RGB',art.size,color)
    dst.paste(art,mask=art.getchannel('A'))
    return dst


def scale(im,x):
    return im.resize((im.width*x,im.height*x),NN)


def gif(path,imgs,durations):
    frames = [f.convert('P',palette=Image.Palette.ADAPTIVE,colors=192,dither=Image.Dither.NONE) for f in imgs]
    frames[0].save(OUT/path,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=False)


def main_sheet():
    out = Image.new('RGB',(1240,540),DEEP)
    txt(out,(22,14),'H4   /   WALK      440 ms     +X',TEXT,20)
    txt(out,(761,19),'v03    ORTHO     4 x 110 ms    /    TWO HANDS',MUTED,16)
    for i,t in enumerate(phases):
        x = 16 + i*304
        color = RIGHT if i<2 else LEFT
        row = rows['walk',t]
        im = native('walk',t)
        im.save(FRAME/f'swordsman_walk_{i}.png')
        panel = Image.new('RGB',(296,480),SLATE)
        txt(panel,(12,10),TAGS[i],color,16)
        txt(panel,(221,10),f'{t:03d} ms',TEXT,14)
        detail = scale(im.crop(PAD),2)
        panel.paste(detail,(4,30),detail)
        draw = ImageDraw.Draw(panel)
        for k,v in row['contacts_world_px'].items():
            px = round(4+2*(v[0]-row['root_px']-PAD[0]))
            py = round(30+2*(v[1]-PAD[1]))
            draw.line((px-5,py+3,px+5,py+3),RIGHT if k.endswith('R') else LEFT,3)
        draw.line((12,300,284,300),'#42556a')
        top = Image.open(RAW/f'top-{t:03d}.png').convert('RGBA').crop((160,88,448,274)).resize((230,149),Image.Resampling.BOX)
        panel.paste(top,(26,314),top)
        txt(panel,(12,451),'TOP',MUTED,13)
        out.paste(panel,(x,48))
    out.save(OUT/'poses.png')
    without = [native('walk',t) for t in phases]
    check = Image.new('RGB',(144*4,136*2),DEEP)
    for i,im in enumerate(without):
        view = im.crop(PAD)
        check.paste(view,(i*144,0),view)
        check.paste(TEXT,(i*144,136,(i+1)*144,272),view.getchannel('A'))
    check.save(OUT/'native-strip.png')
    layers = Image.new('RGB',(576,136),DEEP)
    for i,im in enumerate(without):
        for j,color in ((-1,'#a06a60'),(1,'#426f91'),(0,TEXT)):
            a = without[(i+j)%4].crop(PAD).getchannel('A')
            layers.paste(color,(144*i,0,144*i+144,136),a)
    scale(layers,2).save(OUT/'onion.png')
    views = [flat(im) for im in without]
    gif('walk.gif',views,110)
    gif('walk-4x.gif',[scale(im,4) for im in views],110)
    gif('slow.gif',[scale(im.crop(PAD),3) for im in views],440)
    gif('motion.gif',[scale(flat(native('walk',t).crop(PAD)),3) for t in range(0,440,20)],20)


def ground(width=552, height=180):
    im = Image.new('RGB',(width,height),DEEP)
    d = ImageDraw.Draw(im)
    d.rectangle((0,height-27,width,height),fill=SLATE)
    for x in range(0,width,16):
        d.line((x,height-27,x,height-27+(8 if x%64==0 else 4)),fill='#6983a2')
    return im


def step(panel, clip, t, x, direction=1, height=153, dots=True):
    row = rows[clip,t]
    art = native(clip,t)
    if direction<0: art = art.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    panel.paste(art,(round(x)-128,height-180),art)
    if dots:
        for k,(px,py) in row['contacts_world_px'].items():
            marker = round(x+direction*(px-row['root_px']-128))
            y = height+1+round(py-179.5)
            ImageDraw.Draw(panel).line((marker-2,y,marker+2,y), RIGHT if k.endswith('R') else LEFT,2)


def scenes():
    # At each turn the hero actually stops and the facing changes at idle, just like flipX.
    sequence = [('start',t) for t in range(0,340,20)]
    sequence += [('walk',t) for t in range(0,440,20)]*2
    sequence += [('stop',t) for t in range(0,340,20)]
    sequence += [('stop',340)]
    total = 43.2 + 2*127.6 + 41.4
    reels,holds = [],[]
    for direction in [1,-1]:
        for i,(kind,t) in enumerate(sequence):
            offset = 43.2 if kind=='walk' else (0 if kind=='start' else 43.2+2*127.6)
            if kind=='walk' and i>=17+22: offset +=127.6
            dx = offset + rows[kind,t]['root_px']
            x = 105 + (dx if direction==1 else total-dx)
            panel = ground()
            txt(panel,(12,8),'IDLE   /   TRAVEL   /   STOP',MUTED)
            txt(panel,(364,8),f'{kind.upper():>6}   {t:03d} ms   '+(' >' if direction==1 else '< '),TEXT)
            step(panel,kind,t,x,direction)
            reels.append(panel)
            holds.append(300 if i==0 or i==len(sequence)-1 else 20)
    gif('start-stop.gif',reels,holds)
    grid = Image.new('RGB',(1104,900))
    for i,j in enumerate((0,4,8,14,17,20,24,35,65,78)):
        grid.paste(reels[j],(i%2*552,i//2*180))
    grid.save(OUT/'transition-strip.png')
    # Two simultaneously viewed clocks; the upper four-key variant moves on held samples.
    travel = []
    ticks = sorted(set(range(0,881,20)) | set(range(0,881,110)))
    for now in ticks[:-1]:
        panel = Image.new('RGB',(468,360),DEEP)
        for y,ms in [(0,110),(180,20)]:
            p = ground(468)
            t = now//ms*ms
            step(p,'walk',t%440,94 + .29*t)
            txt(p,(12,8),'A   4 KEYS  /  110 ms  /  HELD ROOT' if y==0 else 'B   BAKED IK  /  20 ms  /  290 px per second',MUTED)
            panel.paste(p,(0,y))
        travel.append(panel)
    gif('contact.gif',travel,[b-a for a,b in zip(ticks,ticks[1:])])
    # Vertical replay is a diagnostic of the actual projection and current game speed.
    depth = []
    for sign in [1,-1]:
        for i in range(4):
            h = round(147 + (i if sign==1 else 4-i)*18.7)
            p = Image.new('RGB',(280,260),DEEP)
            d = ImageDraw.Draw(p)
            for y in range(146,228,19): d.line((14,y,267,y),fill='#364a60')
            txt(p,(12,8),'DEPTH  /  170 px/s   '+('DOWN' if sign==1 else 'UP'),MUTED)
            txt(p,(12,233),'SIDE FRAME REUSE: SLIP',LEFT)
            step(p,'walk',110*i,116,height=h)
            depth.append(p)
    gif('depth-check.gif',depth,110)


if __name__=='__main__':
    main_sheet()
    scenes()
    a,b = [Image.open(RAW/f'walk-{t:03d}.png').convert('RGBA') for t in (0,440)]
    assert not ImageChops.difference(a,b).getbbox(alpha_only=False)
    for name,ms,n in [('walk',440,4),('walk-4x',440,4),('slow',1760,4),('motion',440,22),('contact',880,48),('depth-check',880,8),('start-stop',4280,158)]:
        with Image.open(OUT/(name+'.gif')) as gif_file:
            total = 0
            for i in range(gif_file.n_frames):
                gif_file.seek(i)
                total += gif_file.info['duration']
                if name in ('walk','walk-4x'): assert gif_file.info['duration']==110
            print(name,gif_file.size,gif_file.n_frames,total)
            assert gif_file.n_frames==n and total==ms
