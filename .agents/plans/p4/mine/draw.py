"""Echo Mine. Pixel layers in the same 2x grid as the old tower.

Run with python -B draw.py. The tower module is a project-owned painting library:
its import paints in memory; its exporter is never run on the original project.
"""
from pathlib import Path
from math import pi, cos, sin, hypot
from random import Random
from importlib.util import spec_from_file_location, module_from_spec
from PIL import Image, ImageColor
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
DEST = HERE / 'Resources/P4/mine'
AGENTS = HERE.parents[2]
spec = spec_from_file_location('tower', AGENTS/'art/production-v1/S2/draw.py')
t = module_from_spec(spec)
spec.loader.exec_module(t)
flagstones = t.layers['09-flags'].copy()
t.layers.clear()
ramp, box, dot, pg, path, line = t.ramp, t.box, t.pt, t.pg, t.path, t.line
oval, ring, bolt, gear, slab = t.oval, t.ring, t.bolt, t.gear, t.slab
S = ramp('1b1c30 23263a 2c3348 38435a 47566a 5e7081 768e99 94acaf b5c3b7')
C = ramp('292133 442e3b 604043 815047 a8674e c88a57 e5ad68 f2cd83 ffe3a0')
W = ramp('211e32 34293b 4c3940 6b4843 8a604c a67a58 c7996b e7b77a')
O = ramp('172233 1f3140 264654 336066 49827a 6d9c8b 90baa2 a6cfac')
L = ramp('664048 9a5343 c87a48 eeaa5c ffd780 ffebb2')
R = Random()
ri, pick = R.randint, R.choice


def layer(name):
    t.layer(name)


