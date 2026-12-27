"""Nearest-neighbour native sheets and motion proof. Requires check.py trace."""
from functools import lru_cache
import json
from PIL import Image,ImageDraw,ImageFont
from probe import OUT,WORK
from sample import BOOK,BY_KEY,compose,pick,snapshot

REVIEW=OUT/'review'
REVIEW.mkdir(exist_ok=True)
BG='#10192b'
PANEL='#243653'
DARK='#1b2d48'
TEAL='#8cf2d5'
GOLD='#ffc771'
WHITE='#f2f1df'
MUTE='#8ea7c8'
RULE='#4b6587'
GEAR=[w['id'] for w in BOOK['weapons']]
LABELS={'jump-normal':'单跳','jump-wind':'借风大跳','blink-cast':'星隙移',
        'hurt-ground':'倒地 · 起身','hurt-air':'空中受击','down-defeated':'战败定格'}
NN=Image.Resampling.NEAREST


@lru_cache(None)
def font(size): return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',size)


def title(draw,x,y,text,size=16,ink=WHITE,anchor='lm'):
    draw.text((x,y),text,font=font(size),fill=ink,anchor=anchor)


def sheet():
    page=Image.new('RGBA',(1620,1300),BG)
    d=ImageDraw.Draw(page)
    title(d,20,28,'C3    /    空中与受身',25,TEAL)
    title(d,1598,28,'原生 1×     ·     120 Hz    /    标号为起始拍    /    已扣除世界位移与跳高',17,MUTE,'rm')
    for i,(stem,label) in enumerate(LABELS.items()):
        for n,side in enumerate((1,-1)):
            y=56+(2*i+n)*113 if i<5 else 1186
            x=128 if i<5 else 128+196*n
            track=BOOK['clips'][stem+('-right' if side==1 else '-left')]
            if i<5 or n==0: title(d,19,y+41,label,16,TEAL)
            if i<5: title(d,19,y+66,('右  /  ' if side==1 else '左  /  ')+str(track['ticks'])+' 拍',14,MUTE)
            for slot,ident in enumerate(track['frames']):
                row=BY_KEY[ident]
                px=x+98*slot
                d.rectangle((px,y,px+95,y+109),PANEL if slot%2==0 else DARK)
                d.line((px,y+90,px+95,y+90),fill=RULE)
                art=compose(row,GEAR[(n+i)%4]).crop((80,90,176,182))
                page.alpha_composite(art,(px,y))
                if row['visible']:
                    title(d,px+48,y+99,f'{row["tick"]:02}',12,WHITE,'mm')
                else:
                    title(d,px+48,y+44,'消失' if row['tick']==5 else '已移位',14,GOLD,'mm')
                    title(d,px+48,y+99,'05–06' if row['tick']==5 else '07–11',12,GOLD,'mm')
    title(d,552,1220,'星隙移    /    05–11 拍  身体、掌与杖一起消失     ·     07 拍  切换位置     ·     12 拍  重现',18,GOLD)
    title(d,552,1254,'受击    /    存活看 360 ms 剩余量，空中落地沿用同一时钟；生命归零直接定格。',17,MUTE)
    page.convert('RGB').save(REVIEW/'native.png')


def detail():
    page=Image.new('RGBA',(2040,1260),BG)
    d=ImageDraw.Draw(page)
    title(d,24,33,'C3    /    掌、杖与肤色',25,TEAL)
    title(d,2010,33,'4×    /    左向 · 持杖手在身后      右向 · 持杖手在身前',17,MUTE,'rm')
    for n,item in enumerate(BOOK['weapons']):
        x=20+400*n
        title(d,x+196,77,item['name'],20,WHITE,'mm')
        for r,(stem,side,tick,tone,label) in enumerate([('jump-wind',1,45,'original','借风 · 原色'),
                  ('blink-cast',-1,14,'honey','重现 · 浅麦'),('hurt-ground',-1,17,'chestnut','倒地 · 深栗')]):
            row=pick(stem,side,tick)
            y=100+r*405
            d.rectangle((x,y,x+391,y+392 if r<2 else y+328),PANEL if n%2==0 else DARK)
            tile=compose(row,item['id'],tone).crop((79,92 if r<2 else 110,177,182))
            page.alpha_composite(tile.resize((tile.width*4,tile.height*4),NN),(x,y))
            title(d,x+196,y+tile.height*4+10,label,16,MUTE,'mm')
    page.convert('RGB').save(REVIEW/'detail.png')


def animate():
    samples={}
    for line in (WORK/'probe/samples.jsonl').read_bytes().splitlines():
        r=json.loads(line)
        samples.setdefault(r['test'],[]).append(r)
    frames=[]
    for n in range(96):
        page=Image.new('RGBA',(540,278),BG)
        d=ImageDraw.Draw(page)
        for i,(test,x,y,w,h,ground,offset,length,cycle) in enumerate([
            ('jump',4,4,125,270,241,63,67,96),('wind',133,4,125,270,241,63,96,96),
            ('blink',262,4,274,155,84,72,26,32),('hurt',262,163,274,111,95,148,44,48)]):
            tick=min(n%cycle,length-1)
            r=samples[test][tick]
            pose=snapshot(r)
            row=BY_KEY[pose['key']]
            d.rectangle((x,y,x+w-1,y+h-1),PANEL if i%2==0 else DARK)
            def stage(xy): return x+offset+round(xy[0]-280),y+ground+round(xy[1]-500)
            sx,sy=stage(pose['foot'])
            if test=='blink':
                for j,pt in enumerate(pose['portals']):
                    u,v=stage(pt)
                    d.line((u-36,v,u+36,v),fill=GOLD if j==int(tick>=7) else RULE)
                    d.line((u,v,u,v+3),fill=RULE)
            else: d.line((x+4,sy,x+w-5,sy),fill=RULE)
            px,py=stage(pose['draw'])
            page.alpha_composite(compose(row,GEAR[i]),(px-128,py-180))
        page=page.resize((1080,556),NN)
        d=ImageDraw.Draw(page)
        title(d,28,39,'单跳   /   48 px',20,TEAL)
        title(d,286,39,'借风   /   104 px',20,TEAL)
        title(d,812,44,'星隙移    /    26 拍',19,TEAL)
        tick=min(n%32,25)
        status='消失' if 5<=tick<7 else '已移位' if 7<=tick<12 else '重现' if tick>=12 else '蓄势'
        title(d,812,78,f'{tick:02}    {status}',17,GOLD)
        title(d,546,354,'受身',19,TEAL)
        title(d,546,384,'360 ms',16,MUTE)
        title(d,28,522,'C3     /     逐拍慢放    ·    4.8 倍时长',16,MUTE)
        frames.append(page.convert('RGB'))
    frames[0].save(REVIEW/'motion.gif',save_all=True,append_images=frames[1:],duration=40,loop=0,
                   optimize=False,disposal=1)
    with Image.open(REVIEW/'motion.gif') as gif:
        assert sum(gif.seek(i) or gif.info['duration'] for i in range(gif.n_frames))==3840


if __name__=='__main__':
    sheet()
    detail()
    animate()
