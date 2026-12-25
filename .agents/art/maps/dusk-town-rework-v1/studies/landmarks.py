"""Dusk Town: hand-authored pixel motifs for the two composition studies."""
from PIL import Image, ImageDraw
from functools import lru_cache


def ramp(hexes):
    return ['#'+h for h in hexes.split()]

S=ramp('343044 504962 696781 83859a a4a7b0 c6c6bf e3dfcf fff1cf')
B=ramp('26263e 303454 344778 3860a0 4285bd 65a9d2 98d3df d0f3e4')
G=ramp('532e32 8d4831 b9682b e49436 f9ba42 ffdf77 fff3aa ffffe0')
W=ramp('392537 542d32 773a31 9a4b34 b9653a da8950 f5b769 ffe197')
V=ramp('253f3a 305836 467135 629739 8cbb3c bad552 e8e977 fffbb4')
R=ramp('542134 86253b b33233 dc4931 fc7033 ffaa40 ffe582 fff9c3')


class Pen:
    def __init__(self, im):
        self.d=ImageDraw.Draw(im)
        self.cx=im.width//2
    def r(self,c,x,t,u,b):
        self.d.rectangle((self.cx+x,t,self.cx+u,b),c)
    def h(self,c,x,u,y):
        self.d.line((self.cx+x,y,self.cx+u,y),c)
    def l(self,c,*pairs):
        self.d.line([(self.cx+x,y) for x,y in pairs],c)
    def p(self,c,*pairs):
        self.d.polygon([(self.cx+x,y) for x,y in pairs],c)
    def stamp(self,pal,x,y,rows,side=1):
        for dy,row in enumerate(rows.split()):
            for dx,ch in enumerate(row):
                if ch!='.': self.d.point((self.cx+x+side*dx,y+dy),pal[int(ch)])
    def shade(self,x,y,w,h):
        self.d.ellipse((self.cx+x-w,y-h,self.cx+x+w,y+h),(48,24,50,68))
        self.d.ellipse((self.cx+x-w+3,y-h+1,self.cx+x+w-3,y+h-1),(39,21,36,93))


