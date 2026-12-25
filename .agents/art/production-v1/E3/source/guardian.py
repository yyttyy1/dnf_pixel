"""Bell foundry gatekeeper — native-pixel drawing source. All coords are local to each part."""
import csv, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[3]
H7 = OUT.parents[1] / 'swordsman/2026-12-25/H7'
SIZE = 256, 224
OX, OY = 128, 212
with (H7/'palette.csv').open(encoding='utf-8-sig') as file:
    h7 = {r['key']:r['hex_srgb'] for r in csv.DictReader(file)}
colors = {k:h7[k] for k in 'HIUTRP'}
for keys, ramp in [
    ('kbcdghj','382333 633440 914739 c0713c e7a34c ffd077 ffeab1'), # worked brass
    ('osnmtv','1c2737 263b47 34535a 48736e 77a28c bbd2aa'),         # oxides
    ('xyaef','492239 772a3a af3534 dc5731 ff9e48'),              # cloth
    ('LW','ffce51 fff5c3'),                                     # vents
]:
    colors.update({k:'#'+v for k,v in zip(keys,ramp.split())})

def rot(x,y,angle):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return round(x*c-y*s),round(x*s+y*c)

def local(draw, x, y, angle=0):
    def pt(u,v):
        a,b = rot(u,v,angle)
        return OX + x + a, OY + y + b
    def p(code, *coords):
        pts = [pt(u,v) for u,v in zip(coords[::2],coords[1::2])]
        if code[0]=='-':
            draw.line(pts, fill=colors[code[1]], width=int(code[2:]) if len(code)>2 else 1)
        else:
            draw.polygon(pts, fill=colors[code[0]], outline=colors[code[-1]])
    return p

def bolt(p,x,y,light=True):
    p('k',x-2,y-1,x-1,y-2,x+1,y-2,x+2,y-1,x+2,y+1,x+1,y+2,x-1,y+2,x-2,y+1)
    p('g' if light else 'd',x-1,y-1,x+1,y-1,x+1,y,x,y+1,x-1,y+1)
    p('-j' if light else '-h',x-1,y-1,x,y-1)

def stone(p,col,top,dark,verts):
    p(col+'o',*verts)
    p('-'+top,*verts[:6]); p('-'+dark,*verts[6:])

def shield(draw, x,y,angle, phase):
    # Tapered pointed foot, temple gable, eight stone voussoirs, riveted central lock.
    p=local(draw,x,y,angle)
    p('bH',-25,-29,-8,-46,2,-47,22,-36,28,-29,28,15,22,29,4,47,-3,48,-22,27,-26,8)
    p('d',5,-43,19,-36,26,-28,26,-23,19,-24,12,-30)
    p('k',24,-17,28,-16,28,-7,23,-6)
    p('d',21,7,27,7,26,15,21,17)
    p('gk',-26,-30,-13,-39,-5,-47,4,-43,19,-34,23,-28,23,14,18,28,-3,48,-21,29,-26,15)
    p('d',20,-26,21,14,16,27,-3,46,-5,41,14,20)
    p('h',-25,-29,-13,-37,-5,-45,-3,-41,-18,-27,-24,-19)
    p('-j2',-25,-26,-25,-9); p('-j',-23,-30,-14,-36,-7,-43)
    p('so',-22,-26,-5,-40,17,-27,18,13,13,25,-4,39,-18,24,-22,13)
    stone(p,'m','v','s',(-20,-25,-7,-36,-7,-17,-13,-11,-20,-15))
    stone(p,'n','t','s',(-4,-37,13,-26,10,-18,-4,-13))
    stone(p,'m','t','s',(15,-23,16,-21,16,-4,8,-9,8,-15))
    stone(p,'n','t','s',(-20,-12,-14,-8,-13,6,-21,9))
    stone(p,'n','m','s',(12,1,16,0,16,12,9,16,8,9))
    stone(p,'m','t','s',(-19,13,-8,10,-7,22,-13,26,-17,21))
    stone(p,'n','t','s',(-5,11,4,12,12,19,10,25,-3,35,-10,27,-5,23))
    p('-s',-17,-24,-15,-21,-16,-20,-14,-18); p('-t',-17,-24,-16,-23)
    p('dk',-13,-40,-6,-48,0,-46,6,-41,3,-34,-5,-30,-12,-33)
    p('h',-12,-39,-6,-46,-1,-43,-5,-42,-8,-37,-11,-35)
    p('ck',-12,34,-4,29,5,34,1,44,-3,48,-9,42)
    p('g',-10,35,-4,31,-4,45,-9,40); p('-h',-9,35,-5,33)
    for i,j in [(-5,-37),(-22,-22),(18,-21),(-21,16),(16,17),(-4,37)]:bolt(p,i,j)
    # The two bars hinge outward to expose the cracked keystone in phase II.
    for sign in (-1,1):
        q=sign
        p('bk',-4+q*7,-6,-4+q*25,-10,-4+q*25,6,-4+q*8,9)
        p('d',-4+q*10,-5,-4+q*24,-8,-4+q*24,0,-4+q*9,2)
        p('-h',-4+q*14,-5,-4+q*23,-7)
        bolt(p,-4+q*20,-1)
    p('cH',-19,-5,-13,-14,-5,-18,5,-14,12,-5,12,5,4,14,-4,18,-15,13,-19,5)
    p('g',-18,-4,-12,-13,-5,-16,4,-12,10,-5,-4,8,-18,4)
    p('-j2',-17,-5,-12,-12,-6,-15)
    p('ok',-14,-6,-5,-13,4,-9,8,-4,8,5,0,12,-5,13,-15,6)
    # Bell and its clapper; warm light through the slit only.
    p('d',-11,4,-9,0,-9,-5,-6,-8,-3,-8,1,-5,1,0,4,4)
    p('h',-10,3,-8,-4,-5,-7,-4,-7,-5,3)
    p('-g2',-11,5,3,5);p('-h2',-6,8,-3,8)
    if phase==2:
        p('-o2',3,-30,-1,-23,4,-21,-3,-10,-5,-3,-2,1,-7,9,-6,14,-12,21,-9,24,-10,29)
        p('-e2',2,-28,0,-23,5,-21,-2,-10,-4,-3,-1,1,-6,9,-5,14,-11,21,-8,24,-10,28)
        p('-L',3,-26,1,-23,5,-21,-2,-10,-4,-3,-1,1,-6,9,-5,14,-10,20)
        p('-W2',-3,-5,-4,-2,-2,1,-5,6)
        p('-e',-7,16,-4,18,3,20,5,25)

