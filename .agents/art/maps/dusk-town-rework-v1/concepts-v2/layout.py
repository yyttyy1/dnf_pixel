"""Map-specific review overlay. Read the CSV and real rectangles independently of the TMX."""
import csv, hashlib, json, re
from pathlib import Path
from collections import deque
from xml.etree import ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[4]
def rows(table):
    with (ROOT / 'Config' / f'{table}.csv').open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def flip(row, prefix=''): return int(row[prefix+'X']),360-int(row[prefix+'Y'])
area=next(a for a in rows('WorldArea') if a['Id']=='dusk_town')
spawn=flip(area,'Entry')
anchors={a['Id']:flip(a) for a in rows('WorldInteractable') if a['Area']=='dusk_town'}
assert len(anchors)==9
game=(ROOT/'Assets/Scripts/Adventure/M3TownGame.cs').read_text(encoding='utf-8-sig')
section=game.split('private void RefreshTownObstacles()',1)[1].split('walk.SetObstacles(',1)[0]
raw=[(l,360-b,r,360-t) for l,r,t,b in [tuple(map(int,p)) for p in re.findall(r'Rect\((\d+), (\d+), (\d+), (\d+)\)',section)]]
assert len(raw)==12 and raw[-1]==(62,233,117,262) and 'town.bridge' in section
hud={'hud_top':(0,0,640,34),'hud_bottom':(0,337,640,360),'interaction_prompt_safe':(193,308,447,331)}
tmx=ET.parse(OUT.parent/'tiled-scaffold/tiled/DuskTown.tmx')
def objects(name):return tmx.findall(f'objectgroup[@name="{name}"]/object')
def rect(o):
    x,y,w,h=[int(o.get(k)) for k in ['x','y','width','height']];return x,y,x+w,y+h
assert {o.get('name'):(int(o.get('x')),int(o.get('y'))) for o in objects('90_objects_anchors')}=={'dusk_town':spawn,**anchors}
def expand(box):
    l,t,r,b=box;return l-7,t-7,r+7,b+7
def nearby(point):
    x,y=point
    d={key:(x-u)**2+(y-v)**2 for key,(u,v) in anchors.items()}
    best=min(d,key=d.get)
    return best if d[best]<1600 else None
def flood(whole):
    cells={(x,y) for x in range(28,613) for y in range(34,327)}
    for l,t,r,b in map(expand,raw if not whole else raw[:-1]):
        cells.difference_update((x,y) for x in range(l+1,r) for y in range(t+1,b))
    q=deque([spawn]);seen={spawn};assert spawn in cells
    while q:
        x,y=q.popleft()
        for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if p in cells and p not in seen:seen.add(p);q.append(p)
    return seen

def routes(b):
    west=(228,223) if b else (208,233)
    east=(414,208) if b else (444,227)
    upper=[spawn,(320,246),(347,238),(363,209)] if b else [spawn,(327,209)]
    return [
        [spawn,(318,286)],
        [spawn,(302,231) if b else (311,222),west,(157,241),(128,248)],
        [west,(186,203),(145,174),(118,149)] if b else [west,(194,194),(163,173),(118,149)],
        [west,(232,186)],
        [*upper,(333,178),(334,149)],
        [upper[-1],east,(432,180)],
        [east,(447,243),(520,238)],
        [(520,238),(515,273),(562,274),(606,274),(606,227),(596,164)]
    ]

ready={**anchors,'clock':(596,164),'bridge':(128,248)}
closed,opened=flood(False),flood(True)
assert all(nearby(p)==key and p in closed and p in opened for key,p in ready.items())
assert anchors['bridge'] in opened and anchors['bridge'] not in closed and anchors['clock'] not in opened
assert nearby(spawn)=='gate'
paths={}
for name in ('a','b'):
    paths[name]=routes(name=='b');seen={spawn}
    for line in paths[name]:
        assert line[0] in seen
        seen.update(line)
        for (x,y),(u,v) in zip(line,line[1:]):
            n=max(abs(x-u),abs(y-v))*2
            for j in range(n+1):
                pos=round(x+(u-x)*j/n),round(y+(v-y)*j/n)
                assert pos in closed and pos in opened, (name,pos)
    assert set(ready.values())<=seen
