"""Echo Mine • original 32 PPU pixel characters. Run with Python + Pillow.

Each costume is drawn at native resolution. Local part coordinates are relative
to the feet; angular poses articulated before rasterization, no scaled bitmaps.
"""
from pathlib import Path
from math import sin, cos, radians, pi, atan2, degrees, dist
from PIL import ImageDraw

ROOT = Path(__file__).resolve().parent
RES = ROOT/'Resources/P4/beast2'
ROWS = ('idle', 'move', 'warning', 'active', 'recover', 'stagger')
PAL = {}
for keys, seq in [
    ('#kv', '211e30 372335 482739'),
    ('abcdefgh', '5e3040 853e38 b25738 d87539 eb9d49 f7bc5f ffdb86 fff2c8'),
    ('0123456', '1c2638 29354b 37475d 4b6072 698494 94b8be d2e2d6'),
    ('LMNOPQ', '173545 1e4a50 2e6465 44817a 73ab93 b5d2a6'),
    ('jrstuw', '4c223b 792537 ae3437 e04b31 ff8432 ffffdd'),
    ('xXZY', '116372 21aba1 5bf4d1 caffdc'),
    ('ABCD', '463454 634975 967194 d7a4a4')]:
    PAL.update({k:'#'+hexstr for k,hexstr in zip(keys,seq.split(),strict=True)})


class Brush:
    def __init__(self,img,x,y,rot=0):
        self.img=img
        self.d=ImageDraw.Draw(img)
        self.x,self.y=x,y
        self.c,self.s=cos(radians(rot)),sin(radians(rot))
    def pt(self,x,y):
        return round(self.x+x*self.c-y*self.s),round(self.y+x*self.s+y*self.c)
    def at(self,x,y,r=0):
        return Brush(self.img,*self.pt(x,y),degrees(atan2(self.s,self.c))+r)
    def __call__(self,color,*xy):
        pts=[self.pt(x,y) for x,y in zip(xy[::2],xy[1::2],strict=True)]
        if color.startswith('/'):
            self.d.line(pts,PAL[color[1]],int(color[2:] or '1'))
        elif len(pts)==1:
            self.d.point(pts[0],PAL[color])
        else:
            self.d.polygon(pts,fill=PAL[color[0]],outline=PAL[color[-1]])
    def ring(self,color,x,y,r,ry=None):
        x,y=self.pt(x,y)
        ry=ry or r
        self.d.ellipse((x-r,y-ry,x+r,y+ry),fill=PAL[color[0]],outline=PAL[color[-1]])
    def bolt(self,x,y,iron=False):
        self.ring('2#' if iron else 'bk',x,y,2)
        self('/5' if iron else '/f',x-1,y,x-1,y-1,x,y-1)
        self('6' if iron else 'h',x-1,y-1)
    def shaft(self,a,b,width,metal='124'):
        # Native pixel piston with a thin rim at its lit edge.
        x,y=a
        t=self.at(x,y,degrees(atan2(b[1]-y,b[0]-x)))
        n=round(dist(a,b))
        t(metal[0]+'#',0,-width,n,-width,n,width,0,width)
        t(metal[1],1,-width+1,n-1,-width+1,n-1,0,1,0)
        t('/'+metal[2],2,1-width,n-2,1-width)