def helm(draw,x,y,angle,phase,eye,fin):
    p=local(draw,x,y,angle)
    # Handle cutout is transparent; hammered bell flares to a four-plate mask.
    p('dH',-10,-21,-10,-30,-5,-36,5,-36,10,-31,10,-20,4,-20,4,-29,1,-31,-2,-31,-5,-28,-5,-20)
    p('-h2',-9,-25,-9,-30,-4,-35,3,-35);p('-c2',7,-31,7,-23)
    p('ck',-18,-19,-15,-24,11,-24,17,-19)
    p('-h',-13,-23,2,-23)
    p('so',-28,-5,-22,-15,-12,-21,12,-21,23,-13,28,-4,28,9,33,17,25,24,-4,27,-23,21,-29,13)
    p('n',-26,-5,-20,-14,-11,-19,8,-19,17,-11,22,1,19,18,-21,15)
    p('m',-25,-5,-19,-14,-11,-18,4,-18,13,-10,15,-3,-20,6)
    p('t',-23,-6,-18,-14,-11,-17,-3,-17,-10,-12,-13,-5)
    p('-v2',-21,-11,-16,-15,-10,-17)
    p('ck',-19,-2,-18,-11,-10,-20,-3,-20,-9,-13,-11,-1)
    p('g',-17,-4,-17,-11,-9,-19,-6,-19,-12,-12,-14,-4)
    p('-j',-17,-10,-14,-14);p('-s2',3,-17,9,-12,12,-4)
    p('H',-29,2,-13,1,17,1,10,21,-8,24,-22,19,-28,14)
    p('k',-28,6,-13,10,12,4,3,18,-11,19,-26,14)
    if eye:
        for a,b,c,d in [(-27,6,-21,8),(-12,9,4,5)]:
            p('e',a,b-2,c,d-2,c-1,d+3,a+2,b+3)
            p('-L2',a+1,b,c-1,d);p('-W',a+2,b,c-2,d)
            if phase==2:p('-L',a+2,b+2,c-2,d+2)
    p('ck',-32,-2,-17,0,10,-4,24,-1,20,4,6,4,-15,8,-31,4)
    p('g',-31,-1,-18,1,10,-3,19,0,6,1,-17,5,-30,2)
    p('-j',-30,0,-20,2);p('-h',-9,1,10,-2)
    p('dk',-22,1,-17,-4,-12,2,-16,14,-19,12)
    p('h',-21,1,-17,-2,-18,10);p('-j',-19,2,-18,0)
    p('ns',-28,12,-17,16,8,11,7,21,-9,27,-22,24,-28,19)
    p('-t2',-26,14,-17,17,5,13)
    for xx in [-23,-18,-12,-6,0]:
        yy=18-abs(xx+16)//4
        p('-o2',xx,yy+1,xx+1,yy+5)
        if phase==2 and eye:p('-f',xx,yy+2,xx+1,yy+4)
    p('co',7,5,18,-2,27,3,31,15,23,23,10,24,3,19)
    p('g',9,5,16,1,13,11,9,19,6,18)
    p('nH',16,8,27,3,32,14,26,21,13,23)
    p('-m2',17,12,28,9);p('-m2',16,17,30,13)
    # The hinged brass crest raises instead of simply changing palette.
    dx,dy=rot(16,6,angle)
    f=local(draw,x+dx,y+dy,angle-fin)
    f('bk',-4,-4,8,-10,18,-11,28,-16,26,-6,18,1,8,6,1,6)
    f('g',-1,-4,8,-9,19,-10,26,-14,23,-8,14,-6,8,-2)
    f('-j',4,-6,11,-9,19,-10,25,-13)
    f('-d2',10,1,18,-2,22,-6)
    f('dk',-7,-2,-3,-7,4,-7,8,-1,6,5,0,8,-6,5)
    f('h',-6,-2,-3,-6,3,-6,6,-2,-5,2)
    f('s',-4,-1,-2,-4,3,-4,5,0,2,4,-3,4)
    bolt(f,0,0)

