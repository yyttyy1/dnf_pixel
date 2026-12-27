"""Regenerate seven Unity sheets and art review. No project imports or writes outside this bundle."""
from pathlib import Path
from functools import partial
from hashlib import sha256
import json
from PIL import Image, ImageDraw, ImageFont
from ink import Pose
from outposts import siphon,warden
from lockmaster import lockmaster

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Resources'/'P4'/'beast3'
OUT.mkdir(parents=True,exist_ok=True)
# Name, title and attack state durations (warning, active, recovery).
TASKS=[('siphon','浅滩汲能',siphon, (1350,80,1100)),
       ('siphon_flood','深滩汲能',partial(siphon,flood=True), (1350,80,1100)),
       ('warden','截潮突槌',warden,(800,300,930))]
for s in (0,1):
    for l in (False,True):
        TASKS.append(('lockmaster'+('_p2' if s else '')+('_reflux' if l else ''),
                      ('破闸 · ' if s else '司闸 · ')+('回流闭闸' if l else '拍浪试手'),
                      partial(lockmaster,phase=s,long=l),(1460,100,1800) if l else (370,70,240)))


def build():
    draws=[]; manifest={}; all_ok=True
    for name,title,draw,_ in TASKS:
        ff=[draw(Pose(row,i)) for row in range(6) for i in range(8)]
        w,h=ff[0].size; sheet=Image.new('RGBA',(w*8,h*6)); boxes=[]; dups=[]
        for i,im in enumerate(ff):
            box=im.getbbox(); assert box
            assert box[3]==h-12, (name,i,box)
            if box[0]<=0 or box[1]<=0 or box[2]>=w or box[3]>=h:
                print('clipped',name,divmod(i,8),box); all_ok=False
            if i%8 and im.tobytes()==ff[i-1].tobytes(): dups.append(divmod(i,8))
            boxes.append(box); sheet.paste(im,(i%8*w,i//8*h))
        draws.append(ff)
        x1=min(b[0] for b in boxes); x2=max(b[2] for b in boxes)
        y1=min(b[1] for b in boxes); y2=max(b[3] for b in boxes)
        print(name, 'bbox',x1,y1,x2,y2,'foot',sorted({b[3] for b in boxes}), 'held',dups)
        dest=OUT/('rift_'+name+'.png'); sheet.save(dest)
        manifest[dest.name]=dict(sha256=sha256(dest.read_bytes()).hexdigest(),frame=[w,h],
            pivot=[w//2,h-12],cols=8,rows=['idle','move','warning','active','recover','stagger'],bounds=[x1,y1,x2,y2])
    (ROOT/'sheets.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    assert all_ok
    return draws


def review(draws):
    font=ImageFont.truetype('msyh.ttc',16); small=ImageFont.truetype('msyh.ttc',14)
    bg='#12182a'; ink='#ffce84'; paper='#dbe9f4'; w=1376; h=1322
    im=Image.new('RGB',(w,h),bg); d=ImageDraw.Draw(im)
    d.text((20,14),'C3    /    逆潮裂谷      •      盐铜与鳃火',ink,font)
    for c,label in enumerate(('待命','蓄力前半','蓄力锁定','攻击','破绽')):
        d.text((270+240*c,15),label,paper,font)
    y=50
    for n,(name,title,_,_) in enumerate(TASKS):
        dy=130 if n<3 else 218
        d.rectangle((0,y,w,y+dy-2),fill='#29334a' if n%2 else '#364159')
        d.text((20,y+dy//2-10),title,ink,font)
        d.line((160,y+dy-13,w-10,y+dy-13),fill='#586077')
        for c,i in enumerate((1,18,23,26,41)):
            p=draws[n][i]; im.paste(p,(292+240*c-p.width//2,y+dy-p.height),p)
        y+=dy
    im.save(ROOT/'frames.png')
    # Four synchronized clips, slowed to compare the tells without guessing the in-game tick.
    frames=[]
    for i in range(48):
        out=Image.new('RGB',(1036,430),bg); g=ImageDraw.Draw(out)
        g.text((20,15),'C3    /    逆潮裂谷     ·     逐格动作对照',ink,font)
        g.text((900,15),('待机','移动','预警','攻击','恢复','破绽')[i//8]+'   '+str(i%8+1)+' / 8',paper,small)
        for n,(_,title,_,_) in enumerate(TASKS):
            if n<3: x=193+n*329; y=189
            else: x=132+(n-3)*256; y=414
            p=draws[n][i]; g.rectangle((x-120, y-(135 if n<3 else 208),x+120,y+5),'#33405a')
            out.paste(p,(x-p.width//2,y-p.height),p)
            g.text((x,y-1),title,ink,small,anchor='mm')
        frames.append(out)
    frames[0].save(ROOT/'actions.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=2)

if __name__=='__main__': review(build())
