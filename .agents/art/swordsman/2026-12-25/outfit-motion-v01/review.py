"""Native and town-size proofs; only the previews include a background."""
from check import cell,small
from poses import *
from PIL import ImageFont
from functools import lru_cache

DATA=R.read(OUT/'manifest.json')
WORLD=R.load(ROOT/'.agents/art/maps/dusk-town-rework-v1/production-a/districts-v02/world.png').convert('RGB')
BG='#121e32'; CARD='#273951'; GOLD='#ffd592'; AQUA='#83d8ce'; WHITE='#edf2fa'
NAMES=['原装','霜蓝阔袖','嵌金宽脊剑','阔袖与宽脊剑']

@lru_cache(8)
def img(s):return R.load(OUT/s)
@lru_cache(8)
def font(sz):return ImageFont.truetype('msyhbd.ttc',sz)
def text(p,x,y,s,sz=16,color=WHITE):ImageDraw.Draw(p).text((x,y),s,font=font(sz),fill=color)
def pose(uid,k):
    s=DATA['slots'][uid]
    return cell(img(DATA['pages'][s//64][k]),s)
def panel(uid):
    p=Image.new('RGB',(868,260),BG)
    for i,k in enumerate(COMBOS):
        x=4+i*216
        im=pose(uid,k)
        c=Image.new('RGB',(211,164),CARD if k!='both' else '#354b65')
        c.paste(im,(-22,-30),im)
        p.paste(c,(x,0))
        town=WORLD.crop((599,379,810,470))
        q=small(im);town.paste(q,(49,-5),q)
        p.paste(town,(x,168))
    return p
def header(p,y):
    for i,n in enumerate(NAMES):text(p,16+i*216,y,n,17,GOLD if i==3 else AQUA)

def review():
    overview=Image.new('RGB',(868,964),BG)
    text(overview,14,10,'剑士换装   /   铃花圆庭',23)
    text(overview,474,18,'上排原尺寸  1×       下排城镇  0.44×      ·      同步逐格',14,AQUA)
    header(overview,51)
    for j,(uid,label) in enumerate([('i00','待机'),('w00','慢走'),('r00','跑步')]):
        y=80+j*294
        text(overview,13,y,label+'     /     '+uid,14)
        overview.paste(panel(uid),(0,y+26))
    overview.save(OUT/'overview.png')
    details=Image.new('RGB',(1180,596),BG)
    text(details,18,9,'近手握持   /   4×',22)
    text(details,506,15,'上：双换合成       中：宽剑原件（含手下的柄）       下：阔袖上身可见区域',14,AQUA)
    for j,uid in enumerate(['i00','s2','w05','a05_3','r00','b02_1']):
        n=DATA['slots'][uid];suffix=f'-{n//64}.png' if n>=64 else '.png'
        gx,gy=DATA['frames'][uid]['anchors']['Grip_Main']
        text(details,18+195*j,44,uid,15,GOLD)
        weapon=cell(img('parts/Weapon-wide'+suffix),n)
        upper=cell(img('parts/UpperBody-wide'+suffix),n)
        upper.putalpha(cell(img('masks/UpperBody-wide'+suffix),n))
        for i,part in enumerate([pose(uid,'both'),weapon,upper]):
            c=Image.new('RGB',(47,42),CARD)
            c.paste(part,(24-gx,24-gy),part)
            details.paste(c.resize((188,168),0),(8+j*195,71+174*i))
    details.save(OUT/'grip.png')
    for name,title in [('walk','慢走'),('run','跑步'),('idle','待机')]:
        frames=[];ms=[]
        for uid,q in DATA['frames'].items():
            if not uid.startswith(name[0]):continue
            p=Image.new('RGB',(868,327),BG)
            header(p,3);p.paste(panel(uid),(0,31))
            text(p,15,298,f'{title}     /     {uid}      ·      {q["start_ms"]:04} ms    /    {DATA["cycles"][name]} ms',15)
            text(p,508,299,'原尺寸  1×      /      铃花圆庭  0.44×      ·      右向原速',14,AQUA)
            frames.append(p);ms.append(q['hold_ms'])
        R.exact(OUT/(name+'.apng'),frames,ms)
        with Image.open(OUT/(name+'.apng')) as im:
            for i,ref in enumerate(frames):
                im.seek(i)
                assert im.convert('RGB').tobytes()==ref.tobytes()
        print(name,len(ms),sum(ms))

if __name__=='__main__':review()
