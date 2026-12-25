from paint import *

def paving():
    im=layer();d=ImageDraw.Draw(im);r=Random(895)
    # Low-contrast, flattened plates. Shallow dome of light near centre.
    C=pal('88765b 97855f a28d64 a9966d b49f72 bca878 c4ad7d ccb585 d3bb87 ddc38c e4cc96 eed89b')
    poly(d,[(0,188),(600,188),(600,337),(0,337)],C[4])
    def brightness(x,y):
        return min(7,max(3,round(7-1.6*abs(x-265)/300-1.5*abs(y-248)/80+sin(x*.022+y*.085)*.5)))
    for y in range(188,337):
        for x in range(0,598,3):h(d,x,y,3,C[brightness(x,y)-1])
    for j,y in enumerate([185,196,208,222,237,254,272,293,315]):
        x=r.randint(-52,-8)
        while x<597:
            w=r.randrange(16+2*j,39+5*j);z=r.randint(7+j,10+j*2);v=y+r.randint(-2,1)
            k=brightness(x+w//2,y)+r.choice([-1,0,0,0,1]);
            points=[(0,.32),(.12,.1),(.38,0),(.86,.04),(.98,.28),(1,.69),(.84,.9),(.54,.96),(.13,.88),(.04,.78)]
            pts=[(x+round(w*i)+r.randrange(-1,2),v+round(z*t)+r.randrange(2)) for i,t in points]
            poly(d,shift(pts,0,1),C[k-2]);poly(d,pts,C[k]);line(d,pts[0:4],C[k+1]);line(d,pts[4:7],C[k-1]);
            if r.random()<.5:line(d,[pts[1],(x+w//4,v+4),(x+w//4+3,v+4)],C[k-1]);
            for _ in range(4):
                a=x+r.randint(3,w-3);b=v+r.randint(2,z-2);h(d,a,b,r.randrange(2,7),C[k+r.choice([-1,1])]);
            x+=w+r.randint(2,6)
            if r.random()<.3:
                oval(d,x+3,y+4,5,3,C[k]);h(d,x+1,y+2,5,C[k+1]);x+=10
    return im

def flowers(d,x,y,r,peach=False):
    C=pal('61283f a53343 e44735 fb8c51 ffda85 fff0a1') if peach else pal('813d2e ab5a22 ed8b22 fdbd29 ffe261 fffab5')
    for j in range(9):
        a=x+r.randrange(-8,9);b=y+r.randint(-3,4);z=r.randint(4,10)
        line(d,[(a,b),(a+1,b-z)],PINE[2]);line(d,[(a-2,b-4),(a,b-2),(a+3,b-5)],PINE[5]);
        b-=z;oval(d,a,b,2,2,C[1]);h(d,a-2,b,5,C[2]);h(d,a-1,b-1,3,C[3]);h(d,a-1,b,2,C[4]);h(d,a-1,b-2,2,C[5])

def hills():
    im=layer();d=ImageDraw.Draw(im);r=Random(101)
    for pts in [[(-1,106),(66,108),(92,130),(152,142),(197,158),(221,167),(245,186),(236,191),(223,192),(98,192),(-2,190)],[(300,191),(365,179),(392,147),(423,127),(467,114),(545,97),(600,77),(600,192),(410,191),(330,191)]]:
        poly(d,pts,DEEP[1])
    # Copses follow the shoulders of the old road. Keep the central turn clear.
    for a,b,ya,yb in [(-12,226,102,168),(368,610,163,83)]:
        for j,col in enumerate([DEEP,PINE,MOSS]):
            x=a
            while x<b:
                yy=round(ya+(yb-ya)*(x-a)/(b-a)+j*20+4*sin(x*.07))
                yy=min(yy,184-r.randrange(8));w=r.randint(11,25)
                if j==0:
                    for _ in range(3):
                        crown(d,x+r.randint(-10,10),yy+r.randint(-2,7),w,r.randint(8,16),r,col)
                elif j==1:
                    stone(d,x,yy+20,w,r.randint(17,31),r,SHALE)
                else:
                    crown(d,x,yy+6,w,r.randint(6,13),r,col);frond(d,x,yy+7,9,r)
                x+=r.randrange(10,19)
    for a,b in [(0,223),(385,615)]:
        for i in range(2):
            for x in range(a-i*8,b,15):
                y=round(171+sin(x*.055)*6-abs(290-x)*.13)+i*19+r.randint(-8,7)
                if r.random()<.55:
                    stone(d,x,y,r.randint(13,31),r.randint(14,34),r,r.choice((SHALE,CRAG)))
                else:
                    crown(d,x,y-5,r.randint(11,22),r.randint(9,15),r,r.choice([PINE,MOSS]))
    for x in range(301,381,9):
        crown(d,x,193-round((x-301)*.15),14,r.randint(5,10),r,PINE)
    # Reopen the switchback where it passes in front of the right shoulder.
    poly(d,[(254,183),(276,149),(358,138),(363,168),(341,181),(300,184),(264,192)],(0,0,0,0))
    # Descending final switchback. The bright treads lose their contrast as they
    # meet the playable floor. No broad-overlap seam inside the depth strip.
    p=list(bezier([(335,171),(329,184),(253,175),(261,195)],94))
    for size,c in [(2,'#997546'),(1,'#c49c5a'),(0,'#d7b46c')]:
        for i,(x,y) in enumerate(p):
            w=round(11+i*.13)+size
            oval(d,x,y+size,w,w*.35,c)
    for i in range(22):
        x=342-r.randrange(76);y=round(176+(333-x)*.11)+r.randint(-2,1)
        h(d,x,y,r.randrange(2,8),'#eac775')
    for x,y,w in [(252,187,29),(246,190,34),(242,193,39),(238,196,44)]:
        h(d,x,y,w,'#b99b60');h(d,x+1,y-1,w-2,'#e2be75')
    for x,y in [(239,178),(244,171),(258,167),(276,170),(290,170),(306,169),(314,191),(321,190),(340,187)]:
        crown(d,x,y,11,5,r,MOSS);frond(d,x-4,y+3,6,r)
    for x,y in [(248,198),(274,197),(260,200),(278,201)]:
        oval(d,x,y,9,3,'#b49f72');oval(d,x,y-1,9,3,'#ccb585');h(d,x-5,y-3,10,'#d3bb87')
    return im

def verge():
    im=layer();d=ImageDraw.Draw(im);r=Random(253)
    for a,b in [(-12,227),(304,610)]:
        for j in range(2):
            for x in range(a,b,9):
                y=round(193+3*sin(x*.041)+r.randint(-2,2))
                if j==0:
                    oval(d,x,y+7,18,5,'#92804f');oval(d,x,y+5,14,5,MOSS[3])
                    if r.random()<.55:
                        rw=r.randint(13,25);rh=r.randint(8,21);C=r.choice([DEEP,PINE])
                        if 297<x<360:
                            crown(d,x,y-7,rw,4,r,C)
                        else: crown(d,x,y-12,rw,rh,r,C)
                    else:stone(d,x,y-1,r.randint(11,21),r.randint(9,19),r,CRAG)
                else:
                    crown(d,x,y,r.randint(7,13),r.randint(3,7),r,r.choice([PINE,MOSS]));
                    frond(d,x+r.randint(-3,5),y+6,r.randint(5,12),r)
                    if r.random()<.16:flowers(d,x,y-2,r,x>415 or x<110)
                    if r.random()<.35:stone(d,x+2,y+9,r.randint(3,9),r.randint(2,5),r)
    raised=layer();raised.alpha_composite(im,(0,-3));return raised

def apron():
    im=layer();d=ImageDraw.Draw(im);r=Random(706)
    for x in range(-10,615,5):
        y=round(319+sin(x*.043)*4+r.randrange(-3,4))
        oval(d,x,y+8,13,14,MOSS[2]);oval(d,x,y,9,5,MOSS[4]);
        if r.random()<.54:frond(d,x,y+1,r.randint(4,8),r,MOSS)
    for x in range(-4,637,19):
        y=round(343+9*sin(x*.02))+r.randrange(-4,5)
        if r.random()<.5:stone(d,x,y,r.randint(14,29),r.randint(15,29),r,SHALE)
        else:crown(d,x,y-5,r.randrange(14,29),r.randint(12,25),r,DEEP)
    for x in range(-8,612,8):
        if r.random()<.5: frond(d,x,336,r.randint(7,22),r,DEEP)
    for x in [6,21,41,85,124,138,297,312,326,454,466,568,585]:flowers(d,x,r.randint(322,334),r,x>200)
    return im

def side():
    # Everything that reaches into the walk strip ends outside the 64 px shadow.
    im=layer();d=ImageDraw.Draw(im);r=Random(2328)
    for k in [-2,W+1]:
        s=1 if k<0 else -1
        for y in range(186,317,5):
            x=k+s*r.randint(1,5);oval(d,x,y,12,10,MOSS[3]);
            if r.random()<.43:frond(d,x+s*8,y,6,r,MOSS)
        for y in (208,259,307):
            x=k+6*s
            for a in range(2):stone(d,x,y-a*11,11,14,r,SHALE)
            for a in (-7,2):line(d,[(x+a,y-6),(x+a+2,y+15)],WOOD[0],4);line(d,[(x+a,y-6),(x+a+2,y+15)],WOOD[3],2)
            stone(d,x,y-18,12,9,r,CRAG)
        for y in range(181,335,12):
            crown(d,k-s*4,y,r.randint(8,14),r.randint(9,15),r,DEEP)
            if r.random()<.5:frond(d,k+s*4,y,11,r)
        flowers(d,k+s*6,217,r,True);flowers(d,k+s*6,304,r)
    return im