def heat(p, x, y, frame, length, cold=False):
    """Gas jet that stays connected to the valve. No detached range cues."""
    u=[0,1,3,2,1,-1,-2,-1][frame]
    a,b,c=('X','Z','Y') if cold else ('t','u','g')
    p(a,x-4,y,x-6,y-length//2,x-3,y-length//3,x-3+u,y-length,
      x+1,y-length//2,x+4-u,y-length*2//3,x+3,y)
    p(b,x-3,y,x-2+u,y-length*2//3,x+1,y-length//3,x+3,y-length//2,x+2,y)
    p(c,x-2,y,x,y-length//3,x+1,y)


def wheel(p,x,y,r,i):
    q=p.at(x,y)
    q.ring('1#',0,0,r)
    q.ring('32',0,0,r-1)
    q.ring('k0',0,0,r-3)
    for j in range(5):
        ray=q.at(0,0,j*72-i*18)
        ray('/b2',1,0,r-4,0)
        ray('/d',2,-1,r-4,-1)
    q.ring('dk',0,0,3)
    q.bolt(0,0,True)
    q('/5',-r+2,-3,-r+4,-6)
    q('/6',-r+3,-5,-r+4,-6)


def cart(p,row,i):
    # A short, ram-horned ore locomotive. Lower the plough to reveal the lens.
    x,y=0,[0,0,-1,-1,-2,-2,-1,0][i]
    visor=0
    angle=0
    if row=='move':
        y=[0,0,1,0,-1,0,1,0][i]
    if row=='warning':
        x=[0,1,2,4,5,6,6,6][i]
        y=[0,0,1,1,2,2,3,3][i]
        angle=[0,-2,-4,-6,-7,-8,-9,-10][i]
    if row=='active':
        x=-4
        y=[1,0,1,1,2,1,1,0][i]
        angle=-11
    if row=='recover':
        x=[-4,-3,-1,1,2,2,0,0][i]
        y=[2,3,2,2,1,1,1,0][i]
        visor=[16,19,18,17,17,17,15,11][i]
        angle=4
    if row=='stagger':
        x=[3,7,8,6,5,4,3,2][i]
        y=[0,-2,0,2,3,2,1,1][i]
        visor=[13,15,18,19,18,18,17,15][i]
        angle=[8,13,15,12,8,4,3,3][i]
    t=p.at(x,-31+y,angle)
    rage=row in ('warning','active')
    vent=t.at(17,-18,16)
    if rage:
        heat(vent,0,-7,i,9+[2,4,3,1,4,2,6,7][i])
    vent('2#',-4,7,-5,-6,5,-6,5,8)
    vent('c#',-6,-8,6,-8,6,-4,-6,-4)
    vent('/g',-5,-7,2,-7)
    vent('/4',-3,-3,-3,1)
    t('1#',-24,-10,-16,-21,-6,-26,7,-26,16,-20,24,-14,29,-2,27,13,-20,14)
    t('b#',-18,-15,-12,-24,-6,-28,5,-28,16,-20,20,-14,24,-9,-21,-9)
    t('e',-17,-16,-12,-23,-6,-27,1,-27,9,-22,11,-17)
    t('f',-16,-17,-10,-23,-2,-25,0,-23,-12,-17)
    t('/h',-11,-23,-5,-26,-2,-26)
    t('/a',3,-26,8,-23,13,-16)
    t('c#',-23,-14,-20,-18,9,-19,18,-15,12,-12,-24,-9)
    t('/g',-20,-17,7,-18,10,-17)
    t('0#',-20,-10,0,-13,11,-11,8,1,-20,6)
    # Twin rail slit and front glass.
    t('r' if rage else 'x',-19,-7,1,-10,5,-9,0,-4,-18,1)
    if row!='stagger' or i>=6:
        t('/u3' if rage else '/Z3',-17,-4,-4,-6,2,-8)
        t('/w',-14,-4,-9,-5)
    else:
        t('/f',-14,-7,-10,-5,-14,-2)
    t('N#',-19,2,3,-4,9,-9,25,-8,30,-1,30,10,24,14,-22,12)
    t('O',-16,4,4,-3,9,-7,19,-7,13,4,0,9,-16,10)
    t('L',2,10,17,4,26,-4,29,0,29,9,24,12)
    t('/P',-15,3,3,-3,7,-7)
    t('/M',-16,7,-3,4,3,0,7,4,14,3)
    t('/P',2,1,5,4)
    t.bolt(-7,7)
    t.bolt(10,7,True)
    t('a#',12,-10,24,-10,29,-5,23,-1,14,-3)
    t('/d',14,-9,23,-9,26,-6)
    for j in range(3):
        t('/02',17+4*j,3,15+4*j,8)
        t('/u' if rage else '/3',18+4*j,4,17+4*j,7)
    # Curled bronze horn, a hand cut silhouette.
    t('c#',7,0,2,-5,3,-13,9,-19,17,-19,23,-15,28,-17,34,-24,34,-16,30,-9,23,-6,16,-7,14,-4)
    t('e',6,-10,9,-17,16,-18,23,-13,29,-15,33,-21,31,-14,25,-10,16,-13,11,-11)
    t('/h',8,-15,11,-17,15,-17)
    t('/g',27,-14,31,-17,33,-20)
    t.ring('b#',9,-7,7)
    t.ring('d#',9,-7,5)
    t('/f',5,-8,7,-11,10,-11)
    t.bolt(9,-7,True)
    p('2#',-25,-21,27,-21,32,-17,30,-11,-26,-11)
    p('/4',-21,-19,25,-19,30,-16)
    p('c#',-26,-17,31,-17,31,-13,-26,-13)
    p('/e',-20,-16,25,-16)
    speed=i if row in ('move','active') else 0
    wheel(p,-14,-10,9,speed)
    wheel(p,16,-10,9,speed)
    crank=p.at(0,-10)
    u=round(3*cos(-speed*pi/4))
    v=round(3*sin(-speed*pi/4))
    crank.shaft((-14+u,v),(16+u,v),2)
    for h in (-14,16):crank.bolt(h+u,v)
    # The folded plough is the inverse silhouette of the locked plough.
    open_plough=visor>0
    sy=-27+visor//2
    plate=p.at(-24+(x//2),sy,(19 if open_plough else -8 if rage else 0))
    top=-21+visor
    bottom=16-visor//2
    plate('a#',-6,top-1,8,top-4,12,top+1,10,bottom-2,7,bottom+3,-6,bottom+1,-10,bottom-4,-8,top+3)
    plate('d#',-8,top,3,top-4,6,top,4,bottom,-7,bottom+2,-12,bottom-3,-10,top+4)
    plate('e',-9,top+4,-7,top+1,2,top-3,4,top+1,-7,top+7,-10,bottom-2)
    plate('/h',-7,top+1,2,top-3)
    if not open_plough:
        plate('1#',-7,top+6,3,top+1,1,bottom-4,-9,bottom-1)
        for j in range(3):
            y=top+10+j*7
            plate('f' if rage else 'd',-6,y,2,y-5,2,y-1,-6,y+4)
            plate('/h' if rage else '/f',-5,y,0,y-3)
        plate.bolt(8,-11)
        plate.bolt(7,9)
        plate('/f',-10,top+6,-11,bottom-4)
    else:
        plate('/b2',-6,top+5,4,top+1)
        plate.bolt(8,top+2)
        plate('/5',-9,bottom-2,-1,bottom-4)
    if rage:
        for j in (0,1,2):
            sx=29+(i*5+j*4)%15
            sy=-3-(i+j*3)%8
            p('/g',sx,sy,sx+2+j,sy-j)


def boot(p):
    p('a#',-9,-2,-9,-6,-6,-10,-2,-10,1,-14,5,-12,7,-6,7,-1,4,0,-7,0)
    p('b',-8,-5,-5,-9,-2,-9,1,-6,1,-3,-8,-3)
    p('d',-8,-6,-6,-9,-2,-9,0,-7,-5,-7)
    p('/g',-6,-8,-4,-8)
    p('/0',-7,-2,6,-2)
    p('/4',-5,-1,0,-1)
    p.bolt(3,-7)


def slinger(p,row,i):
    # Retired surveyor: a forked geode crest and the open arc of a winch.
    x=0
    y=[0,-1,-2,-2,-1,0,0,0][i]
    lean=[0,-2,-3,-2,0,1,2,1][i]
    theta=21+lean
    wave=[0,-2,-3,-2,0,2,3,2][i]
    if row=='move':
        y=abs(wave)//2
    if row=='warning':
        x=[1,2,4,5,4,3,2,1][i]
        y=[1,3,5,6,4,2,1,0][i]
        lean=[3,6,9,10,8,7,5,3][i]
        theta=[21,25,32,42,56,68,78,95][i]
    if row=='active':
        x=-5
        lean=[-10,-12,-13,-14,-14,-14,-13,-12][i]
        y=[-3,-2,-1,0,1,3,4,4][i]
        theta=[106,115,127,138,142,140,138,137][i]
    if row=='recover':
        x=[-5,-4,-3,-2,-1,0,0,0][i]
        lean=[-12,-11,-9,-7,-3,0,3,1][i]
        y=[5,5,4,3,2,0,-1,0][i]
        theta=[137,131,120,103,82,58,31,21][i]
    if row=='stagger':
        x=[3,5,6,4,3,2,1,0][i]
        y=[1,-1,0,4,6,5,4,3][i]
        lean=[12,19,21,17,14,11,7,4][i]
        theta=[8,-1,-6,-4,0,3,7,14][i]
    for side in (-1,1):
        shift=wave*side if row=='move' else 0
        foot=9*side+shift
        p.shaft((x+side*5,-21+y),(foot,-8),4,'123')
        boot(p.at(foot,-1-(side==-1)*2-(i//4==int(side==1))*bool(shift)*3))
    q=p.at(x,-27+y,lean)
    q('2#',-12,-6,-5,-14,11,-14,15,-8,13,2,8,11,-6,10,-14,4)
    q('c#',-13,0,13,0,11,7,-4,9,-12,6)
    q('/e',-10,2,8,2)
    q.bolt(-5,4)
    # Hand-drawn leather hopper with a chain and pale quartz.
    q('a#',7,-7,28,-14,26,3,18,10,10,8)
    for n in range(3):
        a=q.at(13+n*5,-5-3*n,n*17-14)
        a('x#',-4,1,-3,-10,0,-14,4,-10,4,0)
        a('Z',-2,-10,0,-12,0,-4,-2,0)
        a('/Y',-2,-10,0,-12)
    q('c#',10,-7,27,-14,30,-13,30,-9,13,-3)
    q('/f',12,-7,27,-13,29,-12)
    q('/d2',19,-4,20,5,24,4,25,-6)
    q('r#',9,-12,21,-13,29,-17,34+wave,-15,28,-12,34+wave,-10,24,-8,13,-9)
    q('/t2',15,-11,24,-12,29,-15)
    q('r#',-18,-14,8,-16,14,-9,7,-4,-6,-3,-17,-7)
    q('/t2',-15,-10,-7,-6,1,-7)
    q('/u',-14,-9,-7,-6)
    head=q.at(-4,-24,lean//2)
    # Magpie mask and a split crown of lapis.
    for dx,rot in ((-6,-32),(5,17)):
        c=head.at(dx,-13,rot+wave)
        c('M#',-4,6,-5,-5,-1,-14,1,-15,5,-6,3,6)
        c('X',-3,-5,1,-13,0,1,-3,4)
        c('/Y',-3,-5,0,-11)
    head('M#',-16,4,-15,-6,-8,-13,3,-15,13,-9,17,-3,15,7,9,13,-7,13,-13,9)
    head('O',-14,-4,-7,-12,2,-14,9,-10,12,-4,1,-4,-9,0)
    head('P',-11,-5,-7,-11,1,-13,4,-12,-5,-9,-6,-5)
    head('d#',-18,0,-13,-5,0,-6,12,-4,17,1,10,3,-5,-1,-17,4)
    head('/g',-16,0,-12,-4,-2,-5,7,-4)
    head('0#',-15,4,-11,0,-1,0,10,4,6,9,0,12,-9,11,-15,8)
    head('dk',-20,8,-14,4,-10,5,-12,8,-14,10)
    head('/g',-18,7,-14,5)
    for n in (-9,1):
        if row=='stagger' or (row=='idle' and i==6):
            head('/f',n-2,5,n,4,n+2,5)
        else:
            head.ring('u' if row=='warning' else 'X',n,5,2,3)
            head('/w2',n,4,n,6)
    head.ring('dk',11,3,6)
    head.ring('1#',11,3,4)
    head.bolt(11,3)
    head('b#',-7,-8,-4,-12,-1,-8,-4,-3)
    head('/g',-5,-8,-4,-10,-3,-8)
    q.shaft((-14,-3),(-21,-6+wave//2),4,'abd')
    q.ring('b#',-21,-6+wave//2,5)
    q('/f',-24,-8+wave//2,-23,-9+wave//2,-20,-9+wave//2)
    # Winch pivots around the right elbow. Counterweight and bucket stay opposite.
    arm=q.at(11,-6,-theta-lean)
    arm.shaft((-12,0),(39,0),2,'235')
    arm('bk',-13,-5,-7,-4,-6,5,-14,5,-15,-1)
    arm('/f',-12,-4,-8,-3)
    arm('/a2',2,3,20,5,37,3)
    arm('/d',7,4,21,4)
    arm=arm.at(-8,0)
    loaded=row not in ('active','stagger') and not(row=='recover' and i<7)
    if loaded:
        arm('2#',43,-6,47,-10,55,-8,58,-3,55,6,47,6)
        arm('4',46,-6,48,-9,54,-7,52,-3,47,-2)
        arm('/6',48,-8,52,-7)
        arm('/u2' if row=='warning' else '/X2',54,-4,52,0,54,3)
    arm('b#',45,-11,49,-12,47,-5,47,5,51,10,47,12,41,6,41,-5)
    arm('/e2',46,-10,43,-4,43,5,47,10)
    arm.bolt(42,0)
    q.ring('b#',11,-6,8)
    q.ring('d#',11,-6,6)
    q('/g',6,-7,9,-11,13,-11)
    q.ring('1k',11,-6,4)
    q.bolt(11,-6)


def mallet(q,hot,charge):
    # A hefty steam driver with a stepped striking shoe, rail insignia, brass collar.
    q.shaft((-62,0),(27,0),4,'abd')
    for x in range(-33,20,6):
        q('/k',x,-3,x-3,3)
    q('c#',23,-6,28,-7,32,-4,32,4,28,7,23,6)
    q('/f',25,-5,28,-5,30,-3)
    q.bolt(28,0,True)
    q('dk',-43,-7,-37,-7,-34,-5,-34,5,-37,7,-43,7)
    q('/g',-40,-6,-37,-6,-36,-5)
    h=q.at(-54,0)
    h('1#',-18,-21,-14,-27,9,-27,16,-20,16,20,11,25,-16,25,-21,20,-21,11,-17,9,-17,-8,-21,-10,-21,-17)
    h('3',-19,-16,-14,-24,8,-24,14,-18,14,-10,-19,-11)
    h('4',-19,-16,-15,-23,2,-23,-3,-19,-6,-14,-18,-14)
    h('5',-17,-19,-14,-23,-1,-23,-6,-21)
    h('/6',-17,-21,-14,-24,-7,-24)
    h('/0',-19,-13,11,-13,15,-16)
    h('3',-20,13,-7,16,9,16,15,13,15,19,9,23,-13,23,-19,18)
    h('2',-4,17,10,17,14,15,14,19,9,22,-8,22)
    h('/5',-20,13,-16,16,-10,17)
    h('/4',-15,22,8,22,13,19)
    h('ak',-16,-11,-6,-16,10,-15,16,-10,16,10,8,15,-6,15,-16,10)
    h('d',-14,-10,-5,-15,8,-14,14,-9,8,-6,-13,-1)
    h('/g',-15,-10,-6,-15,5,-14)
    h('b#',-7,-21,-1,-24,6,-21,6,-14,-1,-11,-7,-14)
    h.bolt(-1,-18,True)
    h('ck',-6,11,5,11,5,17,-1,20,-6,17)
    h('/f',-5,13,-5,16,-2,17)
    h.bolt(-1,15,True)
    for x in (-13,11):
        h('/d',x,-8,x,8)
        for y in (-8,8):h.bolt(x,y)
    h.ring('ek',-1,0,11)
    h.ring('b#',-1,0,9)
    h.ring('0k',-1,0,7)
    h('/g',-10,-4,-5,-9,-2,-10)
    h('/h',-8,-6,-6,-8)
    h('/u3' if hot else '/X3',-5,-2,-1,-5,3,-2)
    h('/u3' if hot else '/X3',-5,3,-1,0,3,3)
    h('/w' if charge else '/g' if hot else '/Y',-5,-2,-1,-5,3,-2)
    h('/w' if charge else '/g' if hot else '/Y',-5,3,-1,0,3,3)
    if hot:
        h('/u2',-16,-7,-20,-2,-20,5,-16,9)
        h('/g',-17,-5,-19,-2,-19,5)
        h('/t2',-7,18,-11,21,-10,24)
        h('/u',-6,-16,-10,-18,-8,-20,-12,-23)
    if charge:
        h('/g2',-18,16,-13,19,8,19,13,17)
        h('/w',-15,17,-11,19,2,19)


def visor(q,hot,charge,stun):
    # The hinged miner's hardhat splits into a pair of signal vanes on overload.
    q('2#',-20,0,-19,-9,-13,-18,-6,-21,6,-21,16,-15,23,-3,21,8,14,16,1,21,-13,19,-18,12)
    q('c#',-21,-5,-16,-16,-7,-22,5,-23,15,-19,22,-9,23,-3,18,3,-18,0)
    q('d',-19,-7,-15,-15,-6,-21,3,-21,10,-17,15,-8,15,-4)
    q('e',-18,-7,-14,-15,-5,-20,2,-20,7,-17,3,-17,-1,-13,-3,-7)
    q('f',-17,-9,-12,-16,-6,-19,-1,-19,-9,-15,-13,-8)
    q('/h',-13,-15,-8,-19,-5,-20)
    q('/a',4,-21,9,-17,14,-7)
    q('/k',12,-18,16,-13,18,-7)
    for dx,rot in [(-13,-36),(14,32)]:
        v=q.at(dx,-13,rot if hot else rot*1.6)
        length=22 if hot else 14
        v('bk',-4,5,-5,-length+5,0,-length,4,-length+3,6,3)
        v('d',-3,0,-4,-length+5,0,-length+1,2,-length+4,1,-3)
        v('/g',-3,-6,-3,-length+5,0,-length+2)
        v('/w2' if hot else '/a2',1,-length+5,2,-5)
        v.bolt(0,0)
    q('0#',-19,-4,4,-6,13,0,9,12,-5,17,-16,12)
    q('rk' if hot else 'Mk',-17,4,-10,6,5,2,1,8,-8,12,-16,9)
    if not stun:
        q('/u3' if hot else '/Z3',-17,5,-10,8,3,3)
        q('/w',-16,5,-11,7,0,4)
        if charge:q('/g2',-9,7,3,3,11,3)
    else:
        q('/t',-17,6,-10,8,1,5)
    q('ck',-24,-3,-14,-7,7,-9,17,-5,20,1,12,3,5,0,-10,3,-24,1)
    q('e',-23,-2,-14,-6,7,-8,12,-6,1,-5,-11,0,-22,0)
    q('/h',-22,-2,-14,-6,-5,-7)
    q('a#',-17,12,-11,10,2,9,8,7,6,16,-1,20,-11,22,-17,17)
    q('c',-15,13,1,10,-7,14,-14,17)
    for x in (-12,-8,-4):q('/k2',x,14,x,18)
    q('b#',-18,-9,-13,-14,-6,-14,-2,-10,-2,-4,-8,1,-14,0,-18,-4)
    q.ring('0k',-10,-7,6)
    q.ring('u' if hot else 'f',-10,-7,4)
    q.ring('h',-11,-8,2)
    q('/h',-16,-11,-13,-13,-9,-13)
    q.ring('1#',14,6,9)
    q.ring('dk',14,6,7)
    q('/g',8,4,12,0,15,0)
    q.ring('b#',14,6,4)
    q.bolt(14,6,True)
    if hot:
        q('/a2',5,-19,2,-15,6,-13,4,-9)
        q('/g',5,-20,2,-15,6,-13,4,-10)
        q('/u',-14,13,-5,11,2,10)


def stack(q,hot,jet,i):
    q('2#',-7,-26,7,-26,7,7,3,12,-6,10)
    q('3',-6,-25,-1,-24,-1,7,-5,8)
    q('/5',-5,-22,-5,0)
    if hot:
        heat(q,0,-27,i,jet)
        q('/u2',2,-21,2,-9)
    else:
        q('b#',-6,-28,-4,-33,5,-33,7,-28,6,-25,-6,-25)
        q('/f',-5,-29,-4,-32,1,-32)
    for y in (-27,-9):
        q('ck',-9,y-2,8,y-2,9,y+2,-9,y+2)
        q('/f',-8,y-1,2,y-1)
        q('/a',6,y,7,y)


def furnace(q,hot,stun,i):
    q('1#',-29,-18,-16,-27,16,-27,32,-15,36,6,26,25,16,31,-12,30,-25,23,-32,9)
    q('N',-28,-15,-15,-23,12,-23,17,-15,4,15,-11,26,-23,19,-30,8)
    q('L',22,-18,30,-13,33,8,25,23,14,29,2,27,17,11)
    q('b#',-25,17,-9,22,13,19,28,12,27,21,14,27,-9,29,-22,25)
    q('/f',-23,18,-9,23,8,21)
    q.bolt(-8,25,True)
    q.bolt(17,22,True)
    for side in (-1,1):
        d=q.at(-9+side*(22 if stun else 17),0,side*(12 if stun else 0))
        d('c#',-5,-13,3,-18,9,-13,9,7,5,15,1,20,-5,13,-7,4)
        d('e',-4,-12,2,-16,5,-13,-1,-7,-4,7,-6,0)
        d('/h',-4,-11,1,-15)
        d.bolt(2,10)
    eye=q.at(-9,4)
    eye.ring('bk',0,0,18 if stun else 16)
    eye.ring('d#',0,0,16 if stun else 14)
    eye('/g',-13,-5,-10,-9,-5,-12,2,-13)
    eye.ring('0k',0,0,14 if stun else 12)
    eye.ring('t' if hot else 'M',0,0,12 if stun else 10)
    eye.ring('u' if hot else 'X',0,0,(8 if stun else 6)+(i%3==1))
    eye('w' if hot else 'Z',-5,0,0,-7,5,0,0,7)
    if not stun:
        for j in ((-7,7) if hot else (-6,0,6)):
            eye('/14',j,-10,j,10)
            eye('/4',j-1,-8,j-1,6)
    else:
        eye('/h',-8,0,8,0)
        eye('/w',0,-10,0,10)


def greave(q):
    q('1#',-16,-2,-16,-8,-10,-14,-6,-14,-7,-21,6,-23,12,-18,10,-10,14,-5,13,-1,7,0,-14,0)
    q('3',-15,-8,-10,-13,-4,-12,5,-7,2,-5,-14,-5)
    q('4',-15,-8,-10,-12,-4,-11,-11,-9,-12,-7)
    q('/6',-14,-9,-10,-12,-8,-12)
    q('bk',-7,-20,-4,-26,7,-26,13,-20,9,-11,-2,-12,-9,-15)
    q('d',-6,-20,-4,-25,5,-25,8,-22,-3,-16,-7,-16)
    q('/g',-6,-20,-4,-25,3,-25)
    q.bolt(3,-19)
    q('/4',-14,-3,7,-3,11,-5)
    q('/0',-9,-9,-4,-6)


def gauntlet(q):
    q('a#',-11,-6,-8,-11,4,-10,11,-5,10,6,4,10,-6,10,-12,4)
    q('c',-10,-6,-7,-10,2,-9,8,-5,4,3,-9,2)
    for j in (-9,-4,1):
        q('bk',j,-3,j+5,-3,j+4,7,j+1,8,j,6)
        q('/e2',j+1,-2,j+3,-2)
    q('dk',-9,-7,-6,-10,2,-9,7,-6,6,-1,1,-1,-1,-5,-8,-4)
    q('/g',-7,-7,-6,-9,1,-8)
    q.bolt(6,-4)


def pauldron(q,hot):
    q('1#',-18,-2,-13,-15,-3,-20,9,-19,17,-11,22,1,19,10,10,15,-4,17,-16,12)
    q('b#',-17,-4,-14,-15,-5,-21,9,-20,18,-13,23,-1,12,-4,-6,4)
    q('e',-16,-6,-13,-14,-3,-20,8,-19,14,-14,-1,-15,-12,-7)
    q('/h',-14,-12,-9,-16,-3,-19,2,-19)
    q('N#',-17,-2,-10,-12,0,-15,12,-12,18,-4,16,8,4,14,-13,11)
    q('O',-15,-2,-10,-11,0,-14,9,-11,3,-9,-7,-5,-10,4)
    q('/Q',-13,-7,-10,-11,-4,-13)
    q('L',-2,10,12,-5,17,-4,15,7,4,13)
    q('ck',-16,5,0,8,20,1,19,9,6,14,-8,14,-17,11)
    q('/f',-16,6,-1,9,8,6)
    q.ring('c#',0,-1,10)
    q.ring('e#',0,-1,8)
    q.ring('0k',0,-1,6)
    for x in (-3,0,3):q('/u' if hot else '/X',x,-4,x,2)
    q('/h',-7,-3,-3,-8,1,-8)
    q.bolt(13,8)
    q.bolt(-11,8)
    if hot:
        q('/t2',6,-17,2,-14,7,-10,6,-7)
        q('/g',6,-17,2,-14,7,-10,6,-7)


def overseer(p,row,i,stage):
    hot=stage==2
    rise=row=='warning'
    slam=row=='active'
    stun=row=='stagger'
    bob=[0,-1,-2,-2,-1,0,1,1][i]
    flutter=[0,-2,-4,-3,0,2,3,2][i]
    step=[0,6,10,6,0,-6,-10,-6][i] if row=='move' else 0
    x,y,angle=0,-55+bob+abs(step)//3,0
    hx,hy,rot=-34,-54+bob,-16+flutter//2
    if hot:
        x-=3
        angle-=5
        hx-=3
        hy-=3
        rot+=14
    if rise:
        x=[-2,-3,0,3,6,8,8,7][i]
        y=[-53,-50,-51,-57,-62,-65,-65,-64][i]
        angle=[-3,-5,0,4,7,10,11,9][i]
        hx=[-32,-35,-36,-35,-34,-34,-31,-36][i]
        hy=[-54,-51,-58,-70,-86,-100,-108,-98][i]
        rot=[-17,-14,-6,12,40,76,102,60][i]
    elif slam:
        x=[-10,-13,-14,-13,-12,-11,-11,-10][i]
        y=[-46,-44,-43,-44,-45,-46,-47,-47][i]
        angle=[-18,-21,-23,-21,-20,-19,-18,-18][i]
        hx=[-42,-44,-45,-44,-43,-43,-42,-41][i]
        hy=[-26,-26,-26,-28,-29,-28,-27,-26][i]
        rot=0
    elif row=='recover':
        x=[-10,-9,-8,-6,-5,-3,-2,-1][i]
        y=[-47,-46,-45,-46,-49,-52,-54,-55][i]
        angle=[-18,-16,-14,-11,-8,-5,-4,-2][i]
        hx=[-41,-40,-39,-37,-35,-34,-33,-33][i]
        hy=[-26,-27,-28,-31,-36,-43,-48,-53][i]
        rot=[0,0,-1,-3,-6,-11,-14,-15][i] if not hot else 0
    elif stun:
        x=[6,9,7,4,2,0,0,-1][i]
        y=[-49,-45,-41,-37,-36,-37,-39,-41][i]
        angle=[9,10,6,2,0,-2,-3,-5][i]
        hx=[-29,-28,-30,-32,-33,-32,-32,-32][i]
        hy=[-38,-32,-28,-26,-26,-26,-26,-27][i]
        rot=[6,3,0,0,0,0,0,0][i]
    for side in (-1,1):
        leg=(21+(9 if stun else 3 if slam else 0)+step)*side
        up=(side<0)*3+(int(abs(step)*.7) if (side>0)==(i<4) else 0)
        p.shaft((x+side*14,y+17),(leg,-14-up),10,'123')
        greave(p.at(leg,-1-up))
    chest=p.at(x,y,angle)
    # The two pistons unfold into a chimney and a pressure dump in phase II.
    jet=11+[0,3,1,4,0,-2,1,4][i]+(14 if slam else 8 if rise else 0)
    stack(chest.at(14,-30,5 if hot else 13),hot,jet,i)
    stack(chest.at(32,-23,35 if hot else 22),hot,jet+6,i)
    cloth=chest.at(16,-23,-15 if rise else 6 if stun else 0)
    cloth('r#',-4,-4,17,-7,36,-7+flutter,54,-13+flutter,46,-3+flutter,54,1+flutter,39,3+flutter,19,0,2,6)
    cloth('s',12,-6,35,-6+flutter,50,-11+flutter,39,-4+flutter,28,-2,16,-4)
    cloth('/u',24,-6+flutter,37,-6+flutter,47,-9+flutter)
    chest('b#',-32,-16,-23,-28,1,-18,-9,3,-29,5,-38,0)
    chest('/f2',-34,-12,-24,-24,-11,-20)
    p.shaft((x-23,y-10),(hx,hy),9,'123')
    furnace(chest,hot,stun,i)
    chest('r#',-27,-25,6,-32,26,-26,20,-15,4,-10,-15,-11,-26,-16)
    chest('/t3',-22,-17,-9,-13,7,-13,22,-23)
    chest('/u',-18,-16,-9,-13,0,-13)
    visor(chest.at(-9,-33+(6 if stun else 0),-14 if stun else angle//2),hot,rise or slam,stun)
    mallet(p.at(hx,hy,rot),hot,rise or slam)
    gauntlet(p.at(hx,hy,rot//2))
    sx,sy=chest.pt(24,-9)
    sx-=p.x; sy-=p.y
    gx,gy=sx+7,sy+38+bob
    if rise or slam:
        gx=round(hx+18*cos(radians(rot)))
        gy=round(hy+18*sin(radians(rot)))
    if stun:gx,gy=x+44,-13
    if row=='recover' and i<5:gx,gy=hx+18+i*10,hy-2
    elbow=(round((gx+sx)/2)+13,round((gy+sy)/2)+6)
    p.shaft((sx,sy),elbow,10,'124')
    p.shaft(elbow,(gx,gy),9,'ace')
    p.ring('1#',*elbow,9)
    p.ring('c#',*elbow,6)
    p.bolt(*elbow)
    gauntlet(p.at(gx,gy,rot//2 if rise else 10))
    pauldron(p.at(sx,sy,-14 if rise else angle//2),hot)
