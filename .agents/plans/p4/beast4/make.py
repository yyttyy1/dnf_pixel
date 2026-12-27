"""The Court, a hand-authored articulated pixel cast. Run: python -B make.py"""
from pathlib import Path
from math import sin, cos, radians
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE/'Resources'/'P4'/'beast4'
OUT.mkdir(exist_ok=True, parents=True)
ROWS = ['idle','move','warning','active','recover','stagger']
# Five ramps: lacquer, lapis cloth, ivory, chased bronze, jade. Carmine for ink & the broken hour.
COLORS = dict(zip('kdhvpbmziwglsacoqtuyejfrn!', (
 '211d36 302749 473c68 624b85 8269a5 334870 4d7194 83adbd c1dfdb fff4d6 '
 'eeb45c ffe094 924e35 61333b c27a38 205069 217b87 4ec9be 8effdf fff9ba '
 '751f49 b6364c ed5944 ff9960 14192b fffff6').split()))
COLORS = {k:'#'+v for k,v in COLORS.items()}

def phase(values): return values[I]
def unit(a): return cos(radians(a)),sin(radians(a))

class Part:
    def __init__(self,x,y,angle=0,s=1,flip=1):
        self.x,self.y=x,y
        self.a,self.sn=unit(angle)
        self.s,self.flip=s,flip
    def pt(self,x,y):
        return round(self.x + self.s*(x*self.a*self.flip - y*self.sn)),round(self.y + self.s*(x*self.sn*self.flip + y*self.a))
    def pts(self,points):
        return [self.pt(x,y) for x,y in zip(points[::2],points[1::2])]
    def line(self,c,*xy,w=1):
        D.line(self.pts(xy),fill=COLORS[c],width=w,joint='curve')
    def p(self,c,*xy,edge=None,w=2):
        pts=self.pts(xy)
        D.polygon(pts,COLORS[c])
        if edge: D.line(pts+[pts[0]],COLORS[edge],width=w,joint='curve')
    def b(self,c,*xy): self.p(c,*xy,edge='k')
    def lens(self,c,x,y,rx,ry,edge=None,steps=36):
        poly=[]
        for n in range(steps):
            u,v=unit(360*n/steps)
            poly.extend((x+u*rx,y+v*ry))
        self.p(c,*poly,edge=edge)
    def star(self,x,y,r,c='!'):
        self.p(c,x-r,y,x-1,y-1,x,y-r-1,x+1,y-1,x+r,y,x+1,y+1,x,y+r+1,x-1,y+1)
    def jewel(self,x,y,r,hot=False):
        self.b('s',x-r-1,y,x,y-r-2,x+r+1,y,x,y+r+2)
        self.p('l',x-r+1,y,x,y-r,x+r-1,y)
        self.p('j' if hot else 't',x-r+2,y,x,y-r+1,x+r-2,y,x,y+r-1)
        self.line('y' if hot else 'u',x-1,y,x,y-r+2,x+1,y)
        if r>5: self.line('!',x-1,y-1,x,y-3)

def start(size):
    global img,D
    img=Image.new('RGBA',size)
    D=ImageDraw.Draw(img)

def ribbon(x,y,length,width,fall,wave,col=('e','j','f'),split=False):
    p=Part(x,y); a,b,c=col
    e=length
    p.b(a,0,0,e*.27,-width+wave,e*.53,-width+fall*.54+wave,e*.79,-width+fall,e,fall-1.7*width,e-5,fall-width*.48,e+2,fall-width*.37,e*.78,fall+2,e*.49,fall*.7+wave,e*.21,wave+2,0,width)
    p.p(b,3,0,e*.27,2-width+wave,e*.53,2-width+fall*.54+wave,e*.79,2-width+fall,e-3,fall-1.7*width+3,e*.69,fall-2,e*.46,fall*.74+wave-3,e*.24,wave-2)
    p.line(c,e*.24,wave-width+3,e*.51,wave-width+fall*.54+3,e*.62,wave-width+fall*.72+3,w=2)
    p.line('g',e*.73,fall-width+2,e*.71,fall-2,w=2)
    if split:
        p.p('f',e+2,fall-3,e+7,fall-9,e+4,fall-3)

def link(x,y,xx,yy,r,base='h',shine='p'):
    p=Part(0,0)
    p.line('k',x,y,xx,yy,w=2*r+3)
    p.line(base,x,y,xx,yy,w=2*r-1)
    p.line(shine,x-1,y-3,xx-1,yy-3,w=2)
    p.lens(base,xx,yy,r,r,'k')

def claw(x,y,a=0,s=1):
    p=Part(x,y,a,s)
    p.b('h',-9,-6,0,-9,8,-6,7,5,1,8,-8,6)
    p.p('m',-7,-5,0,-7,4,-5,2,-1,-7,-1)
    for i in (-7,-3,1):
        p.line('k',i+2,-1,i+2,5)
        p.line('z',i,-2,i,2,w=2)
    p.b('g',-7,-9,0,-11,6,-7,4,-4,0,-6,-5,-4)
    p.line('l',-4,-8,0,-9,3,-7)

