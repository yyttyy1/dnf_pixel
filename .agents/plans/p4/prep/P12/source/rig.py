"""Pose C3's original ink on the battle joint tracks; no sprites read from a trial."""
import sys
from math import hypot
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw
from probe import NEXT

sys.dont_write_bytecode = True
sys.path.extend(str(NEXT / p / 'source') for p in ('J38','J48'))
from poses import C, ROOT, NN, lean_rows, key_axis
from staves import weapon, ITEMS


def expression(p,face):
    # The expression plane includes all warm accents that must stay fixed when tinted.
    if face in ('open','focus'):
        C.expression(p,'side')
        if face=='focus': p.l('h1','12 25 16 26 20 28',2)
        return
    if face=='hit':
        p.l('h1','12 27 15 26 20 29',2)
        p.l('u0','12 31 21 35 13 37',2)
        p.e('k0',18,39,23,44)
        p.r('u4',19,42,21,43)
    else:
        if face=='smile':
            p.l('h1','13 27 16 26 19 26')
            p.l('u0','12 35 15 32 18 32 21 35',2)
            p.l('k0','17 40 20 42 23 40',2)
        else:
            p.l('u0','12 34 15 36 18 36 21 34',2)
            p.l('k0','18 42 20 41 22 42',2)
            if face!='down': p.l('h1','12 29 16 27 20 27')
    p.l('u5','10 39 15 39',2)
    p.l('k7','11 39 12 39')


def reach(p,tip=False):
    # Free palm catches the wind. The small thumb is on the leading side.
    p.art(-4,-5,['k0','k2','k4','k5','k6'],'''
      ...00.00.
      ..0430430
      ..0430430
      004434330
      033434320
      023333220
      .0333220.
      ..03220..
      ...000...''')


