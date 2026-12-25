"""Original native-pixel architecture studies for the town composition sheets."""
from PIL import Image, ImageDraw, ImageFilter
from random import Random

ink, bark, oak, toffee, honey, sun = '462832 673738 995034 c7763f f0a751 ffe499'.split()
stone = '51404b 80616a ac8474 d4ab88 f8d5a1'.split()
red = '62273a 942f39 b84336 d85a36 f77c3d ffaa5a'.split()
jade = '263a45 255059 267071 379683 5cb99a a7dab0'.split()
blue = '332b3d 3b3952 435477 53739a 769dc2 a9cdd0'.split()
gold = '612e2e 99462e c96329 e28930 f9ae47 ffe085'.split()

class Painter:
    def __init__(self, w, h):
        self.im = Image.new('RGBA', (w,h))
        self.d = ImageDraw.Draw(self.im)
        self.r = Random(912)
    def b(self,c,x,y,w=1,h=1):
        self.d.rectangle((x,y,x+w-1,y+h-1),'#'+c)
    def p(self,c,*points): self.d.polygon(points,'#'+c)
    def l(self,c,*points): self.d.line(points,'#'+c)
    def e(self,c,x,y,w,h): self.d.ellipse((x,y,x+w-1,y+h-1),'#'+c)
    def beam(self,x,y,w,h=4):
        b=self.b
        b(ink,x,y,w,h); b(oak,x+1,y+1,w-2,h-2); b(honey,x+1,y+1,w-2)
        for i in range(3,w-2,8): b(toffee,x+i,y+2,self.r.randint(1,3))
    def post(self,x,y,h,w=5):
        b=self.b
        b(ink,x,y,w,h); b(oak,x+1,y,w-2,h-1); b(toffee,x+1,y,1,h-2)
        for j in range(y+4,y+h-6,9): b(honey,x+1,j,1,4)
        b(ink,x-1,y+h-5,w+2,5); b(stone[2],x,y+h-4,w,3); b(stone[4],x,y+h-4,w-1)
        b(stone[1],x+w-2,y+h-3,2,2)
    def masonry(self,x,y,w,n):
        b=self.b
        b(stone[0],x,y,w,n*5+1)
        for j in range(n):
            left=x+1; top=y+j*5+1
            while left<x+w-2:
                a=min(x+w-1-left,self.r.randint(6,11)); s=self.r.randint(1,2)
                if x+w-1-left-a<4: a=x+w-1-left
                b(stone[s],left,top,a-1,4); b(stone[s+1],left,top,a-2,3)
                b(stone[s+2],left+1,top,a-3); b(stone[s],left+a-3,top+2)
                left+=a
    def wall(self,x,y,w,h):
        b=self.b
        b(ink,x,y,w,h); b('edb76d',x+2,y+2,w-5,h-5); b('ffdc94',x+3,y+5,w-12,h-16)
        b('c08050',x+w-8,y+3,5,h-5)
        for i in range(30):
            b(self.r.choice(['e7ae6b','ffe8ad']),self.r.randrange(x+3,x+w-11),self.r.randrange(y+3,y+h-8),2)
        self.masonry(x,y+h-10,w,2); self.beam(x-1,y+h-13,w+2)
        for t in (x,x+w-6): self.post(t,y,h,6)
        b(bark,x+1,y,w-2,5); b(oak,x+2,y+5,w-4,2)
    def window(self,x,y,w,h):
        b=self.b
        b(oak,x-1,y-1,w+2,h+2); b(ink,x,y,w,h); b('d56935',x+2,y+2,w-4,h-4)
        b('ffae42',x+2,y+4,w-5,h-6); b('ffe780',x+2,y+h-6,w-6,4)
        for i in range(x+5,x+w-2,4): b(bark,i,y+1,1,h-2)
        b(bark,x+1,y+h//2,w-2); self.beam(x-2,y+h,w+4)
    def steps(self,c,y,w):
        for i in range(3):
            a=c-w//2-2*i; t=y+i*3; d=w+4*i
            self.b(stone[0],a,t,d,4); self.b(stone[2],a+1,t,d-2,3)
            self.b(stone[3],a+1,t,d-3,2); self.b(stone[4],a+2,t,d-5)
            for j in range(a+6+i*2,a+d-2,10): self.b(stone[2],j,t,1,2)
    def door(self,c,y,w,h):
        b=self.b
        x=c-w//2
        b(ink,x,y,w,h); b('271e2d',x+2,y+2,w-4,h-3)
        for s in (-1,1):
            j=x if s==1 else x+w-1
            self.p(bark,j,y+1,j+s*4,y+4,j+s*4,y+h-4,j,y+h-1)
            self.l(oak,j+s,y+4,j+s,y+h-2)
            self.l('572f34',j+s*3,y+4,j+s*3,y+h-4)
            for t in (y+10,y+h-8):
                self.l(ink,j,t,j+s*4,t); b(honey,j+s*3,t)
        for k in range(3):
            b(['3b2431','512e32','7f4336'][k],x+5-k,y+h-3+k,w-10+k*2)
        for side in (x-4,x+w-1): self.post(side,y,h+1)
        self.beam(x-5,y-3,w+10,5); self.steps(c,y+h,w+4)
    def roof(self,c,y,a,z,depth,pal,curve=0):
        # Model the edge of every tile course; tails fan out with the eave.
        b,l=self.b,self.l
        def pos(t,u):
            return c+round(u*(a+(z-a)*t)), y+round(depth*(1.27*t-.27*t*t)-curve*abs(u)**4)
        rows=round(depth/5); tiles=round(z/3.2)
        def at(i,j): return pos(i/rows,2*j/tiles-1)
        for i in range(rows):
            for j in range(tiles):
                tl,tr,br,bl=at(i,j),at(i,j+1),at(i+1,j+1),at(i+1,j)
                shade=(1 if j/tiles>.74 else 0) + self.r.choice([0,0,0,0,1])
                self.p(pal[3-shade],*tl,*tr,*br,*bl)
                l(pal[1],*tl,*bl); l(pal[2-shade],*bl,*br)
                l(pal[4-shade],tl[0]+1,tl[1],bl[0]+1,bl[1]-1)
                l(pal[4-shade],bl[0]+1,bl[1]-1,br[0]-2,br[1]-1)
                if self.r.randrange(3)==0: b(pal[5-shade],bl[0]+1,bl[1]-2,2)
        for j in range(tiles+1):
            x,t=at(rows,j); nx,nt=at(rows,min(j+1,tiles))
            for k,col in enumerate([pal[1],pal[0],ink,oak,bark,ink]): l(col,x,t+k,nx,nt+k)
            b(pal[0],x-1,t-1,4,4); b(pal[3],x-1,t-1,3,3); b(pal[4],x-1,t-1,2); b(pal[5],x-1,t); b(pal[1],x+1,t+1)
        for s in (-1,1):
            for i in range(rows):
                x,t=pos(i/rows,s); nx,nt=pos((i+1)/rows,s)
                for n,col in enumerate([ink,pal[1],pal[4],pal[3],pal[0]]): l(col,x+n-2,t,nx+n-2,nt)
            x,t=pos(1,s); self.stud(x,t)
        self.beam(c-a-2,y-curve-3,2*a+5,5)
        for j in range(c-a,c+a+1):
            top=pos(0,(j-c)/a)[1]
            b(pal[0],j,y-curve+1,1,top-y+curve+1); b(pal[4],j,top-3,1,3); b(pal[5],j,top-3)
            if (j-c)%6==0: b(pal[2],j,top-2,1,3)
        for j in [c-a,c+a]: self.stud(j,y-curve-2)
    def stud(self,x,y):
        self.e(ink,x-3,y-3,7,7); self.e(toffee,x-2,y-2,5,5); self.e(sun,x-2,y-2,4,4); self.b(oak,x,y,2,2)
    def lamp(self,x,y):
        b=self.b
        b(ink,x-1,y-5,3,22); b(honey,x,y+12,1,6)
        b(bark,x-3,y-1,7,14); self.e(ink,x-5,y,11,12); self.e('be3334',x-4,y+1,9,10)
        self.e('fc5b28',x-3,y+1,6,9); self.e('ffaf38',x-3,y+2,4,6); b(sun,x-2,y+2,2,3)
        for k in (3,8): b('bc392b',x-4,y+k,9)
        b(honey,x-2,y-1,5); b(honey,x-2,y+11,5)
    def flowers(self,x,y,w):
        b=self.b
        self.beam(x,y,w,6)
        for j in range(x+1,x+w,3):
            t=y-self.r.randrange(1,5)
            self.e('30483a',j-3,t-2,7,6); self.e('50803c',j-2,t-3,5,5)
            b('96ba40',j-1,t-3,2,2); b('cee855',j-2,t-2,2)
        for j in range(x+2,x+w,5):
            t=y-self.r.randrange(1,6)
            self.e('be3b4b',j-1,t-1,4,4); b('ff8181',j-1,t-1,3,2); b('fff6ad',j,t)
    def dojo(self):
        b,l,p=self.b,self.l,self.p
        self.wall(15,39,99,48)
        for x in (24,86):
            self.window(x,52,18,19); self.flowers(x-1,77,20)
        self.door(64,51,26,36)
        for x in (40,82): self.post(x,45,43,6)
        for x in (20,94): self.beam(x,45,15,4)
        self.roof(64,13,34,59,29,red,7)
        for x in (15,113): self.lamp(x,46)
        for s in [-1,1]:
            x=64+s*34
            p(ink,x-4,5,x+s*7,1,x+s*6,8,x,12)
            l(honey,x,6,x+s*5,4,x+s*4,7,x,9)
            for y in range(4):
                x=64+(2+6*y)*s
                b(bark,x-3,52,7,13); b('216074',x-2,53,5,11); b('478e93',x-2,53,2,10); b(sun,x-2,62,5)
        # Peaked entry canopy with copper flashings and a rising-sun medallion.
        p(ink,31,51,64,21,97,51,92,56,36,56)
        p(oak,36,52,64,26,92,52); p('f3ad53',40,51,64,30,88,51)
        for x in range(47,84,6): b(bark,x,33+abs(x-64),2,max(1,20-abs(x-64)))
        for s in (-1,1):
            for k,col in enumerate([ink,'722b36','bb3b31','e05730','ff8b3e','ffbf5a',ink,bark,honey,ink]):
                l(col,64,18+k,64+s*16,34+k,64+s*25,40+k,64+s*34,42+k)
            self.stud(64+s*32,46)
            self.lamp(64+s*22,54)
        self.beam(36,50,57,5)
        self.e(ink,54,33,21,21); self.e(toffee,55,34,19,19); self.e(sun,55,34,18,17)
        self.e('932633',57,36,15,15); self.e('de4230',58,37,12,12)
        p(sun,64,37,66,41,70,43,66,45,64,49,62,45,58,43,62,41)
        b(oak,63,42,3,3); self.stud(64,20)
    def forge(self):
        b,p,l,e=self.b,self.p,self.l,self.e
        self.wall(9,46,78,41); self.door(32,55,21,32)
        self.roof(47,21,27,41,28,blue,1)
        self.window(28,37,12,10)
        p(ink,20,38,34,24,48,38,48,41,34,31,20,41)
        for i,c in enumerate([honey,oak,bark]): l(c,20,37+i,34,25+i,48,37+i)
        # Chimney neck and rough cut stone mantle.
        p(ink,56,49,61,32,61,9,79,9,79,30,87,49)
        self.masonry(61,9,19,6)
        for i in range(3): self.masonry(60-i*2,34+i*5,21+i*4,1)
        b('604854',75,10,4,23); b('88615c',74,12,1,20)
        for i in [10,28]: self.beam(59,i,23,4)
        self.masonry(57,4,26,1); b(stone[3],58,2,24,3); b(ink,61,3,18,2)
        self.masonry(52,47,37,8); self.beam(50,46,41,5)
        e(stone[0],54,52,33,31); b(stone[0],54,67,33,17)
        for x,y in [(55,64),(58,58),(63,55),(68,53),(74,55),(79,58),(82,64)]:
            b(stone[2],x,y,4,6); b(stone[4],x,y,4,2)
        e('401e2b',58,59,25,23); b('401e2b',58,70,25,13)
        e('b22f22',60,64,21,19); b('b22f22',60,75,21,8)
        for x,y in [(62,71),(66,66),(70,62),(73,69),(77,65)]:
            p('ff6420',x-3,81,x-2,y+6,x+1,y,x+1,y+5,x+4,y+8,x+4,81)
            p('ffc629',x-2,81,x,y+5,x+3,80)
        e('fff59d',64,75,13,7); b('ffae2f',58,81,24,2)
        self.masonry(51,83,39,1); b(honey,56,83,29,2)
        for x,y in [(65,61),(76,63),(62,68),(69,66)]: b(sun,x,y,1,2)
        self.lamp(14,54)
        # Blacksmith's anvil on a stump.
        e(ink,42,85,19,9); b(bark,43,83,17,8)
        for i in range(44,58,4): b(toffee,i,85,2,6)
        e(honey,42,81,19,6)
        p(ink,38,73,63,73,63,78,56,79,55,81,59,84,44,84,47,80,41,77)
        b('a2bdcf',39,73,23,2); b('657495',43,75,19,2); b('41445b',48,77,6,5); b('8998a4',46,82,10)
        for i,c in enumerate([ink,toffee,honey,ink]): l(c,48+i,70,56+i,57)
        p(ink,39,66,43,59,56,67,52,74); p('7282a5',40,66,43,61,54,67,52,72); l('d5ded8',42,64,44,62,54,68)
    def inn(self):
        b,p,l=self.b,self.p,self.l
        self.wall(12,31,72,56); self.window(22,33,19,14); self.window(55,33,19,14)
        self.roof(48,8,21,40,22,jade,2)
        self.post(46,35,20); self.beam(10,49,76,6)
        self.flowers(20,49,23); self.flowers(53,49,23)
        self.window(20,63,14,12); self.window(63,63,13,12)
        self.door(48,58,18,29)
        self.roof(48,55,35,42,7,red,1)
        for x in range(32,65,7):
            t=75+int(abs(x-48)/4)
            b(bark,x,67,7,t-66); b('dd5333',x+1,67,6,t-67); b('ff9251',x+1,68,2,t-69); b('ffdc8b',x+1,t-2,6)
        self.flowers(17,81,18); self.flowers(62,81,18)
        for x in (11,85): self.lamp(x,65)
        # Herb guild crest: a pale sprout on a cherrywood hanging plaque.
        self.e(ink,35,8,27,26); self.e(honey,36,9,25,23); self.e('863b36',38,11,21,20)
        self.e('4a4e32',41,18,8,7); self.e('495927',48,15,8,8)
        p('98be40',48,24,43,23,41,18,46,19,48,22); p('d2e35e',48,21,50,16,55,15,54,20,49,22)
        l('b9d447',47,28,48,24,48,21,53,16)
        self.e('e9443e',49,23,4,4); b(sun,50,24)
        l('ffed8a',42,19,47,22); l(sun,49,21,54,16)
        for x,y in [(13,23),(18,16),(20,22),(77,20),(80,25)]: self.flowers(x,y,6)
    def store(self):
        b,p,l=self.b,self.p,self.l
        self.wall(8,26,68,36); self.door(34,32,25,30)
        for x in (14,49,55,61,67):
            b(bark,x,34,6,24); b(oak,x+1,35,5,22); b(toffee,x+1,35,1,21)
        self.roof(42,7,25,37,22,gold,1)
        self.beam(17,35,34,4)
        self.lamp(14,39)
        for x in (51,73): self.post(x,46,19)
        self.beam(49,50,30,5); self.beam(49,59,30,4)
        for x,y in [(56,42),(63,34),(70,39)]:
            b(ink,x-2,y,5,60-y); b('74819e',x-1,y+2,3,52-y); b('d0e6df',x-1,y+2,1,52-y)
            b(bark,x-4,53,9,3); b(honey,x-3,54,7); b(toffee,x,56,1,4); b(sun,x-1,60,3,2)
        for x,y in [(5,51),(13,54)]:
            b(ink,x,y,13,12); b(oak,x+1,y+1,11,10); b(honey,x+1,y+1,11); b(toffee,x+1,y+2,1,9)
            l(honey,x+2,y+9,x+10,y+2); b(toffee,x+2,y+10,9)
    def board(self):
        b=self.b
        for x in (9,40): self.post(x,16,28)
        b(ink,6,16,42,19); b(oak,7,17,40,17)
        for i in range(19,34,4): b(bark,7,i,40)
        self.beam(5,32,44,4)
        for x,y,w,h in [(11,20,9,10),(21,18,11,13),(34,21,8,8)]:
            b(bark,x+1,y+1,w,h); b('f5c983',x,y,w,h); b('fff1b4',x,y,w-1,h-2)
            for j in range(y+3,y+h-2,2): b('be8d65',x+2,j,w-4)
            b('b33535',x+w//2,y,2,2)
        self.roof(27,6,16,22,7,red,0)

def draw(im,kind,x,y):
    w,h={'dojo':(128,98),'forge':(100,98),'inn':(96,98),'store':(84,73),'board':(54,46)}[kind]
    a=Painter(w,h)
    getattr(a,kind)()
    mask=a.im.getchannel('A').filter(ImageFilter.MaxFilter(3))
    dst=Image.new('RGBA',(w,h))
    d=ImageDraw.Draw(dst)
    d.ellipse((3,h-h//6,w-2,h-1),(65,35,50,72)); d.ellipse((8,h-h//7,w-6,h-3),(57,34,48,115))
    dst.paste('#'+ink,(0,0,w,h),mask); dst.alpha_composite(a.im)
    im.alpha_composite(dst,(x-w//2,y-h+1))