def link(draw,a,b,w):
    # Recessed articulation between cast plates.
    x,y=a; X,Y=b
    p=local(draw,x,y,math.degrees(math.atan2(y-Y,x-X))+90)
    l=round(math.dist(a,b))
    p('sH',-w,0,w,0,w,l,-w,l)
    p('n',-w+2,0,1,0,1,l,-w+2,l)
    for t in range(5,l,7):
        p('-o2',-w,t,w,t);p('-m',-w+2,t+1,0,t+1)

def leg(draw,hip,toe,near):
    x,y=toe
    knee=(round((hip[0]+x)*.5)-8,min(y-15,round((hip[1]+y)*.5)-3))
    link(draw,hip,knee,10);link(draw,knee,(x,y-12),9)
    p=local(draw,x,y-1)
    p('oH',-21,-6,-13,-12,-9,-18,8,-18,13,-7,13,-1,11,0,-21,0)
    p('n',-19,-6,-12,-11,5,-11,10,-4,-19,-4)
    p('m' if near else 's',-18,-6,-13,-10,-5,-10,-8,-6)
    p('ck',-23,-4,-20,-9,-13,-13,-6,-10,-3,-3,-6,-1,-21,-1)
    p('g' if near else 'd',-21,-5,-19,-9,-13,-12,-9,-10,-13,-8,-15,-4)
    p('-h' if near else '-g',-20,-8,-14,-11)
    p('-d2',-3,-4,11,-4)
    p('do',-11,-19,10,-19,12,-13,6,-9,-9,-10)
    p('-g2',-9,-16,5,-14)
    p=local(draw,*knee)
    p('so',-12,-8,-2,-13,9,-9,12,4,1,11,-11,8,-15,1)
    p('m' if near else 'n',-10,-7,-2,-11,5,-8,2,4,-10,7,-13,0)
    p('-t',-12,-3,-10,-7,-3,-10)
    p('dk',-15,-1,-11,-5,-5,-4,-3,2,-9,6,-14,4)
    bolt(p,-10,0,near)

def ribbons(draw,x,y,lift):
    for i in (1,0):
        p=local(draw,x,y+7*i,19+20*i-lift)
        p('yx',-7,-9,15,-10,31,-6,45,-7,60,-13,54,-2,66,1,52,8,30,11,12,7,0,9)
        p('a',2,-6,17,-9,33,-4,45,-6,56,-10,51,-4,36,2,11,-1)
        p('-e2',17,-7,31,-5,39,-5)
        p('x',12,6,26,3,37,5,55,2,47,7,31,10)
        p('-g2',46,-6,42,7);p('-d',50,-8,46,6)

