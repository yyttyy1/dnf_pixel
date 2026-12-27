"""暮铃镇 · 召唤师「澄铃」；64px 手工像素坐标。Python 3 + Pillow。"""
from pathlib import Path
import json
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
RES = HERE / 'Resources/P4/mageart'
SRC = HERE / 'layers'
SIZE = 64
PARTS = ['Head', 'Expression', 'LowerBody', 'UpperBody', 'Weapon']
# One equipment part may wrap around another. The z order stays the same for all poses.
ORDER = ['Head.tail', 'UpperBody.cape', 'LowerBody', 'UpperBody.torso', 'Head',
         'Expression', 'UpperBody.arm', 'Weapon', 'UpperBody.glove']
INK, DEEP, LIGHT = '#211936', '#42274b', '#fff6d6'
T0,T1,T2,T3,T4,T5 = '#183753','#245471','#2c828e','#49b6a4','#83e6bd','#d8ffd0'
P0,P1,P2,P3,P4 = '#3b2145','#682655','#9f3362','#d5536c','#ff8d76'
O0,O1,O2,O3 = '#753441','#bb5734','#ef9a3f','#ffda75'
SK0,SK1,SK2,SK3 = '#a84d47','#ee8561','#ffbc84','#ffdaac'
V0,V1,V2,V3,V4 = '#322043','#473660','#655680','#9890ab','#d8b8b2'


class Canvas:
    def __init__(self, sheet, x=0, y=0):
        self.draw = ImageDraw.Draw(sheet)
        self.x,self.y = x,y

    def pts(self, coords):
        return [(self.x+x,self.y+y) for x,y in zip(coords[::2], coords[1::2])]

    def fill(self,c,*coords):
        self.draw.polygon(self.pts(coords), fill=c)

    def line(self,c,*coords,w=1):
        self.draw.line(self.pts(coords), fill=c, width=w)

    def rect(self,c,x,y,r,b):
        self.draw.rectangle((x+self.x,y+self.y,r+self.x,b+self.y),fill=c)

    def dot(self,c,x,y):
        self.draw.point((x+self.x,y+self.y), fill=c)


# x shift, y shift, tail hem (x,y in world), back/front sole contacts, grip, bell, face.
# Moving the grip and tip independently gives the wand an arc without rotating a bitmap.
POSES = {
    'hero': (5, [
        (0, 0,(12,48),(27,60),(37,60),(40,42),(48,27),'idle'),
        (0,-1,(11,47),(27,60),(37,60),(40,41),(49,26),'idle'),
        (0,-1,(10,46),(27,60),(37,60),(40,41),(50,26),'idle'),
        (0, 0,(11,46),(27,60),(37,60),(40,42),(49,27),'idle'),
    ]),
    'walk': (10, [
        (2, 0,( 4,36),(24,59),(41,60),(38,42),(48,27),'run'),
        (3, 1,( 5,32),(26,55),(36,60),(40,42),(50,28),'run'),
        (3,-1,( 6,34),(35,57),(30,60),(43,41),(54,28),'run'),
        (2, 0,( 4,37),(41,60),(24,59),(44,40),(55,27),'run'),
        (3, 1,( 5,34),(36,60),(26,55),(42,42),(53,29),'run'),
        (3,-1,( 6,35),(30,60),(35,57),(39,41),(50,27),'run'),
    ]),
    'cast': (12, [
        (-1, 1,(12,47),(27,60),(37,60),(38,43),(49,31),'idle'),
        (-2, 2,(11,48),(26,60),(38,60),(37,40),(42,23),'focus'),
        (-1,-2,( 9,45),(26,60),(39,60),(43,30),(48,13),'focus'),
        ( 3, 0,( 4,37),(25,60),(40,60),(44,38),(57,27),'call'),
        ( 3, 1,( 4,32),(25,60),(40,60),(45,39),(57,28),'call'),
        ( 1, 0,( 8,40),(26,60),(39,60),(42,41),(53,28),'idle'),
    ]),
    'hurt': (12, [
        (-4,-2,(14,42),(24,60),(36,58),(34,43),(47,32),'pain'),
        (-3, 2,(10,44),(25,60),(37,60),(36,45),(50,36),'pain'),
        (-1, 1,( 9,48),(26,60),(37,60),(38,44),(50,31),'focus'),
    ])
}


