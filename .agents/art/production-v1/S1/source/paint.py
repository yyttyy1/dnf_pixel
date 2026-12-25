"""Small discrete brushes for the mountain, all coordinates in 597 × 336 art cells."""
from math import sin,cos,pi,hypot,sqrt
from random import Random
from PIL import Image, ImageDraw, ImageColor

W,H=597,336
def layer(): return Image.new('RGBA',(W,H))
def pal(s): return ['#'+x for x in s.split()]
def line(d,pts,c,width=1): d.line([(round(x),round(y)) for x,y in pts],fill=c,width=width,joint='curve')
def poly(d,pts,c): d.polygon([(round(x),round(y)) for x,y in pts],fill=c)
def h(d,x,y,w,c): line(d,[(x,y),(x+w-1,y)],c)
def oval(d,x,y,w,z,c): d.ellipse((round(x-w),round(y-z),round(x+w),round(y+z)),c)
def shift(pts,x,y): return [(u+x,v+y) for u,v in pts]
def mix(a,b,t):
    x=ImageColor.getrgb(a);y=ImageColor.getrgb(b)
    return '#%02x%02x%02x'%tuple(round(u*(1-t)+v*t) for u,v in zip(x,y))
def interp(pts,x):
    for (a,b),(e,f) in zip(pts,pts[1:]):
        if a<=x<=e: return b+(f-b)*(x-a)/(e-a)
    return pts[0][1] if x<pts[0][0] else pts[-1][1]
def jagged(pts,r,amp=2,step=3):
    out=[]
    for (x,y),(u,v) in zip(pts,pts[1:]):
        n=max(1,int(hypot(x-u,y-v)/step))
        for i in range(n):
            a=i/n
            out.append((round(x*(1-a)+u*a),round(y*(1-a)+v*a)+(r.randint(-amp,amp) if i else 0)))
    return out+[pts[-1]]
def bezier(pts,n=100):
    a,b,c,e=pts
    for i in range(n+1):
        t=i/n;u=1-t
        yield tuple(round(a[k]*u**3+3*b[k]*t*u**2+3*c[k]*t*t*u+e[k]*t**3) for k in (0,1))

PINE=pal('163838 1a4a40 226143 407743 678f3e 90ac43 bac847 e5dc6a')
MOSS=pal('203d37 355537 526e37 75883b 98a940 bfc34c d5d457 f3dd7b')
DEEP=pal('162c32 19393b 20483d 305e41 48783e 679244 91a744 c3c953')
WOOD=pal('352336 4d3033 683934 864734 ac6138 d48442 f5ae58 f9dc7c')
CRAG=pal('343743 48434a 675451 866953 a27c58 c49863 e7bb72 f6d782')
SHALE=pal('293737 374746 50564b 726d53 90865b b6a068 cdb271 e6c880')
RED=pal('43223a 772740 a83539 db5033 f37d34 f9b54b f9e379')
BLUE=pal('28283e 333654 435076 53678b 6596a1 95bab3 d2d5ab')

def crown(d,x,y,w,z,r,C=PINE,bias=0,edge=1):
    """A canopy tuft: a scalloped contour, banded sunward planes and paired leaf chips."""
    def shape(x,y,w,z,k):
        pts=[];n=max(9,int((w+z)*.92));phi=r.random()*2
        for i in range(n):
            a=i*2*pi/n
            rr=1+.085*sin(a*5+phi)+r.uniform(-.10,.10)
            pts.append((x+w*rr*cos(a),y+z*rr*sin(a)))
        poly(d,pts,C[max(0,min(len(C)-1,k+bias))])
    if edge: shape(x,y+1,w+1,z+1,0)
    shape(x,y,w,z,1)
    for i,(cx,cy,rx,ry) in enumerate([(-.07,-.13,.97,.86),(-.17,-.28,.84,.72),(-.27,-.46,.65,.5),(-.35,-.68,.4,.26)],2):
        shape(x+cx*w,y+cy*z,rx*w,ry*z,i)
    for _ in range(round(.23*w*z)):
        px=r.uniform(-.98,.98);py=r.uniform(-.94,.91)
        if px*px+py*py>.96: continue
        u,v=round(x+px*w),round(y+py*z)
        k=max(1,min(len(C)-1,round(3.6-2.3*py-1.2*px-1.5*px*px)+r.choice([-1,1,1])+bias))
        h(d,u,v,r.choice([1,2,2,3]),C[k]);
        if r.random()<.6:h(d,u+1,v-1,r.randint(1,2),C[k])

def frond(d,x,y,size,r,C=PINE):
    for j in [-1.05,.95,-.44,.52,.1]:
        s=size*r.uniform(.68,1.2);a=j+r.uniform(-.16,.16)
        u=x+sin(a)*s;v=y-cos(a)*s
        poly(d,[(x,y),(x+sin(a-.42)*s*.58,y-cos(a)*s*.73),(u,v),(x+sin(a+.34)*s*.66,y-cos(a)*s*.47)],C[1])
        line(d,[(x,y),(x+sin(a-.18)*s*.56,y-cos(a)*s*.62),(u,v)],C[r.randint(3,5)])
        line(d,[(x+sin(a-.18)*s*.65,y-cos(a)*s*.7),(u,v)],C[6])

def stone(d,x,y,w,z,r,C=SHALE,moss=True):
    """Broken upper face, one light catch, a vertical scarf, and draped moss."""
    def p(u,v): return round(x+w*u),round(y+z*v)
    pt=[p(*a) for a in [(-1,-.2),(-.78,-.66),(-.51,-.91),(.18,-1),(.64,-.86),(.92,-.58),(1,-.12),(.71,0),(-.61,.02)]]
    a,b,c,e,f,g,i,j,k=pt
    poly(d,shift(pt,0,1),C[0]);poly(d,pt,C[1]);m=p(.1,-.53);n=p(-.35,-.45)
    poly(d,[a,b,c,e,m,n,p(-.55,-.12),k],C[3]);poly(d,[c,e,f,g,m,n,b],C[5]);poly(d,[b,c,e,p(-.22,-.76)],C[6]);
    poly(d,[m,g,p(.59,-.51),p(.28,-.11),p(-.23,-.05)],C[2]);line(d,[n,m,p(.65,-.72)],C[4]);line(d,[a,b,c,e],C[6]);
    if w<8:return
    line(d,[p(.02,-.95),p(-.24,-.73),p(-.18,-.7),n,p(-.51,-.09)],C[1]);
    for _ in range(w//3):
        u,v=p(r.uniform(-.68,.63),r.uniform(-.49,-.16)); h(d,u,v,r.randint(1,3),C[r.randint(1,3)])
    if moss:
        for j in range(-w*2//3,w//3,3):
            u=x+j;v=round(y-z*.94+abs(j/w+.2)*z*.28)
            z1=r.randint(1,4);z1+=r.randrange(max(1,z//3)) if r.random()<.25 else 0
            line(d,[(u,v),(u-1,v+z1)],MOSS[r.randint(1,3)],3);h(d,u-1,v,4,MOSS[4]);h(d,u-1,v-1,3,MOSS[r.randint(5,7)])
