"""Lantern Walk. Native 1:1 pixel masters, local lighting and tiled export. No input art."""
import json
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageColor

SOURCE = Path(__file__).resolve().parent
ART = SOURCE.parent / 'Art'
ART.mkdir(exist_ok=True)
rng = random.Random(4614)
pick = rng.choice
ink, violet, ox, sienna, tan, gold, pale, white = '#251c37 #46304c #703c44 #ae5545 #d9814e #ffb957 #ffe88e #fffcd6'.split()
marine, jade, teal, mint = '#13314b #165968 #27968b #87efd6'.split()


def begin(size=(640,360)):
    global im, d
    im = Image.new('RGBA',size)
    d = ImageDraw.Draw(im)


def box(x,y,w,h,c):
    if w>0 and h>0:
        d.rectangle((x,y,x+w-1,y+h-1),fill=c)


def ln(points,c,w=1):
    d.line(points,fill=c,width=w)


def oval(x,y,a,b,c):
    d.ellipse((x-a,y-b,x+a,y+b),fill=c)


def poly(points,c):
    d.polygon(points,fill=c)


def blend(a,b,f):
    return tuple(round(x+(y-x)*f) for x,y in zip(ImageColor.getrgb(a),ImageColor.getrgb(b)))


def glow(x,y,rx,ry,power,light=(255,130,36)):
    # Add a quantized falloff to visible surfaces only. Transparent borders stay clear.
    px=im.load()
    for j in range(max(0,y-ry),min(im.height,y+ry+1)):
        for i in range(max(0,x-rx),min(im.width,x+rx+1)):
            p=px[i,j]
            if not p[3]: continue
            w=round(max(0,1-((i-x)/rx)**2-((j-y)/ry)**2)**2*power*24)/24
            px[i,j]=tuple(min(255,v+round(w*c)) for v,c in zip(p,light))+(p[3],)


def stamp(x,y,rows,palette,scale=1,flip=False):
    for j,row in enumerate(rows):
        for i,s in enumerate(row[::-1] if flip else row):
            if s!='.': box(x+scale*i,y+scale*j,scale,scale,palette[s])


metal=dict(zip('Xrwobgypmcht',[ink,violet,ox,sienna,tan,gold,pale,white,marine,jade,teal,mint]))
def pod(x,y,cool=False):
    pal=dict(metal)
    if cool: pal.update(o=jade,b=teal,g='#51c6ae',y=mint)
    stamp(x-5,y,['...XggX...','..XwXwXX..','.XboggoXX.','XogygbyboX','XbyyygybbX',
                 'XgyppgybgX','XgyppgybgX','XbyyygyboX','XogygbyboX','.XboggoXX.','..XwXwXX..',
                 '....gb....','....wo....','...bbb....','...gob....'],pal)