def hair(c):
    # 3/4 fringe. Local origin = (32,13); the ribbon sits on the near temple.
    f,l,r,d = c.fill,c.line,c.rect,c.dot
    f(INK,-12,11,-11,6,-7,2,-4,1,1,1,4,-1,4,1,8,2,11,6,12,11,
        11,16,10,19,6,23,0,23,-3,22,-8,19,-9,22,-11,19,-13,19,-11,15)
    f(SK0,-8,11,7,7,10,10,10,18,6,22,0,22,-6,19)
    f(SK1,-6,10,8,9,9,13,9,18,6,21,0,21,-6,19)
    f(SK2,-5,14,6,10,9,14,9,18,6,21,1,21,-4,19)
    f(SK3,-3,15,5,11,9,15,9,18,6,20,1,20,-2,18)
    l(SK1,-1,18,1,18)
    f(T0,-11,10,-10,6,-6,3,-3,2,1,2,3,1,7,3,10,6,11,11,11,15,
        8,13,6,10,4,13,-1,15,-4,15,-6,19,-6,16,-8,16,-10,19,-10,16,-12,17)
    f(T1,-11,10,-8,6,-3,3,3,2,8,4,10,7,11,13,8,11,7,8,6,10,
        2,13,-3,14,0,11,-5,14,-7,17,-7,14,-10,17,-9,14,-11,15)
    f(T2,-11,9,-9,6,-7,4,-3,2,2,2,7,3,10,7,10,12,7,7,5,10,
        1,13,-2,13,1,10,-5,13,-6,12,-9,15,-9,13,-11,14)
    f(T3,-10,8,-7,4,-4,3,0,2,5,3,9,6,10,10,7,6,4,10,0,12,2,9,-3,11,-2,9,-9,12)
    f(T4,-9,7,-6,4,-2,3,4,3,8,5,8,6,6,5,3,8,0,9,1,7,-4,9,-5,8,-9,10)
    l(T5,-6,6,-4,5,-1,5); l(T5,-4,6,-3,6); l(T5,1,5,3,5); d(T5,5,5)
    l(T4,5,9,3,11); l(T3,-9,13,-7,11); l(T2,-10,17,-10,18)
    # Ear, side curl and bell hairpin.
    f(SK0,-8,14,-6,13,-3,15,-4,18,-6,18,-8,16)
    f(SK2,-7,14,-5,14,-4,16,-5,17,-7,16)
    d(SK1,-6,15)
    l(T0,-5,11,-4,15,-5,17); l(T2,-5,12,-5,14)
    f(INK,-15,6,-12,6,-9,8,-6,6,-5,9,-7,11,-6,14,-10,13,-14,15,-13,11)
    f(P2,-14,7,-12,7,-10,9,-12,11,-13,10)
    l(P4,-13,8,-12,8,-11,9)
    f(P3,-10,10,-7,7,-7,9,-9,11)
    f(P1,-9,11,-7,13,-10,12,-13,14,-12,12)
    f(O1,-12,11,-10,9,-8,10,-8,12,-10,13)
    r(O3,-11,10,-9,11); d(LIGHT,-10,10)
    l(O2,-9,13,-8,16); d(LIGHT,-8,15)
    l(V0,-6,18,-6,20); l(O3,-6,18,-6,19)


