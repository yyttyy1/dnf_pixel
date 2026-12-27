"""逆潮裂谷 · original art for Dusk Town. Python 3.13 + Pillow; repo-local S1 brushes."""
import sys
from pathlib import Path
from math import cos, sin, pi
from random import Random
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT.parents[2]/'art/production-v1/S1/source'))
import paint as brush
from paint import W,H,pal,mix,bezier,layer,jagged

RGB=pal('172338 23354b 314660 425d72 577882 789997 a4baad ddd6ae')
BR=pal('292132 483345 684245 915343 b9774a df9953 e7bb7d ffe8a7')
SE=pal('16354a 1c475a 20596a 2a717f 398c96 61b0ae 87c6b9 b3deca e7efce')
IV=pal('152f3a 164249 215855 346c55 49835c 70a15a a9bd62 dfd775')
RF=pal('3c2942 623445 8b3c45 b64d45 d96a47 ee995d ffb774 ffe1a0')
INK=RGB[0]
OUT=ROOT/'Resources/P4/rift'
def start(name,seed):
    global d,im,r
    r=Random(seed); im=layer(); planes[name]=im; d=ImageDraw.Draw(im)
def box(l,t,w,h,c):
    if w>0 and h>0:d.rectangle((round(l),round(t),round(l+w-1),round(t+h-1)),fill=c)
def l(pts,c,w=1):brush.line(d,pts,c,w)
def p(pts,c):brush.poly(d,pts,c)
def oval(x,y,rx,ry,c):brush.oval(d,x,y,rx,ry,c)
def ring(x,y,a,b,c,w=1):d.ellipse((x-a,y-b,x+a,y+b),outline=c,width=w)
def crown(x,y,w,h,bias=0):brush.crown(d,x,y,w,h,r,IV,bias)
def bolt(x,y):
    oval(x,y,2,2,BR[0]); box(x-1,y-1,3,3,BR[4]);box(x-1,y-1,2,1,BR[6]);box(x+1,y,1,2,BR[2])
def cord(x,y,u,v,slack,a=BR[0],b=BR[4],w=2):
    pts=list(bezier([(x,y),(x+(u-x)/3,y+slack),(u-(u-x)/3,v+slack),(u,v)],abs(u-x)*2))
    l(pts,a,w+1);l([(i,j-1) for i,j in pts],b,1)

def sky():
    start('01 dusk', 972)
    colors=pal('414d7c 526588 6c7e99 8291a5 9fa5af b3adb0 ceb7b1 e8bbac f6c6a8 ffd59f ffe3ac ffeac7')
    for i,c in enumerate(colors):
        y=i*9
        box(0,y,W,H,c)
        for j in range(40):box(r.randrange(W),y+r.randrange(-4,4),r.randint(4,43),1,c if j%2 else colors[max(0,i-1)])
    for x,y,w,h in [(101,20,119,17),(434,32,80,13),(543,15,62,11),(172,51,53,8),(303,43,61,4),(357,64,40,6)]:
        tops=[(x-w,y),(x-w*.6,y-h*.46),(x-w*.4,y-h*.4),(x,y-h),(x+w*.14,y-h*.55),(x+w*.46,y-h*.58),(x+w*.57,y-h*.33),(x+w,y)]
        path=jagged(tops,r,1,3);p(path,'#ffd6ae');p([(a,b+2) for a,b in path],'#c498a8')
        for _ in range(5):box(x+r.randint(-w,w),y+r.randint(1,5),r.randint(7,44),1,'#ffd7b2')
    for radius,c in [(32,'#ffd49b'),(25,'#ffdf9f'),(21,'#ffecaf'),(17,'#fff6cf')]:oval(230,74,radius,radius,c)
    for _ in range(15):box(216+r.choice([-1,1])*r.randrange(16,50),r.randrange(65,86),r.randint(10,36),1,'#ffedc0')
    for x,y,w in [(254,58,4),(261,61,2),(274,53,3),(246,54,3),(315,37,5),(327,32,3)]:
        l([(x-w,y-1),(x-1,y),(x,y+1),(x+1,y),(x+w,y-2)],'#70577b')

