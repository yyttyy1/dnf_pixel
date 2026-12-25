"""H6 / B1 · single-handed recoil cels. All coordinates in native pixels.
The body studies are drawn on the H6 key positions, not traced from the render.
Use -B: reads the project B study as a library of editable garment/boot stamps.
"""
import csv, json, sys, math
from pathlib import Path
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parents[1]
H6 = OUT.parent
V = H6.parent / 'H7/v02'
B1 = V / 'B1'
sys.path.insert(0, str(V/'B/source'))
import draw as B
from draw import canvas, compose, stamp, colors

base_head = Image.open(B1/'pixel/Head.png').convert('RGBA')
base_eye = Image.open(B1/'pixel/Expression.png').convert('RGBA')
face_keys = json.loads((B1/'poses/anchors.json').read_text())['art_anchors']
frames = list(csv.DictReader((H6/'frames.csv').read_text(encoding='utf8').splitlines()))
samples = {s['t_ms']:s for s in json.loads((H6/'samples.json').read_text())['samples']}
parts = ('Head','Expression','UpperBody','LowerBody','Weapon')

# The nape is the pivot, NOT the centre of the hair. Three integer shears preserve
# every pixel and the exact B1 eye/side lock. The face and head share the same map.
def turn(pivot, dest, angle):
    h = math.tan(math.radians(angle/2))
    s = math.sin(math.radians(angle))
    def move(x,y):
        x,y=x-pivot[0],y-pivot[1]
        x+=round(h*y)
        y-=round(s*x)
        return (x+round(h*y)+dest[0], y+dest[1])
    return move

def plot(im,move):
    r=canvas()
    l,t,w,h=im.getbbox()
    src,dst=im.load(),r.load()
    for y in range(t,h):
        for x in range(l,w):
            if src[x,y][3]: dst[move(x,y)]=src[x,y]
    return r

def outlines(im,code,limit=5):
    # Correct stair-steps that leave a single diagonal pinhole at the exterior.
    l,t,r,b=im.getbbox()
    a=im.crop((l-1,t-1,r+1,b+1)).getchannel('A')
    ImageDraw.floodfill(a,(0,0),127)
    if a.histogram()[0]<=limit:
        for y in range(a.height):
            for x in range(a.width):
                if not a.getpixel((x,y)):im.putpixel((l+x-1,t+y-1),colors[code])
    return im

def face(state):
    if state=='look': return base_eye
    f=canvas()
    if state=='open':
        f.paste(base_eye.crop((149,94,162,112)),(149,94))
        stamp(f,157,114,'rrrrr\n.rtt')
        return f
    # B1 lash and brow, 1 eye only. Lid closes on the same iris centre.
    stamp(f,150,95,'''
.iii
..iiii
....iiii
......iiii
''')
    if state=='pinch':
        stamp(f,151,102,'''
ii
.iiii
...iiiii
....iiiiii
..iiiii
iii
''')
        stamp(f,156,113,'''
.mmmm
mmrrrm
.mttm
''')
    else:
        stamp(f,151,104,'''
.......ii
ii...iiii
.iiiiiii
..iiiii
''')
        stamp(f,156,114,'..rrr\n.rr')
    return f

def idle_face():
    """A shallow three-quarter look. Keep the cap, ear and B1 lock unchanged."""
    f=canvas()
    f.paste(base_eye.crop((149,94,162,112)),(143,94))
    stamp(f,158,96,'''..ii
.iii
i
.iii
ijjji
ijWji
ijjji
.jjdi
..jj''')
    stamp(f,155,114,'rrr')
    return f

# Head, waist, exposed knee caps, right shoulder / elbow, left elbow / fist.
# Waist is on the belt at y=143 in B; H6 Pelvis is below the belt. Elbows are
# projected out to retain a visible crook when the steel swings across the legs.
# t    neck      tilt face     belt       R knee     L knee    R shoulder R elbow    L elbow    L fist
POSES={
   0:((128,120),  0,'look', (128,144),(118,160),(139,159),(119,125),(111,136),(146,136),(147,149)),
  20:((121,122),  2,'shut', (127,145),(117,160),(139,159),(112,127),(104,133),(146,138),(144,145)),
  50:((113,127), 14,'pinch',(124,148),(115,161),(139,160),(104,132),( 95,131),(141,142),(140,141)),
  80:((114,127), 17,'pinch',(122,150),(114,162),(140,161),(105,132),( 94,130),(142,142),(137,134)),
 110:((118,127),  9,'pinch',(122,151),(113,162),(140,161),(109,132),( 96,129),(144,142),(138,134)),
 150:((126,129), -4,'shut', (123,152),(114,162),(140,161),(118,134),(103,131),(146,143),(141,143)),
 190:((131,130),-12,'open', (124,153),(115,162),(140,161),(123,135),(108,136),(148,145),(141,149)),
 230:((131,128),-10,'look', (125,151),(116,162),(140,161),(123,133),(108,135),(148,145),(141,150)),
 290:((129,122), -4,'look', (127,146),(118,161),(139,160),(120,127),(109,134),(148,139),(144,149)),
 330:((128,120),  0,'look', (128,144),(118,160),(139,159),(119,125),(112,136),(147,136),(146,149)),
 360:((128,120),  0,'look', (128,144),(118,160),(139,159),(119,125),(111,136),(146,136),(147,149)),
None:((132,134),-24,'shut', (122,155),(112,163),(140,162),(124,139),(108,138),(148,150),(139,154)),
}