@lru_cache(None)
def slit(side,amount):
    # A shared aperture, in character space, cut once across all passes.
    m=Image.new('L',(256,192),255 if amount==0 else 0)
    if amount in (1,2):
        pen=ImageDraw.Draw(m)
        for y in range(80,186):
            centre=128+side*(-12+(149-y)//3)
            half=(23 if amount==1 else 8)+(0,2,1,0,-1,-2,0,1)[(y//3)%8]
            pen.line((centre-half,y,centre+half,y),255)
            if 3 <= y%13 < 6:
                pen.line((centre+half+3,y,centre+half+8,y),255)
                pen.line((centre-half-6,y,centre-half-3,y),255)
    return m


def render(action,k,side):
    hx,hy,roll,nod,drag,hem=k.torso
    gripx,gripy,turn,freex,freey=k.arms
    stack=[]
    def xy(x,y): return (128+x*side,y)
    def local(m,point=(0,0)): return C.Pen(m,point[0]*side,point[1],side)
    def add(name,m): stack.append((name,m))
    def place(name,point=(0,0)):
        m=C.blank()
        add(name,m)
        return local(m,point)
    def swing(pos): return C.rot(pos,(hx,hy),roll)
    def rotate(m,angle,axis):
        return m.rotate(-angle*side,NN,center=xy(*axis)) if angle else m
    j={'root':(0,179.5),'pelvis':(hx,hy),'neck':swing((hx,hy-14)),
       'nearHand':(gripx,gripy),'farHand':(freex,freey)}
    for i,label in enumerate(('near','far')):
        sx,sy,kx,ky=k.legs[i*4:i*4+4]
        j[label+'Hip']=swing((hx-2+4*i,hy+2))
        j[label+'Knee']=(kx,ky)
        j[label+'Ankle']=(sx-2,sy-6)
        j[label+'Sole']=(sx,sy)
        a,b=j[label+'Shoulder']=swing((hx-4+i*8,hy-9-i))
        x,y=j[label+'Hand']
        # Bias elbows away from the cloth. Pull the elbow in as an arm straightens.
        bend=round(max(0,min(5,(21-hypot(a-x,b-y))*.45)))
        j[label+'Elbow']=(round((a+x)/2)+bend*(-1 if i==0 else 1),round((b+y)/2)+1)
    # Swing the head as a single rigid part around its junction with the collar.
    # Use one nearest-neighbour rotation (face shares the pivot) to keep the eyes clear.
    neck=j['neck']
    h=(neck[0],neck[1]-41)
    def anchor(dx,dy): return C.rot((h[0]+dx,h[1]+dy),neck,roll+nod)
    j.update(head=anchor(0,0),eye=anchor(15,29),star=anchor(-11 if side==1 else -10,12),
             crown=anchor(0,21))
    cx,cy=xy(*h)
    def fit(m):
        tile=m.crop((cx-40,cy,cx+40,cy+64)).resize((70,56),NN)
        out=C.blank()
        out.paste(tile,(cx-35,cy))
        return out
    def pitch(m):
        out=rotate(m,roll+nod,neck)
        # Comb the lower pigtail along the ground when the body rolls over it.
        if out.getbbox() and out.getbbox()[3]>180:
            strip=out.crop((0,171,256,out.getbbox()[3]))
            out.paste(0,(0,171,256,192))
            out.paste(strip.resize((256,9),NN),(0,171))
        return out
    locks=C.blank()
    p=local(locks,h)
    C.bunch(p.sub(-16,23,-1))
    C.locks(p,'side')
    add('locks',pitch(lean_rows(fit(locks),cx,cy+20,cy+49,drag*side)))
    for label in ('far','near'):
        leg=C.blank()
        C.boot(local(leg),j,label,'side')
        ax,ay=xy(*j[label+'Ankle'])
        add(label+'Boot',lean_rows(leg,ax,ay,ay+1,0,.81))

    def free():
        C.sleeve(place('farSleeve'),j,'far')
        palm=place('free',j['farHand'])
        if action=='jump-wind' and k.phase in ('lift','reach','float','unfurl','hang'):
            reach(palm)
        else: C.resting_hand(palm)
    def keyed():
        C.sleeve(place('nearSleeve'),j,'near')
        handle=C.blank()
        C.key(local(handle,j['nearHand']))
        add('focus',rotate(handle,turn,j['nearHand']))
        C.palm(place('palm',j['nearHand']))

    (free if side>0 else keyed)()
    skirt=C.blank()
    C.skirt(local(skirt,j['pelvis']),'side')
    skirt=lean_rows(skirt,xy(hx,hy)[0],hy-2,hy+13,hem*side,.75)
    add('hem',rotate(skirt,roll,j['pelvis']))
    dress=C.blank()
    C.dress(local(dress,(hx,hy-14)),'side')
    a,b=xy(hx,hy-14)
    dress=dress.transform((256,192),Image.Transform.AFFINE,(1.25,0,-a*.25,0,1/1.16,b-b/1.16),NN)
    add('dress',rotate(dress,roll,j['pelvis']))
    (keyed if side>0 else free)()

    main,face=C.blank(),C.blank()
    p=local(main,h)
    C.dome(p,'side'); C.cheeks(p,'side'); C.fringe(p,'side')
    C.shine(C.Pen(main,cx-128,cy))
    for pos in C.tails(p,'side'): C.bow(p.sub(*pos))
    star=p.sub(-13 if side==1 else -11,14 if side==1 else 13)
    C.star(star)
    star.l('g5','-2 6 4 3',2); star.l('g1','-2 7 4 4')
    expression(local(face,h),k.face)
    add('crown',pitch(fit(main)))
    add('expression',pitch(fit(face)))
    joints={name:xy(*pt) for name,pt in j.items()}
    meta=key_axis(joints,side,turn)
    at=next(i for i,row in enumerate(stack) if row[0]=='focus')
    mask=slit(side,k.cut)
    def crop(m): return Image.composite(m,C.blank(),mask) if k.cut else m
    body=crop(C.union(m for n,m in stack[:at]))
    hands=crop(C.union(m for n,m in stack[at+1:]))
    keys={}
    for item in ITEMS:
        m,bow,teeth=weapon(item,side,meta,stack[at][1])
        keys[item]=(crop(m),bow,teeth)
    return body,hands,keys,stack,joints,meta