def body(draw,x,y):
    p=local(draw,x,y)
    p('so',-31,-13,-21,-25,21,-23,34,-11,31,12,24,19,34,32,16,38,-4,34,-21,39,-34,31,-26,12)
    for i in (-1,0,1):
        q=local(draw,x+17*i,y+17,-17*i)
        q('nH',-10,0,8,1,11,16,2,23,-10,19)
        q('m',-7,4,1,5,3,19,-7,16)
        q('-d2',-8,15,1,19,9,14);q('-t',-7,6,2,7)
    p('mH',-29,-10,-25,-23,8,-22,25,-13,21,4,-11,12,-28,4)
    p('t',-26,-9,-21,-15,4,-16,-4,-7,-14,-3)
    p('n',-23,-4,-10,0,18,-8,16,3,-11,9)
    p('-g2',-25,-3,-11,4,16,-5)
    p('xH',-28,9,2,12,30,6,29,17,2,22,-26,18)
    p('-a2',-24,12,-5,15,15,13)
    p('gk',-17,10,-8,8,-1,13,-3,21,-14,23,-19,17)
    bolt(p,-10,15)
    p('yH',-32,-19,-26,-30,28,-31,36,-22,29,-12,-4,-7,-26,-12)
    p('a',-30,-21,-25,-26,19,-22,33,-25,27,-17,9,-16,-11,-12,-26,-15)
    p('-e2',-29,-19,-14,-14,4,-15)

def gauntlet(draw,x,y):
    p=local(draw,x,y)
    p('nH',-14,-5,-10,-14,9,-14,13,-3,11,7,5,11,-8,11,-15,5)
    for i in (-10,-4,2):
        p('mH',i,-4,i+5,-6,i+7,5,i+5,9,i+2,8)
        p('-t2',i+2,-3,i+4,-4)
    p('dk',-12,-14,8,-18,13,-10,-11,-6)
    p('-g2',-10,-12,4,-15)

def shoulder(draw,x,y,angle):
    p=local(draw,x,y,angle)
    p('bH',-19,4,-13,-13,-3,-21,10,-19,20,-11,23,1,28,10,18,16,-4,19,-21,12)
    p('d',-18,2,-13,-11,-2,-19,8,-17,17,-11,20,4,-6,10)
    p('g',-16,-1,-10,-12,-1,-18,10,-15,15,-10,6,-10,-2,4)
    p('-j2',-14,-6,-9,-13,-3,-17,3,-17)
    p('ns',-7,-3,3,-13,13,-11,18,-5,21,6,2,12,-12,7)
    p('m',-6,-3,3,-12,11,-10,11,-3,5,5,-9,6)
    p('-t2',-4,-4,4,-11,10,-10)
    p('dk',-21,3,-6,7,22,1,27,9,15,14,-6,17,-21,11)
    p('-h2',-19,5,-6,9,19,4)
    for i,j in [(-14,10),(9,10),(20,7)]:bolt(p,i,j)
    p('ck',-6,-2,0,-6,7,-4,11,3,6,10,-3,10,-8,4)
    p('h',-5,-1,0,-5,6,-3,8,1,-5,5)
    p('s',-3,0,2,-2,6,2,4,7,-2,6)
    bolt(p,1,3)

def render(phase=1, x=0, y=0, lean=0, tilt=0, roll=0, eye=1, lift=0, fin=None,
           front=(-18,-1), rear=(19,0), fist=(40,-37), guard=(-46,-58,0)):
    im=Image.new('RGBA',SIZE)
    d=ImageDraw.Draw(im)
    sx,sy,angle=guard
    cx,cy=x+lean,y-68
    hx,hy=cx-6+lean//3,cy-35
    elbow=round((sx+cx)/2)-2,round((cy+sy)/2)+11
    link(d,(cx-18,cy-4),elbow,11)
    link(d,elbow,(sx,sy),11)
    gauntlet(d,sx+3,sy)
    ribbons(d,cx+18,cy-19,lift)
    leg(d,(x-13,y-44),front,False)
    leg(d,(x+16,y-44),rear,True)
    body(d,cx,cy)
    arm=cx+26,cy-5
    elbow2=arm[0]+14,round((arm[1]+fist[1])/2)
    link(d,arm,elbow2,12); link(d,elbow2,fist,12)
    gauntlet(d,*fist)
    shoulder(d,*arm,roll)
    helm(d,hx,hy,tilt,phase,eye,fin if fin is not None else (0 if phase==1 else 57))
    shield(d,*guard,phase)
    # Preserve binary alpha and the exact contact row. Outline sides and top only.
    a=im.getchannel('A')
    edge=a.filter(ImageFilter.MaxFilter(3))
    edge.paste(0,(0,OY,SIZE[0],SIZE[1]))
    under=Image.new('RGBA',SIZE,colors['H']);under.putalpha(edge)
    under.alpha_composite(im)
    return under, {'eye':[OX+hx+rot(-5,8,tilt)[0], OY+hy+rot(-5,8,tilt)[1]], 'grip':[OX+sx,OY+sy],
                   'tip':[OX+sx+rot(-3,48,angle)[0],OY+sy+rot(-3,48,angle)[1]],
                   'front':[OX+front[0],OY+front[1]],'rear':[OX+rear[0],OY+rear[1]]}