def face(c, mood):
    f,l,r,d = c.fill,c.line,c.rect,c.dot
    if mood in ('pain','focus'):
        l(INK,3,16,4,17,6,17,7,16)
        if mood == 'pain': l(INK,4,15,6,16,4,17)
        l(SK0,6,19,7,19)
        return
    l(DEEP,3,13,5,12)
    r(LIGHT,3,15,6,17)
    r(INK,4,14,6,17); l(INK,2,14,6,14); d(INK,2,13)
    r(P1,5,15,6,17); r(P3,5,17,6,17); d(LIGHT,5,15)
    if mood == 'call':
        r(DEEP,6,19,7,20); d(P4,6,20)
    else:
        d(SK0,7,19)


def tail(c, x, y, ex, ey):
    # A curled lock, with the return stroke held back one beat during a sprint.
    f,l = c.fill,c.line
    a,b = x-10,y+9
    if ey<=40:
        f(INK,a+3,b+6,a-1,b-2,a-6,b-3,a-11,b+1,ex+6,ey-5,ex+1,ey-5,
          ex+3,ey-2,ex,ey,ex+6,ey,ex+4,ey+1,ex+11,ey,ex+14,ey-4,a-4,b+6)
        f(T0,a+2,b+5,a-2,b-1,a-6,b-2,a-10,b+2,ex+7,ey-4,ex+3,ey-4,
          ex+5,ey-2,ex+3,ey-1,ex+10,ey-1,ex+13,ey-5,a-5,b+4)
        f(T1,a,b+3,a-3,b-1,a-6,b-2,a-9,b+1,ex+7,ey-4,ex+4,ey-4,
          ex+7,ey-2,ex+10,ey-2,ex+12,ey-6,a-5,b+3)
        f(T2,a-3,b,a-6,b-1,a-10,b+2,ex+7,ey-3,ex+9,ey-3,a-7,b+3)
        l(T3,a-8,b+2,a-6,b,a-4,b); l(T4,a-6,b,a-5,b)
        return
    u,v = (a+ex)//2-3, (b+ey)//2-3
    f(INK,a+4,b+2,a,b-3,a-5,b-5,a-4,b-3,a-8,b-2,a-11,b+2,
      u-3,v,u-2,v+3,ex,ey-3,ex+1,ey-1,ex+4,ey,ex+8,ey-1,ex+10,ey-3,
      u+6,v+6,u+6,v+1,a+3,b+5)
    f(T0,a+2,b+2,a-4,b-2,a-7,b-1,a-10,b+3,u-2,v,u,v+4,ex+1,ey-3,
      ex+6,ey-2,ex+8,ey-3,u+5,v+5,u+4,v+1,a,b+5)
    f(T1,a,b+1,a-4,b-2,a-7,b,a-9,b+4,u-1,v,u+2,v+5,ex+2,ey-3,
      ex+6,ey-3,u+3,v+4,u+3,v,a-2,b+5)
    f(T2,a-2,b,a-5,b-2,a-8,b+1,u-1,v,u+3,v+5,u+1,v,a-4,b+4)
    f(T3,a-4,b,a-6,b,a-8,b+2,a-8,b+5,a-6,b+3)
    l(T4,a-7,b+2,a-6,b+1); l(T2,u+3,v+4,ex+4,ey-3)


def boot(c, x, y, tx, ty, near):
    f,l,r,d = c.fill,c.line,c.rect,c.dot
    kx = (tx+x)//2 + max(0,60-ty)//2
    ky = (y+ty)//2
    for color,w in [(INK,6),(V1 if near else V0,4),(V2 if near else V1,2)]:
        l(color,x,y,kx,ky,tx,ty-3,w=w)
    f(INK,tx-3,ty-7,tx+2,ty-7,tx+2,ty-5,tx+1,ty-4,tx+4,ty-3,
      tx+5,ty-2,tx+5,ty-1,tx-3,ty-1)
    f(P1 if near else V0,tx-2,ty-6,tx+1,ty-6,tx,ty-4,tx+3,ty-3,tx+3,ty-2,tx-2,ty-2)
    l(P2 if near else V1,tx-1,ty-5,tx-1,ty-3,tx+3,ty-3)
    l(O3 if near else O1,tx-2,ty-6,tx+1,ty-6)
    l(P4 if near else V2,tx+2,ty-3,tx+3,ty-3)


