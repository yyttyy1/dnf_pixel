"""Mist Crossing, original joint drawings. Render at native resolution; no external art."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from math import sin,cos,pi
import hashlib, json

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'Art'
SHOW=ROOT/'Review'
INK='#211b37'
COP=['#6a284a','#a3374c','#df543f','#fc8653','#ffbc69','#ffe4a0']
GOLD=['#744044','#b76236','#e59a45','#ffd779','#fff5c8']
SEA=['#263157','#225273','#23858b','#53c8b7','#b3f4cc']
SILK=['#472953','#704078','#a35e8b','#dda6ac','#ffe1b5','#fff5cf']
def start(w=128,h=128):
    global im,d
    im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
def poly(c,points,o=None): d.polygon([(round(x),round(y)) for x,y in points],c,o)
def line(c,w,*points):d.line([(round(x),round(y)) for x,y in points],c,w,joint='curve')
def oval(x,y,w,h,c,o=None):d.ellipse((round(x-w),round(y-h),round(x+w),round(y+h)),c,o)
def bead(x,y,r,p):
    oval(x,y,r,r,p[0],INK);oval(x,y-1,r-1,r-2,p[2]);oval(x-1,y-r//2,r//2,r//3,p[-1])
def local(x,y,s=1,rot=0,k=1):
    a,b=cos(rot),sin(rot)
    def pts(*points):return [(x+s*(a*u*k-b*v), y+b*u*k+a*v) for u,v in points]
    return pts
def claw(x,y,s,rot,gap):
    m=local(x,y,s,rot)
    bead(x,y+2,8,SEA)
    poly(COP[0],m((-8,-7),(0,-15),(9,-15),(18,-11),(22,-4),(12,-5),(9,-3),(2,1),(-6,2)),INK)
    poly(COP[3],m((-7,-7),(1,-14),(10,-13),(17,-10),(20,-6),(11,-7),(6,-5),(-4,-3)))
    poly(COP[4],m((-3,-9),(1,-13),(9,-12),(13,-10),(5,-10),(1,-7)))
    line(COP[5],2,*m((-1,-10),(2,-12),(6,-12)))
    m=local(x,y,s,rot+gap)
    poly(COP[1],m((-6,0),(5,-2),(9,0),(12,-2),(19,-2),(15,4),(6,9),(-3,8),(-7,5)),INK)
    poly(COP[3],m((0,0),(4,0),(9,2),(15,0),(11,4),(5,6),(-2,4)))
    bead(x,y,4,GOLD)

def crab(row,i):
    start();u=i/7;w=sin(i*pi/4);v=cos(i*pi/4)
    lift=[.15+.05*w,.19+.81*u,1-.04*w,.96-u*u,.05+.1*(1-u),.12*u][row]
    span=[32,32+4*u,36+2*w,36-u,36-3*u,37-5*u][row]
    down=[0,0,0,5*u,11+round(3*v),5*(1-u)][row]
    x=64+round((3*w if row==4 else -3*u if row==3 else 0));y=86+round(2*w+down-4*lift)
    for s in (-1,1):
        for j in (2,1,0):
            a=x+s*(11+8*j); b=y+9+j*2
            knee=(a+s*9, b-1+round(2*(w if j==1 else v)))
            foot=(a+s*(13+round(w*s)),115-j*3-(7 if row==4 and j==2 else 0))
            for thick,c in [(9,INK),(6,COP[1]),(3,COP[3])]:
                line(c,thick,(x+s*10,y+9),knee,(foot[0],foot[1]-4))
            bead(*knee,4,COP)
            poly(INK,[(foot[0]-s*4,foot[1]-5),foot,(foot[0]+s*4,foot[1]),(foot[0]+s*2,foot[1]-6)])
            line(COP[2],2,(foot[0],foot[1]-5),(foot[0]+s*2,foot[1]-1))
    # The capstan is strapped over the carapace; the loose tail trails behind the right claw.
    a=x+6
    tail=[(a+7,y-25),(x+23,y-29),(x+32,y-24+3*v),(x+34+w*3,y-16+2*v)]
    line(INK,6,*tail);line(GOLD[2],4,*tail);line(GOLD[3],1,*tail)
    bead(*tail[-1],4,SEA)
    for j in range(4):
        oval(a,y-16-4*j,15,5,GOLD[1],INK);oval(a-1,y-17-4*j,11,3,GOLD[3]);
    oval(a,y-30,16,5,SEA[1],INK);oval(a-1,y-31,13,3,SEA[3]);oval(a-1,y-31,7,2,SEA[0])
    bead(a-2,y-33,4,GOLD)
    m=local(x,y)
    poly(SEA[0],m((-31,-10),(-27,-18),(-13,-22),(12,-21),(27,-16),(31,-6),
        (29,5),(18,13),(-16,14),(-28,9)),INK)
    poly(SEA[2],m((-29,-10),(-26,-16),(-12,-21),(12,-20),(25,-15),(28,-9),(13,-5),(-18,-4)))
    poly(SEA[3],m((-26,-13),(-17,-18),(-10,-19),(6,-18),(-8,-16),(-17,-11)))
    for s in (-1,1):
        for j in range(3):
            line(SEA[3],2,*m((s*(20+j*3),-13+j),(s*(15+j*3),-10+j)))
    oval(x-4,y+1,24,12,COP[1],INK);oval(x-5,y,22,10,COP[3]);oval(x-7,y+5,14,5,GOLD[3]);
    line(INK,2,*m((-12,4),(-8,6),(-5,4),(-2,6),(2,4)))
    for s in (-1,1):
        ex=x-5+s*11;ey=y-7+(2 if row==4 else 0)
        oval(ex,ey,7,9,INK);oval(ex-1,ey,5,7,GOLD[4]);oval(ex-2,ey+1,3,5,INK)
        oval(ex-3,ey-2,1,1,'white')
        if row==4:
            oval(ex,ey,6,8,COP[3]);line(INK,2,(ex-4,ey-3),(ex+4,ey+3));line(INK,2,(ex+4,ey-3),(ex-4,ey+3))
        else: line(INK,3,(ex-s*6,ey-3),(ex+s*6,ey-8))
        cx=x+s*span;cy=y+1-30*lift+2*s*v
        limb=[(x+s*18,y+8),(x+s*28,y+1),(cx,cy)]
        line(INK,12,*limb);line(SEA[1],9,*limb);line(SEA[3],4,*limb)
        bead(x+s*28,y+1,6,GOLD)
        claw(cx,cy,s,-.75*lift+.16*s*w,-.15+.5*lift)
    return im

def moth(row,i):
    start();u=i/7;w=sin(i*pi/4);v=cos(i*pi/4)
    x=64;y=66+round([3*w,-1-3*u,-4+2*w,-4+14*u*u,11+2*v,10*(1-u)][row])
    r=[.25*w,-.5*u,-.39+.12*w,-.5+1.01*u,.35+.05*v,.4-.53*u][row]
    for s in (-1,1):
        m=local(x,y,s,r,.81+.08*v)
        def shape(c,*points,o=None):poly(c,m(*points),o)
        shape(SILK[1],(6,-2),(32,0),(43,10),(44,20),(35,18),(38,31),(27,25),
            (24,32),(10,22),o=INK)
        shape(SILK[3],(10,4),(31,6),(39,15),(29,14),(34,24),(19,17),(15,21))
        shape(SEA[1],(8,4),(10,-17),(26,-25),(44,-32),(56,-33),(58,-29),(55,-15),
            (51,-12),(52,-4),(46,-2),(45,6),(35,4),(33,11),(19,4),(7,7),o=INK)
        shape(SEA[3],(11,1),(15,-16),(33,-24),(55,-30),(51,-16),(46,-11),(47,-5),
            (36,-1),(30,6),(24,1))
        shape(SILK[5],(9,-3),(17,-15),(32,-22),(48,-26),(38,-14),(28,-11),(22,-2))
        shape(GOLD[2],(34,-21),(44,-23),(40,-19),(45,-14),(36,-15),(31,-10),o=INK)
        bead(*m((37,-17))[0],4,SILK)
        for j in range(3):line(SEA[4],2,*m((39+j*5,-7-j*3),(43+j*5,-8-j*3)))
        line(GOLD[3],2,*m((14,-3),(21,-9),(29,-12)))
        stalk=[(x+s*4,y-8),(x+s*11,y-25),(x+s*20,y-29+3*v),(x+s*22,y-22+3*v)]
        line(INK,4,*stalk);line(GOLD[2],2,*stalk);bead(*stalk[-1],4,GOLD)
        for j in range(2):
            line(INK,3,(x+s*6,y+8),(x+s*(12+j*3),y+17),(x+s*(13+j*4+w*2),y+22+j*3))
    oval(x,y+15,10,14,INK);oval(x,y+15,8,12,GOLD[1]);oval(x,y+15,6,9,GOLD[3]);oval(x,y+15,4,7,GOLD[4]);
    for j in (11,20):line(GOLD[1],1,(x-7,y+j),(x+7,y+j))
    oval(x-2,y,16,12,SILK[3],INK);oval(x-4,y-3,13,9,SILK[0]);
    for s in (-1,1):
        ex=x-5+s*6
        if row==4:line(GOLD[3],2,(ex-s*3,y-1),(ex+s*3,y-5))
        else:oval(ex,y-3,2,4,GOLD[3]);oval(ex,y-4,1,2,GOLD[4]);
    m=local(x-3,y)
    poly(SILK[2],m((-17,-8),(-11,-15),(-5,-21),(6,-21),(11,-15),(19,-8),(13,-10),(-1,-8)),INK)
    poly(SILK[4],m((-14,-10),(-5,-20),(4,-20),(-2,-11)))
    line(GOLD[3],2,*m((-16,-9),(-2,-10),(15,-10)));bead(x-4,y-19,4,GOLD)
    return im

def props():
    start(144,48)
    for x,lit in ((24,False),(72,True)):
        oval(x,42,10,4,SEA[0],INK);line(INK,6,(x,40),(x,10));line(GOLD[2],2,(x-1,40),(x-1,10))
        oval(x,23,9,11,GOLD[3] if lit else SEA[1],INK)
        oval(x,23,5,9,GOLD[4] if lit else SEA[2])
        for j in (13,32): oval(x,j,9,3,GOLD[2] if lit else SEA[2],INK)
        bead(x,9,4,GOLD if lit else SEA)
        if lit:
            for s in (-1,1):
                line(GOLD[3],2,(x+12*s,15),(x+16*s,11));line(GOLD[4],2,(x+12*s,22),(x+17*s,22))
    for s in (-1,1):
        for w,c in [(8,INK),(6,GOLD[1]),(3,GOLD[3])]:
            line(c,w,(120,33),(120+8*s,23),(120+12*s,32),(120,39),(120-9*s,43))
    bead(120,33,5,COP);line(COP[3],3,(115,10),(120,16),(125,10))
    return im

def render():
    ART.mkdir(exist_ok=True); SHOW.mkdir(exist_ok=True)
    index={}; props().save(ART/'crew-props.png')
    shadows=Image.new('RGB',(768,256),'#efdbb7')
    for name,fn in [('cable-crab',crab),('lantern-moth',moth)]:
        sheet=Image.new('RGBA',(1024,768)); frames=[]
        for pose in range(48):
            row,col=divmod(pose,8);tile=fn(row,col)
            sheet.paste(tile,(128*col,128*row));box=tile.getbbox()
            if col==6:shadows.paste(INK,(128*row,128*len(index),128*row+128,128*len(index)+128),tile.getchannel('A'))
            assert min(box[:2])>=2 and max(box[2:])<=126,(name,pose,box)
            assert tile.getchannel('A').getextrema()==(0,255)
            frames.append({'pose':pose,'bounds':box,'rgba':hashlib.sha256(tile.tobytes()).hexdigest()})
        assert len({f['rgba'] for f in frames})==48
        sheet.save(ART/(name+'.png'));index[name]=frames
    shadows.save(SHOW/'silhouettes.png')
    (ART/'index.json').write_bytes(json.dumps(dict(frame=[128,128],anchor=[64,116],ppu=32,columns=8,
        rows=['idle','raise','lock','strike','exposed','recover'],props=['off','on','knot'],frames=index),indent=2).encode())
if __name__=='__main__':render()