def ridge(pts,m,trees=0):
    path=jagged(pts,r,2,4);p(path+[(pts[-1][0],176),(pts[0][0],176)],m[0])
    for (x,y),(u,v) in zip(path,path[1:]):
        n=r.randint(1,5);bottom=r.randint(13,55);j=r.choice([-3,-1,4,6])
        c=m[2] if (x<230)==(y<v) else m[1]
        p([(x,y),(u,v),(u-n,v+6),(x+j,y+bottom),(x+j-2,y+bottom),(x+1,y+6)],c)
        if r.random()<.6:l([(x,y),(u,v)],m[-1]);
        if trees and r.random()<.64:
            h=r.randint(3,trees);box(x,y-h,1,h,m[0]);
            for i in range(3):
                y1=y-h+i*h/4;w=1+i*h/19
                p([(x,y1),(x-w,y1+h*.5),(x+w,y1+h*.5)],m[0])

def cascade(x,y,w,end,cs=SE):
    box(x,y,w,end-y,cs[3]);box(x+2,y,w-4,end-y,cs[5]);
    for j in range(x,x+w,2):
        q=r.choice([4,5,5,6,6,7]); t=r.randrange(2,9)
        box(j,y+r.randrange(0,3),r.randint(1,3),end-y-t,cs[q]);box(j,y,2,r.randint(1,4),cs[7]);
        for k in range(3):box(j,r.randrange(y,end-4),1,r.randrange(2,6),cs[min(q+1,7)])
    for j in range(x-3,x+w+3,3):
        oval(j,end,r.randint(3,8),r.randint(2,6),cs[6]);oval(j,end-2,3,2,cs[7]);box(j,end-r.randrange(5,9),1,1,cs[7])

def cliffs():
    start('02 narrowing gorge',233)
    ridge([(0,51),(93,70),(133,62),(154,64),(183,88),(208,92),(225,106),(257,94),(278,97),(286,81),(298,75),(306,55),(319,53),(325,68),(344,67),(363,46),(406,34),(421,64),(437,52),(521,26),(597,59)],pal('a58398 ba8e99 dc9d97 f4b08f'))
    ridge([(0,30),(113,36),(126,55),(158,57),(163,89),(196,97),(208,109),(243,116),(286,100),(308,88),(332,83),(340,61),(369,51),(389,61),(400,36),(424,33),(443,57),(482,35),(597,18)],pal('776f8d 896d91 a48197 d59e9c'),7)
    ridge([(0,0),(86,14),(109,38),(115,74),(150,84),(155,100),(184,106),(207,117),(225,138),(271,136),(320,123),(362,110),(373,82),(404,78),(455,79),(473,54),(482,18),(527,6),(580,43),(599,30)],pal('485879 556989 7083a0 b39bab'),11)
    for x,y,w in [(371,89,4),(383,83,11),(402,79,3),(134,85,8),(145,87,2)]:cascade(x,y,w,144,pal('364e69 405774 4a6584 67859e 738fa4 88a6b4 9eb7b9 b6c9c5'))
    for _ in range(60):
        y=r.randrange(97,144); x=r.randrange(154,407)
        if abs(x-230)<y-86:box(x,y,r.randrange(8,67),1,r.choice(['#b698a6','#d0afb2','#dfb4a9']))

