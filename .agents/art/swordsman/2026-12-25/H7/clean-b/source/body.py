"""B1 side profile cel kit. Use with python -B. Poses are selected, never retimed."""
import sys
sys.dont_write_bytecode=True
from poses import B,B1,OUT,NAMES,pose
from PIL import Image, ImageDraw
sys.path.insert(0,str(B/'source'))
import draw as b
from art import colors, canvas, compose, stamp
from cloth import legs,coat
from arms import arm,hands as grip

HEAD,EXP=[Image.open(B1/'pixel'/(k+'.png')).convert('RGBA') for k in NAMES[:2]]

def shift(pic,x=0,y=0):
    dst=canvas();dst.paste(pic,(x,y));return dst

def horizontal(im,x,y,run,d=1):
    for i,k in enumerate(run):
        if k!='.':im.putpixel((x+i*d,y),colors[k])

def blade(p):
    if p['time_ms']==315:return b.weapon
    a=p['measured']; x,y=a['Guard']; end=a['Tip'][0]; tail=a['Pommel'][0]; d=1 if end>=x else -1
    n=abs(end-x); grip=abs(x-tail); im=canvas()
    if grip:
        for j,stripe in enumerate(['6666','9898','8789','7777','6666']):
            horizontal(im,x,y+j-2,(stripe*6)[:grip],-d)
        for j,row in enumerate(['.00.','0530','0440','0330','0120','.00.']):
            horizontal(im,tail-2*d,y+j-3,row,d)
    if n>=5:
        horizontal(im,x,y-2,'0'*(n-4),d)
        horizontal(im,x,y-1,('5555555554444444555555555544'*3)[:n-5]+'3300',d)
        horizontal(im,x,y,'5'*(n-1)+'40',d)
        horizontal(im,x,y+1,'1'*(n-4)+'00',d)
    for j,row in enumerate(['..0000','.034430','.045433','0145344','0233002','0121101','.012210','.00100']):
        horizontal(im,x-2*d,y-4+j,row,d)
    if p['time_ms'] in (350,356,362,368,373):
        stamp(im,x-5,y-4,'''
...00000
..0344430
.034555430
03443223430
02321541230
01231013210
.012333210
..0112110
....000
''')
    return im

def following(p):
    # Reference plus the adjacent transfer: redraw the lifted elbow and edge of the silver cuff.
    if p['time_ms']==315:return b.front,b.rear,b.handL,b.handR
    arm=canvas()
    stamp(arm,122,119,'''
.....kkkkkkk
....kpppppptkkk
...kppuuuuuptppkkkkk
..kppuuuuuuuptppppppkk
.ktpuuuuuuuuupppuuuuppk
.ktpuuuuuuuptppuuuuuupk
ktppppppppttppppppppptk
ktpppppppstppppppppptsk
ktppppppsttpppppppptsk
ktppppppsttttttttttsk
kstpppppsssssssssssrk
.kstppppssrrrrrrrrrk
..krstttsskkkkkkkkk
...krrssrrk
....kkkkkk
''')
    wrist=b.front.crop((135,125,148,136))
    for y in range(wrist.height):
        for x in range(wrist.width):
            if wrist.getpixel((x,y)) in [colors[k] for k in 'Q012345']:
                arm.putpixel((x+138,y+124),wrist.getpixel((x,y)))
    return arm,b.rear,shift(b.handL,2,-1),shift(b.handR,3,-1)

def create(p):
    t=p['time_ms']; h=p['head_delta']
    head,expr=shift(HEAD,*h),shift(EXP,*h)
    if t in (300,315):front,rear,left,right=following(p)
    else:front,rear,left,right=arm(p,'R'),arm(p,'L'),*grip(p)
    near,far,pants,belt=legs(p)
    lower=compose(far,near,pants)
    sword=blade(p); hands=compose(right,left) if t<=205 else compose(left,right)
    if t>=392:
        for y in range(192):
            for x in range(256):
                if left.getpixel((x,y))[3]:sword.putpixel((x,y),(0,0,0,0))
    vest=coat(p)
    upper=compose(rear,vest,front,hands)
    parts=dict(zip(NAMES,(head,expr,upper,lower,sword)))
    # Include pad behind the belt and a continuous hilt behind fingers in the full slots.
    order=[(4,lower),(3,upper),(4,belt),(1,head),(2,expr)]
    if t<=205:order.insert(0,(5,sword))
    else:order.append((5,sword))
    if t<=328:order.append((3,hands))
    body=compose(*(im for ix,im in order if ix!=5))
    final=compose(*(im for ix,im in order))
    owner=Image.new('L',final.size)
    for ix,im in order:owner.paste(ix,mask=im.getchannel('A'))
    masks={}
    for i,k in enumerate(NAMES,1):
        masks[k]=canvas();masks[k].paste((255,255,255,255),mask=owner.point([255 if v==i else 0 for v in range(256)]))
    return parts,masks,body,final,dict(handL=left,handR=right,near=near,far=far)

def export(t):
    p=pose(t); parts,masks,body,full,witness=create(p)
    dest=OUT/'pixel'/('%03d'%t);(dest/'masks').mkdir(parents=True,exist_ok=True)
    for name,im in parts.items():
        im.save(dest/(name+'.png')); masks[name].save(dest/'masks'/(name+'.png'))
    body.save(dest/'Body.png');full.save(dest/'Full.png')
    return full

if __name__=='__main__':
    from poses import TIMES
    for t in TIMES:
        im=export(t)
        if t==315:assert im.tobytes()==Image.open(B1/'pixel/315.png').tobytes()
        print(t,im.getbbox())
