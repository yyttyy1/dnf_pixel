"""P03 pencil strokes, new dash / hook / brace poses. Right-facing; flip at the foot."""
import sys
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE.parent/'P03'))
from poses import Brush, FOX, ARM, paint, leg, unit, INK

# Root, snout advance, dive, ears swept back, tip drop, hind and fore toes.
# 0..5 spring, 6..7 land, 8..11 watch the owner, 12..15 reel in.
FOX_KEYS=[
    (0,0,0,0,1,1,0,0,0,0), (-1,2,0,2,3,-3,0,0,-1,0),
    (0,2,2,2,5,-1,-2,0,3,-4), (1,0,3,1,8,5,-5,-2,7,-6),
    (2,-2,3,0,9,11,-7,-5,10,-7), (2,-1,3,2,8,13,-5,-4,9,-3),
    (1,3,2,2,7,8,-3,0,6,0), (0,2,0,1,3,1,0,0,2,0),
    (0,0,0,-1,0,-2,0,0,0,0), (0,-1,0,-2,1,0,0,0,0,0),
    (0,0,1,-1,2,2,0,0,0,0), (0,1,1,0,1,1,0,0,0,0),
    (2,-2,3,1,9,14,-7,-6,10,-7), (1,3,1,3,7,9,-4,0,6,0),
    (-1,1,0,1,4,2,0,0,2,0), (0,0,0,0,1,-2,0,0,0,0)]

def ember(i):
    b=Brush()
    tail,far,torso,near,scarf,face=FOX
    x,y,h,k,sweep,tip,hx,hy,fx,fy=FOX_KEYS[i]
    def wick(u,v):
        t=unit((43-v)/24)
        return u-round(max(0,tip)*.35*t),v+round(tip*t)
    paint(b,tail,x,y,wick)
    leg(b,far[:1],(x,y),(hx//2,hy),1)
    leg(b,far[1:],(x,y),(fx//2,fy),-1)
    paint(b,torso,x,y)
    leg(b,near[:2]+near[6:],(x,y),(hx,hy),1 if hy else 0,boot=50)
    leg(b,near[2:6],(x,y),(fx,fy),-2 if fy else 0,boot=50)
    paint(b,scarf,x,y)
    b.bell(40+x-sweep//3,41+y)
    def ear(u,v):
        t=unit((24-v)/10)
        return u-round(sweep*t),v+round(sweep*t*.6)
    for a,z in [(0,3),(3,6),(6,11),(11,17),(17,22),(22,23)]:
        if a==17 and i in [6,13]:
            b.l(INK,38,31,41,32,44,30)
        else: paint(b,face[a:z],x+h,y+k,ear if a in (0,6) else None)
    b.finish()
    u,v=wick(10,16)
    b.glint(x+u,y+v,'#ffe776',3 if i in (4,8,12) else 2)
    return b.image

# Torso, tuck, shell roll, tail lag, ore opening, fore paw x/y, hind paw x/y.
# Six approach frames followed by two impacts, four breathing, four releasing.
ARM_KEYS=[
    (0,0,0,0,0,0,0,0,0,0), (-1,1,1,1,1,0,-1,0,0,0),
    (-2,2,3,2,-1,1,-2,-2,0,0), (0,0,4,0,-4,2,0,-5,-3,0),
    (2,-3,4,-2,-2,3,5,-6,-4,-3), (2,-1,5,2,2,4,6,-2,-4,-2),
    (2,3,4,3,-5,6,6,0,-4,0), (1,2,3,2,-3,5,5,0,-3,0),
    (0,1,2,1,-1,4,4,0,-3,0), (0,0,2,0,0,5,4,0,-3,0),
    (0,0,1,0,1,4,4,0,-3,0), (0,1,2,1,1,3,4,0,-3,0),
    (0,1,2,1,0,3,4,0,-3,0), (0,0,1,0,-1,2,3,-1,-2,0),
    (-1,-1,0,-1,1,1,1,-1,0,0), (0,0,0,0,1,0,0,0,0,0)]

def stone(i):
    b=Brush()
    belly,far,hind,front,scarf,shell,face,helm=ARM
    x,y,tuck,tilt,tip,crystal,fx,fy,hx,hy=ARM_KEYS[i]
    paint(b,belly[:4],x,y,lambda u,v:(u,v+round(tip*unit((20-u)/12))))
    paint(b,belly[4:],x,y)
    leg(b,far[:2],(x,y),(hx//2,hy),1)
    leg(b,far[2:],(x,y),(fx//2,fy),-1)
    leg(b,hind,(x,y),(hx,hy),1,18,49)
    leg(b,front,(x,y),(fx,fy),-1,34,49)
    paint(b,scarf,x,y)
    b.bell(41+x,46+y)
    def ridge(u,v): return u,v+round(tilt*(u-25)/16-crystal*unit((25-v)/11))
    paint(b,shell,x,y,ridge)
    paint(b,face,x-tuck//2,y+tuck)
    paint(b,helm,x+int(tuck>=3),y+round(tuck*.65))
    b.finish()
    if crystal>2:
        u,v=ridge(24,15)
        b.glint(x+u,y+v,'#97ffdf',3 if i==6 else 2)
    return b.image

if __name__=='__main__':
    for fn in (ember,stone):
        atlas=Image.new('RGBA',(512,128))
        for i in range(16):
            m=fn(i)
            x,y,u,v=m.getbbox()
            assert x>0 and y>0 and u<64 and v<=57, (fn.__name__,i,m.getbbox())
            atlas.paste(m,(i%8*64,i//8*64))
        atlas.save(HERE/f'art/{fn.__name__}.png')
