"""Right-facing one-handed walk study. Run with python -B walk.py."""
from pathlib import Path
import sys, json, math
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(BASE/'walk-depth-v3/clean-b/source'))
from paint import (head, expr, vest, belt, leg, shade, stamp, xy, line, C, over,
                   empty, moved, art_anchor, add, oval, fill)

N, MS, PITCH = 24, 50, 2
BACK = '#293951'
SHEET = (28,32,220,192)

# Poses are in lower-exclusive sole coordinates. Travel is +2 px per cel.
# At contact, the heel and trailing toe share weight for three samples.
def limb(f, side, waist):
    depth = 1 if side=='R' else -1
    i = (f + (0 if depth==1 else N//2)) % N
    g = 180 if depth==1 else 179
    x = 137-2*i if i<15 else (108,109,113,119,125,131,136,139,139)[i-15]
    lift = (0,0,0,0,0,0,0,0,0,0,1,2,3,4,5,7,9,10,9,7,5,3,2,1)[i]
    toe = (3,1,0,0,0,0,0,0,0,0,0,0,0,0,0,2,4,6,7,7,6,6,5,4)[i]
    heel = (x,g-lift)
    ball = (x+11,g-toe)
    hip = add(waist,(-3*depth,4))
    bend = (2,3,4,5,5,5,4,3,3,3,3,4,4,5,6,7,8,9,9,8,7,5,3,2)[i]
    knee = xy(((hip[0]+x+3)*.5+bend,(hip[1]+g-9-lift)*.5-max(0,toe-3)*.45))
    thigh,boot=leg(side,heel,ball,knee,hip)
    if side=='L':
        # Reserve a small reflected edge on the toe even behind the nearer shin.
        left,top,right,bottom=boot.getbbox()
        for py in range(top,bottom):
            for px in range(max(left,x+6),right):
                k=boot.getpixel((px,py))
                if k in (C['U'],C['T']) and thigh.getpixel((px,py))==k:
                    light=C['T' if k==C['U'] else 'R']
                    thigh.putpixel((px,py),light)
                    boot.putpixel((px,py),light)
    return thigh,boot,dict(heel=heel,ball=ball,hip=hip,knee=knee,
                           contact='heel' if i<2 else 'flat' if i<10 else 'toe' if i<=14 else None)

def stroke(img, a, b, width, k):
    line(img,k,a,b,2*width+1)
    for x,y in (a,b): oval(img,k,x,y,width,width)

def arm(shoulder,elbow,hand,front):
    src=empty()
    ink=lambda k:k if front else shade.get(k,k)
    for key,r,off in [('k',7,0),('r',6,0),('t',5,1),('p',4,2)]:
        a,b=[add(v,(off,0)) for v in (shoulder,elbow)]
        stroke(src,a,b,r,ink(key))
        stroke(src,b,add(hand,(off,0)),r-1,ink(key))
    oval(src,ink('u'),shoulder[0]+2,shoulder[1]-2,3,2)
    dx,dy=[a-b for a,b in zip(hand,elbow)]
    L=math.hypot(dx,dy)
    def wrist(u,v):return (hand[0]+(u*dx+v*dy)/L,hand[1]+(u*dy-v*dx)/L)
    def strip(k,u,v,l,r):fill(src,k,wrist(u,l),wrist(v,l),wrist(v,r),wrist(u,r))
    strip('Q',-12,-3,-6,6)
    for k,lo,hi in [('1',-5,5),('2',-3,5),('3',-1,5),('4',1,5),('5',2,3)]:
        strip(k if front else str(max(1,int(k)-1)),-11,-4,lo,hi)
    line(src,'Q',wrist(-6,-5),wrist(-6,5))
    return src

def fist(hand,front):
    result=empty()
    stamp(result,hand[0]-5,hand[1]-5,'''
...kkkkkk
..ktppppuk
.ktpupuuupk
ktpuuuuuupk
ktpppppptpk
ktppsrrtppk
kstppptptk
.ktsptpttk
..ksstssk
...krrrk
....kkk
''' if front else '''
...kkkkk
..ktppptk
.ktpuuupk
ktpppppptk
ktpptsptpk
ktptskptpk
kstpttpttk
.kstttssk
..krrrk
...kkk
''', None if front else shade)
    return result

def blade(h,angle):
    steel=empty()
    d=math.radians(angle)
    dx,dy=math.cos(d),math.sin(d)
    def point(u,v):return xy((h[0]+u*dx-v*dy,h[1]+u*dy+v*dx))
    knob,guard,tip=[point(i,0) for i in (-13,5,63)]
    for key,w in [('0',5),('6',3),('9',1)]:line(steel,key,knob,guard,w)
    stamp(steel,knob[0]-2,knob[1]-2,'''
.000
04320
05420
03210
.000
''')
    for x in range(guard[0]-3,tip[0]+1):
        for y in range(guard[1]-5,tip[1]+2):
            s=(x-h[0])*dx+(y-h[1])*dy
            v=(y-h[1])*dx-(x-h[0])*dy
            half=min(3.7,(64-s)*.36)
            if 4<=s<=63 and abs(v)<half:
                k='0' if abs(v)>half-.88 else '0543210'[min(6,max(0,round(v)+3))]
                steel.putpixel((x,y),C[k])
    steel.putpixel(tip,C['0'])
    for k,w in [('0',5),('2',3),('4',1)]:stroke(steel,point(6,-7),point(6,7),w//2,k)
    line(steel,'5',point(5,-7),point(5,0),1)
    return steel,dict(Grip_Main=h,Grip_Off=None,Guard=guard,Tip=tip,Pommel=knob)

def render(f):
    f%=N
    # The pelvis loads, then the head settles one cel later. R hand trails R foot.
    bob=(0,1,1,1,0,-1,-1,-2,-2,-2,-1,-1)
    phase=(f-1)*2*math.pi/N
    q=math.cos(phase)
    dy=bob[f%12]; hy=bob[(f-1)%12]
    dx=round(-math.sin(phase)); hx=0
    waist=(128+dx,143+dy)
    limbs,boots,soles={},{},{}
    for side in 'RL':limbs[side],boots[side],soles[side]=limb(f,side,waist)
    front=xy((125-7*q,146+dy-2*q*q))
    free=xy((141+13*q,146+dy-3*q*q-q))
    rearS,rearE=xy((135+2*q,125+dy)),xy((138+7*q,135+dy-2*q*q))
    nearS,nearE=xy((124-2*q,126+dy)),xy((121-5*q,135+dy-q*q))
    sword,anchors=blade(front,26+2*math.cos(phase-.5))
    face=moved(head,hx,hy); eyes=moved(expr,hx,hy)
    rear=over(arm(rearS,rearE,free,False),fist(free,False))
    torso=moved(vest,round(q),dy); strap=moved(belt,dx,dy)
    fore=arm(nearS,nearE,front,True); grip=fist(front,True)
    body=over(rear,limbs['L'],limbs['R'],torso,strap,fore,face,eyes)
    result=over(body,sword,grip)
    anchors.update({key:add(p,(hx,hy)) if p else None for key,p in art_anchor.items()})
    anchors.update(waist=waist,buckle=add(waist,(8,0)),hand_L=free,
                   shoulder_L=rearS,elbow_L=rearE,shoulder_R=nearS,elbow_R=nearE,feet=soles)
    return result,anchors,(boots,sword,grip,body)

def stage(actor,rect=SHEET):
    bg=Image.new('RGB',actor.size,BACK)
    floor=ImageDraw.Draw(bg)
    floor.rectangle((0,180,255,191),'#24344a')
    floor.ellipse((100,177,162,182),'#19253b')
    bg.paste(actor,mask=actor)
    return bg.crop(rect)

def publish():
    (HERE/'frames').mkdir(exist_ok=True)
    clip=[];timing=[]
    keys=Image.new('RGB',(4*128,2*150),'#172840')
    for f in range(N):
        img,anchors,_=render(f)
        name=f'frames/walk-{f:02d}.png'
        img.save(HERE/name)
        timing.append(dict(frame=f,start_ms=f*MS,duration_ms=MS,path=name,
                           travel_x=f*PITCH,anchors=anchors))
        clip.append(stage(img).resize((576,480),0))
        if f%3==0:
            n=f//3
            keys.paste(stage(img,(80,36,206,184)),(128*(n%4),150*(n//4)))
    keys.resize((1536,900),0).save(HERE/'keys.png')
    clip[0].save(HERE/'real.gif',save_all=True,append_images=clip[1:],loop=0,duration=MS,optimize=False)
    meta=dict(canvas_px=[256,192],ppu=32,pivot=[128,192],ground_exclusive=179.5,
              axis='right/down; boot soles lower exclusive, weapon pixel centers',
              duration_ms=N*MS,travel_per_cycle=N*PITCH,timeline=timing)
    (HERE/'clock.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':publish()
