"""Pack H9 renders for review; no camera or per-frame position adjustment."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
import csv, json, hashlib, sys
sys.dont_write_bytecode=True
from motion import BASE as P,REF,PLAY
REPORT=json.loads((P/'samples.json').read_text('utf8'))
for src,sha in REPORT['inputs'].items():
    assert hashlib.sha256((P.parent/src).read_bytes()).hexdigest()==sha,src
rows={int(t):r for t,r in REPORT['ms'].items()}
frames=sorted((set(PLAY)-{90,326})|{76,105})
times=frames[:-1]
bg='#111b2b';card='#21314b';accent='#194652';cream='#f8d7a1';white='#edf6ff';gray='#adc2d7';mint='#81ddce'
L=Image.Resampling.LANCZOS
crop=(80,44,240,188)
def font(px,bold=False):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',px)
def put(im,src,x,y):im.paste(src,(x,y),src)
def frame(t,mode='main',box=crop,scale=2):
    d=P/'render' if mode!='X' else REF/'action/v04/frames'
    src=Image.open(d/('main' if mode=='X' else mode)/f'{t:03}.png').convert('RGBA')
    ratio=src.width//256
    box=box or (0,0,256,192)
    return src.crop(tuple(q*ratio for q in box)).resize(((box[2]-box[0])*scale,(box[3]-box[1])*scale),L)
def native():
    dest=P/'frames';dest.mkdir(exist_ok=True)
    assert not ImageChops.difference(frame(0,box=None,scale=3),frame(600,box=None,scale=3)).getbbox(alpha_only=False)
    for t in times:
        f=frame(t,box=None,scale=1);x,y,r,b=f.getbbox()
        assert 0<x<r<256 and 0<y<b<192
        assert crop[0]<=x and r<=crop[2] and crop[1]<=y and b<=crop[3]
        f.save(dest/f'{t:03}.png')
    with (P/'frames.csv').open('w',encoding='utf8',newline='') as fp:
        w=csv.writer(fp)
        names=['ROOT','ball.L','ball.R','heel.L','heel.R','Pelvis','Chest','Grip_Main','Grip_Off','Guard','Tip']
        w.writerow(['pose_id','source_frame','hold_ms','contacts','event','root_offset','phase','file']+[label+'_'+k for label in names for k in 'xy'])
        for i,t in enumerate(times):
            phase='windup' if t<280 else 'strike' if t<420 else 'recovery'
            w.writerow([f'H9_{t:03}',t,frames[i+1]-t,'L flat; R '+('flat' if rows[t]['world']['heel.R'][2]<.001 else 'ball'),
                        'hitbox' if t==343 else '','0:0',phase,f'frames/{t:03}.png']+
                        [round(v,5) for k in names for v in rows[t]['game'][k]])
    with (P/'frames.csv').open(encoding='utf8') as fp:table=list(csv.DictReader(fp))
    assert [sum(int(r['hold_ms']) for r in table if r['phase']==k) for k in ('windup','strike','recovery')]==[280,140,180]
    assert [r['source_frame'] for r in table if r['event']]==['343']

def animate():
    fast=[0,30,65,105,137,160,185,215,235,256,280,317,343,369,395,420,447,477,502,526,550,575]
    for stem,rate,hold in [('break.apng',1,0),('hit.apng',1,90),('break.gif',1,0),('slow.gif',4,0),('top-clear.gif',4,0)]:
        gif=stem.endswith('.gif');top=stem.startswith('top');seq=fast if rate==1 and gif else times
        clips=[];ticks=[]
        for t in seq:
            f=frame(t,'top-clear',(80,48,240,144),3) if top else frame(t,scale=3)
            im=Image.new('RGB',f.size,card);put(im,f,0,0);clips.append(im)
            ticks.append(round(t*rate/10)*10 if gif else t*rate)
        duration=[b-a+(hold if t==343 else 0) for t,a,b in zip(seq,ticks,ticks[1:]+[600*rate])]
        assert not gif or min(duration)>=20
        clips[0].save(P/stem,format='GIF' if gif else 'PNG',save_all=True,append_images=clips[1:],duration=duration,loop=0,optimize=True)
        with Image.open(P/stem) as src:
            durations=[]
            for i in range(src.n_frames):src.seek(i);durations.append(src.info['duration'])
            assert durations==duration,(durations,duration)
            print(stem,len(durations),sum(durations),'ms',sum(durations[:seq.index(343)]))

def sheet():
    cells=[(0,'双握'),(65,'沉肩'),(137,'提柄'),(215,'后坐'),(280,'转胯'),(317,'下劈'),(343,'接触'),(395,'压停'),(477,'收柄'),(600,'复位')]
    im=Image.new('RGB',(1680,795),bg);d=ImageDraw.Draw(im)
    d.text((23,15),'S    破势   /   600 ms',white,font(26,True));d.text((1655,23),'蓄势 280    ·    重斩 140    ·    回收 180    /    无特效预演',gray,font(19),anchor='rt')
    for i,(t,caption) in enumerate(cells):
        x=15+331*(i%5);y=70+337*(i//5)
        d.rounded_rectangle((x,y,x+323,y+326),9,accent if t==343 else card)
        d.text((x+17,y+10),caption,white,font(19,True));d.text((x+304,y+12),f'{t:03} ms',cream,font(17),anchor='rt')
        put(im,frame(t),x+2,y+35)
    d.text((22,751),'343 ms  判定      /      395 ms  剑尖最低      /      600 ms  与起势相同，回放不重复停留',mint,font(18))
    im.save(P/'poses.png')

def silhouette(f,color=white,alpha=255):
    solid=Image.new('RGBA',f.size,color);solid.putalpha(f.getchannel('A').point(lambda x:round(x*alpha/255)))
    return solid

def contact():
    im=Image.new('RGB',(1580,854),bg);d=ImageDraw.Draw(im)
    d.text((22,14),'S    破势   /   接触前后',white,font(26,True));d.text((1553,19),'280 + 140 × 0.45  =  343 ms    ·    固定镜头，脚下原点一致',gray,font(19),anchor='rt')
    for i,(t,caption) in enumerate([(317,'斩落'),(334,'掠过水平'),(343,'判定'),(395,'压停')]):
        x=15+389*i
        d.rounded_rectangle((x,64,x+380,408),9,accent if t==343 else card)
        d.text((x+16,79),caption,white,font(19,True));d.text((x+359,81),f'{t} ms',cream,font(17),anchor='rt')
        put(im,frame(t),x+30,111)
    d.text((22,427),'X    普攻横斩      /      S    破势重斩',white,font(23,True));d.text((1553,432),'主视刃线：横斩近水平    ·    破势向下 27.45°',mint,font(18),anchor='rt')
    for i,(mode,t) in enumerate([('X',145),('X',249),('main',280),('main',343)]):
        x=15+389*i
        d.rounded_rectangle((x,475,x+380,835),9,card if mode=='X' else accent)
        d.text((x+16,489),('X    横斩' if mode=='X' else 'S    破势')+('  ·  蓄势' if i%2==0 else '  ·  接触'),white,font(18,True))
        d.text((x+359,491),f'{t} ms',cream,font(17),anchor='rt')
        put(im,silhouette(frame(t,mode,(49,44,237,188))),x+2,527)
    im.save(P/'contact-343.png')

def onion():
    im=Image.new('RGB',(1490,528),bg);d=ImageDraw.Draw(im)
    d.text((22,13),'相邻选帧   /   足点与出剑路径',white,font(23,True))
    for i,ts in enumerate([(76,105,115),(317,334,343),(343,353,369)]):
        x=16+490*i
        d.rounded_rectangle((x,61,x+479,511),9,card)
        for j,(t,color,alpha) in enumerate(zip(ts,('#ff976d',mint,white),(115,140,195))):
            put(im,silhouette(frame(t,scale=3),color,alpha),x,81)
            d.text((x+19+j*148,73),f'{t} ms',color,font(18,True))
    im.save(P/'onion.png')

def hands():
    im=Image.new('RGB',(1352,712),bg);d=ImageDraw.Draw(im)
    d.text((20,14),'双握检查   /   主视与去头俯视',white,font(23,True))
    d.text((1332,18),'右护腕遮住左掌时，副握仍随柄移动',gray,font(17),anchor='rt')
    for i,t in enumerate([90,325,343]):
        x=14+443*i;g=rows[t]['world']['Sword_CTRL'];u,v=rows[t]['game']['Sword_CTRL']
        d.rounded_rectangle((x,60,x+434,697),9,accent if t==343 else card)
        vis=rows[t]['visible'];d.text((x+14,72),f'{t:03} ms',cream,font(18,True))
        d.text((x+416,73),'右掌 %.0f%%  /  左掌 %.0f%%'%(vis['game.R'],vis['game.L']),white,font(16),anchor='rt')
        for j,(mode,cx,cy) in enumerate([('main',u,v),('top-clear',128+g[0],96+g[1])]):
            xx=round(cx)-38;yy=round(cy)-17
            put(im,frame(t,mode,(xx,yy,xx+61,yy+40),7),x+3,107+j*292)
    im.save(P/'grip.png')

if __name__=='__main__':native();animate();sheet();contact();onion();hands()