def sky():
    for j in range(142): box(0,j,640,1,blend('#212247','#80729a',j//5/28))
    glow(203,52,72,59,.36,(115,170,236))
    oval(203,52,24,24,'#fce6af'); oval(207,48,18,18,'#fff5ca')
    for x,y,w in [(146,65,26),(221,46,21),(200,60,13),(394,35,36),(74,17,13)]:
        box(x-w,y,w*2,2,'#9283ac'); box(x-w//2,y-3,w,3,'#7e75a0'); box(x+4,y+4,w+3,1,'#ad8fa9')
    for _ in range(79):
        x,y=rng.randrange(640),rng.randrange(84)
        if abs(x-203)>25: box(x,y,1,1,pick(['#dfbda4','#91a3cf']))
    for j,t in enumerate(['#514e7d','#393960','#282846']):
        for x in range(-15,665,6):
            h=round(58+19*j+14*math.sin(x/32+j*2)+rng.randrange(-7,6))
            poly([(x-17,135),(x-3,h+13),(x,h),(x+2,h),(x+14,135)],t)
    for x,y in [(163,30),(240,29),(410,51),(464,19),(176,83),(390,65),(140,58)]:
        box(x-2,y,5,6,ox); box(x-1,y,3,5,tan); box(x-1,y+2,2,3,pale)
        glow(x,y,10,12,.3)
    for y in range(112,360): box(0,y,640,1,blend('#365375','#142443',(y-112)//8/32))
    for _ in range(600):
        x,y=rng.randrange(640),rng.randrange(113,360)
        box(x,y,rng.randrange(2,17),1,pick(['#263c5a','#33516d','#25506d']))
    for x in (29,140,303,487,611):
        for y in range(317,360,3):
            box(x+rng.randrange(-11,8),y,rng.randrange(3,18),1,pick([sienna,tan,gold,'#7d5256']))
    im.save(SOURCE/'water.png')


def beam(x,y,h,width=8):
    box(x,y,width,h,ink); box(x+1,y,width-3,h,sienna); box(x+2,y,1,h,tan)
    box(x+width-3,y,2,h,ox)
    for b in (y+2,y+h-6):
        box(x-1,b,width+2,5,ink); box(x,b+1,width,2,ox); box(x+1,b+1,width-3,1,gold)


def roof(cx,y,width,height,colors):
    # A curved eave: narrow ridge tiles fan out, every third course has a brass stop.
    shade,mid,lit,edge=colors
    half=width//2
    def z(x): return round(8*max(0,(abs(x-cx)/half-.66)*3)**2)
    def edge_y(x): return y+height-z(x)
    for x in range(cx-half,cx+half):
        floor=edge_y(x)
        box(x,floor-2,1,10,ink); box(x,floor+2,1,4,ox)
        box(x,floor+2,1,1,tan); box(x,floor+5,1,1,sienna)
    for x in range(cx-half,cx+half,6):
        top=cx+int((x-cx)*.67)
        for k in range(7):
            xx=x+k
            start=top+int(k*.67)
            ln([(start,y),(xx,edge_y(xx))],[shade,mid,lit,mid,mid,mid,shade][k])
        for j in range(4,height,5):
            xx=round(top+(x-top)*j/height)
            yy=y+j-round(z(x)*j/height)
            box(xx,yy,6,1,shade); box(xx+1,yy-1,2,1,edge)
        box(x,edge_y(x)-1,6,3,ink);box(x+1,edge_y(x)-1,4,2,mid)
        box(x+2,edge_y(x)-1,2,1,edge)
    for dx in (-half,half):
        x=cx+dx; b=edge_y(x)
        oval(x,b,4,4,ink);oval(x,b,3,3,tan);oval(x-1,b-1,1,1,pale);box(x,b+1,2,1,ox)
        ln([(x,b-2),(x,b-7),(x+(4 if dx>0 else -4),b-10)],gold,2)
    w=int(half*.7)
    for k,c in enumerate([ink,edge,lit,shade,ink]): box(cx-w,y-4+k,w*2,1,c)
    for x in (cx-w,cx+w):
        oval(x,y-5,3,3,ink);oval(x,y-5,2,2,gold);box(x,y-6,2,1,pale)


def house(cx,y,w,colors):
    x=cx-w//2
    box(x-3,y,w+6,142-y,ink); box(x,y,w,132-y,ox)
    for i in range(x+5,x+w-7,10):
        box(i,y+18,8,108-y,ink);box(i+1,y+19,6,107-y,pick([tan,sienna,gold]))
        for b in range(y+21,127,7):
            box(i+1,b,6,1,ox);box(i+3,b,1,7,ox)
    for i in range(x+5,x+w-8,16):
        box(i,117,12,13,violet);box(i+2,118,7,9,ink);box(i+3,120,6,7,ox)
    for i in (x-3,cx-3,x+w-5): beam(i,y+11,125-y)
    for b in (y+22,114,131):
        box(x-4,b,w+8,4,ink);box(x-3,b+1,w+6,1,tan)
    roof(cx,y,w+26,22,colors)
    for i in (x+10,x+w-10):
        ln([(i,y+21),(i,y+32)],ink,2);pod(i,y+28);glow(i,y+34,20,22,.57)


def market():
    red=[ox,sienna,tan,gold]; blue=['#222841','#354883','#5a77a0','#acb4c8']; green=[marine,jade,teal,mint]
    house(36,13,108,blue); house(111,55,79,red)
    house(554,23,87,green);house(628,49,82,red)
    house(315,65,136,blue);roof(315,37,106,21,red)
    for x in (284,341): beam(x,63,18)
    box(296,55,38,18,ink);box(299,57,32,15,ox)
    for i in range(301,330,4): box(i,60,2,12,tan)
    oval(315,66,8,10,ink);oval(315,66,6,8,gold);oval(313,65,3,6,pale)
    glow(315,66,24,18,.41)
    for i in (13,68,575,620):
        beam(i-4,59,89); roof(i,67,32,10,red)
    for i in (52,150,244,385,504,589): beam(i-3,85,57)
    for a,b,mid,sag in [(0,147,17,19),(147,261,13,17),(261,377,10,12),(377,504,15,28),(504,640,10,20)]:
        def height(x): return mid+int(sag*(1-((x-(a+b)//2)/((b-a)/2))**2))
        for i in range(a,b): box(i,height(i),1,2,ink)
        for i in range(a+11,b,19):
            y=height(i);box(i,y,1,6,ink);pod(i,y+4,i%4==0);glow(i,y+10,16,18,.54)
    for x in (9,119,233,391,485,606):
        for j in range(23):
            i=x+rng.randrange(-24,24); b=rng.randrange(120,136)
            oval(i,b,6,4,marine);oval(i,b-1,5,3,jade);box(i-2,b-3,3,1,teal)
            if j%4==0: box(i,b-3,3,3,tan);box(i,b-4,2,2,gold)
    im.save(SOURCE/'market.png')


def deck():
    for x in (38,110,185,262,373,453,533,606):
        beam(x,298,49,14)
        for s in (-1,1):
            ln([(x+6,338),(x+6+s*32,300)],ink,9);ln([(x+6,338),(x+6+s*32,300)],ox,5)
    for j in range(3):
        box(18+j*5,302+j*6,604-j*10,7,ink);box(20+j*5,303+j*6,600-j*10,4,[sienna,ox,violet][j])
    box(19,130,602,177,ink)
    for j in range(15):
        y=132+11*j
        x0=23
        while x0<617:
            n=min(617-x0,rng.randrange(58,128))
            box(x0,y,n-1,11,'#452f44')
            box(x0,y,n-2,10,pick(['#78505a','#78535c','#80555b','#79505b']))
            box(x0+2,y,max(0,n-4),1,'#986268')
            for i in range(3):
                x=x0+rng.randrange(1,max(n-2,2)); w=min(n+x0-x-4,rng.randrange(4,31))
                box(x,y+3+i*2,w,1,pick(['#714c59','#855960']))
            if n>12:
                for x in (x0+2,x0+n-5): box(x,y+4,2,2,'#5a3e4e');box(x,y+4,1,1,'#aa6d66')
            x0+=n
    for y in (134,293):
        for i,col in enumerate([ink,tan,sienna,ox,ink]): box(21,y+i,599,1,col)
    for x in range(21,618,27):
        beam(x,289,14,7)
    for x in (24,614):
        for i,col in enumerate([ink,tan,sienna,ox,ink]): box(x+i,137,1,157,col)
        for y in range(145,286,30): beam(x-2,y,18,10)
    for y in (219,230):
        for i,c in enumerate(['#503445','#d58158','#76434d','#543649']): box(144,y+i,353,1,c)
        for x in range(149,495,17): box(x,y+1,2,1,'#ffca71')
    for x in (144,496):
        for y in (219,230): oval(x,y+1,4,3,ink);oval(x,y+1,3,2,tan);box(x-1,y,3,2,pale)
    for x in (34,137,311,502,611): glow(x,141,101,66,.16)
    im.save(SOURCE/'pier.png')


def foreground():
    for x0,x1 in [(12,110),(122,223),(429,520),(538,630)]:
        for y in (302,311):
            for k,c in enumerate([ink,tan,sienna,ox,ink]): box(x0,y+k,x1-x0,1,c)
        for x in range(x0+13,x1-5,17): beam(x-2,305,12,5)
        for x in (x0,x1):
            beam(x-4,292,29,10);oval(x,292,6,4,ink);oval(x,291,4,3,gold);box(x-2,289,3,2,pale)
    for x,y,cool in [(23,305,False),(74,318,True),(150,308,False),(207,321,False),(458,310,True),(572,320,False),(617,302,True)]:
        pod(x,y,cool);glow(x,y+8,16,19,.54)
    im.save(SOURCE/'rail.png')


def stand(paper,state):
    # Foot (40,76). Burnt-out: broken tether. Recovered: two cream ribbons crossing the stem.
    x,y=40,76
    oval(x,y,25,5,(28,18,33,104));oval(x,y-2,20,4,ink)
    oval(x,y-5,19,4,ox);oval(x,y-6,17,3,tan);oval(x,y-7,14,2,ink)
    beam(x-5,y-39,33,11)
    for j,c in enumerate([ink,gold,sienna,ox,ink]): box(x-11,y-15+j,23,1,c)
    roof(40,13,48,11,[marine,jade,teal,mint] if paper else [ox,sienna,tan,gold])
    for i in (25,51): beam(i,25,33,5)
    for i in range(2):
        box(21-i,55+i*3,38+i*2,3,ink);box(22-i,55+i*3,36+i*2,1,gold if i else tan)
    lit=state in [1,3]
    color=(mint if paper else pale) if lit else '#71596a'
    if paper:
        poly([(40,28),(52,37),(40,53),(28,37)],ink)
        poly([(40,30),(50,37),(40,50),(30,37)],teal if lit else jade)
        poly([(40,30),(50,37),(40,37)],color)
        poly([(30,37),(40,37),(40,50)],color)
        ln([(40,28),(40,53)],gold);ln([(29,37),(51,37)],gold)
        for i in (30,50):ln([(i,38),(i-1,43),(i+2,50)],teal)
    else:
        for dx,dy in [(0,-5),(-4,1),(4,1),(-2,6),(2,6)]:
            oval(40+dx,40+dy,5,6,ink);oval(40+dx,40+dy,4,5,tan if lit else ox)
            oval(39+dx,39+dy,2,3,color)
        ln([(40,34),(40,53)],sienna);ln([(34,39),(40,46),(46,39)],sienna)
    if lit:
        glow(40,40,25,29,.65,(90,200,188) if paper else (255,151,28))
        for a,b in [(19,29),(60,37),(16,46)]:box(a,b,1,5,pale);box(a-1,b+2,3,1,white)
    if state==2:
        ln([(33,33),(40,40),(36,46),(45,54)],ink,4)
        ln([(33,33),(40,40),(36,46),(45,54)],'#ff7262',2)
        for a,b in [(39,22),(34,14),(43,9)]:oval(a,b,3,2,(46,36,48,175))
    if state==3:
        ln([(28,69),(35,61),(48,67),(54,62)],mint,3);ln([(50,69),(42,60),(33,66),(30,64)],white,2)
        oval(40,63,3,3,gold);oval(40,63,1,1,pale)


def cart(t):
    oval(40,75,30,4,(28,18,33,98))
    for x in (24,56):
        oval(x,67,9,9,ink);oval(x,67,7,7,tan);oval(x,67,6,6,ox)
        for i in range(4):
            a=i*math.pi/2+t*math.pi/8
            ln([(x,67),(x+round(math.cos(a)*6),67+round(math.sin(a)*6))],gold,2)
        oval(x,67,2,2,ink);oval(x,66,1,1,pale)
    for x in (17,58): beam(x,37,21,5)
    for i in range(3):
        box(12-i,50+i*4,56+i*2,5,ink);box(13-i,51+i*4,54+i*2,2,[gold,sienna,tan][i])
    roof(40,27,52,9,[marine,jade,teal,mint]);pod(40,37)
    for x in (27,53): box(x,42,1,8,tan);box(x-1,44,3,6,gold)
    glow(40,44,22,19,.4)


def arrow(k):
    def rot(points):
        a=k*math.pi/4
        return [(40+round(x*math.cos(a)-y*math.sin(a)),45+round(x*math.sin(a)+y*math.cos(a))) for x,y in points]
    poly(rot([(-13,-6),(-1,-4),(-2,-11),(18,0),(-2,11),(-1,4),(-13,6),(-8,0)]),ink)
    poly(rot([(-10,-4),(2,-2),(0,-8),(14,0),(0,8),(2,2),(-10,4),(-5,0)]),mint)
    poly(rot([(-9,-3),(3,-2),(2,-6),(13,0),(-5,0)]),white)
    oval(40,45,3,3,marine);oval(40,45,2,2,gold)


def assets():
    begin(); sky(); begin(); market(); begin(); deck(); begin();foreground()
    base = Image.open(SOURCE/'water.png').convert('RGBA')
    for name in ['market','pier','rail']: base.alpha_composite(Image.open(SOURCE/f'{name}.png'))
    base.save(ART/'street.png')
    atlas=Image.new('RGBA',(640,240))
    names=[f'{s}_{t}' for s in ['copper','kite'] for t in ['unlit','burning','stolen','recovered']]
    names += [f'cart{i}' for i in range(4)]+['side','target','raised','safe']
    names += ['arrow_'+s for s in ('e','se','s','sw','w','nw','n','ne')]
    cells={}
    for i,n in enumerate(names):
        begin((80,80))
        if i<8: stand(i>=4,i%4)
        elif i<12: cart(i-8)
        elif i==12:
            for r in range(39,3,-1): oval(40,64,r,round(r*.35),(255,212,111,20+(39-r)*4))
            for x in (16,64):ln([(x,54),(x-3,61),(x+1,69)],pale,2)
        elif i==13:
            poly([(29,5),(51,5),(40,16)],ink);poly([(32,6),(48,6),(40,13)],gold);box(35,6,11,2,pale)
        elif i==14:
            pod(40,40);glow(40,45,12,19,.6)
            for x,y in ((30,42),(47,37),(49,49)):box(x,y,1,5,pale);box(x-2,y+2,5,1,white)
        elif i==15:
            oval(40,66,17,7,marine);oval(40,66,16,6,mint);oval(40,66,13,4,(39,150,139,110))
            ln([(33,65),(38,68),(47,62)],white,2)
        else: arrow(i-16)
        xy=(i%8*80,i//8*80); atlas.paste(im,xy); cells[n]=[*xy,80,80]
    atlas.save(ART/'signs.png')
    spec={'mapId':'lantern_walk','size':[640,360],'origin':'top-left','entry':[320,224],
          'walkInclusive':[48,152,592,284],'rail':[144,224,496,224],'stands':[[144,204],[496,204]],
          'atlas':'signs.png','standAndCartPivot':[40,76],'arrowPivot':[40,45],'sidePivot':[40,64],
          'cells':cells}
    (ART/'index.json').write_text(json.dumps(spec,indent=2)+'\n','utf8')
    def place(i,x,y,p=(40,76)):
        u,v=80*(i%8),80*(i//8)
        base.alpha_composite(atlas.crop((u,v,u+80,v+80)),(x-p[0],y-p[1]))
    place(1,144,204);place(4,496,204); place(13,496,194)
    ImageDraw.Draw(base).rectangle((318,224,321,246),fill=ink)
    ImageDraw.Draw(base).rectangle((319,225,320,243),fill=gold)
    place(9,320,283);place(16,320,132,(40,45));base.save(ART/'preview.png')


if __name__=='__main__': assets()
