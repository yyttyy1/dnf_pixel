"""Reproducible composition sketches, using our own study brushes, never input images."""
import math as m
from pathlib import Path
from random import Random
import sys
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(OUT.parent / 'studies'))
import flora, houses, landmarks, town

NEAREST = Image.Resampling.NEAREST
def pal(s): return ['#'+x for x in s.split()]
def dot(p): return tuple(round(u) for u in p)
SAND = pal('dbb97d ecc98b f0d599 f8dfa7 f9e3af')
PAVE = [pal(x) for x in ('a68a55 887d52 b9b27c e3d39b', 'af9459 928659 c9bd8d ebdbab',
    '999050 76764d a6a575 d6c995','b89b60 9c855b caba82 eee0a6')]
LIME = [pal(x) for x in ('816648 a38460 d4b682 f3deaa', '937751 b29168 e0c48f f8e4b3')]
SLATE = [pal(x) for x in ('445144 526454 919474 c3bc8e','445d50 63725e a2a57d d7c99b')]

def slab(d, x, y, w, h, colors, r):
    # Tilted planes with individual broken shoulders and warm reflected light.
    outline = [(2,21),(17,6),(37,0),(69,0),(90,16),(99,32),(97,70),(81,94),
               (59,99),(20,92),(6,79),(0,47)]
    pp=[(x+round(u*w/100)+r.choice([0,0,1]),y+round(v*h/100)+r.choice([0,0,1])) for u,v in outline]
    a,b,c,e=colors
    for dy,col in ((3,a),(2,b),(0,c)):
        d.polygon([(u+(dy==3),v+dy) for u,v in pp],col)
    d.line(pp[0:4],e);d.line(pp[5:8],b)
    if w<11:return
    d.line((x+w//4,y+2,x+w//2,y+2),e)
    d.line((x+1,y+4,x+1,y+h//2),e)
    if r.random()<.25:d.line((x+w-7,y+h-1,x+w-6,y+h-3,x+w-3,y+h-4),b)
    if r.random()<.52:
        u=x+r.randint(0,w-6);v=y+h+1
        d.line((u-1,v,u+4,v,u+6,v-1), '#859242',2)
        d.line((u-2,v-1,u+1,v,u+2,v-2),'#a6b945',2)
        d.line((u+1,v-1,u-1,v-3),'#c8ca5b')

def paving(im,r,steps):
    d=ImageDraw.Draw(im)
    for _ in range(2900):
        x=r.randrange(640);y=r.randrange(360)
        d.line((x,y,x+r.randint(2,6),y),r.choice(SAND[1:4]),r.choice([1,2]))
    for row in range(-1,17):
        x=-r.randrange(40)
        while x<640:
            y=row*22+r.randrange(3)
            w=r.randint(15,23);h=r.randint(12,16)
            step=steps and y<212 and x<420
            slab(d,x,y,w,h,r.choice(LIME if step else PAVE),r)
            x+=w+r.randint(4,6)
            if r.random()<.88:
                size=r.randrange(6,10)
                slab(d,x,y,size,6,r.choice(PAVE),r)
                slab(d,x+r.randrange(3),y+11,r.randint(3,6),4,r.choice(PAVE),r)
                x+=size+4
            for dy in [8,18]:
                a=x-r.randint(3,11);b=y+dy
                d.line((a,b,a+2,b),'#c5a46a',2);d.line((a,b,a+1,b),'#f7dfa4')

def medallion(im,r):
    # A communal paved court; the centre is walkable, not a fountain or a quest marker.
    d=ImageDraw.Draw(im)
    cx,cy=253,211
    def pt(a,s):return dot((cx+m.cos(a)*s,cy+m.sin(a)*s*.48))
    for s,t,n,p in [(83,78,44,PAVE),(77,61,32,LIME),(60,57,38,PAVE),(56,41,19,LIME),
                     (40,23,13,LIME),(22,0,7,LIME)]:
        for i in range(n):
            a=2*m.pi*(i/n+s/57); b=a+2*m.pi/n
            path=[pt(a,s),pt((a+b)/2,s),pt(b,s),pt(b,t),pt(a,t)]
            col=r.choice(p)
            d.polygon(path,fill=col[2],outline=col[1]);d.line(path[0:2],col[3])
    # The abstract petal pattern repeats the little curved mouth of a bronze bell.
    for i in range(8):
        a=m.pi*i*.25
        edge=[pt(a+delta,s) for delta,s in [(0,8),(-.27,24),(-.22,31),(0,37),(.22,31),(.27,24)]]
        d.polygon(edge,fill='#bb925f',outline='#a38760');d.line(edge[2:5],'#f3daa0')
    for s,col in [(12,'#907853'),(10,'#f5d186'),(6,'#c2925c')]:d.polygon([pt(i*m.pi/6,s) for i in range(12)],col)

def stairs(im,r,x,y,w,n):
    d=ImageDraw.Draw(im)
    for j in range(n):
        l=x-j;u=x+w+j;v=y+j*6
        for h,col in enumerate(pal('ffedbc ecd6a2 e5c896 d8b982 a88661 917257')):
            d.line((l,v+h,u,v+h),col)
        for a in range(l+8+12*(j%2),u-4,24):
            d.line((a,v,a-1,v+4),'#b5966a');d.line((a+1,v,a,v+3),'#fce8b0')
            d.line((a-5,v+2,a-2,v+2),'#eed6a5')
        for a in (l-10,u):slab(d,a,v-2,10,6,r.choice(SLATE),r)

def terraces(im,r):
    d=ImageDraw.Draw(im)
    # Worn, shallow ramp aprons between the different flights. No vertical cut.
    for y,l,u in [(161,62,364),(216,147,463)]:
        for j in range(3):
            for x in range(l-4*j,u,15):slab(d,x,y+j*8,14,7,r.choice(LIME),r)
    for x,y,w,n in [(77,161,97,4),(286,161,67,4),(163,215,144,5),(337,215,101,5)]:
        stairs(im,r,x,y,w,n)
    for x in [187,276,358,151,449]:
        v=186 if x in [187,276,358] else 245
        for j in range(3):slab(d,x-6,v-9*j-7,10,6,r.choice(SLATE),r)

def river(im,r,steps):
    def banks(y):
        c=(35+7*m.cos(y/46)+5*m.sin(y/16)) if not steps else 31+3*m.sin(y/14)
        w=(21 if not steps else 26)+2*m.sin(y/15)
        mouth=max(0.,min(1.,(23-abs(y-247))/13))
        return round(c-w+mouth*(33-c+w)),round(min(60,c+w)*(1-mouth)+mouth*91)
    d=ImageDraw.Draw(im)
    for y in range(360):
        a,b=banks(y)
        for k,col in [(-7,'#727445'),(-3,'#525f48'),(0,'#245362'),(2,'#21727a'),(5,'#259da0'),(10,'#3cb9b5')]:
            d.line((a+k,y,b-k,y),col)
        for k in range(4):
            x=r.randint(a+2,b-7)
            d.line((x,y,min(b-3,x+r.randrange(3,13)),y),r.choice(pal('309a9f 41c0b9 71dad0 46b5b0 399ea4')))
    for y in range(2,365,10):
        if 228<y<267: continue
        for i,x in enumerate(banks(y)):
            slab(d,x-6,y-6,r.randint(9,14),r.randrange(7,10),r.choice(SLATE),r)
            if r.random()<.28:flora.draw(im,'reeds',x+(5 if i else -4),y,r.randrange(2352))
    if not steps:return
    # Mountain spring from the north, kept behind the boundary of the upper court.
    for y in range(30):
        u=int(376+.9*m.cos(y/2))
        d.line((29,y,u,y), '#257a84' if y>21 else '#30adaf')
        for j in range(25):
            x=r.randint(35,u);d.line((x,y,x+r.randint(3,12),y),r.choice(pal('2198a0 5bcabe 90e4c8 2f9da8')))
    for x in range(52,389,12):slab(d,x,23+r.randrange(4),12,8,r.choice(SLATE),r)
    for y in [40,96,161,274]:
        a,b=banks(y)
        for x in range(a-5,b+5,11):slab(d,x,y-4,11,10,r.choice(SLATE),r)
        for x in range(a+5,b-4):
            h=r.randrange(15,22)
            d.line((x,y-3,x-1,y+h),'#1d737f')
            d.line((x,y-4,x,y+h-4),r.choice(pal('6ccec7 a4e2cf 409daa 57bdbb')))
            d.line((x,y-4,x,y), '#cfefda')
            if x%4==1:
                d.line((x-2,y+h,x+5,y+h-1),'#83ded1',3)
                d.line((x-1,y+h-1,x+1,y+h-1),'#e4f4cf')
    wheel(im,35,125)

def wheel(im,x,y):
    # Waterwheel over the non-playable western strip. Two offset rings and oak paddles.
    d=ImageDraw.Draw(im)
    def pos(i,r,offset=0):
        t=2*m.pi*i/12-.2
        return dot((x+offset+r*m.cos(t),y+r*m.sin(t)*.93))
    for i in range(12):
        a,b=pos(i,20,5);d.line((x+5,y,a,b),'#1d5360',6)
    for dx in [5,0]:
        for i in range(12):
            a,b=pos(i,20,dx);u,v=pos(i+1,20,dx)
            d.line((x+dx,y,a,b),'#552e2c',5);d.line((x+dx,y,a,b),'#bf7542',3)
            d.line((x+dx,y-1,a,b-1),'#e7a04d')
            d.line((a,b,u,v),'#502b31',7);d.line((a,b,u,v),'#a15436',5)
            d.line((a,b-2,u,v-2),'#edac58');d.line((a,b+1,u,v+1),'#592f30');d.line((a,b,a+1,b),'#ffe68e')
            if dx==5:
                d.polygon([pos(i,19),pos(i,25),pos(i,25,6),pos(i,19,6)],'#804027',outline='#46262b')
                d.line([pos(i,24),pos(i,24,6)],'#da9150')
    for k,h in enumerate(['#452732','#75382f','#ce7343','#fbb651','#ffe37d','#79503e']):
        d.polygon([pos(i,7-k) for i in range(12)],h)
    for i,j in [(-20,20),(-11,22),(-3,23),(7,24),(11,19)]:
        d.line((x+i,y+j,x+i+6,y+j),'#8ae1cb',2);d.line((x+i,y+j-1,x+i+3,y+j-1),'#eaf6d9')

def lantern(im,x,y):
    body,h=landmarks._sprite('lamp')
    body=body.copy()
    for j in range(6,22):
        for i in range(4,15):
            rr,g,b,a=body.getpixel((i,j))
            if a and rr>100:
                # Unlit vermilion silk with dark ribs; save light for the quest.
                body.putpixel((i,j),(min(212,int(rr*.82)),44+int(g*.16),43+int(b*.14),a))
    im.alpha_composite(body,(x-body.width//2,y-h))

def flag(im,x,y,tone='teal',h=37):
    d=ImageDraw.Draw(im);p=pal('2e353e 255960 3e7d75 6db596 e3da92' if tone=='teal' else '513043 91364a c74a41 e87d49 ffe28f')
    d.line((x,y,x,y-h),'#452c32',3);d.line((x-1,y,x-1,y-h),'#b87346')
    y-=h;d.line((x-2,y+1,x+12,y+1),'#482c38',3);d.line((x-2,y,x+12,y),'#f5bc68')
    for j in range(23):
        s=round(1.4*m.sin(j*.32))
        a=x+2+s
        d.line((a,y+2+j,a+8,y+2+j),p[0]);d.line((a+1,y+2+j,a+7,y+2+j),p[2 if j<10 else 1]);d.line((a+2,y+2+j,a+3,y+2+j),p[3]);
        if j in [2,20]:d.line((a+1,y+2+j,a+7,y+2+j),p[4])
    d.polygon([(x+6,y+8),(x+9,y+12),(x+6,y+16),(x+3,y+12)],p[4])
    d.line((x+6,y+10,x+6,y+14),p[1]);d.line((x+4,y+12,x+8,y+12),p[1])

def wing_tops(im,steps):
    # The roofs sit on stepped side walls, rather than on a single front plane.
    for x,y,w,h,p in ([(83,70,35,47,houses.red),
            (341,72,54,46,houses.red),(398,94,62,50,houses.jade),(488,141,64,58,houses.red)]
            if steps else [(55,82,40,44,houses.red),(149,77,36,49,houses.red),
            (275,86,54,48,houses.red),(373,113,64,47,houses.gold),(513,153,61,68,houses.red)]):
        a=houses.Painter(w+10,h+8)
        a.wall(9,17,w-8,h-13);a.window(15,22,max(9,w-24),h-31)
        a.roof(w//2+5,6,w//2-7,w//2,12,p,2)
        im.alpha_composite(a.im,(x-4,y))

def architecture(im,steps):
    wing_tops(im,steps)
    for k,x,y in [('dojo',118,137),('forge',329,138),('store',436,172),('inn',518,229),('board',232,176)]:
        temp=Image.new('RGBA',im.size);houses.draw(temp,k,x,y)
        if steps and k in ['forge','store','inn']:
            origin,replacement={'forge':(houses.blue,houses.red),'store':(houses.gold,houses.jade),'inn':(houses.jade,houses.gold)}[k]
            lut={bytes.fromhex(u):bytes.fromhex(v) for u,v in zip(origin,replacement)}
            for j in range(y-90,y):
                for i in range(x-50,x+50):
                    px=temp.getpixel((i,j));q=lut.get(bytes(px[:3]))
                    if q:temp.putpixel((i,j),(*q,px[3]))
        im.alpha_composite(temp)
    for k,x,y in [('clock',583,153),('bridge',71,265),('wall',562,263)]:landmarks.draw(im,k,x,y)
    # Split the entrance into two cantilevered half-roofs. Leave a view of the return point.
    gate,_=landmarks._sprite('gate')
    for sign in [-1,1]:
        x=318+55*sign
        half=gate.crop((0,0,52,72) if sign<0 else (98,0,150,72))
        if sign>0:half=half.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        wing=Image.new('RGBA',(63,72));wing.alpha_composite(half)
        wing.alpha_composite(half.crop((0,0,26,23)).transpose(Image.Transpose.FLIP_LEFT_RIGHT),(37,0))
        if sign>0:wing=wing.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        im.alpha_composite(wing,(x-(29 if sign<0 else 34),242))
    for x,y,c in [(58,132,'teal'),(162,131,'teal'),(240,307,'red'),(386,307,'red')]:flag(im,x,y,c)
    for x,y in [(82,133),(177,138),(200,175),(285,138),(458,165),(478,227),(606,145),(263,306),(373,306)]:lantern(im,x,y)
    for x,y in [(379,166),(394,174),(500,224),(365,135)]:town.cask(im,x,y)

def compose(steps):
    r=Random(2713 if steps else 915)
    im=Image.new('RGBA',(640,360),SAND[2]);paving(im,r,steps)
    items=[]
    def put(k,x,y):items.append((y,x,k))
    def grove(x,y,n,dx=32):
        for i in range(n):
            u=x+i*dx+r.randint(-4,4); v=y+r.randint(-6,5)
            put('tree',u,v);put('bush',u-10,v+5);put('bush',u+8,v+6)
    def flowers(x,y,counts,colors):
        for j,count in enumerate(counts):
            a=x-(count*15)//2+r.randint(-2,2);t=y+j*13
            town.garden(im,r,a-2,t-14,count*15+3,14,True)
            for i in range(count):put(colors[j%len(colors)],a+7+i*15,t+r.randrange(3))
    def beds(x,y,n):
        for j in range(n): put('bush',x+j*18,y+r.randrange(5))
    def deck(x,y,n):
        for j in range(n):put('stump',x+j*17,y+r.randrange(3))
    for x,y,w,h in [(0,0,670,46),(70,37,118,88),(278,30,120,100),(552,35,90,110),
                 (621,100,50,260),(-5,331,285,62),(365,330,290,50)]:town.garden(im,r,x,y,w,h)
    if not steps:
        grove(80,31,17);grove(99,18,16);grove(594,62,2)
        flowers(224,41,[6,5,5],['gold','gold','pink']);beds(191,85,5)
        flowers(459,44,[8,7,6],['red','red','gold']);beds(407,87,7)
        flowers(231,138,[5,6,6],['red','pink']);flowers(106,193,[4,5,4],['pink','red']);beds(79,180,4)
        flowers(149,292,[7,8,7,5],['gold','red','red','pink']);deck(96,277,6)
        flowers(476,309,[6,8,7,8],['red','pink','gold']);beds(427,295,7)
        flowers(634,193,[2,2,2,1],['pink','red']);flowers(437,270,[4,5],['gold','red']);deck(213,292,2)
        put('bench',165,219);grove(530,332,4);grove(502,377,4)
    else:
        grove(380,39,9);grove(590,61,3);grove(489,62,2)
        beds(152,54,3);flowers(228,60,[4,5,6],['gold','gold','red']);beds(200,105,4);flowers(214,141,[4,4,3],['red','pink'])
        flowers(403,54,[6,5,4],['gold','pink']);flowers(97,207,[4,4],['gold','red'])
        flowers(580,310,[5,7,9,10],['red','gold','pink','pink']);grove(434,362,3)
        flowers(119,302,[4,5,3],['pink','red']);flowers(634,198,[2,2,2],['pink','red']);grove(149,351,3)
        deck(85,284,4);deck(518,307,4);put('bench',438,292);put('bench',195,294)
        flowers(468,109,[4,4,3],['gold','red']);beds(435,93,6)
    grove(210,368,3);grove(380,375,4);grove(72,365,3)
    for y in [80,137,192,233,304,353]:put('tree',642,y)
    for y in [91,150,203,303,359]:put('tree',-13,y)
    river(im,r,steps)
    if steps:terraces(im,r)
    else:medallion(im,r)
    def plant(subset):
        for y,x,k in sorted(subset):
            if k=='bench':town.bench(im,x,y)
            else:flora.draw(im,k,x,y,r.randrange(34546))
    plant(it for it in items if it[0]<=227)
    architecture(im,steps)
    plant(it for it in items if it[0]>227)
    return im.convert('RGB').quantize(256,dither=Image.Dither.NONE)

if __name__=='__main__':
    for name in ['a','b']:
        art=compose(name=='b');art.save(OUT/f'concept-{name}.png')
        art.resize((1280,720),NEAREST).save(OUT/f'concept-{name}-2x.png')
