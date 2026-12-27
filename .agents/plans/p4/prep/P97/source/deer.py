"""P97. Hand-keyed joints and local pixel cuts. All art faces right."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFilter

HERE=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'art'
OUT.mkdir(parents=True,exist_ok=True)
ink,deep,blue,teal,lit,mint,ice,cream,white,brown,amber,gold,red,rouge=(
 '#231d37','#27426a','#1e6991','#2198a3','#58d7be','#97ffe0','#bbdbe0','#fff6de',
 '#fffefa','#84404a','#ef9744','#ffdf70','#ba2842','#ff654c')

class Pen:
    def __init__(self):
        self.im=Image.new('RGBA',(64,64)); self.d=ImageDraw.Draw(self.im); self.at(0,0)
    def at(self,x,y): self.x=x; self.y=y
    def pts(self,xy): return [(self.x+x,self.y+y) for x,y in zip(xy[::2],xy[1::2])]
    def p(self,c,*xy): self.d.polygon(self.pts(xy),c)
    def l(self,c,*xy,w=1): self.d.line(self.pts(xy),c,width=w)
    def r(self,c,*xy): self.d.rectangle(self.pts(xy),c)
    def edge(self):
        outline=Image.new('RGBA',self.im.size,ink)
        outline.putalpha(self.im.getchannel('A').filter(ImageFilter.MaxFilter(3)))
        return Image.alpha_composite(outline,self.im)

# Back xy, cheek xy relative to the back, ear droop, tail fan, bell swing,
# near hind xy, near fore xy, far hind xy, far fore xy, lid, opacity.
keys=[
 (0,0,0,0,0,0,0, 0,0,0,0,0,0,0,0,0,255),
 (0,-1,0,0,0,-1,0, 0,0,0,0,0,0,0,0,0,255),
 (0,-1,0,-1,-1,-2,1, 0,0,0,0,0,0,0,0,0,255),
 (0,-1,0,0,0,-1,1, 0,0,0,0,0,0,0,0,0,255),
 (0,0,1,0,1,0,0, 0,0,0,0,0,0,0,0,0,255),
 (0,1,1,0,3,1,-1, 0,0,0,0,0,0,0,0,1,255),
 (0,1,0,0,1,2,-1, 0,0,0,0,0,0,0,0,0,255),
 (0,0,0,0,-2,1,0, 0,0,0,0,0,0,0,0,0,255),
 (-1,3,1,4,3,3,-2, 0,0,-3,-4,0,0,0,0,1,158),
 (-1,0,0,1,1,1,-1, 0,0,-4,-9,0,0,1,0,0,230),
 (0,-1,-1,-1,-1,-1,0, 0,0,4,-6,0,0,1,0,0,255),
 (1,2,1,3,3,-3,2, 0,0,3,0,0,0,0,0,1,255),
 (0,2,1,3,4,-1,-2, -3,0,-3,-5,0,0,0,-2,0,255),
 (1,-1,2,0,4,0,-3, -6,0,0,-10,-6,-2,6,-7,0,255),
 (1,-3,2,1,4,2,-4, -10,-6,10,-8,-9,-4,5,-10,0,255),
 (1,-3,2,2,3,3,-3, -11,-9,12,-5,-9,-8,6,-5,0,255),
 (2,0,2,3,2,1,-2, -4,-5,9,0,-6,-6,3,-1,0,255),
 (1,3,1,3,4,-2,2, 1,0,4,0,0,0,1,0,1,255),
 (0,1,1,1,2,-2,2, 0,0,3,0,0,0,0,0,0,255),
 (0,0,0,0,1,-1,1, 0,0,1,0,0,0,0,0,0,241),
 (0,-1,-1,-1,0,1,0, 0,0,-1,-2,0,0,-1,0,1,208),
 (0,-2,-1,-1,-1,3,-1, 0,-1,-3,-5,1,-2,-2,-3,1,157),
 (-1,-3,-1,0,1,4,-1, 0,-3,-4,-7,1,-4,-2,-5,1,92),
 (-1,-4,-1,1,3,5,0, 0,-5,-5,-9,1,-6,-2,-7,1,38)]

def leg(b,root,toe,rear,near):
    x,y=root; u,v=toe
    k=(x+u)//2+(-2 if rear else 1); h=(y+v)//2
    b.p(blue if near else deep,x-3,y,x+3,y,k+2,h,u+1,v-1,u-1,v-1,k-1,h)
    b.p(cream if near else lit,x-1,y,x+2,y,k+1,h,u+1,v-3,u,v-3,k,h)
    b.p(deep,u-1,v-3,u+1,v-3,u+3,v-1,u+3,v,u-1,v)
    b.l(gold if near else amber,u-1,v-3,u+1,v-3)
    b.l(teal,u+2,v-1,u+2,v)

def antlers(b):
    for side in [-1,1]:
        def tine(*xy):
            line=[v if j%2 else side*v for j,v in enumerate(xy)]
            b.l(brown,*line,w=3); b.l(gold if side<0 else amber,*line,w=1)
        tine(3,-5,5,-10,10,-14,10,-18)
        tine(6,-11,5,-16); tine(10,-14,14,-15,15,-18)
        b.r(amber,side*10-1,-18,side*10+1,-17)
        b.l(cream,side*10-1,-18,side*10,-18)
        b.r(gold,side*5-1,-10,side*5+1,-9)

def draw(i):
    x,y,h,k,ear,tail,swing,rx,ry,fx,fy,rx2,ry2,fx2,fy2,lid,opacity=keys[i]
    hx,hy=min(2,x+h),y+k
    b=Pen(); b.at(x,y)
    b.p(deep,18,36,10,35,5,28+tail,10,30+tail,9,25+tail,15,28+tail)
    b.p(teal,17,34,10,33,6,29+tail,12,31+tail,10,26+tail,14,29+tail)
    b.l(mint,6,28+tail,12,31+tail,10,26+tail,14,28+tail)
    b.at(0,0)
    leg(b,(25+x,39+y),(24+rx2,51+ry2),True,False)
    leg(b,(32+x,39+y),(32+fx2,51+fy2),False,False)
    b.at(43+hx,23+hy)
    b.p(blue,2,-5,8,-10,13,-10+ear,11,-5+ear,7,-2)
    b.l(mint,7,-8,12,-10+ear)
    antlers(b)
    back=b.edge()
    b=Pen(); p,l,r=b.p,b.l,b.r
    leg(b,(19+x,39+y),(16+rx,54+ry),True,True)
    leg(b,(37+x,39+y),(39+fx,54+fy),False,True)
    b.at(x,y)
    p(deep,13,37,15,32,20,29,31,30,37+h,21+k,44+h,24+k,42,38,39,44,34,45,30,42,24,42,18,46,14,43)
    p(blue,14,36,16,32,21,30,31,30,39+h,20+k,43+h,24+k,39,42,33,41,27,40,20,42,17,44,14,40)
    p(teal,14,37,17,32,20,30,31,30,38+h,22+k,38,32,30,36,24,35,19,39,17,42)
    p(lit,15,35,17,32,21,30,30,30,24,32,19,32)
    p(ice,19,43,24,39,30,40,35,37,40+h,26+k,44+h,26+k,42,38,39,43,36,44,31,41,24,41)
    p(cream,31,39,35,37,40+h,26+k,43+h,28+k,41,38,38,42,34,40)
    l(white,40,34,40,38,38,40)
    for u,v in ((18,34),(21,36),(24,33)):
        r(cream,u,v,u+1,v+1)
    # A cut in the mane and the ferryman's knotted collar.
    p(deep,30,31,30+h,25+k,34+h,26+k,35+h,21+k,40+h,24+k,36,30)
    p(lit,30,30,33+h,25+k,38+h,23+k,36,28)
    p(red,33+h,27+k,43+h,29+k,42+h,33+k,35+h,32+k,31+h,30+k)
    l(rouge,33+h,29+k,38+h,31+k,43+h,30+k)
    p(red,35+h,31+k,25,33,28,31,24,29,32,29)
    l(rouge,25,29,31,30,34+h,31+k)
    b.at(41+hx,31+hy)
    l(brown,0,0,swing,3,w=2)
    b.at(41+hx+swing,34+hy)
    p(brown,-2,-1,0,-2,2,-1,3,2,1,4,-1,4,-3,2)
    r(amber,-2,0,2,2); r(gold,-2,0,1,1); r(white,-1,-1,0,0)
    l(ink,0,2,0,3); l(ink,-2,2,2,2)
    b.at(43+hx,23+hy)
    p(deep,-8,-2,-6,-6,-2,-8,5,-8,9,-5,10,-1,14,0,14,3,11,6,3,6,-5,4)
    p(teal,-8,-2,-6,-5,-2,-8,4,-8,8,-5,9,0,13,1,11,5,3,5,-4,3)
    p(lit,-6,-5,-1,-8,5,-7,7,-5,4,-4,1,-5,-4,-1)
    p(ice,-5,0,-2,-2,2,-4,6,-4,8,0,13,1,12,4,10,5,2,5,-4,3)
    p(cream,-4,0,0,-3,4,-5,7,-4,8,0,13,1,11,4,3,4,-3,2)
    p(ink,11,0,14,0,14,2,12,2); l(white,12,0,13,0)
    l(brown,9,3,10,3,11,2)
    if lid: l(ink,0,0,2,1,4,0)
    else:
        r(ink,1,-3,4,1); l(ink,0,-3,3,-4,5,-3); r(blue,2,0,3,1)
        r(white,1,-3,2,-2); l(mint,2,1,3,1)
    l(rouge,-2,1,-1,1)
    p(blue,-5,-2,-11,-3,-16,-10+ear,-8,-9+ear,-4,-6)
    p(cream,-5,-4,-11,-5,-15,-10+ear,-8,-8+ear)
    l(amber,-12,-8+ear,-8,-6,-7,-5)
    p(cream,-4,-4,-3,-7,-5,-8,-1,-9,3,-8,5,-6,1,-7,-2,-5)
    body=b.edge()
    b=Pen(); b.at(43+hx,23+hy)
    b.l(blue,-10,-17,-6,-15,-3,-14,3,-14,6,-15,10,-17,w=2)
    b.l(mint,-10,-17,-6,-15,-3,-14,3,-14,6,-15,10,-17)
    a=swing//2
    b.p(blue,0,-14,a+2,-11,a,-9,a-2,-11)
    b.p(lit,0,-14,a+1,-11,a,-10,a-1,-11)
    b.l(white,a,-12,a,-11)
    string=b.im
    for layer in (back,body,string):
        if opacity!=255: layer.putalpha(layer.getchannel('A').point(lambda a:round(a*opacity/255)))
    return back,body,string,Image.alpha_composite(Image.alpha_composite(back,body),string)

if __name__=='__main__':
    pages={k:Image.new('RGBA',(512,192)) for k in ('far','near','string','hart')}
    for i in range(24):
        for page,frame in zip(pages.values(),draw(i)):
            page.paste(frame,(64*(i%8),64*(i//8)))
    for name,page in pages.items(): page.save(OUT/(name+'.png'))