def foot(x,y,flip=1,size=1,angle=0):
    p=Part(x,y,angle,size,flip)
    p.b('h',-16,-2,-12,-9,-6,-11,-5,-17,8,-17,10,-5,8,-1,-11,-1)
    p.p('b',-13,-4,-10,-8,-5,-9,2,-5,6,-3)
    p.p('c',-14,-4,-11,-9,-5,-10,0,-6,-6,-6,-9,-3)
    p.line('g',-12,-6,-10,-8,-6,-9,-4,-7,w=2)
    p.p('s',-6,-14,-5,-11,3,-8,9,-12,8,-16,2,-13)
    p.line('l',-5,-14,1,-12,7,-15)

# Moon-mirror: the porcelain cat hides behind the reflective side.
def mirror_disc(x,y,a,scale,glare):
    p=Part(x,y,a,scale)
    p.lens('a',1,0,19,32,'k')
    p.lens('g',-1,0,18,31,'k')
    p.lens('s',-1,0,16,29,'l')
    p.lens('q',-2,0,14,26,'k')
    p.p('o',-15,-1,-13,-13,-7,-21,0,-23,7,-17,10,-9,10,6,5,16,0,21,-8,16,-12,11)
    p.p('b',-13,-5,-8,-19,-4,-22,0,-22,6,-17,9,-10,7,-6,-10,7,-14,6)
    p.p('t',-13,-6,-10,-16,-6,-21,0,-22,3,-20,-4,-14,-8,-6,-8,2,-11,4)
    p.p('t',-8,13,10,-4,10,2,2,13,-6,17)
    p.line('u',-10,-11,-7,-18,-3,-20,w=2)
    p.line('t',-3,22,4,17,9,11)
    p.p('u' if glare else 'i',-12,1,-4,-7,4,-5,9,0,2,6,-5,8)
    p.p('!' if glare else 'q',-8,0,-3,-6,2,0,-4,7)
    p.line('!' if glare else 'n',-4,-4,-4,4,w=2)
    for s in (-1,1):
        p.b('c',-11,s*26,-5,s*28,-2,s*36,5,s*28,11,s*25,6,s*24,-2,s*29)
        p.jewel(-2,s*28,5,True)
        p.jewel(s*16,0,4,True)
    if glare:
        p.star(-3,0,5+I//2)
        p.star(-8,-12,2+I%3)

def mirror():
    start((128,128))
    attack=STATE=='active'; recovering=STATE=='recover'; hurt=STATE=='stagger'; moving=STATE=='move'
    air=phase([0,1,2,1,0,-1,-2,-1]); sway=phase([-2,-2,-1,0,2,2,1,0])
    dx,dy=0,air
    turn=-6; reach=0
    if moving: dy=phase([0,-2,-4,-2,0,-2,-4,-2]); dx=-3;turn=-15
    if STATE=='warning': dx=phase([0,1,3,5,6,7,7,6]);dy=I; turn=3+I;reach=I//2
    if attack: dx=-8+I//2;dy=-4+I;turn=-9;reach=-5
    if recovering or hurt:
        t=phase([1,1,1,1,.9,.7,.36,.1]); turn=-6+89*t; reach=8*t
        dx=(9 if hurt else 1)*t;dy=11*t
    x,y=63+dx,61+dy
    p=Part(x,y)
    # Segmented coil and split silk mantle.
    p.b('b',8,19,24,17,39,7,42,-7+sway,36,-14+sway,32,-10+sway,35,-3+sway,30,2+sway,25,-4+sway,25,-15+sway,32,-22+sway,43,-22+sway,51,-13+sway,50,5,43,20,30,29,14,27)
    p.p('m',18,19,34,12,43,3,44,-9+sway,40,-16+sway,32,-16+sway,27,-6+sway,28,-15+sway,34,-20+sway,42,-20+sway,49,-12+sway,47,7,38,19,26,24)
    p.line('z',30,-16+sway,36,-20+sway,42,-19+sway,46,-14+sway,w=2)
    p.line('s',34,11,40,19,w=5);p.line('g',34,10,41,17,w=2)
    p.jewel(43,13,4)
    step=phase([0,6,9,4,0,-6,-9,-4]) if moving else 0
    for side in (-1,1):
        fx=63+side*(11+step); fy=116-(max(0,side*air)*3 if moving else 0)
        link(x+8*side,y+15,fx,fy-9,5)
        foot(fx,fy,1,.78)
    ribbon(x+13,y+1,33,8,8+air,sway,('e','j','f'))
    p.b('h',-16,-3,13,-6,21,11,26,23,21,24,21,29,13,25,4,34,-6,28,-19,32,-12,20)
    p.p('m',-14,0,11,-1,20,21,10,20,5,27,-6,21,-16,26)
    p.line('z',1,7,6,11,9,21,w=3)
    p.line('g',-10,19,4,26,19,20,w=2)
    p.b('e',-14,-7,16,-9,19,-3,11,5,4,8,-11,2)
    p.p('f',-12,-4,11,-5,16,-7,7,0,1,1)
    # Slanted cat mask, raised ears, split brow, eye sockets.
    h=Part(x-3,y-17,12 if hurt else -5 if moving else 0)
    h.b('h',-23,-21,-9,-13,7,-15,24,-26,21,-7,24,1,18,12,11,16,6,14,0,19,-13,15,-22,7,-21,-9)
    h.p('z',-21,-18,-11,-12,5,-13,21,-22,17,-5,20,4,17,10,14,5,7,8,-3,16,-13,11,-18,4)
    h.p('i',-19,-15,-10,-10,5,-12,17,-18,11,-4,16,2,5,4,2,11,-4,15,-10,11,-16,5)
    h.p('w',-18,-12,-9,-9,0,-11,9,-13,7,-9,-5,-3,-12,-4)
    h.p('e',11,-12,19,-19,16,-9,13,-6);h.p('r',13,-11,17,-15,15,-10)
    h.p('n',-17,-4,-7,1,-12,6,-16,3);h.p('n',-3,1,10,-5,8,2,2,6,-3,5)
    if not (hurt or STATE=='idle' and I==6):
        h.line('q',-15,0,-11,2,w=2); h.line('q',-2,3,5,0,w=3);h.line('u',-2,2,4,0)
    h.p('d',-9,6,-5,6,-7,9);h.jewel(-6,-8,5)
    h.line('s',3,10,11,6,w=2);h.line('s',5,12,11,9)
    h.jewel(17,7,5,True);h.line('g',17,11,18,17);h.jewel(18,18,3)
    # Outer shoulder is rounded like a claw; non-guard states lower the mirror.
    p.b('b',9,-3,17,-6,24,2,21,11,11,14,4,9)
    p.p('m',9,-2,17,-4,21,2,9,5,6,8);p.line('g',10,10,20,7,22,4,w=2)
    mx=x-23+reach;my=y+10+(9 if recovering or hurt else 0)
    link(x+12,y+10,mx+9,my+8,6)
    claw(mx+15,my+7,12,.76)
    mirror_disc(mx,my,turn,.93,STATE=='warning' and I>3 or attack)
    return img

# Copyist: a bird-shaped inkpot. A double brush tip leaves the matching pair of walls.
def brush(x,y,a,bloom):
    p=Part(x,y,a)
    p.b('a',-3,-30,3,-30,3,15,-3,15)
    p.line('g',-1,-27,-1,13,w=2)
    p.b('c',-6,-24,-3,-30,3,-30,6,-24,2,-20,-3,-20)
    p.jewel(0,-29,5)
    p.line('l',-4,-24,3,-24)
    p.b('c',-5,9,5,9,6,18,-6,18)
    p.line('g',-4,11,4,11,w=2);p.line('l',-4,16,4,16)
    p.b('m',-5,18,6,18,8,26,5,36,-5,41,-3,34,-8,28)
    p.p('w',-4,20,2,20,-1,29,-4,31,-6,27)
    p.p('i',2,20,5,20,6,26,0,32,-2,28)
    p.p('f' if bloom else 'e',-5,29,-2,31,6,27,3,35,-4,39,-2,34)
    p.line('l' if bloom else 'j',0,32,3,31,0,35,w=2)
    if bloom: p.star(-3,38,4,'y')

def scroll(x,y,a,flip=1):
    p=Part(x,y,a,1,flip)
    p.b('s',-7,-23,7,-23,7,23,-7,23)
    p.p('i',-5,-21,5,-21,5,18,-5,19)
    p.p('w',-5,-21,-2,-21,-2,18,-5,19)
    for v in (-17,-15,-11,8,10,14):p.line('h',-4,v,1,v)
    p.b('e',-8,-4,7,-4,7,4,-8,4)
    p.line('j',-6,-2,5,-2,w=2)
    p.jewel(-2,0,4,True)
    for side in (-1,1):
        p.lens('c',0,21*side,8,4,'k');p.lens('l',-1,21*side-1,5,1)
        p.lens('d',0,23*side-1,3,1)

def scribe():
    start((128,128))
    warning=STATE=='warning'; attack=STATE=='active'; hurt=STATE=='stagger'
    air=phase([0,2,3,2,0,-2,-3,-2]);sway=phase([0,0,1,2,1,0,-1,-2]);
    dx,dy=0,air
    bx,by,angle=-34,-1,12
    if STATE=='move':dx=-4;dy=air-3;angle=18+air
    if warning:
        dx=phase([1,4,5,5,3,5,5,5]);dy=phase([0,-2,-4,-5,0,-2,-4,-5]);
        angle=phase([18,35,51,70,28,39,51,62]);by=phase([-3,-7,-13,-15,1,-6,-13,-16]);bx=-32+I//2
    if attack: dx=-7+I//3;dy=4;bx=-35;by=-2;angle=-8-I
    if STATE=='recover':
        t=phase([1,.9,.8,.65,.5,.35,.2,.1]);dx=-5*t;dy=5*t; angle=12-29*t;by=1*t
    if hurt: dx=phase([10,10,7,9,6,5,2,0]);dy=dx*.62;angle=12-5*dx;by=dx*.4
    x,y=69+dx,65+dy
    p=Part(x,y)
    # Binder poles, tied papers, feather tails.
    scroll(x+29,y-5,24+sway);scroll(x+21,y-11,8+sway)
    ribbon(x+13,y+10,29,10,24+air,sway,('z','i','w'))
    ribbon(x+11,y+6,31,7,15+air,sway,('e','j','r'))
    for side in (-1,1):
        link(x+6*side,y+16,69+side*8,109,4)
        foot(69+side*9,115,1,.68)
    p.b('d',-16,-8,17,-9,20,13,29,26,18,32,3,30,-3,35,-24,28,-17,16)
    p.p('b',-12,-6,11,-6,17,9,9,29,-2,25,-8,29,-20,25,-13,10)
    p.p('m',-13,-2,-4,0,-10,16,-13,24,-19,23,-12,11)
    p.line('c',-20,25,-4,31,3,27,16,29,24,25,w=3)
    p.line('l',-19,24,-4,30,3,26)
    p.p('i',-11,1,-6,0,0,20,-4,26,-7,22);p.line('w',-10,2,-4,23,w=2)
    p.b('e',-17,5,17,2,18,8,2,12,-17,12)
    p.line('f',-15,7,0,7,14,4,w=2)
    p.jewel(3,9,5,True)
    # Court hat has two ink tabs, a seal, and a torn talisman.
    h=Part(x-3,y-18,-12 if hurt else -6 if warning else 3)
    h.b('h',-19,-13,16,-13,20,-1,15,12,4,20,-9,16,-18,7)
    h.p('n',-18,-8,13,-8,9,6,-5,13,-17,4)
    h.p('i',-17,1,-9,6,-3,5,8,1,15,-2,10,10,5,9,1,17,-6,13,-10,11,-15,10)
    h.p('w',-13,5,-6,7,-2,6,2,4,1,11,-2,9,-6,12)
    h.b('c',-10,0,-4,1,-8,7,-23,9,-16,4)
    h.line('l',-18,7,-10,2,-7,2,w=2)
    if not hurt and not (STATE=='idle' and I==5):
        h.line('r',-15,-3,-12,-1,w=2);h.line('l',-5,-1,3,-4,w=3);h.line('y',-4,-2,0,-3)
    h.b('e',-18,-9,-14,-23,-6,-25,10,-22,14,-11,27,-14,31,-11,28,-7,9,-7)
    h.p('j',-15,-11,-12,-21,-6,-22,8,-20,11,-12)
    h.line('r',-11,-20,-6,-21,2,-20,w=2)
    h.p('a',-6,-23,0,-22,2,-10,-4,-9)
    h.b('c',-25,-11,-2,-15,15,-13,20,-7,6,-5,-9,-5,-24,-7)
    h.line('l',-22,-10,-2,-13,12,-11,w=2)
    h.jewel(-7,-11,6,True)
    h.b('i',9,-7,16,-8,18,10,14,16,9,10)
    h.p('w',10,-5,14,-6,15,12,11,9)
    h.line('j',11,-2,14,-2,13,4,11,3,w=2);h.line('j',11,7,15,7)
    # Left sleeve pushes the pointed pen; free sleeve carries another scroll.
    link(x-12,y+3,x+bx,y+by,7,'b','m')
    p.b('b',5,3,18,-3,25,4,21,16,10,24,2,20)
    p.p('m',9,4,17,0,22,4,17,13,9,16)
    p.line('z',13,4,18,3,20,6,w=2)
    p.line('c',6,18,13,19,21,11,w=3);p.line('g',7,17,13,18,20,11)
    scroll(x+8,y+14,-69+sway);claw(x+10,y+16,25,.72)
    brush(x+bx,y+by,angle,attack or warning and I>=5)
    claw(x+bx+4,y+by,16,.8)
    return img
# Chronarch: gold beaked mantle, segmented copper clock and a two-pronged minute hand.
def sundial(x,y,angle,p2,open_core,charge):
    # Full exposed inner ring; paired notches indicate direction of rotation.
    p=Part(x,y,angle)
    def wedge(a,r1,r2,half,offset=0):
        values=[]
        for r,j in [(r1,-half),(r2-3,-half),(r2,-half+4),(r2,half-4),(r2-3,half),(r1,half)]:
            u,v=unit(a+j+offset);values.extend([u*r,v*r])
        return values
    for n in range(12):
        a=n*30
        hot=charge>0 and n<charge
        r=57+(8+(n%3)*2 if p2 else 0)+(5 if open_core else 0)
        hw=11 if p2 else 14.75
        p.p('a',*wedge(a,r-13,r,hw),edge='k')
        p.p('s' if p2 else 'm',*wedge(a,r-11,r-3,hw-.9))
        p.p('g' if p2 else 'c',*wedge(a,r-5,r-1,hw-1.4))
        p.p('r' if p2 else 'l',*wedge(a,r-4,r-1,hw-3,-1))
        p.p('f' if p2 else 'z',*wedge(a,r-11,r-9,hw-1))
        u,v=unit(a)
        p.line('k',(r-13)*u,(r-13)*v,(r-5)*u,(r-5)*v,w=4)
        p.line('u' if open_core else 'y' if hot else 'r' if p2 else 'g',(r-13)*u,(r-13)*v,(r-5)*u,(r-5)*v,w=2)
        if n%3==0:
            p.jewel((r-4)*u,(r-4)*v,7,p2)
            if p2:
                p.p('e',(r+4)*u,(r+4)*v,(r+9)*u-4*v,(r+9)*v+4*u,(r+17)*u,(r+17)*v,(r+9)*u+4*v,(r+9)*v-4*u,edge='k')
                p.line('r',(r+6)*u,(r+6)*v,(r+14)*u,(r+14)*v,w=2)
        elif p2:
            p.line('r',(r+2)*u,(r+2)*v,(r+5)*u,(r+5)*v,w=2)
    # Pinion hands swivel with body; there is no independent timer to desync.
    for a,span in [(22,40),(-52,36)]:
        u,v=unit(a)
        p.line('k',0,0,u*span,v*span,w=6)
        p.line('g',0,0,u*span,v*span,w=2)
        p.jewel(u*span,v*span,4,p2)

def mantle(x,y,r,p2,wide):
    p=Part(x,y,r)
    p.b('d',-6,-9,22,-12,51,2,74,17,89,17,82,28,78,30,83,35,67,40,62,47,48,41,38,60,14,49,-11,35)
    p.p('e' if p2 else 'b',7,-6,22,-9,51,5,75,22,85,20,74,29,77,34,63,35,55,40,49,34,30,52,8,35)
    p.p('j' if p2 else 'm',20,-6,47,6,70,21,56,17,37,12)
    p.p('a' if p2 else 'h',27,7,41,15,54,27,50,25,29,13,49,32,33,31)
    p.line('s',35,53,44,38,60,45,65,37,78,34,75,31,85,23,w=4)
    p.line('g',34,53,44,37,59,43,64,36,77,33,74,30,85,22,w=2)
    for i in range(3):
        q=Part(x+27+6*i,y+2-i*7,r-12*i+wide)
        q.b('a',-3,0,9,-8,27,-8,48,-18,42,-2,19,6,3,6)
        q.p('g' if p2 else 'z',0,0,13,-7,26,-6,45,-15,32,-3,12,2)
        q.p('y' if p2 else 'w',3,-1,13,-6,26,-5,41,-12,32,-6,21,-3)
        q.line('c',9,4,24,1,39,-4,w=2)
    p.jewel(37,20,7,p2)

def mask(x,y,angle,p2,hurt,shine):
    p=Part(x,y,angle)
    # Rear plumage, crested crown and bone cheek plate.
    p.b('d',-25,-10,-21,-23,-7,-29,16,-25,29,-15,30,1,39,13,30,12,36,20,25,17,26,24,14,19,10,31,-8,28,-21,15)
    p.p('m',15,-18,24,-11,25,-2,34,10,26,8,31,15,21,11,21,18,12,14,10,22,-1,14)
    p.line('z',26,4,31,9,27,7);p.line('p',17,9,27,15,w=2)
    p.p('b',-23,-9,-19,-21,-7,-26,13,-23,19,-15,16,1,11,13,-11,21,-19,10)
    p.p('m',-21,-10,-19,-21,-6,-25,7,-22,0,-17,-14,-12)
    p.p('z',-17,-17,-11,-22,-3,-24,0,-22,-7,-19)
    # Split the crest into antlers on the broken hour.
    for f in (-1,1):
        t=Part(*p.pt(3+f*9,-17),(-28 if p2 else 4)*f+angle,1 if f==1 else .82,f)
        t.b('a',-7,6,0,-5,15,-7,33,-19,30,-8,25,-1,30,1,13,7,6,12)
        t.p('c',-3,5,0,-2,15,-4,30,-15,26,-6,14,2,8,6)
        t.p('l',-2,4,1,-3,15,-6,30,-16,23,-8,11,-2)
        if p2:
            t.b('j',11,-5,17,-20,23,-26,21,-12,18,-7)
            t.line('r',14,-8,18,-19,22,-23,w=2)
    p.b('s',-24,-12,-11,-21,6,-17,21,-14,13,-6,-4,-9,-17,-5)
    p.p('g',-23,-13,-11,-18,8,-16,18,-14,12,-11,-8,-14,-19,-9)
    p.line('l',-21,-13,-11,-18,7,-16,w=2)
    p.jewel(-12,-15,7,p2)
    # Black visor and thin fire of the eye.
    p.b('n',-25,-8,-10,-7,9,-10,2,5,-7,13,-22,8)
    p.p('i',-26,-8,-12,-6,-15,0,-24,-2)
    p.p('w',-8,-6,14,-10,10,0,3,7,2,3,-5,6,1,-1)
    p.p('z',10,-5,12,3,6,10,3,5)
    if not hurt:
        p.line('f' if p2 else 't',-10,0,-4,-1,3,-4,w=4)
        p.line('y' if shine else 'r' if p2 else 'u',-9,0,-5,-1,-1,-2,w=2)
        if shine:p.star(-7,0,4)
    p.b('s',-25,-4,-15,-5,-10,4,-18,13,-33,19,-30,7)
    p.p('g',-24,-2,-17,-3,-13,3,-24,7,-31,16,-28,6)
    p.line('l',-30,12,-24,0,-18,-2,w=2)
    p.p('i',-9,7,-2,7,12,2,8,17,1,22,0,17,-7,21,-5,14,-14,17)
    p.p('w',-9,9,-3,8,7,5,1,12,-5,16,-4,11,-11,15)
    p.b('s',11,-12,23,-17,29,-14,26,-2,14,7,7,4)
    p.p('l',12,-10,25,-15,20,-9,11,1)
    p.jewel(17,-4,7,p2)
    p.line('g',18,3,19,11,17,14,w=2);p.jewel(17,15,4,p2)
    if p2:
        p.line('e',-6,8,-1,11,0,8,4,9,8,4,w=3)
        p.line('r',-6,8,-1,11,0,8,4,9,8,4)

def shoulder(x,y,angle,p2,side=1):
    p=Part(x,y,angle,1 if side==1 else .83,side)
    p.b('a',-20,2,-16,-13,-5,-19,9,-18,22,-11,29,3,17,8,7,20,-8,14)
    p.p('b',-17,1,-13,-11,-5,-16,8,-15,20,-9,24,2,12,6,6,16,-8,11)
    p.p('z',-17,0,-12,-11,-4,-15,6,-14,19,-8,13,-2,-5,-3,-7,10)
    p.p('w',-13,-4,-11,-10,-4,-14,5,-13,-2,-10,-8,-5)
    p.line('s',-18,0,-8,11,6,17,14,6,26,2,w=4)
    p.line('g',-18,0,-8,10,6,16,14,5,26,1,w=2)
    p.b('c',-5,-5,3,-10,16,-7,29,-12,25,-5,15,1,4,8)
    p.line('l',-2,-5,4,-8,16,-5,26,-10,w=2)
    p.jewel(3,-1,7,p2)

def blade(x,y,a,p2,flash):
    p=Part(x,y,a)
    p.b('s',-70,0,-45,-11,-26,-10,-20,-6,-12,-8,-11,7,-20,6,-26,10,-45,11)
    p.p('z',-67,0,-44,-9,-26,-8,-21,-4,-17,-5,-18,3,-29,7,-44,8)
    p.p('w',-66,0,-45,-8,-29,-7,-38,-4,-49,-4)
    p.p('h',-55,0,-44,-5,-33,-4,-24,0,-34,4,-45,4)
    p.line('y' if flash else 'r' if p2 else 't',-51,0,-35,0,-29,-2,w=2)
    p.line('g',-62,2,-45,9,-29,8,w=2)
    p.b('d',-19,-3,18,-3,19,3,-18,3)
    p.line('g',-17,-2,18,-2,w=2)
    p.jewel(18,0,5,p2)
    for s in (-1,1):
        p.b('s',-18,0,-23,11*s,-30,21*s,-20,19*s,-12,8*s,-11,0)
        p.line('l',-17,5*s,-23,14*s,-27,18*s,w=2)
    p.jewel(-16,0,8,p2)
    if flash:
        p.star(-43,0,7);p.star(-61,0,4,'l')

def sand(x,y,a,p2,charge):
    p=Part(x,y,a)
    for s in (-1,1):
        p.b('q',-13,s*18,13,s*18,11,s*10,2,s,-3,s,-11,s*10)
        p.p('i',-10,s*16,10,s*16,9,s*11,0,s*2,-8,s*9)
        p.p('r' if p2 else 't',-8,s*13,8,s*13,0,s*2)
        p.line('w',-8,15*s,-8,11*s,-3,6*s,w=2)
        p.b('s',-16,14*s,16,14*s,19,19*s,13,21*s,-14,21*s,-19,18*s)
        p.line('l',-15,s*16,15,s*16,w=2);p.jewel(0,17*s,4,p2)
        p.line('k',s*15,-14,s*14,14,w=5);p.line('g',s*15,-14,s*14,14,w=2)
    p.jewel(0,0,5,p2)
    if charge:p.star(0,0,9)

def seal_key(x,y,a,p2,charge):
    p=Part(x,y,a)
    p.b('s',-6,-27,0,-36,6,-27,6,21,0,34,-6,21)
    p.p('h',-4,-26,0,-32,4,-26,4,19,0,28,-4,19)
    p.line('u' if charge else 'f' if p2 else 'z',0,-24,0,20,w=2)
    for n in (-22,-15,-8,6,13):p.line('l',-4,n,2,n,w=2)
    p.jewel(0,-26,6,p2)
    if charge:p.star(0,-26,6)
def keeper(skill,p2):
    start((256,224))
    idle=STATE=='idle';moving=STATE=='move';warning=STATE=='warning';attack=STATE=='active';hurt=STATE=='stagger';recover=STATE=='recover'
    exposed=recover and skill==('arc' if p2 else 'seal')
    air=phase([0,2,3,2,0,-2,-3,-2]); sway=phase([-2,-2,-1,0,2,2,1,0])
    dx=dy=0
    # Coordinate of the outstretched hand, and the orientation of the active tool.
    ax,ay,ang=-34,21,-26
    bx,by=24,25
    face=0;wide=0;ring=air
    if idle:dy=air;ang+=sway
    if moving:dy=phase([1,-2,-4,-2,1,-2,-4,-2]);dx=-5;face=-4;ang=-14+air;wide=-7;ring=4*I
    if warning:
        ring=(I+1)*5;wide=-I
        if skill=='arc':
            dx=phase([2,4,5,8,10,10,11,10]);dy=phase([1,4,5,5,2,0,-2,-3]);face=I
            ax=phase([-39,-41,-43,-46,-49,-53,-57,-59]);ay=phase([14,7,-6,-13,-20,-27,-31,-33]); ang=phase([-14,2,19,34,50,64,77,87])
        elif skill=='drain':
            dx=3;dy=-I;face=6
            ax=-48-3*I;ay=-3-6*I;ang=phase([0,21,44,69,112,143,172,180]);bx=6-I*2;by=18-I*3
        else:
            dy=I;face=-I;dx=2
            ax=-46-I*3;ay=-1-I*3;ang=phase([-24,-20,-18,-12,-8,-4,0,0]);bx=37+I*5;by=0-2*I
    if attack:
        ring=44+I*2;wide=1;face=-9
        if skill=='arc':
            dx=-11+I//2;dy=4+I;ax=-40+I//2;ay=-2+3*I;ang=phase([8,1,-7,-13,-18,-21,-23,-24]);bx=36;by=8
        elif skill=='drain':
            dx=-8+I//2;dy=3;ax=-48;ay=-7+I;ang=180;bx=-12;by=4
        else:
            dx=-7;dy=8;ax=-44+I;ay=19+I;ang=0;bx=-8-I;by=18+I
    if recover:
        t=phase([1,.96,.87,.7,.52,.31,.13,0]);ring=50*t
        dx=-7*t;dy=(19 if exposed else 8)*t;face=(-14 if exposed else -7)*t
        if skill=='arc': ax=-34-t*3;ang=-26+t*5
        if skill=='drain':ax=-34-t*14;ay=21-20*t;ang=180 if I<5 else -26
        if skill=='seal':ax=-34-t*4;ay=21-7*t;ang=0 if I<5 else -26;bx=24-36*t;by=25-9*t
        if exposed:
            ax=-34-t*14;ay=21-t*8;bx=24+t*18;by=25-10*t;wide=13*t
    if hurt:
        t=phase([1,1,.8,.9,.67,.5,.3,.1]);dx=14*t;dy=7*t;face=18*t;ang=-18*t-26;bx=24+11*t;by=25-18*t;wide=6*t;ring=-16*t
    if p2: ring=-ring
    x,y=131+dx,128+dy
    p=Part(x,y)
    sundial(x+11,y-27,ring,p2,exposed,(I*2 if warning else 12 if attack else 0))
    ribbon(x+6,y-14,77,17,31+2*air,sway*2,('a','e','f') if p2 else ('d','v','p'),p2)
    ribbon(x+16,y-21,73,13,15+air,sway*2,('e','j','f'),p2)
    mantle(x,y+1,3+sway+wide*.32,p2,wide)
    step=phase([0,11,17,9,0,-11,-17,-9]) if moving else 0
    for s in (-1,1):
        fx=131+s*(22+step);fy=212-(max(0,s*air)*4 if moving else 0)
        link(x+s*10,y+19,fx,fy-15,10)
        q=Part(fx,fy-27,-8*s,1,s)
        q.b('m',-11,-13,6,-11,14,-15,11,-3,7,10,-9,9)
        q.p('z',-9,-11,5,-9,11,-12,6,-3,-6,2)
        q.line('l',-8,-9,4,-6,10,-10,w=2)
        foot(fx,fy if s==-1 else fy-1,1 if s==-1 else -1,1.3)
    # Torso and hanging talismans leave the world-space lock marker readable.
    p.b('d',-28,-10,4,-24,32,-10,23,12,34,39,25,49,14,42,0,56,-16,44,-31,48,-37,38,-23,12)
    p.p('b',-24,-10,0,-19,28,-10,19,8,29,36,25,44,14,37,0,49,-17,38,-28,42,-32,36,-19,9)
    p.p('m',-19,11,-8,14,-19,33,-31,39,-26,29)
    p.p('m',10,11,18,13,27,37,19,34,10,26)
    p.line('s',-33,40,-28,45,-15,40,-1,52,14,39,25,46,32,39,w=5)
    p.line('g',-33,39,-28,44,-15,39,-1,51,14,38,25,45,32,38,w=2)
    p.b('e',-24,4,6,9,23,2,23,13,2,20,-22,15)
    p.line('f',-22,8,4,13,21,6,w=3)
    p.b('s',-14,15,11,16,15,37,0,55,-13,38)
    p.p('d',-10,18,8,18,12,36,1,49,-9,36)
    p.line('g',-7,22,-3,26,-5,34,0,39,6,33,4,27,8,22,w=2)
    if exposed:
        p.lens('q',0,5,15,15,'k');p.jewel(0,5,13);p.star(0,5,8+air,'u')
    else:p.jewel(-3,12,7,p2)
    # Far arm, weapon, near bracer. The minute hand pivots about the wrist.
    link(x-20,y-5,x+ax,y+ay,10,'h','m')
    shoulder(x-19,y-9,8+face,p2,-1)
    held=skill if (warning or attack or recover and I<5) else 'arc'
    flash=attack or warning and I>=6
    if held=='arc':blade(x+ax,y+ay,ang,p2,flash)
    if held=='drain':sand(x+ax-5,y+ay-19,ang,p2,flash)
    if held=='seal':seal_key(x+ax,y+ay,ang,p2,flash)
    claw(x+ax,y+ay,ang*.23 if held=='arc' else 0,1.24)
    # Beaded red collar below the bird mask.
    p.b('e',-28,-20,-8,-13,13,-16,27,-23,16,-5,-4,2,-24,-9)
    p.line('j',-23,-15,-6,-8,10,-11,21,-17,w=5)
    p.line('r',-21,-16,-6,-10,9,-13,w=2)
    mask(x-7,y-34,face,p2,hurt or exposed and I<6,flash)
    link(x+17,y-6,x+bx,y+by,11,'b','z')
    shoulder(x+21,y-8,-10+face*.4,p2)
    if held=='seal':seal_key(x+bx,y+by,-ang,p2,flash)
    claw(x+bx,y+by,-17,1.28)
    if p2:
        p.line('e',16,-9,11,-3,19,4,15,8,w=3)
        p.line('r',16,-9,11,-3,19,4,15,8)
    return img


def frames(name):
    global I,STATE
    for STATE in ROWS:
        for I in range(8):
            if name=='court_mirror':yield mirror()
            elif name=='court_scribe':yield scribe()
            else:yield keeper('drain' if 'drain' in name else 'seal' if 'seal' in name else 'arc','_p2' in name)

NAMES=['court_mirror','court_scribe']+['court_keeper'+phase+skill for phase in ('','_p2') for skill in ('','_drain','_seal')]

def build():
    sheets={}
    for name in NAMES:
        tiles=list(frames(name));w,h=tiles[0].size
        sheet=Image.new('RGBA',(8*w,6*h))
        for i,tile in enumerate(tiles):
            sheet.paste(tile,((i%8)*w,(i//8)*h))
        sheet.save(OUT/(name+'.png'))
        sheets[name]=tiles
    return sheets


def previews(sheets):
    color='#c6bca8';dark='#313552'
    # Read vertically as wind-up / contact / counter window; chronarch in cast order.
    board=Image.new('RGB',(1280,6*224+256),color)
    draw=ImageDraw.Draw(board)
    for i,name in enumerate([NAMES[j] for j in [2,3,4,7,6,5]]):
        for col,n in enumerate([0,19,23,24,33]):
            p=sheets[name][n];x,y=col*256,256+224*i
            if col==2:draw.rectangle([x,y,x+255,y+223],dark)
            if i==3:draw.line([x,y,x+255,y],dark,3)
            board.paste(p,(x,y),p)
    for z,name in enumerate(NAMES[:2]):
        for col,n in enumerate([0,11,17,21,23,24,29,34,43,46]):
            p=sheets[name][n];board.paste(p,(col*128,128*z),p)
    board.save(HERE/'poses.png')
    # GIF is a review surface; all active windows are 75 ms; 10 ms review grid.
    def track(indices,times,base=0):
        result=[];prev=base
        for row,dt in times:
            for n in range(8):
                end=base+round((n+1)*dt/8)
                result.append((prev,end,indices[row*8+n]));prev=end
            base+=dt
        return result
    tracks=[]
    for i,duration in enumerate([830,1200]):
        tracks.append(track(sheets[NAMES[i]],[(0,850),(1,640),(2,duration),(3,75),(4,960 if i==0 else 1150),(5,600)]))
    for seq in ([2,3,4],[7,6,5]):
        lane=[]
        for n,j in enumerate(seq):
            lane+=track(sheets[NAMES[j]],[(0,600 if n==0 else 0),(2,1350 if n==1 else 1050),(3,75),(4,[720,960,1920][n])],lane[-1][1] if lane else 0)
        tracks.append(lane)
    events=set([0])
    for lane in tracks:
        m=lane[-1][1]
        for off in range(0,tracks[-1][-1][1],m):
            events.update(round((t+off)/10)*10 for t,_,_ in lane if t+off<tracks[-1][-1][1])
    times=sorted(events)+[round(tracks[-1][-1][1]/10)*10]
    atlas=[];deltas=[]
    for a,b in zip(times,times[1:]):
        frame=Image.new('RGB',(768,224),color)
        for k,lane in enumerate(tracks):
            dt=(a+5)%lane[-1][1]
            p=next(p for start,end,p in lane if start<=dt<end)
            frame.paste(p,([0,128,256,512][k],212-(p.height-12)),p)
        atlas.append(frame);deltas.append(b-a)
    atlas[0].save(HERE/'cast.gif',save_all=True,append_images=atlas[1:],duration=deltas,loop=0,optimize=True,disposal=1)

if __name__=='__main__':
    previews(build())
