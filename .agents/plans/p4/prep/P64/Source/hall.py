"""Copper Moon: layered 640x360 native-pixel painting for mirror_hall."""
import math
from random import Random
from PIL import Image, ImageDraw, ImageColor, ImageOps

SIZE = (640,360)
INK = '#17162d'
METAL = ['#422437','#6c3841','#985242','#c77947','#eaa75b','#ffda81']
TIMBER = ['#201b38','#38233e','#4d2841','#703440','#914044','#b35847']


def plane():
    im = Image.new('RGBA', SIZE)
    return im,ImageDraw.Draw(im)


def rgb(c):
    return ImageColor.getrgb(c) if isinstance(c,str) else c


def blend(a,b,t):
    return tuple(round(x+(y-x)*t) for x,y in zip(rgb(a),rgb(b)))


def steps(d, stops):
    for (y0,c0),(y1,c1) in zip(stops,stops[1:]):
        for y in range(y0,y1,3):
            d.rectangle((0,y,639,min(y1-1,y+2)),blend(c0,c1,(y-y0)/(y1-y0)))


def distant_pines(d,x,y,h,c,rng):
    d.line((x,y-h,x,y),c)
    for dy in range(3,h-1,2):
        for s in (-1,1):
            end = x+s*rng.randint(1,dy//3+2)
            d.line((x,y-h+dy-2,end,y-h+dy),c,2)


def ridge(d,rng,points,c,shade,lit,trees=0):
    ys=[]
    for (a,b),(e,f) in zip(points,points[1:]):
        offset=0
        for x in range(a,e):
            offset=max(-4,min(4,offset+rng.choice([-2,-1,0,0,1,2])))
            ys.append(round(b+(f-b)*(x-a)/(e-a))+offset)
    d.polygon([(0,150),*enumerate(ys),(639,150)],c)
    for x,y in enumerate(ys):
        if x<5 or rng.random()>.51: continue
        h=rng.randint(4,23)
        if y < ys[x-5]:
            d.line((x,y,x-h//3,y+h//2),lit,rng.choice([1,2]))
        else:
            d.line((x,y+2,x+h//4,y+h),shade,rng.choice([1,1,2,3]))
    if trees:
        for x,y in enumerate(ys):
            if rng.random()<.13: distant_pines(d,x,y+3,rng.randint(5,trees),shade,rng)


def pagoda(d,x,y,s):
    d.line((x,y-34*s,x,y), '#2d3354')
    for i in range(3):
        a=y-6*s-i*9*s
        w=(11-i*2)*s
        d.rectangle((x-w//2,a,x+w//2,a+8*s),'#383853')
        d.polygon([(x-w,a-2),(x-w+3,a),(x-3,a-3),(x,a-6),(x+3,a-3),
                   (x+w-3,a),(x+w,a-2),(x+w-2,a+2),(x-w+2,a+2)],'#262e53')
        for dx in (-2,0,2): d.line((x+dx,a+3,x+dx,a+5),'#efaa72')


def vista():
    im,d=plane(); r=Random(964)
    steps(d,[(0,'#262956'),(51,'#565b8a'),(85,'#c27f91'),(116,'#ffc284'),(155,'#8c7492'),(166,'#433b55')])
    for _ in range(160):
        x,y=r.randrange(640),r.randrange(75)
        d.point((x,y),r.choice(['#7982ae','#fff4c5','#aaa1b4']))
    for _ in range(47):
        x,y=r.randrange(640),r.randrange(19,95)
        c=blend(im.getpixel((x,y))[:3],'#ffc991',.25)
        w=r.randint(10,56)
        d.polygon([(x-w,y),(x-11,y-1),(x,y-4),(x+6,y-2),(x+w,y),(x+2,y+1)],c)
        d.line((x-w+10,y+3,x+7,y+3),c)
    ridge(d,r,[(0,70),(93,97),(116,76),(142,98),(185,58),(220,93),(272,80),
               (330,123),(381,87),(423,101),(471,62),(507,86),(527,74),(640,111)],
          '#816a89','#705f85','#d39097')
    ridge(d,r,[(0,80),(81,115),(148,89),(192,110),(238,83),(320,119),
               (382,94),(423,108),(482,94),(528,119),(607,79),(640,95)],
          '#48547a','#3c486d','#786583',9)
    pagoda(d,224,105,1); pagoda(d,468,109,1)
    ridge(d,r,[(0,70),(60,91),(129,121),(160,111),(188,132),(269,129),
               (374,140),(413,125),(441,131),(522,104),(570,94),(640,77)],
          '#282e50','#202444','#45466c',17)
    return im


def deck():
    im,d=plane(); r=Random(396)
    # Keep the walking strip quiet. Wood grain follows the slight perspective.
    bands=[165,176,188,202,218,236,256,278,302,328,356,360]
    for i,(y,ey) in enumerate(zip(bands,bands[1:])):
        w=113+i*15
        for x in range(-w+(37*i)%w,640,w):
            skew=round((x-320)/40)
            d.polygon([(x,y),(x+w-1,y),(x+w-1+skew+4,ey),(x+skew,ey)],
                      r.choice(['#483a51','#453950','#42374c','#40344b']))
            d.line((x,y,x+skew,ey),'#2f2a42',2)
            d.line((x+1,y,x+skew+1,ey),'#5b4556')
            for _ in range(7):
                a=x+r.randrange(10,w-31); b=r.randint(y+1,ey-2)
                d.line((a,b,a+r.randrange(4,24),b),r.choice(['#45344a','#4d3b4e','#564051']))
            d.line((x+6,y+4,x+7,y+4),'#2b263e'); d.line((x+6,y+5,x+7,y+5),'#6c4853')
        d.line((0,y,639,y),'#2e293f'); d.line((0,y+1,639,y+1),'#5e495b')
    # One cool moon and two warm sconces, with horizontal broken reflections.
    src=im.load()
    for y in range(165,360):
        a=r.random()
        for x in range(640):
            b=abs(x-320)
            rim=max(0,(b-196)/132)*.58+max(0,184-y)/70+max(0,y-298)/110
            cool=math.exp(-(b/100)**2)*max(0,1-(y-176)/160)*(.27+.10*a)
            warm=math.exp(-((b-225)/64)**2)*max(0,1-(y-186)/120)*(.35+.11*a)
            c=blend(src[x,y][:3],rgb(INK),min(.85,rim))
            c=blend(c,(83,157,180),cool)
            src[x,y]=blend(c,(210,115,66),warm)+(255,)
    for x,col in [(320,'#7494a3'),(92,'#ac6951'),(547,'#ac6951')]:
        for _ in range(90):
            u=round(r.gauss(x,29))%640; v=r.randint(178,283)
            d.line((u,v,u+r.randrange(3,22),v),blend(src[u,v][:3],rgb(col),r.uniform(.15,.40)))
    return im


def bead(d,x,y,w,c):
    d.polygon([(x-w,y),(x,y-w),(x+w,y),(x,y+w)],c)


def rails(d,y,x0,x1):
    d.rectangle((x0,y+18,x1,y+24),INK)
    d.line((x0,y+18,x1,y+18),TIMBER[4],2)
    for x in range(x0,x1,12):
        d.rectangle((x,y+3,x+2,y+18),TIMBER[1])
        d.line((x+2,y+4,x+2,y+16),TIMBER[4])
    for k,c in enumerate([METAL[3],TIMBER[4],TIMBER[2],TIMBER[2],INK]):
        d.line((x0,y+k,x1,y+k),c)
    for x in range(x0+9,x1,60):
        d.rectangle((x-4,y-5,x+4,y+21),INK); d.rectangle((x-2,y-3,x+2,y+19),TIMBER[2])
        d.line((x-2,y-1,x-2,y+18),TIMBER[4]); d.line((x-5,y-4,x+5,y-4),METAL[2],2)
        bead(d,x,y-7,4,METAL[1]); bead(d,x,y-8,2,METAL[4])


def hanging_lamp(d,x,y):
    a=METAL
    d.line((x,0,x,y+30),INK,2)
    for dy in (32,35,38): d.line((x-2,y+dy,x+2,y+dy),a[2],2)
    for off in (-2,0,2): d.line((x+off,y+39,x+off,y+47-abs(off)),TIMBER[4])
    for w,h,c in [(13,20,INK),(11,18,a[2]),(9,17,'#eb7f40'),(7,14,'#ffb847'),(5,10,'#ffe787')]:
        d.ellipse((x-w,y+12-h,x+w,y+12+h),c)
    for off in (-8,-4,1,6,11):
        w=10 if -8<off<11 else 8
        d.line((x-w,y+12+off,x+w,y+12+off),a[3])
    for off in (-6,28):
        d.rectangle((x-7,y+off,x+7,y+off+3),INK)
        d.line((x-6,y+off+1,x+6,y+off+1),a[4])
    d.line((x-4,y+6,x-4,y+17),'#fff8bc',2)


def gallery():
    im,d=plane(); a=METAL; t=TIMBER
    rails(d,138,0,320)
    d.rectangle((0,161,320,168),INK)
    for y,c in enumerate([a[2],a[1],t[2],INK],165): d.line((0,y,320,y),c)
    d.rectangle((0,0,320,18),INK)
    for y,c in enumerate([t[3],t[4],a[3],t[3],t[2],t[1],INK],12): d.line((0,y,320,y),c)
    for x in range(0,320,22):
        d.rectangle((x,18,x+12,23),INK); d.line((x+2,20,x+10,20),a[1])
        d.polygon([(x+2,24),(x+10,24),(x+6,29)],t[2])
    # Silk festoon and two subordinate folds.
    for k in range(3):
        wave=[(x,round(5+k*6+(1-k*.13)*35*math.sin((x-42)/205*math.pi))) for x in range(42,248)]
        d.polygon([(42,0),*wave,(247,0)],['#5f2542','#822f49','#491e38'][k])
        d.line(wave,[t[4],t[3],a[3]][k],2)
    for x in range(43,247,10):
        y=wave[x-42][1]; d.line((x,y+2,x,y+4),a[3]); d.point((x,y+6),a[4])
    for k,c in enumerate([t[1],'#6b273d','#822f49']):
        d.line([(x,round((wave[x-42][1]-4)*(k+1)/4)) for x in range(42,248)],c,3)
    for x in range(112,211,18):
        y=wave[x-42][1]-8
        bead(d,x,y,4,t[3]); bead(d,x,y,2,t[4])
    d.polygon([(0,0),(156,0),(129,11),(92,22),(62,24),(0,68)],t[1])
    for x in range(0,45,9):
        d.rectangle((x,0,x+6,164),t[1]); d.line((x+6,0,x+6,164),t[3])
        d.line((x+2,0,x+2,164),INK)
    for x,w in [(43,17),(234,9)]:
        for delta,c in [(0,INK),(2,t[2]),(4,t[3]),(6,t[4])]:
            d.rectangle((x-w+delta,0,x+w-delta,163),c)
        d.line((x+w-4,16,x+w-4,148),t[5],2)
        for y in (28,140,155):
            d.rectangle((x-w-3,y,x+w+3,y+9),INK)
            d.line((x-w-2,y+1,x+w+2,y+1),a[3],2)
            d.line((x-w-2,y+4,x+w+2,y+4),a[1],3)
            d.line((x-w-2,y+7,x+w+2,y+7),a[2]); bead(d,x,y+4,4,a[3]); bead(d,x,y+4,2,a[5])
        d.rectangle((x-w-6,162,x+w+6,168),INK)
        d.line((x-w-5,163,x+w+5,163),t[3])
    d.polygon([(57,30),(95,30),(60,66)],INK)
    d.line([(58,34),(79,34),(58,55)],a[2],2)
    for x in (43,234):
        if x==43:
            d.line((x-6,38,x-6,139),t[3],4); d.line((x-9,38,x-9,139),t[2],2)
            d.line((x+11,41,x+11,139),a[3],1)
        for y in (49,128):
            bead(d,x,y,7,t[2]); bead(d,x,y,5,a[3]); bead(d,x,y,3,a[1])
        d.line((x,55,x,122),a[2]); d.line((x+1,55,x+1,122),t[2])
        bead(d,x,89,5,a[2]); bead(d,x,89,3,t[1])
    hanging_lamp(d,93,69)
    d.polygon([(0,166),(56,166),(45,194),(25,309),(0,351)],INK)
    for x,col in ((51,t[3]),(53,a[2]),(54,a[3]),(55,t[1]),(57,t[2])):
        d.line((x,167,x-30,320),col,2)
    for y in range(173,319,16):
        x=round(41-(y-167)*.19)
        d.line((0,y,x,y),t[1],2)
        d.line((x-1,y,x+1,y-10),t[2],2)
        bead(d,x-5,y+1,4,t[2]); bead(d,x-5,y+1,2,a[1])
    rails(d,328,0,320)
    d.rectangle((0,352,320,359),INK)
    im.alpha_composite(ImageOps.mirror(im.crop((0,0,320,360))),(320,0))
    return im


def moon():
    im,d=plane(); a=METAL
    cx,cy=320,91
    for sign in [-1,1]:
        x=cx+sign*68
        d.polygon([(x-sign*9,156),(x-sign*8,103),(x+sign*14,78),(x+sign*4,117),
                   (x+sign*12,139),(x+sign*20,123),(x+sign*20,144),(x,162)],INK)
        d.line([(x,116),(x+sign*11,147),(x+sign*17,140)],a[3],2)
    for i,c in enumerate([INK,a[2],a[4],a[1],a[0],a[1],a[2],a[1],INK]):
        y=157+i*2; w=72+3*(i//3)
        d.line((cx-w,y,cx+w,y),c,2)
    for radius,col in [(75,INK),(72,a[2]),(71,a[4]),(70,a[1]),(68,INK),(65,a[1]),(64,a[2]),
                       (62,a[4]),(61,a[1]),(59,INK),(57,'#6bbcc0'),(56,'#27537a')]:
        d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),col)
    # Notched bezel alternating between brass ticks and jade cabochons.
    for n in range(64):
        t=n*math.pi/32
        x,y=cx+round(67*math.cos(t)),cy+round(67*math.sin(t))
        if n%8==0:
            for r,c in [(8,INK),(6,a[4]),(5,a[0]),(4,'#267284'),(2,'#79dace')]: bead(d,x,y,r,c)
        else:
            d.line((x,y,x+round(3*math.cos(t)),y+round(3*math.sin(t))),a[3] if n%2==0 else a[2])
    # Moonlit ceramic surface. Glazed reflections occupy only the top and sides.
    for y in range(-55,56):
        dx=round(math.sqrt(55**2-y*y))
        color=blend('#548faa','#25335a',round((y+55)/7)*7/110)
        d.line((cx-dx,cy+y,cx+dx,cy+y),color)
    for r,alpha in [(40,'#629eae'),(34,'#7eb6b9'),(31,'#abe0cb'),(29,'#e0f4ce')]:
        d.ellipse((cx-r,cy-12-r,cx+r,cy-12+r),alpha)
    d.ellipse((cx-20,cy-44,cx+31,cy+6),'#6399ad')
    d.ellipse((cx-17,cy-40,cx+30,cy+6),'#5087a5')
    for x,y,w in [(302,67,28),(286,77,20),(335,89,29),(299,94,40),(325,103,30)]:
        d.polygon([(x-w//2,y),(x-4,y-2),(x,y-4),(x+7,y-1),(x+w//2,y)],'#90c5bf')
        d.line((x-w//2,y+2,x+w//2,y+2),'#82b7be')
    for x,y in [(332,64),(347,73),(327,85)]:
        d.line((x,y-3,x,y+3),'#c1e5cb'); d.line((x-2,y,x+2,y),'#c1e5cb')
    for x,y,w in [(320,115,78),(316,119,48),(325,122,60),(320,129,35),(318,134,28)]:
        d.line((x-w//2,y,x+w//2,y),'#446283')
        d.line((x-w//4,y+2,x+w//4,y+2),'#527895')
    return im


def build():
    im=vista()
    for overlay in (deck(),gallery(),moon()): im.alpha_composite(overlay)
    assert im.getchannel('A').getextrema()==(255,255)
    return im.convert('RGB').quantize(256,dither=Image.Dither.NONE).convert('RGBA')