def lower(c):
    f,l,r,d = c.fill,c.line,c.rect,c.dot
    f(INK,-4,42,4,42,8,48,6,50,2,50,-1,51,-6,50,-9,49)
    f(V1,-4,43,3,43,7,48,3,49,-1,50,-8,48)
    l(V4,-7,48,-3,49,0,49,6,48); l(LIGHT,2,49,5,48)
    f(P1,-4,43,4,43,7,47,3,48,-3,48,-8,48)
    f(P2,-3,43,3,43,5,47,2,47,0,45,-2,47,-6,47)
    f(P3,1,44,3,43,4,46,2,46); l(P3,-3,45,-4,46)
    l(O2,-5,43,0,44,4,43); l(O3,1,44,3,43)


def cape(c, back):
    f,l = c.fill,c.line
    ex,ey = (-15,44) if back else (-12,51)
    f(INK,-4,33,-8,39,ex,ey,ex+5,ey,-4,46,1,37)
    f(P1,-4,35,-8,40,ex+2,ey-1,ex+5,ey-1,-5,45,-1,38)
    l(P3,-5,37,-8,41,ex+2,ey-1)
    l(O3,ex+3,ey-1,ex+5,ey-1)


def torso(c):
    f,l,r,d = c.fill,c.line,c.rect,c.dot
    f(INK,-6,35,-3,34,5,34,7,38,5,41,5,43,0,44,-5,43,-6,40)
    f(V1,-5,36,4,35,5,37,4,42,0,43,-4,42)
    f(V4,0,36,5,36,4,42,2,42)
    l(LIGHT,3,38,3,41); l(O2,-3,42,3,42)
    f(P1,-6,36,-3,33,5,35,6,37,2,39,-5,37)
    l(P3,-5,35,2,37,5,36); l(O3,-5,36,2,38,5,37)
    d(LIGHT,2,37); d(T3,2,38)


def arm(c,x,y,gx,gy):
    f,l,r,d = c.fill,c.line,c.rect,c.dot
    sx,sy=x-4,y+38
    # Wide sleeve, elbow ahead of the shoulder on release.
    ex,ey = (sx+gx)//2-1, max(sy,gy)+1
    for col,width in [(INK,7),(P1,5),(P2,3)]:
        l(col,sx,sy,ex,ey,gx,gy,w=width)
    l(P3,sx-1,sy,sx+1,sy+2,ex,ey-1,gx,gy-2)
    l(P4,sx,sy,sx+1,sy+1)
    if gy < sy:
        r(INK,gx-4,gy+1,gx+1,gy+4)
        r(V4,gx-3,gy+2,gx,gy+3); l(LIGHT,gx-2,gy+2,gx,gy+2)
        l(O2,gx-3,gy+4,gx,gy+4)
    else:
        r(INK,gx-4,gy-2,gx-1,gy+3)
        r(V4,gx-3,gy-1,gx-2,gy+2); l(LIGHT,gx-3,gy-1,gx-3,gy+1)
        l(O3,gx-4,gy-1,gx-4,gy+2)


def hand(c):
    c.fill(INK,-2,-1,0,-2,2,-1,2,1,0,2,-2,2)
    c.rect(SK1,-1,-1,1,1); c.rect(SK3,-1,-1,0,0); c.dot(SK2,1,0)