def rock(x,y,w,h,mat=S,v=3):
    """Slate with tilted cleavage faces, tucked shadow and chipped bevel."""
    m = ri(w//4,w//2)
    q = ri(w//2,3*w//4)
    d = ri(max(1,h//6),max(2,h//3))
    p = [(x,y-h//3),(x+m//2,y-h+d),(x+m,y-h),
         (x+q,y-h+d//2),(x+w-1,y-h//2),(x+w,y-2),(x+q,y),(x+2,y)]
    pg(p,mat[v-2]); j = (x+m-1,y-h//2+1)
    pg([p[0],p[1],j,(x+q-1,y-2),(x+3,y-2)],mat[v])
    pg([p[1],p[2],p[3],j],mat[v+1]);path([p[1],p[2],p[3]],mat[v+2])
    pg([j,p[3],(x+w-2,y-h//2),(x+q,y-3)],mat[v-1])
    if w > 14:
        path([(x+2,y-h//3),(x+m//2+1,y-h+d+2),(x+m,y-h+2)],mat[v+1])
        path([(x+q,y-2),(x+q+1,y-6),(x+w-3,y-h//2)],mat[v-2])
        line(x+5,y-4,x+m-1,y-6,mat[v-1]);dot(x+5,y-5,mat[v+1])


def ore(x,y,k=1,mat=O):
    for i in range(ri(3,5)):
        a=x+ri(-5,5)*k; h=ri(4,10)*k; dx=ri(-3,4)*k
        pg([(a-2*k,y),(a-2*k+dx,y-h+2*k),(a+dx,y-h),(a+2*k+dx,y-h+2*k),(a+2*k,y)],mat[2])
        pg([(a-2*k,y-1),(a-2*k+dx,y-h+2*k),(a+dx,y-h+2*k),(a,y-1)],mat[4])
        path([(a-2*k+dx,y-h+2*k),(a+dx,y-h),(a+2*k+dx,y-h+2*k)],mat[6])
        line(a+dx,y-h+2*k,a,y-1,mat[5]);dot(a+dx,y-h,mat[7])
        path([(a-2*k+dx,y-h+2*k),(a+dx,y-h+4*k),(a+2*k+dx,y-h+2*k)],mat[5]);
        line(a+dx-k,y-h+2*k,a-k,y-4*k,mat[6]);dot(a+dx-1,y-h+2*k,mat[7])
    for i in range(5):rock(x+ri(-6,4)*k,y+ri(-1,2),4*k,ri(2,4)*k,S,ri(2,3))


def beam(x,y,u,v,width=7,m=W,tone=4):
    vertical=abs(v-y)>abs(u-x)
    dx,dy=(1,0) if vertical else (0,1)
    line(x,y,u,v,m[0],width+2);line(x,y,u,v,m[tone-2],width)
    line(x-dx,y-dy,u-dx,v-dy,m[tone-1],width-2)
    k=width//2-1
    line(x-dx*k,y-dy*k,u-dx*k,v-dy*k,m[tone+1]);line(x+dx,y+dy,u+dx,v+dy,m[tone])
    if width>5:
        for _ in range(3):
            a=R.random()*.8; b=a+R.random()*.17
            line(round(x+(u-x)*a)-dx,round(y+(v-y)*a)-dy,round(x+(u-x)*b)-dx,round(y+(v-y)*b)-dy,m[tone-2])


def pipe(pts,width=8,m=C,shade=4):
    path([(x+2,y+3) for x,y in pts],S[0],width+2)
    path(pts,m[0],width+2);path(pts,m[shade-2],width)
    path([(x-1,y-1) for x,y in pts],m[shade],width-4)
    path([(x-2,y-2) for x,y in pts],m[shade+1],2)
    for (x,y),(u,v) in zip(pts,pts[1:]):
        if abs(x-u)>20 and y==v:
            for a in range(min(x,u)+10,max(x,u)-3,35):
                band(a,y,width//2+2,False,m)
        if x==u and abs(y-v)>20:
            for a in range(min(y,v)+10,max(y,v)-4,35):
                band(x,a,width//2+2,True,m)


def band(x,y,w,vertical=True,m=C):
    for i,k in enumerate((0,5,4,2,1,0)):
        if vertical: line(x-w,y-3+i,x+w,y-3+i,m[k])
        else: line(x-3+i,y-w,x-3+i,y+w,m[k])
    dot(x-1,y-1,m[6]);dot(x+1,y+1,m[0])


def cable(u,v,sag,ink=S[0],width=1):
    x,y=u; a,b=v
    path([(x+i,round(y+(b-y)*i/(a-x)+4*sag*i*(a-x-i)/(a-x)**2)) for i in range(a-x+1)],ink,width)


def chain(x,y,end):
    line(x,y,x,end,S[0],3)
    for j in range(y,end,7):
        box(x-2,j,x+2,j+4,S[0]);box(x-1,j,x+1,j+3,S[3]);line(x,j+1,x,j+5,S[1]);
        line(x-1,j,x,j,S[5]);line(x,j+3,x,j+6,S[4])


def lamp(x,y,on=True):
    line(x,y-9,x,y-4,S[0],2)
    pg([(x-5,y-2),(x-2,y-6),(x+2,y-6),(x+5,y-2),(x+3,y+5),(x-3,y+5)],W[0]);
    box(x-3,y-2,x+3,y+3,L[1] if on else W[2]);box(x-2,y-2,x+2,y+2,L[3] if on else S[3]);
    box(x-1,y-1,x+1,y+2,L[5] if on else S[2]);line(x-2,y-4,x+2,y-4,C[4]);line(x-4,y-3,x,y-3,C[5]);
    line(x-2,y+4,x+2,y+4,C[4]);dot(x+3,y-3,C[6]);
    if on: lights.append((x,y,25,23))


def cart(x,y,loaded):
    for xx in (x-13,x+13):
        oval(xx,y-4,5,5,S[0]);ring(xx,y-4,4,S[4]);bolt(xx,y-4,C)
    if loaded:
        for _ in range(6):rock(x+ri(-19,5),y-21,ri(9,14),ri(7,13))
        ore(x+8,y-24);ore(x-9,y-24,1,C)
    pg([(x-23,y-24),(x+23,y-24),(x+17,y-7),(x-17,y-7)],S[0]);
    for i in range(3):
        a=21-i*2;b=y-22+i*5;box(x-a,b,x+a,b+3,W[3]);line(x-a,b,x+a,b,W[4]);
        line(x-a+4,b+2,x-a+ri(5,16),b+2,W[2]);
    for d in (-1,1):
        beam(x+d*15,y-23,x+d*11,y-9,5,S);bolt(x+d*15,y-21,C);dot(x+d*11,y-10,C[6]);
    box(x-24,y-25,x+24,y-23,S[1]);line(x-23,y-25,x+23,y-25,S[5]);
    pg([(x,y-20),(x+5,y-16),(x,y-12),(x-5,y-16)],C[2]);path([(x-4,y-16),(x,y-19),(x+4,y-16)],C[5]);


def bridge(x,u,y,dy=0):
    def at(a):return y+round((a-x)*dy/(u-x))
    for a in range(x,u,24):
        b=at(a);line(a,b,a,b+70,S[2],4);line(a-1,b,a-1,b+70,S[3]);line(a,b+1,a+24,b+24,S[2],2);line(a,b+26,a+24,b,S[2],2)
        line(a,b-9,a,b,S[2]);line(a,b-8,a+24,at(a+24)-8,S[2]);
    line(x,y,u,y+dy,S[2],4);line(x,y-2,u,y+dy-2,S[4]);
    for a in range(x+2,u,43):box(a,at(a)-7,a+1,at(a)-5,C[5])


def shaft(isboss):
    layer('01-blue-haze')
    for i in range(25):
        k=i/24;box(0,i*6,596,190,(42+round(k*100),53+round(k*120),76+round(k*80)))
    if not isboss:
        for x in (113,157,288,316,342,372):
            w=ri(8,18);z=ri(-6,25);b=ri(60,113)
            pg([(x-w,z),(x+w,z),(x+4,b-13),(x-2,b),(x-4,b-11)],'#364b61')
            pg([(x+2,z),(x+w,z),(x+4,b-13),(x-2,b)],'#435c70')
        for x in (283,296,316,351):
            y=ri(109,131);box(x-4,y,x+5,160,'#4a6979');line(x-6,y,x+6,y,'#496278',2)
            for d in (-1,1):box(x+2*d,y+3,x+2*d+1,y+5,'#d8b784')
    for _ in range(33):
        x=ri(5,595); h=ri(65,166); w=ri(10,34);
        pg([(x-w,190),(x-w,h+14),(x,h),(x+w,h+ri(6,22)),(x+w,190)],pick(['#425c70','#4f697b','#547885']))
    for x in (89,254,338,477):
        line(x,15,x,171,'#40536a',4)
        for y in (78,121):
            line(x-9,y,x+9,y,'#40536a',3);line(x+7,y,x+7,y+12,'#40536a');box(x+6,y+12,x+8,y+15,'#d39b70')
    if not isboss:
        cable((220,43),(410,67),34,'#37465c');cable((220,42),(410,64),31,'#37465c');
        for x,y in ((294,85),(368,84)):
            line(x,y,x+7,y,'#36445b',2);line(x+1,y,x+2,y+8,S[3]);line(x+6,y,x+5,y+8,S[3]);
            pg([(x-2,y+8),(x+9,y+8),(x+6,y+16),(x,y+16)],'#36475e');line(x-2,y+8,x+9,y+8,'#7f8a88');dot(x+2,y+10,'#d8a567');
        for i in range(50):
            x=ri(234,407);y=ri(65,136);dot(x,y,pick(['#9bac98','#899e99','#809491']))
    bridge(0,598,95,48) if isboss else bridge(0,598,166,-60)
    bridge(0,278,103,13) if not isboss else bridge(275,598,148,-59)
    layer('02-shale')
    for side in (-1,1):
        for y in range(20,207,24):
            end=(120 if isboss else 72)+ri(-27,25)+abs(95-y)//2
            for j in range(-40,end,30):
                x=j if side<0 else 556-j
                rock(x,y+ri(-5,4),ri(37,59),ri(36,63),S,ri(2,3))
    for x in range(-10,609,23):
        h=ri(15,34)+min(46,abs(x-291)//4)
        pg([(x,0),(x+ri(2,14),h),(x+23,h-16),(x+44,0)],S[1]);
        rock(x,h-10,ri(23,37),ri(48,68),S,2)
    for x in (68,197,240,366,430,450,469,498):
        h=ri(20,64);pg([(x-7,0),(x+7,0),(x+ri(0,6),h)],S[1]);line(x+6,1,x+3,h-4,S[2])


def frame(x,y):
    for d in (-1,1):
        beam(x,y+47,x+d*44,y+4,10);bolt(x+d*29,y+19,C)
    beam(x,y,x,187,16);beam(x-44,y,x+44,y,11)
    for b in (y+1,y+37,146,176):
        band(x,b,10,True,S);bolt(x-5,b,C);bolt(x+5,b,C)
    slab(x-12,178,x+12,189,3,S)


def field():
    layer('03-lift')
    for a in (102,216):
        beam(a,-6,a,184,8,S)
        for y in range(9,181,28):band(a,y,6,True,S)
    for x in (120,196):
        chain(x,3,86);beam(x,78,x,151,6,S);beam(x-5,77,x+7,77,5,S)
    beam(115,78,202,78,7);beam(115,152,204,152,8);beam(114,145,201,145,5,S)
    for k in range(6):line(123,86+k*8,193,86+k*8,S[2])
    for k in range(6):line(127+k*12,84,127+k*12,145,S[2])
    cart(158,142,True)
    for a in (121,195):
        line(a,0,a,61,S[0],2);gear(a,31,16,12,C)
        beam(a,89,a,138,5,W);bolt(a,81,C);bolt(a,150,C)
    beam(120,131,196,131,4,S)
    for x in (120,196):lamp(x,102)
    for x in (161,166):line(x,0,x,74,S[1],2)
    gear(163,75,12,10,W)
    layer('04-truss')
    for a,b in ((-20,252),(386,611)):
        beam(a,24,b,24,12);beam(a,16,b,16,6,S)
        pipe([(a,57),(b-58,57),(b-42,73),(b-42,173)],8,C,3) if a>0 else pipe([(a,78),(24,78),(42,60),(42,32),(a+112,32)],8)
    frame(64,26);frame(239,26);frame(418,26);frame(565,26)
    cable((214,22),(449,24),30,S[0],2);cable((204,12),(478,27),20,S[1]);cable((209,15),(486,10),44,S[1]);
    for x in (289,377):
        y=round(22+2*(x-214)/235+120*(x-214)*(449-x)/235**2)
        line(x,y,x,y+13,S[0]);lamp(x,y+15)
    # Seven shift lights: a gap in the last socket is a clue, not a collectible.
    beam(428,87,558,87,6);beam(431,111,552,111,5)
    for x in (434,549):chain(x,36,86)
    for k in range(7):
        x=441+17*k;lamp(x,101,k!=6)
        if k!=6:box(x-2,115,x+2,120,C[2]);line(x-1,116,x+1,116,C[5])
    gear(417,55,18,12,C,-.2);gear(435,28,10,8,W);gear(563,142,22,14,W)
    pipe([(592,-7),(592,110),(576,126),(576,179)],10)
    for i in range(3):
        z=518+12*i;chain(z,4,38+i*5)
    cable((23,9),(215,8),19,S[0],2)
    layer('05-switchback')
    for x in range(0,601,39):
        beam(x,152,x,183,4,W,3);beam(x,151,x+39,179,4,W,3)
    beam(-1,153,600,153,5,W,3);beam(-1,181,600,181,6,S,3)
    for x in range(3,600,39):bolt(x,153,C)
    beam(418,176,558,176,3,S,4)
    cart(457,175,False);cart(515,175,True)
    for x in (68,233,415,564):lamp(x,137)


def boss():
    layer('03-smelting-hall')
    for a in (93,500):
        beam(a,0,a,184,20,S);beam(a-91,78,a+91,78,14,S)
        for z in (12,49,91,119,151):band(a,z,13,True,C)
    for d in (-1,1):
        x=298+d*62;beam(x,32,x+d*118,179,22,S);beam(x+d*155,21,x+d*123,181,13)
        for i in range(3):
            y=43+20*i
            pipe([(298+d*300,y),(298+d*(187-14*i),y),(298+d*(159-14*i),y+28),(298+d*(159-14*i),189)],12,C if i!=1 else O,3)
        for i in range(5):
            a=298+d*(33+i*16);pipe([(a,-11),(a,170)],10,C,3)
        cable((min(x,x+99*d),17),(max(x,x+99*d),14),41,S[0],3)
    layer('04-governor')
    beam(196,152,397,152,21,S);beam(298,-10,298,177,32,S)
    oval(298,99,78,78,S[0]);oval(298,96,76,76,S[2]);
    for r,k in ((74,4),(71,0),(67,5),(64,3),(60,1),(50,2)):
        ring(298,96,r,C[k],2)
    for i in range(36):
        a=i*pi/18; x=298+round(71*cos(a));y=96+round(71*sin(a));bolt(x,y,C)
    for i in range(12):
        a=(i+.5)*pi/6
        path([t.coord(298,96,a-.08,26),t.coord(298,96,a,59),t.coord(298,96,a+.08,26)],S[4],3)
    gear(298,96,55,24,C,pi/12)
    ring(298,96,50,C[2],2);ring(298,96,39,C[1],2);ring(298,96,38,C[4])
    for i in range(12):
        a=(i+.5)*pi/6;bolt(*t.coord(298,96,a,45),C)
    oval(298,96,23,23,C[0]);ring(298,96,22,C[5],2);ring(298,96,20,C[3],3);ring(298,96,17,S[4]);
    for j,v in ((15,3),(13,5),(10,2),(7,4)):
        pg([(298,96-j),(298+j,96),(298,96+j),(298-j,96)],C[v]);
    path([(293,96),(298,90),(303,96)],C[6]);bolt(298,96,C)
    for d in (-1,1):
        x=298+d*95
        chain(x,-22,181);chain(x+9*d,-8,178)
        gear(x,111,24,14,W);gear(x+18*d,76,13,9,C);gear(x-2*d,47,18,10,C)
        beam(x+3*d,111,x-25*d,144,7,C);bolt(x+3*d,111,C);bolt(x-25*d,144,C)
        beam(x,18,x,72,6,S);gear(x,20,13,10,W);lamp(x+10*d,142)
    layer('05-pressure-house')
    for d in (-1,1):
        x=298+222*d;u=x-38*d
        frame(x+56*d,19)
        for i in range(4):
            y=131+12*i; pipe([(x+82*d,y),(x-19*d,y),(x-38*d,y+19),(x-38*d,192)],8,C,3)
        beam(x,95,x,181,22,S);beam(x,-6,x,77,10,S)
        for y in (28,68,89,138,173):band(x,y,14,True,C)
        oval(x,106,25,25,S[0]);oval(x,105,24,24,C[3]);ring(x,105,23,C[5]);oval(x,105,19,19,S[1]);
        for j in range(13):
            a=pi*(.8+j*.12);line(*t.coord(x,105,a,13),*t.coord(x,105,a,17),C[5 if j<10 else 3]);
        line(x,105,*t.coord(x,105,pi*(1.5+d*.23),15),C[6],2);bolt(x,105,C)
        beam(u-19,92,u+19,92,5);chain(u,94,106);lamp(u,113)
        beam(x-18,155,x+18,155,8,W);gear(x,153,12,10,C)
        beam(298+d*100,133,298+d*165,133,5,W);bolt(298+d*106,133,C);bolt(298+d*161,133,C)
        for j in (0,17,34):
            lamp(298+d*(122+j),143)


def apron(isboss):
    layer('06-copper-lode')
    box(0,176,596,188,S[0]);beam(0,178,596,178,7,S,3)
    for x in range(-10,606,12):
        if isboss or not (270<x<388 or 440<x<530):
            rock(x,ri(182,188),ri(14,24),ri(10,23),S,ri(2,3))
            if ri(0,3)==0:ore(x+7,ri(173,181),1,pick([C,O]))
    for x in range(0,601,6):rock(x,ri(186,189),ri(7,12),ri(4,8),S,ri(2,3))
    for x in (38,101,223,385,492,558):
        ore(x,183,2 if x in (38,558) else 1,pick([C,O]))
    if isboss:
        for x in (213,252,298,342,383):beam(x,157 if x!=298 else 164,x,184,4,S)
        beam(209,161,387,161,4,S);beam(213,174,383,174,4,S)
        for d in (-1,1):
            x=298+63*d; chain(x,158,167);lamp(x,170)
    layer('07-amber-light')
    # A local amber spill per actual lamp, masked into the nearest surfaces.
    for x,y,w,h in lights:
        for yy in range(max(0,y-h),min(y+h,186)):
            for xx in range(max(0,x-w),min(x+w,597)):
                a=hypot((xx-x)/w,(yy-y)/h)
                if a>.95 or abs(yy-y)<4 and abs(xx-x)<4:continue
                strength=round(3*(1-a)**2)
                if strength<1:continue
                dot(xx,yy,(255,156,63,22*strength))
    layer('08-stone-deck')
    deck = ramp('424357 515465 5c5f71 686977 71727c 787981 808188 85878e 8b8e94 989ca0 a9aba9' if isboss else
                '3c4051 54576a 616977 6a7580 747f86 7d878b 848e92 899497 91999a 99a2a0 a4aaa5')
    swap = {ImageColor.getrgb(a)+(255,):ImageColor.getrgb(b)+(255,) for a,b in zip(t.F,deck)}
    for count,col in flagstones.getcolors(4096):
        if col[3] and col not in swap:
            v=max(1,min(10,round((col[0]-96)/11)))
            swap[col]=ImageColor.getrgb(deck[v])+(255,)
    tile=flagstones.load();pix=t.im.load()
    for y in range(187,310):
        for x in range(597):pix[x,y]=swap.get(tile[x,y],tile[x,y])
    for y in (190,300):
        for i in range(0,596,14):
            box(i,y,i+8,y+9,W[1]);line(i+1,y+1,i+7,y+1,W[4]);box(i+1,y+2,i+7,y+7,W[3]);line(i+5,y+2,i+6,y+4,W[2]);
        beam(0,y+2,596,y+2,4,S);beam(0,y+8,596,y+8,4,S)
        for i in range(3,597,28):dot(i,y+2,C[5]);dot(i,y+8,C[5])
    # Shallow weathering on the stone outer edges only. Neither lane gets a painted rail.
    for i in range(72):
        a=ri(30,565);y=ri(202,212) if i%2 else ri(291,299)
        k=ri(3,5);line(a,y,a+ri(2,6),y,deck[k]);line(a+1,y+1,a+3,y+1,deck[k+2]);
    layer('09-flanks')
    for d in (-1,1):
        x=298+d*285
        box(x-13,187,x+13,298,S[0]);
        for y in range(188,296,13):slab(x-12,y,x+12,y+12,3,S)
        beam(x-12*d,188,x-12*d,299,4,S,3)
        for y in (193,237,287):
            beam(x-12,y,x+12,y,6,W,3);bolt(x+7,y,C);bolt(x-7,y,C)
        for y in range(206,286,22):
            line(x-7,y,x+7,y+10,S[2],2);line(x-5,y,x+7,y+8,S[4]);
    layer('10-near-edge')
    box(0,309,596,335,S[0]);beam(0,310,596,310,7,W,3)
    for x in range(-21,610,24):
        slab(x,315,x+23,334,2,S);line(x+1,316,x+7,316,S[4])
    for x in (68,226,373,526):
        beam(x,300,x,342,9,S,3);band(x,306,6,True,C);bolt(x,315,W)
    for x in range(-5,601,12):
        if x<133 or x>438 or 245<x<344:
            rock(x,338,ri(16,29),ri(15,30),S,2)
            if ri(0,3)==0:ore(x,ri(321,331),ri(1,2),pick([C,O]))
    for x in (123,448):pipe([(x-47,342),(x-34,326),(x+14,326),(x+39,351)],10,C if isboss else O,3)
    for x in (5,577):ore(x,317,2,O)


def build(name):
    isboss=name=='boss';t.layers.clear();lights.clear()
    seed=44710+int(isboss);R.seed(seed);t.R.seed(seed)
    shaft(isboss);(boss if isboss else field)();apron(isboss)
    result=Image.new('RGBA',(597,336))
    for k,img in t.layers.items():
        if k!='08-stone-deck' and k!='01-blue-haze':
            assert img.crop((34,212,564,292)).getbbox() is None,k
        result.alpha_composite(img)
    assert result.getchannel('A').getextrema()==(255,255)
    result.resize(t.FULL,Image.Resampling.NEAREST).save(DEST/(name+'.png'))
    # Same native layer writer as our tower. Its output name is fixed; redirect privately.
    t.OUT=HERE
    t.aseprite({k:im.resize(t.FULL,Image.Resampling.NEAREST) for k,im in t.layers.items()})
    (HERE/'battle_tower.aseprite').replace(HERE/(name+'.aseprite'))
    return result


if __name__=='__main__':
    DEST.mkdir(parents=True,exist_ok=True);lights=[]
    preview=Image.new('RGB',(597,678),S[0]);
    for j,key in enumerate(('field','boss')):preview.paste(build(key),(0,342*j))
    preview.save(HERE/'preview.png')
