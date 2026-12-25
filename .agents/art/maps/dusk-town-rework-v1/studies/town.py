"""Original Dusk Town colour studies. Native art pixels, no sampled textures."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from math import sin, cos, hypot
from random import Random
import sys
sys.dont_write_bytecode=True
import flora, houses, landmarks
OUT=Path(__file__).resolve().parent
W,H=640,360

def stone(d,x,y,w,h,pal,r):
    # Hand-cut octagons: asymmetric shoulders and a shallow front bevel.
    l=w//4; a,b,c,e=[r.randint(1,max(1,l)) for _ in range(4)]
    m=max(1,h//4)
    pts=[(x+a,y),(x+w-b,y),(x+w,y+m),(x+w-1,y+h-m),(x+w-c,y+h),(x+e,y+h),(x,y+h-m),(x,y+m)]
    d.polygon([(i+1,j+2) for i,j in pts],pal[0]);d.polygon([(i,j+1) for i,j in pts],pal[1]);d.polygon(pts,pal[2]);d.line(pts[6:]+pts[:2],pal[3]);d.line(pts[2:5],pal[1]);
    if w>11:
        d.line((x+a,y+1,x+a+w//4,y+1),pal[3]);d.line((x+w-c-3,y+h-1,x+w-c,y+h-1),pal[1])
        if r.random()<.4: d.line((x+3,y+m+2,x+5,y+m+2),pal[3])

def colors(s):return ['#'+v for v in s.split()]
P=[colors(s) for s in ['998950 827e57 b4ae87 d6c99f','94834f 837952 bcb58e e1d6a9','ac9056 968560 c6b88f e6d6a6','93904d 757953 a7aa7f d2c899']]
R=colors('364e4f 576661 888b76 c5c393')

def terrain(b,r):
    im=Image.new('RGBA',(W,H),'#ded08e');d=ImageDraw.Draw(im)
    for _ in range(3200):
        x,y=r.randrange(W),r.randrange(H);w=r.randint(1,6)
        d.line((x,y,x+w,y),r.choice(['#d6c383','#ead797','#e5d693']))
    # A staggered cobbled surface, with loose smaller stones in the gutters.
    for row in range(-1,18):
        y=row*22; x=-30+r.randrange(25)
        while x<W:
            w=r.randrange(14,25);h=r.randrange(12,18);dy=r.randrange(4)
            stone(d,x,y+dy,w,h,r.choice(P),r)
            if r.random()<.8:
                k=x+r.choice([2,w-6]);t=y+h+dy
                d.line((k,t,k+5,t),'#849332',2);d.line((k+1,t+1,k+4,t+1),'#a6b548')
                d.line((k-1,t-2,k+1,t),'#96a132');d.line((k+4,t,k+6,t-2),'#98ae44')
                d.line((k+1,t,k+2,t),'#c5c54d')
            x+=w+4
            if r.random()<.83:
                stone(d,x,y+r.randint(0,3),r.randint(4,8),6,r.choice(P),r);stone(d,x+r.randint(-1,3),y+r.randint(11,13),r.randint(3,6),r.randint(3,5),r.choice(P),r);x+=12
            for i in range(2):
                k=x-r.randrange(2,15);d.line((k,y+19,k+r.randrange(1,3),y+19),r.choice(['#bca568','#efdfaa']))
    return im

def stream(im,b,r):
    d=ImageDraw.Draw(im);water=Image.new('L',im.size);w=ImageDraw.Draw(water)
    if not b:
        points=[(43+round(6*sin(y/30)+6*sin(y/91)+10*sin((y-172)/48)),y) for y in range(-50,415)]
    else:
        points=[(201+round(6*sin(y/33)),y) for y in range(-30,151)]
        points+=[(198-round(68*(1-cos(i/80))),150+round(65*sin(i/80))) for i in range(126)]
        points+=[(x,215+round(5*sin((x-130)/30))) for x in range(130,-50,-1)]
    for width,col in [(65,'#98a647'),(59,'#74774b'),(52,'#506855'),(47,'#236574'),(40,'#278f98'),(28,'#35b4b9')]:
        d.line(points,col,width=width,joint='curve')
    w.line(points,255,width=45,joint='curve')
    for _ in range(7600):
        x,y=r.randrange(W),r.randrange(H)
        if water.getpixel((x,y)):
            q=r.choice(['#218a9c','#5ccec3','#b4efd0','#46bdbc','#3aa8b2']);d.line((x,y,x+r.randrange(2,11),y),q)
            if r.random()<.23:d.line((x+2,y+1,x+5,y+1),q)
    for n in range(6,len(points)-6,10):
        x,y=points[n];u,v=points[n+5];p,q=points[n-5];a=u-p;c=v-q; length=hypot(a,c) or 1
        for sign in (-1,1):
            t=r.randint(24,28)*sign/length;xx=x+round(t*c);yy=y-round(t*a)
            stone(d,xx-6,yy-5,r.randint(9,14),r.randint(6,10),R,r)
            if r.random()<.23:flora.draw(im,'reeds',xx,yy+4,n)
    return im


def garden(im,r,x,y,w,h,soil=False):
    """Broken turf verges around the beds; thin raised ochre front lip."""
    d=ImageDraw.Draw(im)
    tones=colors('664438 946640 b28845 99683a b5844a d6a651' if soil else
                 '887338 a39440 b5ba49 a4ad3c caca5b e7dc72')
    for j in range(-2,h+4,2):
        z=max(0,6-min(j,h-j))
        left=x+z+r.randint(-2,1);right=x+w-z+r.randint(-1,2)
        d.rectangle((left,y+j,right,y+j+1),tones[0 if j>h+1 else 1 if j>h-2 or j<1 else 2])
        for _ in range(w//9):
            u=r.randint(left,right);v=y+j+r.randrange(2)
            d.line((u,v,u+r.randint(1,4),v),r.choice(tones[2:5]))
    for _ in range(w*h//98):
        u=r.randrange(x+4,x+w-4);v=r.randrange(y+4,y+h)
        d.line((u-2,v-1,u,v+1,u+2,v-2),tones[3]);d.line((u,v-2,u,v),tones[5])


def terrace(im,r,x,end,y,cx,width):
    """Golden limestone courses, handrail caps and worn broad steps."""
    d=ImageDraw.Draw(im)
    low,high=cx-width//2,cx+width//2
    for a,b in ([(x,low),(high,end)] if width else [(x,end)]):
        d.rectangle((a,y,b,y+23),'#86744c')
        for j in range(3):
            left=a
            while left<b-3:
                size=min(b-left,r.randint(11,18))
                stone(d,left,y+3+j*6,size,5,r.choice([R,P[0],P[3]]) if j else P[3],r)
                left+=size
        for u in range(a,b-3,17):stone(d,u,y-3,min(16,b-u),6,P[1],r)
    if not width:return
    for j in range(6):
        for a,c in enumerate(['#ede1b5','#d3c99d','#c0ad81','#8a754d']):
            t=y+j*4+a
            d.line((low-j,t,high+j,t),c)
            for k in range(low+8+(j%2)*12,high,24):d.point((k,t),'#968767')
        for u in [low-j-7,high+j]:stone(d,u,y+j*4-3,7,6,P[3],r)


def bench(im,x,y):
    layer=Image.new('RGBA',(38,22))
    a=landmarks.Pen(layer)
    w=landmarks.W
    a.shade(1,19,18,2)
    for i in [-13,10]:
        a.r(w[0],i,2,i+3,19);a.r(w[4],i+1,2,i+2,18)
    for j,row in enumerate([3,7,12,15]):
        span=15 if j<2 else 17
        a.r(w[0],-span,row-1,span,row+3)
        a.r(w[4],1-span,row,span-1,row+2);a.h(w[6],1-span,span-1,row)
        a.h(w[2],1-span,span-1,row+2)
        a.h(w[5],-8+j,-4+j,row+1)
        for i in [-12,11]:a.h(w[1],i,i,row+1)
    im.alpha_composite(layer,(x-19,y-21))


def cask(im,x,y):
    layer=Image.new('RGBA',(19,22));a=landmarks.Pen(layer)
    a.shade(0,20,9,2)
    a.stamp(landmarks.W,-7,0,'''
        ...000000000... .0066555555400. .0654444444430.
        065323332333240 065444444444330 046666655555430
        003333333333200 065445444343230 065345434342230
        054345434342230 054345434342230 054345434342230
        054345434342230 054345434342230 043345434342220
        003333333333200 064333333333320 .0433533434220.
        .0033533434200. ...000000000...''')
    for j in (6,15):
        a.h(landmarks.S[1],-7,7,j);a.h(landmarks.S[3],-6,5,j)
        a.h(landmarks.S[5],-5,-2,j)
    im.alpha_composite(layer,(x-9,y-21))


def study(b=False):
    r=Random(2176 if b else 1281)
    im=terrain(b,r)
    items=[]
    def add(kind,x,y):items.append((y,x,kind))
    def run(kind,x,y,n,step=16,dy=0,drift=1):
        for i in range(n):add(kind,x+i*step,y+i*dy+r.randint(-drift,drift))
    def beds(x,y,n,rows):
        garden(im,r,x-10,y-13,16*n+4,14*len(rows)+2,True)
        for i,tone in enumerate(rows):run(tone,x+i%2*2,y+14*i,n)
    def grove(x,y,n):
        run('tree',x,y,n,39,drift=5)
        run('bush',x-11,y+7,n*2,20,drift=3)

    # Set the tree line in successive rows so the bright sky edge is cropped.
    garden(im,r,-20,-8,685,64)
    for left,n in ([(0,5),(254,11)] if b else [(-14,1),(90,15)]):
        run('tree',left,17,n,40,drift=6)
        grove(left+10,43,n)
    if b:
        terrace(im,r,239,641,153,412,76)
        terrace(im,r,-4,172,156,0,0)
        garden(im,r,241,42,366,53)
        garden(im,r,0,44,157,57)
        garden(im,r,482,189,177,55)
        garden(im,r,-20,245,199,61)
        garden(im,r,-5,300,64,65)
        garden(im,r,234,182,112,31)
        garden(im,r,247,300,101,72)
        garden(im,r,473,303,190,76)
        for k,x,y in [('dojo',85,129),('clock',510,139),('inn',315,117),
                      ('forge',560,263),('board',305,222),('store',108,335),
                      ('gate',410,325),('bridge',197,151),('wall',568,169)]:add(k,x,y)
        for x,y in [(13,108),(143,117),(256,113),(375,119),(456,119),(566,105),
                    (632,257),(495,259),(252,221),(157,322),(321,332),(499,332)]:add('lamp',x,y)
        beds(28,140,3,['red']);beds(134,145,2,['gold'])
        run('bush',20,168,3,20);run('stump',92,165,4,19)
        beds(403,61,4,['red','pink','pink']);run('bush',399,101,4,21)
        run('tree',595,96,2,37,drift=6);beds(588,108,4,['gold','red','red'])
        run('bush',240,56,3,2,19);beds(241,116,2,['pink'])
        beds(261,186,6,['red','red']);run('bush',475,183,3,21)
        add('tree',617,198);add('tree',506,223);run('stump',475,233,2,18)
        run('bush',181,285,2,22);add('bench',210,257);add('bench',610,159)
        run('cask',132,343,3,15);add('cask',152,354)
        beds(619,216,2,['gold','gold','red','red']);run('stump',155,275,3,20)
        grove(3,300,2);beds(9,315,3,['pink','pink','red','red'])
        run('bush',82,266,4,20);add('tree',170,320)
        beds(189,315,5,['gold','gold','pink','pink']);grove(285,344,2)
        run('stump',238,292,4,20);run('bush',297,305,3,21)
        beds(482,307,6,['red','pink','pink']);grove(593,333,2)
        run('bush',482,360,6,20)
    else:
        garden(im,r,84,38,540,80)
        garden(im,r,169,122,115,51)
        garden(im,r,606,118,42,121)
        garden(im,r,422,102,120,42)
        garden(im,r,44,302,237,68)
        garden(im,r,375,305,300,64)
        garden(im,r,560,196,87,64)
        garden(im,r,200,268,76,42)
        garden(im,r,362,264,80,52)
        for k,x,y in [('dojo',118,143),('clock',580,156),('inn',520,232),
                      ('forge',334,143),('board',232,179),('store',432,174),
                      ('gate',318,286),('bridge',60,265),('wall',562,268)]:add(k,x,y)
        for x,y in [(84,157),(166,151),(290,146),(480,126),(538,118),
                    (616,158),(472,232),(182,179),(173,299),(446,303)]:add('lamp',x,y)
        beds(187,59,6,['gold','gold','pink']);run('bush',187,110,5,21)
        beds(394,58,6,['red','red','gold']);run('bush',390,107,6,21)
        add('tree',520,83);run('bush',625,84,5,0,20)
        run('tree',169,45,2,116,drift=5);run('tree',440,32,2,169,drift=6)
        beds(494,120,3,['pink','pink']);run('stump',370,146,2,18)
        run('bush',197,142,4,22);beds(192,159,5,['red','red'])
        add('tree',625,212);beds(586,218,4,['gold','pink','pink'])
        run('bush',100,202,3,20);beds(102,214,4,['pink','pink'])
        add('bench',178,228);add('bench',493,282)
        add('cask',388,170);add('cask',377,172);add('cask',392,182)
        run('stump',93,284,4,19);beds(100,301,5,['gold','red','red'])
        add('tree',66,341);run('bush',98,359,5,21)
        beds(214,286,3,['gold','gold']);run('stump',192,297,1)
        beds(395,285,3,['red','red']);run('bush',469,302,4,21)
        beds(464,319,6,['pink','gold','gold','pink']);grove(580,340,3)
        grove(196,358,3);grove(380,353,2)
        run('tree',-16,80,3,0,45);run('tree',-16,331,2,3,44)

    stream(im,b,r)
    for seed,(y,x,k) in enumerate(sorted(items)):
        if k in flora.SIZES:flora.draw(im,k,x,y,seed)
        elif k=='bench':bench(im,x,y)
        elif k=='cask':cask(im,x,y)
        elif k in ('dojo','inn','forge','store','board'):houses.draw(im,k,x,y)
        else:landmarks.draw(im,k,x,y)
    return im.convert('RGB').quantize(256,dither=Image.Dither.NONE)


if __name__=='__main__':
    for name in ('a','b'):
        pic=study(name=='b')
        pic.save(OUT/(name+'.png'))
        pic.resize((W*2,H*2),Image.Resampling.NEAREST).save(OUT/(name+'-2x.png'))