def wand(c, gx, gy, bx, by):
    x,y = gx-round((bx-gx)*.41),gy-round((by-gy)*.41)
    for a,b in [(-1,0),(1,0),(0,1),(0,-1)]:
        c.line(INK,x+a,y+b,gx+a,gy+b,bx+a,by+b)
    c.line(O2,x,y,gx,gy,bx,by)
    c.rect(INK,x-1,y-1,x+1,y+1); c.dot(O3,x,y)
    c.x,c.y = bx,by
    f,l,r,d = c.fill,c.line,c.rect,c.dot
    f(INK,0,-6,2,-3,5,-4,5,0,3,4,0,6,-4,4,-5,0,-4,-4,-2,-3)
    f(O1,0,-5,2,-2,4,-3,4,0,2,3,0,5,-3,3,-4,0,-4,-3,-2,-2)
    f(O3,0,-5,2,-2,4,-3,3,0,2,3,0,3,-3,2,-4,-3,-2,-2)
    f(T0,0,-3,3,0,0,3,-3,0); f(T3,0,-2,2,0,0,2,-2,0)
    l(T5,0,-1,0,1); l(LIGHT,-1,0,1,0)
    d(LIGHT,-3,-2); d(LIGHT,3,-2); d(O3,0,4)


def render(pose):
    dx,dy,end,back,front,grip,bell,mood = pose
    x = 32+dx
    z = {name: Image.new('RGBA',(64,64)) for name in ORDER}
    tail(Canvas(z['Head.tail']),x,13+dy,*end)
    cape(Canvas(z['UpperBody.cape'],x,dy),end[1]<=40)
    legs = Canvas(z['LowerBody'])
    boot(legs,30,46+dy,*back,False)
    boot(legs,34,46+dy,*front,True)
    lower(Canvas(z['LowerBody'],32+dx//2,dy))
    torso(Canvas(z['UpperBody.torso'],x,dy))
    hair(Canvas(z['Head'],x,13+dy))
    face(Canvas(z['Expression'],x,13+dy),mood)
    arm(Canvas(z['UpperBody.arm']),x,dy,*grip)
    wand(Canvas(z['Weapon']),*grip,*bell)
    hand(Canvas(z['UpperBody.glove'],*grip))
    out = Image.new('RGBA',(64,64))
    for layer in z.values(): out.alpha_composite(layer)
    return out,z


def main():
    RES.mkdir(parents=True,exist_ok=True)
    SRC.mkdir(parents=True,exist_ok=True)
    preview=Image.new('RGB',(6*64,4*64),'#272639')
    meta={'size':64, 'pivot':[32,60], 'parts':PARTS,'zOrder':ORDER,'actions':{}}
    clips=[]
    times=[]
    for row,(name,(fps,poses)) in enumerate(POSES.items()):
        strip=Image.new('RGBA',(64*len(poses),64))
        meta['actions'][name]={'fps':fps, 'loop':name in ('hero','walk'), 'frames':[]}
        layers={part:Image.new('RGBA',strip.size) for part in ORDER}
        for i,pose in enumerate(poses):
            sprite,z=render(pose)
            meta['actions'][name]['frames'].append({'grip':pose[5],'bell':pose[6]})
            clips.append(sprite.resize((256,256),Image.Resampling.NEAREST))
            times.append(round((i+1)*1000/fps)-round(i*1000/fps))
            strip.paste(sprite,(64*i,0))
            for part,art in z.items(): layers[part].paste(art,(64*i,0))
            xy = (64*i,64*row)
            preview.paste('#a6a1ad' if i%2 else '#524563', xy+(xy[0]+64,xy[1]+64))
            preview.paste(sprite,xy,sprite)
        strip.save(RES/(name+'.png'))
        for part,art in layers.items(): art.save(SRC/f'{name}.{part}.png')
    preview.resize((1536,1024),Image.Resampling.NEAREST).save(HERE/'review.png')
    (HERE/'frames.json').write_text(json.dumps(meta, indent=2)+'\n',encoding='utf8')
    clips[0].save(HERE/'motion.apng',save_all=True,append_images=clips[1:],duration=times,loop=0)


if __name__=='__main__': main()
