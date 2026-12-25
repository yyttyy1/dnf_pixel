"""Offline link poses, read-only upstream. Run with python -B build.py."""
from pathlib import Path
from math import sin, cos, radians, hypot, pi, atan2, degrees
import hashlib, json, sys
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
V6 = OUT.parent / 'motion-v06'
sys.path[:0] = [str(V6 / 'walk'), str(V6 / 'run')]
import walk as W
import run as R
import paint as P
from paint import empty, moved, over, xy, add, line, stamp, C

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

WALK = read(V6/'walk/clock.json')['timeline']
RUN = read(V6/'run/anchors.json')['frames']
IDLE = P.IDLE.parent
IDLE_MS = read(IDLE/'provenance.json')['durationsMs']
GROUND = {'R':180,'L':179}
STAND = {'R':116,'L':139}  # common sole columns in all six idle poses
ACCEL_X = (2, 5, 9, 14, 21, 30)
BRAKE_X = ((6,11,14,16,18), (6,11,14,16,18), (6,11,14,16,18), (3,5,6,7,8))
BRAKE_W = (6, 9, 14, 14)
START_X = (0, 0, 2, 5, 8)
links = {}

def mix(a,b,t):return round(a+(b-a)*t)
def point(a,b,t):return tuple(mix(i,j,t) for i,j in zip(a,b))
def opposite(s):return 'L' if s=='R' else 'R'
def shift(a,x,y=0):return add(a,(x,y))

def walking(i):
    a = WALK[i]['anchors']
    return {**a, **{k+'.'+s:a[k+'_'+s] for s in 'RL' for k in ('shoulder','elbow')},
            'hand.R':a['Grip_Main'], 'hand.L':a['hand_L'], 'pitch':0, 'tilt':0}