def ivy(a,x,y,n,side=1):
    a.l(V[0],(x,y),(x+side,y+n*3-2))
    for i in range(n):
        d=side if i%2==0 else -side
        a.stamp(V,x+(i//3%2)*side,y+3*i,'.0110 146521 02331 .010',d)
        if i%4==2: a.stamp(G,x+3*d,y+3*i,'56 32',d)


def rock(a,x,t,w,h,light=5):
    u=x+w-1; b=t+h-1
    a.r(S[0],x,t+1,u,b); a.h(S[0],x+1,u-1,t)
    a.r(S[light-2],x+1,t+1,u-1,b-1)
    a.r(S[light],x+1,t+1,u-3,b-2)
    a.h(S[light+1],x+2,u-2,t+1); a.h(S[light+2],x+2,x+w//3,t+1)
    a.h(S[light-1],x+1,x+w//2,b-1)
    a.l(S[light-1],(u-2,t+1),(u-2,b-2))
    if w>12: a.l(S[light-1],(x+5,b-2),(x+6,b-3),(x+8,b-3))


def courses(a,x,u,t,rows,light=5):
    for j in range(rows):
        k=x; z=t+j*5
        a.r(S[light-2],x,z,u,z+4)
        while k<u:
            end=min(u,k+([7,12,9,11,8][(j+k)%5] if k>x else [5,10,7][j%3]))
            if end>u-5: end=u
            tone=light-((k+j)%3==0)
            a.r(S[tone],k+1,z,end,z+3)
            a.h(S[tone+1],k+2,end-1,z)
            a.h(S[tone-1],end-2,end,z+3)
            if (k+j)%4==0: a.h(S[tone-1],k+2,k+3,z+2)
            k=end+1


def paper(a,x,t):
    a.stamp(R,x-5,t,'''
        ...00000... ..0154320.. ...00000... ..0455420..
        .057666430. .046655320. 03566554320 04677665420
        03566554320 04677665420 04676665420 03566554320
        .046655320. .035554320. ..0344320.. ...00000...
        ...01520... ....030.... ....050.... ...04320... ...03020...''')


def lamp(a):
    a.shade(1,32,7,2)
    rock(a,-5,27,11,6,4)
    a.r(W[0],-2,14,2,27);a.r(W[3],-1,16,1,25);a.r(W[5],-1,16,-1,25)
    a.h(G[4],-2,2,25)
    paper(a,0,2)
    a.stamp(B,-7,0,'......000...... .....02610..... ....0454320.... ..05643333210.. 005544333332100 032222111111110 .0000000000000.')
    a.h(G[5],-5,3,5)
    ivy(a,-4,26,2,-1)


def roof(a,profiles,top):
    # Hip roof: curved ridges, staggered shingle courses and turned eaves.
    for i,w in enumerate(profiles):
        y=top+i
        a.h(B[0],-w,w,y)
        for x in range(1-w,w):
            edge=x*10//w
            tone=2 if edge>=6 else 4 if edge<=-3 else 3
            if (i%4)==3: tone-=1
            if (x+(i//4%2)*3)%6==0 and i%4!=3: tone+=1
            if (x+(i//4%2)*3)%6==5 and i%4==0: tone+=1
            if abs(x+int(w*.55))<=1: tone=6 if x<-w*.55 else 5
            if abs(x-int(w*.55))<=1: tone=4 if x<w*.55 else 2
            if x==1-w:tone=6
            if x==w-1:tone=2
            a.h(B[tone],x,x,y)
    w=profiles[-1]; y=top+len(profiles)-1
    for i,t in enumerate([0,5,3,1,0]):
        a.l(B[t],(-w,y+i-3),(-w+5,y+i),(-w+13,y+i+1),(w-13,y+i+1),(w-5,y+i),(w,y+i-3))
    for s in (-1,1):
        a.stamp(G,w*s,y-6,'00 050 0630 054310 .035543100 ..012334554322 ..000001111110',-s)
    return y


def clock(a):
    a.shade(3,121,32,6)
    a.r(S[0],-23,62,23,120)
    courses(a,-22,22,62,11)
    a.r(S[2],18,65,22,115)
    rock(a,-25,111,51,9,4)
    for x in [-23,14]:
        rock(a,x-2,114,14,8)
        rock(a,x-1,109,12,7,4)
        for i in range(6): rock(a,x,68+7*i,10,8,5 if x<0 else 4)
        rock(a,x-2,65,14,7)
    # Recessed entrance with copper studs and curved limestone voussoirs.
    for x,y,w,h,c in [(14,89,4,5,S[0]),(13,90,4,5,S[6]),(11,92,4,5,S[3]),(10,93,4,4,W[0]),(8,96,4,4,W[2])]:
        a.p(c,(-x,117),(-x,y+h),(-x+w,y),(x-w,y),(x,y+h),(x,117))
    for x in [-7,-3,1,5]:
        a.r(W[3],x,101,x+2,116); a.r(W[4],x,103,x,114)
    a.r(W[0],0,96,0,116)
    for s in [-1,1]:
        for y in [103,112]:
            a.h(W[0],8*s,4*s,y);a.h(G[4],6*s,6*s,y)
        a.stamp(G,2*s,106,'00 65 31',s)
        rock(a,s*12-3,96,7,5)
    rock(a,-3,88,7,7)
    for i in range(3):rock(a,-11-i*2,115+i*3,23+i*4,5)
    # Open belfry and a gilt bell with a chipped lip.
    a.r(B[0],-21,34,21,64)
    a.r(B[1],-15,42,15,61)
    for x in [-21,12]:
        rock(a,x,36,10,27,4 if x>0 else 5)
        a.r(S[3],x+5,43,x+6,58)
        rock(a,x-2,38,14,7);rock(a,x-2,56,14,7)
    a.stamp(G,-10,38,'''
        ........00000........ ........06430........ .......0654310.......
        ......000000000...... .....02466654310..... ....0367766543210....
        ....0477665543210.... ...026666555433210... ...012333333222110...
        ...036765554432210... ...036765554432210... ...036655554432210...
        ...036655554432210... ..02576555444332210.. ..03666555544432210..
        .0245555444443322210. .0123332222222111110. 035667766655443322110
        065776655544432123320 022222211111110001110 .0000000344300000000.
        ........02310........ .........000.........''')
    rock(a,-26,60,53,8,4)
    a.h(B[1],-24,24,68);a.h(G[4],-23,23,65)
    for s in [-1,1]:
        a.stamp(B,24*s,69,'000000 024431 024531 024431 024431 024431 024431 024431 024431 024431 024431 024431 024431 024431 024431 024431 024431 024431 024431 024431 024431 .02431 ..0241 ...020 ....0',-s)
        a.stamp(G,23*s,75,'..5. .464 4566 .464 ..5.',-s)
    # Dial with hour markers, stopped hands and a hairline split.
    for d,c in [(16,S[0]),(15,S[3]),(14,S[6]),(13,G[0]),(12,G[4]),(11,G[1]),(10,G[6])]:
        a.d.ellipse((a.cx-d,75-d,a.cx+d,75+d),fill=c)
    for dx,dy in [(0,9),(4,8),(8,4),(9,0)]:
        for sx in [-1,1]:
            for sy in [-1,1]:
                a.l(W[1],(dx*sx,75+dy*sy),((dx-(dx==9))*sx,75+(dy-(dy==9))*sy))
    a.l(B[0],(-5,71),(0,75),(4,68));a.l(B[0],(-5,72),(0,76),(4,69))
    a.l(G[2],(8,82),(5,79),(6,78),(4,77));a.stamp(G,-1,74,'150 631 110')
    # Roof, bells and pennant.
    roof(a,[2,3,4,4,5,6,7,7,8,9,10,11,12,13,14,15,16,18,20,22,24,27,30,30],11)
    a.r(G[0],-1,0,1,13);a.r(G[5],0,1,0,11)
    a.stamp(R,1,1,'00000..... 0543300000 0465432220 043321100. 0000000...')
    a.stamp(G,-4,7,'...000... ..05730.. .0465420. .0265320. ..04420.. .0233320. 055554320 000000000')
    for x,y,n,s in [(-26,61,5,-1),(-22,61,3,1),(22,95,6,1),(19,94,3,-1),(-23,105,5,-1),(-28,112,3,-1),(22,113,3,1),(25,116,2,1)]:ivy(a,x,y,n,s)


def gate(a):
    for s in [-1,1]:
        x=s*46
        a.shade(x+2,66,15,4)
        a.r(S[0],x-7,20,x+7,62)
        for i in range(5): rock(a,x-6,24+i*7,13,8,4 if s>0 else 5)
        rock(a,x-10,59,21,9,4);rock(a,x-8,54,17,8)
        rock(a,x-9,30,19,6)
        a.r(W[0],x-10,20,x+10,30);a.r(W[2],x-9,22,x+9,28)
        for z in [-7,-3,1,5]:
            a.r(W[4],x+z,22,x+z+1,28);a.h(G[4],x+z,x+z,28)
        a.p(W[0],(s*25,26),(s*39,26),(s*39,40))
        a.p(W[3],(s*28,27),(s*38,27),(s*38,37))
        a.l(W[5],(s*30,27),(s*38,35))
        a.r(W[0],s*59-1,18,s*59+1,28)
        paper(a,s*59,26)
        a.stamp(G,x-4,38,'...000... ..04630.. .0355420. 023212310 063176430 043122320 .0433320. ..04320.. ...000...')
        ivy(a,x+7*s,48,6,s)
        ivy(a,x+3*s,55,3,-s)
    a.r(W[0],-63,18,63,27);a.r(W[3],-62,20,62,25)
    for x in range(-60,61,8):
        a.h(W[4],x-1,x+4,24);a.h(W[2],x-2,x,23)
        a.stamp(W,x-2,19,'00000 05430 04320 01210 00000')
    a.h(W[5],-61,61,26)
    roof(a,[50,51,52,53,54,55,56,57,59,61,64,67,69,70],3)
    a.r(B[0],-52,2,52,4);a.h(B[5],-51,51,3)
    for s in [-1,1]:
        a.stamp(B,55*s,0,'00000. 066540 035320 024310 .02210 ..0000',-s)
    # Double crown and carved sun crest.
    roof(a,[3,5,7,9,11,14,17,20,23,26],1)
    a.stamp(G,-5,0,'....000.... ...05630... ..0566430.. .035443210. 02532222320 06425752430 05422422420 .054222420. ..0344420.. ...02320... ....000....')
    rock(a,-13,17,27,14,3)
    a.r(G[4],-11,19,11,28);a.r(B[1],-10,20,10,27)
    a.stamp(G,-8,21,'.......555....... ......56765...... ..5..56...65..5.. .565665...566565. 565.55.....55.565 5......555......5')
    for s in [-1,1]:
        x=64*s
        a.shade(x+1,65,6,2)
        a.r(W[0],x-2,48,x+2,65);a.r(W[4],x-1,49,x,63)
        a.stamp(W,x-8*s,50,'''
            .0000000000000... 055555555555540.. 0433433433333340.
            04444444444444430 0343333334334330. 023333344333320..
            .0000000000000...''',s)
        a.stamp(G,x-3*s,51,'....6. .....6 666666 .....6 ....6.',s)
        ivy(a,x+2*s,60,2,s)


def wall(a):
    a.shade(0,20,31,4)
    a.r(S[0],-30,7,30,20)
    courses(a,-29,29,6,3,4)
    for x,t,w in [(-30,0,14),(-17,1,14),(-4,3,10),(5,5,8),(12,2,9),(20,1,11)]:
        rock(a,x,t,w,8,5)
        a.h(S[6],x+2,x+w-3,t+2)
    a.l(S[0],(5,5),(2,10),(5,12),(-1,17),(0,20))
    a.l(S[1],(4,5),(1,10),(4,12),(-2,17))
    a.l(S[6],(5,13),(0,17),(1,20))
    a.l(S[1],(2,14),(8,15),(10,17))
    for x,y,w in [(-8,16,9),(1,18,7),(10,17,6),(6,20,5)]: rock(a,x,y,w,5,4)
    for x,t,n in [(-28,0,6),(-24,0,3),(-20,1,2),(26,9,4),(22,14,3),(-15,15,3)]: ivy(a,x,t,n)


def bridge(a):
    for s in [-1,1]:
        a.shade(s*29,29,16,6)
        def across(c,i,j,t):a.h(c,i*s,j*s,t)
        for t in [9,24]:
            for j in range(7):
                across(W[[0,5,3,3,2,1,0][j]],8+[2,0,4,7,5,3,6][j],43,t+j)
        for j,c in enumerate([W[0],G[4],W[1]]):
            a.l(c,(42*s,4+j),(34*s,6+j),(29*s,6+j),(22*s,4+j),(17*s,7+j),(14*s,11+j))
        for x in [41,21]:
            a.stamp(W,x*s-3,1,'..000.. .05650. 0543440 0433220 0254210 0234210 0234210 0234210 0234210 0223210 0111110 0000000')
        for i in range(6):
            x=44-5*i; t=10+(i%3==0)
            a.p(W[0],(s*x,t),(s*(x-4),t),(s*(x-6),27),(s*(x-2),27))
            a.p(W[[4,5,4,4,5,4][i]],(s*x,t+1),(s*(x-3),t+1),(s*(x-5),25),(s*(x-2),25))
            across(W[6],x-3,x,t+1);across(W[2],x-4,x-2,26)
            for y in [13,23]:across(W[1],x-2,x-2,y)
            a.l(W[3],((x-2)*s,15+i%3),((x-3)*s,20+i%3))
        for i,n in enumerate(([1,3,1,6,8,2,5,1,4,3,0,4,7,2,3,1,0] if s>0 else [0,3,6,5,8,3,6,3,2,1,0,2,4,6,3,1,0])):
            u=13-i//8
            across(W[0],u-n,14-i//8,10+i)
            if n and i<16:across(W[5 if i%3==1 else 4],u-n+1,u+1,10+i)
            if n>=3:across(W[6],u-n+1,u-n+2,10+i)
        for j,c in enumerate([W[0],G[4],W[1]]):
            a.l(c,(41*s,24+j),(32*s,27+j),(29*s,27+j),(21*s,24+j),(18*s,27+j),(17*s,31+j))
        a.h(G[5],16*s,17*s,32)
        for x in [41,21]:
            a.stamp(W,x*s-3,21,'..000.. .05650. 0554440 0622240 0543420 0254210 0444430 0222210 0444430 0223210 0223210 0111110 0000000')
        ivy(a,s*40,29,2,s)


@lru_cache(None)
def _sprite(kind):
    fn,w,h={'clock':(clock,70,126),'gate':(gate,146,70),'lamp':(lamp,15,34),
            'bridge':(bridge,90,36),'wall':(wall,64,24)}[kind]
    im=Image.new('RGBA',(w+4,h+3))
    fn(Pen(im))
    return im,h


def draw(im,kind,x,y):
    sprite,h=_sprite(kind)
    im.alpha_composite(sprite,(round(x)-sprite.width//2,round(y)-h))