def cloth(neck, waist, rk, lk):
    # Boots are locked in screen space. Knit cuff, knee, short leg and belt
    # each take a separate deformation; the soles do not scale with compression.
    boots, legs, shorts, band, vest = (canvas() for _ in range(5))
    for leg,dx,cut,kx,ky,knee in [(B.far,-6,161,147,159,lk), (B.near,-5,162,122,160,rk)]:
        for x in range(108,158):
            for y in range(153,180):
                c=leg.getpixel((x,y))
                if not c[3]: continue
                if y>=cut and c in [colors[ch] for ch in 'QfghlHIUTRP']:
                    boots.putpixel((x+dx,y),c)
        # Avoid moving fragments of skin below the cuff when the knee bends.
        x,y=knee
        if leg is B.near:
            stamp(legs,x-8,156,'''....kkkkkkkk
..kkstttttttkk
.kstppppppppptk
.kstpppppuuuuptk
kstpppppuuuuupptk
ksttpppppppppptsk
kssstttttttttttsk
.krssssssssssssrk
..krrrssssssssrk
...kkkkkkkkkkkk''')
        else:
            stamp(legs,x-8,155,'''....kkkkkkkk
..kkssttttttkk
.krrsstttttttsk
.krrstttttppptsk
krrsstttpppppptsk
krrssttttttttttsk
krrrsssttttttssrk
.krrssssssssssrk
..krrrrrrrrrrrk
...kkkkkkkkkkk''')
    bx,by=waist
    nx,ny=neck
    for y in range(ny-4,by):
        k=(y-ny+4)/(by-ny+3)
        row=116+round(26*k)
        x=round(nx*(1-k)+bx*k)
        vest.paste(B.vest.crop((118,row,145,row+1)),(x-15,y))
    band.paste(B.belt.crop((118,140,146,147)), (bx-13,by-3))
    # Draw the waistband intact. Tuck the dark thigh seam towards the knee;
    # the separate near hem folds up as the weight comes onto it.
    for left,right,leg_x,pt in [(114,135,122,rk),(135,151,147,lk)]:
        h=max(2,158-by-2)
        for i in range(h):
            y=by+3+i
            k=i/(h-1)
            row=146+round(k*14)
            bend=round((1-k)*(bx-131)+k*(pt[0]-leg_x-(2 if left>120 else 0)))
            strip=B.pants.crop((left,row,right,row+1))
            shorts.paste(strip,(left+bend,y),strip)
    # Deep poses expose more of the far hip. Carry the waistband into this
    # tucked, shadowed panel behind the two trouser legs.
    lining=canvas()
    ImageDraw.Draw(lining).polygon([(bx-9,by+2),(bx+9,by+2),(lk[0],157),
        (bx+6,by+5),(rk[0],157)],fill=colors['X'],outline=colors['Z'])
    lower=compose(legs,boots,lining,shorts,band)
    return outlines(lower,'Z',15),band,vest

# Lower value far arm. Keep the cuff and the first curl of fingers in front of
# the biceps when the fist snaps back towards the throat.
def arm(shoulder,elbow,end,near):
    im=canvas(); d=ImageDraw.Draw(im)
    def run(a,b,w,c):
        d.line([a,b],fill=colors[c],width=2*w+1)
        for x,y in (a,b):d.ellipse((x-w,y-w,x+w,y+w),fill=colors[c])
    def offset(p,dx,dy): return p[0]+dx,p[1]+dy
    for width, c in [(6,'k'),(5,'r' if near else 'm'),(4,'t' if near else 's')]:
        run(shoulder,elbow,width,c)
        run(elbow,end,width-1,c)
    run(offset(shoulder,0,-1),offset(elbow,0,-1),4,'p' if near else 's')
    run(offset(shoulder,1,-2),offset(elbow,1,-2),2,'u' if near else 't')
    run(offset(elbow,-1,0),end,3,'p' if near else 's')
    run(offset(elbow,0,0),offset(end,0,-1),2,'u' if near else 't')
    if near:
        stamp(im,elbow[0]+2,elbow[1]-3,'''..tt
.tt
.t
.tp
..pp''')
    return im