def running(i):
    a = RUN[i]['anchors']
    return {**a, 'pitch':R.BODY[i%7][1], 'tilt':7,
            'neck':(152+(R.BODY[i%7][1]-34)//3,123+R.BODY[i%7][2])}

STILL = {'waist':(128,145),'neck':(131,124),'pitch':0,'tilt':0,
         'shoulder.R':(119,128),'elbow.R':(114,138),'hand.R':(111,149),
         'shoulder.L':(137,127),'elbow.L':(144,138),'hand.L':(147,148),
         'Tip':(136,183)}

def bridge_sword(h,tip):
    # Projection into depth shortens the blade mid-turn. Keep hilt and guard
    # attached to the near fist and draw the steel on its own depth plane.
    axis,length,angle = R.axis(h,tip)
    steel = empty()
    for k,w in [('0',5),('6',3),('9',1)]:line(steel,k,axis(-13,0),axis(6,0),w)
    p=axis(-13,0)
    stamp(steel,p[0]-2,p[1]-2,'''
    .000
    04320
    05420
    03210
    .000''')
    c,s=cos(radians(angle)),sin(radians(angle))
    for x in range(min(h[0],tip[0])-5,max(h[0],tip[0])+6):
        for y in range(min(h[1],tip[1])-5,max(h[1],tip[1])+6):
            u=(x-h[0])*c+(y-h[1])*s
            v=(y-h[1])*c-(x-h[0])*s
            a=min(3.7,(length+1-u)*.43)
            if 4<=u<=length+.5 and abs(v)<a:
                k='0' if abs(v)>a-.95 else '0543210'[max(0,min(6,round(v)+3))]
                steel.putpixel((x,y),C[k])
    steel.putpixel(tip,C['0'])
    for k,w in [('0',5),('2',3),('4',1)]:W.stroke(steel,axis(6,-7),axis(6,7),w//2,k)
    line(steel,'5',axis(5,-7),axis(5,0),1)
    return steel, dict(Grip_Main=h,Grip_Off=None,Guard=axis(5,0),Tip=tip,Pommel=p)

def turn_head(u, neck):
    # Draw the change of view with the existing three-quarter face, isolated
    # above the collar. No source cel in the idle or either loop is resized.
    head=empty(); eyes=empty()
    raw=P.idle.crop((99,72,156,126))
    ex=Image.new('RGBA',raw.size)
    for box in ((24,35,35,45),(40,35,48,45),(31,48,41,51)):
        ex.paste(raw.crop(box),box)
        raw.paste(raw.getpixel((36,45)),box)
    size=point((75,66),(57,54),u)
    for dst,src in [(head,raw),(eyes,ex)]:
        dst.paste(src.resize(size,0),(neck[0]-size[0]//2-2,neck[1]-size[1]+2))
    return head,eyes

def figure(a,b,t,feet,turn=0,lift=0):
    art={key:point(a[key],b[key],t) for key in ['waist','neck','shoulder.L',
         'shoulder.R','elbow.L','elbow.R','hand.L','hand.R','Tip']}
    pitch=mix(a['pitch'],b['pitch'],t); tilt=mix(a['tilt'],b['tilt'],t)
    for key in art:art[key]=shift(art[key],0,lift)
    waist=art['waist']; h=art['hand.R']; neck=art['neck']
    if a['pitch'] or b['pitch']:
        # The wrist leads the projected turn so the tip does not sweep through a boot.
        s=sin(pi*t)
        art['hand.R']=h=shift(h,-round(5*s),-round(6*s))
        art['elbow.R']=shift(art['elbow.R'],-round(4*s),-round(3*s))
        art['Tip']=(art['Tip'][0]-round(5*s),mix(art['Tip'][1],h[1]+32,s))
    blade,weapon=bridge_sword(h,art['Tip']);art.update(weapon)
    near=W.arm(art['shoulder.R'],art['elbow.R'],h,True)
    fist=W.fist(h,True)
    far=over(W.arm(art['shoulder.L'],art['elbow.L'],art['hand.L'],False),W.fist(art['hand.L'],False))
    vest=R.rotate(P.vest,(128,143),waist,pitch)
    belt=moved(P.belt,waist[0]-128,waist[1]-143)
    if turn:
        hd,ex=turn_head(turn,neck)
    else:
        hd,ex=(R.rotate(im,(136,120),neck,tilt) for im in (P.head,P.expr))
    legs={};contacts={};soles={}
    for s,(heel,ball,knee) in feet.items():
        hip=shift(waist,-3 if s=='R' else 3,4)
        if hypot(knee[0]-hip[0],knee[1]-hip[1])<6:
            knee=(hip[0]+5,hip[1]+4)
        art['hip.'+s]=hip;art['knee.'+s]=knee
        leg,shoe=P.leg(s,heel,ball,knee,hip)
        for kind,anchor in [('heel',heel),('ball',ball)]:
            art[kind+'.'+s]=anchor
            if anchor[1]==GROUND[s]:
                assert shoe.getpixel((anchor[0],anchor[1]-1))[3]==255
                contacts[kind+'.'+s]=anchor
        assert shoe.getbbox()[3]<=GROUND[s]
        soles[s]=shoe.getbbox()[3]
        legs[s]=leg
    body_parts=[('UpperBody',far),('LowerBody',over(legs['L'],legs['R'])),
                ('UpperBody',vest),('UpperBody',belt)]
    parts=dict(body_parts=body_parts,head_parts=[('Head',hd),('Expression',ex)],
               body=over(*(piece for key,piece in body_parts)),arm=near,head=over(hd,ex),
               sword=blade,fist=fist)
    art['contacts']=contacts;art['soles']=soles
    return parts,art

def feet_for_walk(i,s):
    f=WALK[i]['anchors']['feet'][s]
    return tuple(tuple(f[k]) for k in ['heel','ball','knee'])

def stance(s,x=0):
    h=STAND[s]+x;g=GROUND[s]
    return (h,g),(h+11,g),(h+3,161)

def swing(a,b,t,raise_by):
    up=round(sin(pi*t)*raise_by)
    return tuple(shift(point(u,v,t),round(.45*up) if j==2 else 0,-up) for j,(u,v) in enumerate(zip(a,b)))

def stop(i,k):
    # Recover the free leg before lifting the planted leg. The torso unwinds last.
    plant='R' if i<12 else 'L'
    feet={}
    for s in 'RL':
        f=feet_for_walk(i,s)
        t=max(0,(k-2)/2) if s==plant else min(1,k/2)
        feet[s]=swing(f,stance(s),t,5)
    return figure(walking(i),STILL,k/5,feet,turn=.28 if k==4 else 0,lift=1 if k<3 else 0)

def start(k):
    dx=START_X[k-1]
    feet={}
    for s in 'RL':
        heel,ball,knee=feet_for_walk(15,s)
        if s=='L':
            feet[s]=(139-dx,179),(150-dx,179),point(stance(s)[2],knee,k/5)
        else:
            feet[s]=swing(stance(s), (heel,ball,knee),max(0,k-1)/4,3)
    return figure(STILL,walking(15),k/5,feet,turn={1:.7,2:.22}.get(k,0),lift=1 if k<=2 else 0)

def run_foot(i,s):
    a=RUN[i]['anchors']
    x,y=a['heel.'+s];u,v=a['ball.'+s]
    return (x,y),(x+11,v),a['knee.'+s]

def accel(i,k):
    plant='R' if i<12 else 'L'; free=opposite(plant)
    target=7 if i<12 else 0; dx=ACCEL_X[k-1]
    heel,ball,knee=feet_for_walk(i,plant)
    g=GROUND[plant]
    last=run_foot(target,plant)
    toe_y=g if k>1 else max(g-1,ball[1]); heel_y=min(heel[1],g-(0,0,2,6,9)[k-1])
    f=(shift((heel[0],heel_y),-dx), shift((ball[0],toe_y),-dx),point(knee,last[2],k/6))
    if k==5:f=swing(f,last,.55,2)
    other=swing(feet_for_walk(i,free),run_foot(target,free),k/6,10)
    return figure(walking(i),running(target),k/6,{plant:f,free:other},lift=(1,2,1,-1,-3)[k-1])

def brake(i,k):
    s='R' if i<7 else 'L';o=opposite(s);j=i%7;g=GROUND[s]
    target=(BRAKE_W[j]+(12 if s=='L' else 0))%24;dx=BRAKE_X[j][k-1]
    heel,ball,knee=feet_for_walk(target,s)
    a=RUN[i]['anchors'];t=k/5
    hx=a['heel.'+s][0]-dx; bx=a['ball.'+s][0]-dx
    if not j:bx=hx+11
    if j:
        if k>=2:hx=bx-11
        hy=g-(0,2,3,2)[k-1] if j==1 else g-(0,3,4,5)[k-1]
        if j==3:hy=min(g-3,hy)
    else:hy=g
    fixed=((hx,hy),(bx,g),point(a['knee.'+s],knee,t))
    other=swing(run_foot(i,o),feet_for_walk(target,o),t,4)
    return figure(running(i),walking(target),t,{s:fixed,o:other},lift=(3,2,1,0)[k-1])

def bridges():
    for k in range(1,5):yield f's{k}',*start(k)
    for i in range(24):
        for k in range(1,5):yield f'p{i:02d}_{k}',*stop(i,k)
        for k in range(1,6):yield f'a{i:02d}_{k}',*accel(i,k)
    for i in [0,1,2,3,7,8,9,10]:
        for k in range(1,5):yield f'b{i:02d}_{k}',*brake(i,k)

def compose(parts):
    return over(*(parts[n] for n in ['body','arm','head','sword','fist']))

def emit():
    frames={}; hashes={}
    folder=OUT/'frames';folder.mkdir(exist_ok=True)
    def store(id,image,contacts,ms,dx):
        path=folder/(id+'.png')
        if isinstance(image,Path):path.write_bytes(image.read_bytes())
        else:image.save(path)
        hashes[id]=hashlib.sha256(path.read_bytes()).hexdigest()
        frames[id]=dict(ms=ms,dx=dx,contacts=contacts)
    for i,ms in enumerate(IDLE_MS):
        image=moved(P.png(IDLE/f'hero_idle_{i}.png'),64,64)
        store(f'i{i:02d}',image,{'heel.'+s:(STAND[s],GROUND[s]) for s in 'RL'},ms,0)
    for i,row in enumerate(WALK):
        feet=row['anchors']['feet']
        contacts={p+'.'+s:feet[s][p] for s in 'RL' for p in ('heel','ball') if feet[s][p][1]==GROUND[s]}
        store(f'w{i:02d}',V6/'walk'/row['path'],contacts,row['duration_ms'],2)
    for i,row in enumerate(RUN):
        contacts={n:row['anchors'][n] for n in row['contacts']}
        store(f'r{i:02d}',V6/'run'/row['frame'],contacts,row['hold_ms'],10)
    for id,p,a in bridges():
        k=int(id[-1])-1
        travel={'s':START_X,'p':(0,)*4,'a':ACCEL_X,'b':BRAKE_X[int(id[1:3])%7] if id[0]=='b' else ()}[id[0]]
        dx=travel[k]-(travel[k-1] if k else 0)
        store(id,compose(p),a['contacts'],30,dx)
    def final_dx(xs):return xs[-1]-xs[-2]
    table=dict(frames=frames,start=final_dx(START_X),accel=final_dx(ACCEL_X),
               brake=list(map(final_dx,BRAKE_X)),walk=BRAKE_W)
    rows=json.dumps(table,ensure_ascii=False,separators=(',',':'))
    code=(OUT/'controller.js').read_text(encoding='utf8')
    (OUT/'motion.js').write_text(code.replace('/*MOTION_DATA*/null',rows),encoding='utf8')
    (OUT/'sha256.json').write_text(json.dumps(hashes,indent=2)+'\n',encoding='utf8')
    print(len(frames),'frames')

if __name__=='__main__':emit()