assert all((x,248) in opened for x in range(28,129))
print('Reachable lattice points:',len(closed),len(opened),'Nine prompts for both routes OK')

def scale(p):return tuple(x*2 for x in p)
def mark(p,r):
    x,y=scale(p);return x-r,y-r,x+r,y+r
fontpath=Path('C:/Windows/Fonts/msyh.ttc')
def font(size):return ImageFont.truetype(str(fontpath),size) if fontpath.is_file() else ImageFont.load_default(size)
def overlay(name):
    src=Image.open(OUT/f'concept-{name}.png').convert('RGB')
    im=Image.open(OUT/f'concept-{name}-2x.png').convert('RGB')
    assert src.size==(640,360) and im.size==(1280,720) and im.tobytes()==src.resize(im.size,Image.Resampling.NEAREST).tobytes()
    im=Image.blend(im,Image.new('RGB',im.size,'#19212a'),.31)
    d=ImageDraw.Draw(im,'RGBA')
    for box in raw:
        d.rectangle(scale(expand(box)),outline='#ff9e7e',width=2)
        d.rectangle(scale(box),fill='#d038431f',outline='#ffc0a475')
    for k in ['bridge','clock']:
        d.ellipse(mark(anchors[k],80),outline='#ffdd85af',width=2)
        d.line([scale(ready[k]),scale(anchors[k])],fill='#ffe093',width=2)
        d.ellipse(mark(anchors[k],5),fill='#ffcf69',outline='#512c1d')
    for route in paths[name]:
        for col,w in [('#11394e',8),('#97f7e9',4)]:d.line(list(map(scale,route)),fill=col,width=w,joint='curve')
    for x in range(28,128,8):d.line((x*2,496,x*2+9,496),'#ffcb6e',5)
    for key,p in {**ready,'RETURN':spawn}.items():
        d.ellipse(mark(p,9),fill='#f3ffcf',outline='#12333d',width=3)
        dx,dy={'inn':(-28,29),'clock':(-40,31),'bridge':(13,-24),'RETURN':(0,35),
            'notice_board':(14,30),'cracked_wall':(0,26),'gate':(0,25)}.get(key,(0,-24))
        d.text((p[0]*2+dx,p[1]*2+dy),key,font=font(16),fill='#fcf5d4',stroke_fill='#163441',stroke_width=3,anchor='mm')
    for key,box in hud.items():d.rectangle(scale(box),fill='#18243beb',outline='#7aa2ce')
    title='B   /   叠泉台街' if name=='b' else 'A   /   铃庭环街'
    d.text((24,32),title+'     ·     脚底路线核对',font=font(23),anchor='lm',fill='#fff0c2')
    d.text((1256,34),'640 × 360   /   蓝带：界面占用       珊瑚框：障碍外扩 7 px       金圈：两处修复交互半径 40 px',font=font(17),anchor='rm',fill='#c7ddfa')
    d.text((640,639),'交互提示预留    x 193–447   /   y 308–331',font=font(18),fill='#c8e2ff',anchor='mm')
    d.text((24,696),'青线：断桥与修桥都可走     ·     白点：建议脚底     ·     金点：与站位有偏差的交互中心     ·     金虚线：修后接通',font=font(17),fill='#b2f5e1',anchor='lm')
    d.text((1256,696),'研究稿     /     非游戏画面',font=font(17),fill='#ffda9d',anchor='rm')
    im.save(OUT/f'layout-{name}.png')

for name in paths:overlay(name)
info={'space':'640x360 px; origin top left. Rectangles = left, top, right, bottom.',
    'spawn':spawn,'anchors':anchors,'standing':ready,'routes':paths,'reachable_without_bridge':len(closed),
    'reachable_with_bridge':len(opened),'raw_fixed':raw[:-1],'raw_broken_bridge':raw[-1],
    'hud':hud,'scaffold_missing_raw':sorted(set(raw)-set(map(rect,objects('obstacles_raw')))),
    'scaffold_missing_expanded':sorted(set(map(expand,raw))-set(map(rect,objects('obstacles_expanded7')))),
    'scaffold_hud_differences':{o.get('name'):rect(o) for o in objects('hud_safe') if rect(o)!=hud[o.get('name')]},
    'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*.png'))}}
(OUT/'layout.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