def roof(x,y,w,h,M=SE):
    def side(row):return [(x+u,y+v) for u,v in row]+[(x-u,y+v) for u,v in reversed(row)]
    path=side([(0,-h),(w*.36,-h),(w*.51,-h*.51),(w*.78,-h*.23),(w,-h*.32),(w*.93,0),(w*.64,2),(0,3)])
    p(path,INK);p([(xx,yy-2) for xx,yy in path],M[1]);
    for n in range(1,h,2):
        a=(1-n/h);t=round(w*(.34+.49*a*a));box(x-t,y-2-n,2*t,1,M[4 if n>h//2 else 3]);
    for i in range(-w,w+1,4):l([(x+i*.34,y-h-1),(x+i*.54,y-h*.54),(x+i*.9,y-2)],M[2])
    l(side([(0,1),(w*.68,0),(w*.9,-2),(w,-h*.32-2)]),BR[5]);
    box(x-w*.38,y-h-3,round(w*.76),2,BR[3]);box(x-w*.38,y-h-3,round(w*.76),1,BR[6]);
    for s in [-1,1]:oval(x+s*w*.39,y-h-3,1,2,BR[5])

def span():
    start('03 high aqueduct',653)
    for a,b in [(93,155),(155,246),(246,337),(337,398),(398,457)]:
        x=(a+b)/2;w=(b-a)/2-4
        def arch(t):return [(x+w*cos(i*pi/100),107+t-28*sin(i*pi/100)) for i in range(101)]
        p([(a,74),(b,74),(b,154),(b-4,154)]+arch(7)+[(a+4,154),(a,154)],RGB[1])
        p([(a,73),(b,73),(b,154),(b-4,154)]+arch(0)+[(a+4,154),(a,154)],RGB[2])
        l(arch(-2),RGB[4],3);l(arch(-4),RGB[3]);
        for i,j in arch(-4)[::6]:box(i,j,1,3,RGB[2]);
        box(a-4,95,2,53,RGB[4]);box(a-6,99,12,3,RGB[2]);box(a-6,99,12,1,RGB[5]);
        box(a-7,122,14,32,RGB[2]);box(a-7,122,2,32,RGB[3]);box(a-8,122,16,1,RGB[4]);
    box(88,72,369,3,RGB[1]);box(88,71,369,1,BR[5]);box(88,67,369,1,BR[3]);
    for x in range(94,449,7):box(x,65,2,7,RGB[2]);box(x,65,2,1,BR[6])
    for x,w,y in [(155,16,58),(337,26,55)]:
        box(x-w*.6,y,w*1.2,71-y,RGB[1]);
        for u in [-.56,-.3,.25,.54]:box(x+u*w,y,2,71-y,BR[3]);
        box(x-w*.19,y+5,w*.4,7,BR[5]);box(x-w*.14,y+5,w*.3,5,BR[7]);
        if w>16:
            box(x-8,y-23,17,14,RGB[2]);box(x-4,y-22,9,12,BR[6]);box(x,y-22,1,12,BR[1]);roof(x,y-23,18,9)
            box(x-1,y-44,2,11,BR[4]);oval(x,y-37,2,2,BR[5]);
        roof(x,y,w,11)
    for u,v in [(0,58),(551,629),(454,542),(33,105)]:
        y=r.randrange(52,85);ridge([(u-4,y-26),(u+23,y-20),(v-9,y),(v,152)],pal('1e354e 2b435d 426478 6e9289'),18)
    cascade(474,62,21,148); cascade(503,68,8,152)
    for _ in range(55):
        x=r.choice([r.randrange(0,115),r.randrange(450,583)])
        y=round(45+abs(x-522)*.25) if x>400 else round(29+.46*x)
        crown(x,y,r.randrange(7,17),r.randrange(4,9),-1)
    for x,y,w,s in [(0,150,123,1),(597,150,147,-1)]:
        for xx in range(0,w,11):
            z=round((w-xx)*.34+sin(xx/11)*5)+r.randrange(1,9);brush.stone(d,x+s*xx,y,r.randrange(11,21),z+4,r,RGB,False)
            crown(x+s*xx,y-z-3,r.randrange(8,17),r.randrange(4,9))
        for xx in range(0,w-4,8):
            crown(x+s*xx,y-r.randrange(6,12),r.randrange(9,21),r.randrange(5,12),-1)
            brush.stone(d,x+s*xx,y,r.randrange(6,12),r.randrange(6,12),r,RGB,False)

def wheel(x,y,rad):
    def polar(i,d):return (round(x+cos(i)*d),round(y+sin(i)*d))
    def spoke(i,a,b,w,e,c):p([polar(i-w,a),polar(i+w,a),polar(i+e,b),polar(i-e,b)],c)
    ring(x,y,rad-1,rad-1,BR[0],8);ring(x,y,rad-4,rad-4,BR[4],2)
    for i in range(16):
        t=pi*i/8
        spoke(t,rad-3,rad+5,.105,.089,INK);spoke(t,rad-2,rad+3,.07,.075,BR[3]);
        l([polar(t+.07,rad),polar(t+.075,rad+3),polar(t-.075,rad+3)],BR[5]);
        if i%2==0:
            spoke(t,6,rad-4,.63,.114,BR[0]);spoke(t,8,rad-4,.36,.08,BR[3]);
            l([polar(t-.24,11),polar(t-.06,rad-5)],BR[5],2);l([polar(t+.12,12),polar(t+.06,rad-5)],BR[1]);
    for offset,t,m in [(2,1,BR[6]),(4,2,BR[4]),(7,3,BR[0]),(9,1,BR[5])]:ring(x,y,rad-offset,rad-offset,m,t)
    for i in range(16):bolt(*polar(pi*i/8,rad-5))
    for size,c in [(18,BR[0]),(16,BR[5]),(15,BR[3]),(13,BR[1]),(11,SE[0]),(9,SE[2]),(6,SE[4])]:oval(x,y,size,size,c)
    p([(x,y-8),(x+5,y+2),(x,y+8),(x-5,y+2)],SE[6]);p([(x,y-8),(x+5,y+2),(x,y+5)],SE[7]);
    for i in range(4):bolt(*polar((i+.5)*pi/2,14))

def course(x0,x1,y0,y1,m,step=24):
    box(x0,y0,x1-x0,y1-y0,m[0]);
    for y in range(y0,y1-6,10):
        x=x0
        while x<x1:
            w=min(x1-x,r.randint(step-6,step+7));t=r.choice([2,2,2,3,3])
            if w<4:break
            box(x+1,y,w-1,9,m[t]);box(x+1,y+1,1,7,m[t+1]);box(x+2,y,w-4,1,m[t+2]);
            box(x+w-3,y+7,2,2,m[1]);box(x+r.randrange(2,w-1),y+4,2,1,m[t+1]);x+=w
def beam(x,y,w,m=RGB):
    for off,h,k in [(0,8,0),(0,5,2),(0,1,5),(2,2,3),(5,1,1)]:box(x,y+off,w,h,m[k])
    for u in range(x+5,x+w-4,13):box(u,y+2,1,3,m[1]);box(u+1,y+1,1,3,m[4]);

def gates():
    start('03 lock and bronze wheel',153)
    course(0,W,89,158,RGB)
    for x in [35,102,158,438,494,561]:
        oval(x,115,21,20,RGB[0]);box(x-21,115,43,41,RGB[0]);cascade(x-14,118,29,149)
        for i in range(9):
            a=pi*(i+.5)/9
            def xy(t,v):return x+round(v*cos(t)),115-round(v*sin(t))
            p([xy(a+t,b) for t,b in [(-.152,21),(.152,21),(.172,26),(-.172,26)]],RGB[4]);l([xy(a-.152,21),xy(a+.152,21)],RGB[2]);
    beam(0,84,W);beam(0,77,W,BR)
    for s in [-1,1]:
        x=298+s*108;u=298+s*215
        cord(x,22,298+s*288,-15,82);cord(x,34,298+s*288,15,70)
        cord(x,39,u,22,44)
        box(u-19,48,39,29,RGB[0]);box(u-16,49,33,18,BR[4]);box(u-14,50,29,15,BR[6]);
        for j in range(-16,18,4):box(u+j,48,1,20,BR[2]);
        box(u-17,56,35,2,BR[3]);beam(u-25,68,51);roof(u,46,43,21)
        for j in range(48):crown(u+r.randint(-55,55),r.randrange(71,85),r.randrange(4,12),r.randrange(3,5),-1)
        for j in range(7):crown(u+r.randint(-55,55),r.randrange(85,97),r.randrange(4,8),r.randrange(4,9),-1)
    course(194,404,25,158,RGB);beam(182,18,232,BR);roof(298,13,137,41,RGB)
    box(217,32,163,120,RGB[0]);
    for x in range(219,381,7):box(x,33,5,113,RGB[1]);box(x,34,1,118,RGB[2])
    for y in [42,73,110]:beam(215,y,166,BR)
    for x in [219,236,336,355]:cascade(x,64,19,151)
    for x in [190,406]:
        course(x-18,x+19,5,159,RGB);box(x-12,0,25,151,RGB[0]);box(x-10,0,21,151,BR[3]);box(x-7,0,15,151,BR[1]);
        for i in range(8,140,8):ring(x,i,3,6,BR[4],2);box(x-3,i-3,1,3,BR[6])
        for y in [22,68,128,143]:beam(x-22,y,45)
        wheel(x,46,22);beam(x-24,7,49,BR)
    wheel(298,81,61)

def water(boss):
    source=merge().convert('RGB');start('04 estuary',170); y0=143
    for y in range(y0,206):
        t=(y-y0)/62; fill=SE[4-round(2*t)]
        box(0,y,W,1,fill)
        for x in range(0,W,5):
            v=max(0,round(y0-(y-y0)*1.45+r.randint(-5,5)))
            color=source.getpixel((x,v));value=round(sum(color)/3/32)
            if value>=5 and not boss:ref=['#67abac','#97b2a9','#c9bba1','#f7d79c','#feeeb5'][min(4,value-5)]
            else:ref=SE[min(6,max(1,value-round(t*2)))]
            if r.random()>.22+t*.45:box(x+r.randint(-4,1),y,r.randint(6,19),1,ref)
    for _ in range(285):
        x=r.randrange(W);y=r.randrange(y0,198);box(x,y,r.randrange(1,14),1,SE[r.randint(2,5)])
    for _ in range(55):
        x=r.randrange(W);y=r.randrange(y0,198);box(x,y,r.randrange(2,8),1,SE[6]);
    if boss:
        for x in [35,102,157,225,244,345,364,439,494,561]:
            for j in range(-18,20,3):
                y=r.randint(144,149);oval(x+j,y,6,3,SE[6]);oval(x+j,y-2,4,2,SE[7]);
                box(x+j+3,152+r.randrange(9),r.randrange(3,9),1,SE[7])
    else:
        for _ in range(25):box(r.randint(188,249),r.randrange(y0,181),r.randrange(3,21),1,'#fde0a4')

def ferry():
    start('05 late ferry',144)
    oval(382,178,76,5,SE[1]);
    for _ in range(46):box(r.randrange(315,439),r.randrange(178,189),r.randrange(2,19),1,r.choice([SE[2],SE[3],BR[2]]))
    for x,y,w in [(374,75,51),(419,108,33)]:
        h=159-y;box(x-1,y-5,3,h+6,BR[0]);box(x-1,y-4,1,h+6,BR[4]);oval(x,y-5,2,2,BR[5]);
        p([(x,y-3),(x+12,y-5),(x+25,y-2),(x+16,y-1),(x+22,y+3),(x+12,y+1),(x,y+4)],RF[3]);
        l([(x,y-3),(x+12,y-4),(x+21,y-2)],RF[5]);
        l([(x,y+1),(x-65 if w>40 else x+39,161)],BR[1]);
        def sail(t):
            u=round(x-(.42+.42*sin(t*pi*.79))*w);v=round(y+4+(h-11)*t)
            return [(u,v-2),(x-round(w*.39),v+1),(x+5,v-5)]
        for j in range(5):
            a,b,c=sail(j/5); f,e,k=sail((j+1)/5)
            p([a,b,c,k,e,f],RF[4]);p([a,b,e,f],RF[5]);p([c,k,(k[0]-6,k[1]+1),(c[0]-5,c[1]+1)],RF[3]);
            l([a,b,c],BR[1],2);l([a,b,c],RF[6]);l([a,f],BR[1]);l([c,k],BR[1]);
    box(376,149,44,11,BR[1]);box(380,152,36,7,BR[5]);
    for x in range(379,418,4):box(x,152,2,7,BR[2]);
    roof(398,148,30,10)
    deck=[(303,153),(316,162),(338,164),(399,164),(432,158),(453,147),(464,147),(446,168),(425,179),(332,179),(310,167)]
    p(deck,BR[0]);p([(307,157),(327,166),(415,165),(446,156),(455,151),(438,167),(419,176),(331,176),(312,166)],BR[2]);
    l(deck[:7],BR[5],2);l([(320,166),(351,170),(406,170),(441,163)],BR[4]);
    for x in range(333,431,11):bolt(x,169)
    l([(309,177),(336,179),(411,179),(446,176)],SE[5]);

def paving(boss):
    start('06 tideway',6212);m=pal('627080 6e7c88 788692 7e8d95 84949b 8b9ba0 90a0a3 9ba9aa a3b0ae') if boss else pal('707784 808692 8c949c 939ca2 9aa4a6 a2acae abb4b2 b4bcb7 bfc3b9')
    beam(0,192,W);box(0,199,W,137,m[2]);
    y=199
    for row,height in enumerate([9,11,13,14,15,17,18,21]):
        x=-r.randint(6,38);y2=y+height-1
        while x<W:
            w=r.randint(29+row*2,50+row*2);sk=round((x-298)*height/645);t=r.choice([3,4,4,5,5]);
            verts=[(x+2,y),(x+w-3,y),(x+w-1,y+2),(x+w-1+sk,y2-1),(x+w-2+sk,y2),(x+2+sk,y2),(x+1+sk,y2-1),(x+1,y+2)]
            p(verts,m[t]);l(verts[:3],m[t+1]);l(verts[4:6],m[t-1]);
            a=r.randrange(5,w-9);b=r.randrange(y+3,y2-2)
            box(x+a,b,r.randrange(3,min(w-5-a,11)),1,m[t+1]);
            if r.random()<.6:box(x+a+2,b+1,2,1,m[t+1]);
            if r.random()<.3:l([(x+7,y+1),(x+10,y+4),(x+12,y+4),(x+14,y+6)],m[t-1])
            x+=w
        y=y2+1
    if boss:
        for i in [110,107,103,75,72,40]:ring(298,251,i,round(i*.34),m[3]);
        for i in range(12):
            def loc(angle,rad):return (298+rad*cos(angle),251+.34*rad*sin(angle))
            a=i*pi/6;p([loc(a-.1,43),loc(a,96),loc(a+.08,43),loc(a,50)],m[3]);
            l([loc(a,52),loc(a,93)],m[5]);
        for i in range(6):
            t=i*pi/3;u,v=loc(t,16);l([loc(t-.6,20),loc(t,27),loc(t+.9,10)],m[3],2)
    for i in range(7):
        y=199+i
        for x in range(W):
            color=im.getpixel((x,y))[:3]
            d.point((x,y),mix('#%02x%02x%02x'%color,RGB[1],(7-i)/13))
    beam(0,303,W);course(0,W,311,340,RGB)

def merge():
    result=layer()
    for item in planes.values():result.alpha_composite(item)
    return result

def bank(boss):
    start('07 moorings and tide gauge',433)
    for s in [1,-1]:
        base=0 if s==1 else W-1
        u=base+s*(92 if s==1 and not boss else 59);v=base+s*9
        cord(v,161,u,168,20,INK,BR[4],3)
        cord(u,168,u+s*66,187,15,INK,BR[4],2)
        for x,y,z in [(u+s*66,182,10),(u,157 if boss or s==-1 else 101,16),(v,135,15)]:
            w=z//2
            box(x-w,y,z,194-y,INK);box(x-w+1,y,z-3,193-y,BR[2]);box(x-w+2,y,3,193-y,BR[4]);
            for j in range(4):
                box(x-w+3+j*2,y+4+r.randrange(3),1,r.randrange(2,9),BR[1 if j>1 else 3]);
            beam(x-w-1,y,z+2,BR);beam(x-w-2,189,z+4)
            if z>=15:
                for k in [0,3,6]:
                    l([(x-w,161+k),(x+w,164+k)],BR[1],3);l([(x-w,160+k),(x+w,163+k)],BR[5]);
            if y==101:
                box(x-4,y+9,8,49,BR[1]);
                for j in range(10):box(x-4,y+10+5*j,8 if j%3==0 else 4,2,BR[7 if j%3 else 5]);
                p([(x-8,y),(x,y-10),(x+8,y)],BR[2]);l([(x-8,y),(x,y-10),(x+8,y)],BR[5]);bolt(x,y-7)
        for j in range(10):
            x=base+s*r.randint(0,46);y=195-r.randint(1,5)
            crown(x,y,r.randint(5,10),r.randint(3,6),-1)
            brush.frond(d,x,y,r.randrange(5,18),r,IV)
        for j in range(0,105,11):
            x=base+s*j;y=round(316+j*.2)+r.randint(0,9)
            crown(x,y,13,9,-1);brush.frond(d,x,y+6,r.randint(11,21),r,IV)
        for i in range(11):
            x=base+s*r.randint(3,73);y=round(314+abs(x-base)*.2)+r.randint(-4,8)
            oval(x,y,2,2,RF[3]);box(x-1,y-1,3,2,RF[5]);box(x-1,y-2,2,1,BR[7]);
        for x in [base+s*129,base+s*242]:
            cord(x,314,x-s*93,314,23,INK,BR[3],3);box(x-6,305,13,33,INK);box(x-4,308,9,29,BR[2]);
            beam(x-11,301,23,BR);bolt(x,313);bolt(x,328)
    for x in [8,588]:
        course(x-8,x+9,198,304,RGB,14)
        for y in [196,295]:beam(x-9,y,19,BR)

def compose(boss):
    global planes
    planes={};sky();cliffs();gates() if boss else span();water(boss)
    if not boss:ferry()
    paving(boss)
    bank(boss)
    return merge()

def draw(boss):
    name='boss' if boss else 'field'
    result=compose(boss);result.save(ROOT/(name+'.png'))
    OUT.mkdir(parents=True,exist_ok=True)
    result.resize((W*2,H*2),Image.Resampling.NEAREST).save(OUT/(name+'.png'))
if __name__=='__main__':
    for boss in [False,True]:draw(boss)