def gloves(grip, off, elbow):
    gauntlet, fist, free = canvas(), canvas(), canvas()
    x,y=grip
    stamp(gauntlet,x-5,y-12,'''
...QQQQQ
.QQ455554QQ
Q455555554Q
Q455555554Q
Q345555543Q
Q344444432Q
.Q2333332Q
.Q2222221Q
..QQ111QQ
...QQQQ
''')
    # Fist wraps the diagonally trailing grip. Fingers cross only the leather.
    stamp(fist,x-4,y-5,'''
...kkkk
..ktpppk
.kpuuuupk
ktpuuuuptk
kpuupttppk
kppptpspk
.kptpptsk
..ktttsk
...krrk
....kk
''')
    x,y=off
    stamp(free,x-4,y-5,'''
...kkkkk
..ktppptk
.ktppppptk
ktttttptsk
kptpssstsk
ksptttrssk
.kstttsrk
..ksssrk
...kkkk
''')
    return gauntlet, fist, free

def steel(p):
    # Work in blade coordinates. The apex stays on the projected Tip, not the
    # edge of a width-stroked line. The wrapped hilt extends under the fingers.
    w=canvas(); d=ImageDraw.Draw(w)
    x,y=p['Guard']; tx,ty=p['Tip']; px,py=p['Pommel']
    n=math.hypot(tx-x,ty-y)
    a,b=(tx-x)/n,(ty-y)/n
    def uv(u,v): return (round(x+a*u-b*v),round(y+b*u+a*v))
    def fill(c,*uvs):d.polygon([uv(*pair) for pair in uvs],fill=colors[c])
    h=math.hypot(x-px,y-py)
    for width,c in [(3,'0'),(2,'7'),(1,'9')]:
        fill(c,(-h,-width),(1,-width),(1,width),(-h,width))
    for k in range(2,round(h),3):d.line([uv(-k,-2),uv(1-k,2)],fill=colors['6'])
    for z,c in [(3,'0'),(2,'3')]:
        d.ellipse((px-z,py-z,px+z,py+z),fill=colors[c])
    stamp(w,px-1,py-2,'45\n44')
    fill('0',(1,-5),(n-9,-5),(n-4,-3),(n,0),(n-9,5),(1,5))
    fill('2',(1,-4),(n-9,-4),(n-2,0),(n-9,4),(1,4))
    fill('4',(1,-4),(n-9,-4),(n-2,0),(1,0))
    fill('3',(2,0),(n-3,0),(n-10,2),(2,2))
    fill('5',(2,-3),(n-10,-3),(n-3,-1),(2,-1))
    fill('4',(n*.33,-3),(n*.5,-3),(n*.4,-1),(n*.31,-1))
    fill('0',(-2,-8),(2,-8),(3,-4),(3,5),(1,8),(-2,8),(-2,3),(-1,-3))
    fill('2',(-1,-7),(1,-7),(2,-4),(2,4),(0,7),(-1,7))
    fill('4',(-1,-7),(1,-7),(2,-3),(0,0))
    for k in ('Grip_Main','Guard','Tip','Pommel'): assert w.getpixel(p[k])[3],k
    return w

def build(t):
    neck,angle,mood,belt,rk,lk,sh,el,fe,free=POSES[t]
    snap=turn(face_keys['neck'],neck,angle)
    f=idle_face() if t in (0,330,360) else face(mood)
    head,expr=outlines(plot(base_head,snap),'Q'),plot(f,snap)
    pts={k:tuple(int(v+.5) for v in xy) for k,xy in samples[t]['evaluated_px'].items()}
    grip=pts['Grip_Main']
    wrist=grip[0],grip[1]-7
    sword=steel(pts)
    lower,band,vest=cloth(neck,belt,rk,lk)
    near=arm(sh,el,wrist,True)
    far=arm((neck[0]+8,neck[1]+6),fe,free,False)
    cuff,fist,off=gloves(grip,free,el)
    upper=compose(far,vest,off,near,cuff,fist)
    front=compose(near,cuff,fist)
    layers=[(4,lower),(3,upper),(4,band),(3,front),(1,head),(2,expr),(5,sword),(3,fist)]
    owner=Image.new('L',head.size)
    for idx,im in layers: owner.paste(idx,mask=im.getchannel('A'))
    frame=compose(*(im for idx,im in layers))
    anchors={k:snap(*xy) if xy else None for k,xy in face_keys.items()}
    if t in (0,330,360):
        anchors.update(near_eye=snap(149,105),far_eye=snap(161,102),mouth=snap(156,114))
    anchors.update(waist=belt,buckle=(belt[0]+8,belt[1]+1))
    anchors.update({'shoulder.R':sh,'elbow.R':el,'wrist.R':wrist,'hand.R':grip,
        'elbow.L':fe,'hand.L':free,'knee.R':rk,'knee.L':lk,
        'ball.R':(120,180),'ball.L':(144,179),'Grip_Off':None})
    for k in ['Grip_Main','Guard','Tip','Pommel']:anchors[k]=pts[k]
    return frame,(head,expr,upper,lower,sword),owner,anchors
