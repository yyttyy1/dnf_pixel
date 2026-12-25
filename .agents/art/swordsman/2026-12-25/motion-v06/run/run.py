"""Original right-facing single-hand run study. Run with Python and Pillow from any cwd."""
from pathlib import Path
from math import sin, cos, radians, hypot, atan2, degrees, pi
import sys, json, csv
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
BASE = OUT.parents[1]
sys.path.insert(0, str(BASE / 'walk-depth-v3/clean-b/source'))
import paint as h4
from paint import C, empty, over, stamp, fill, line, oval, moved, add, xy, SIZE

BG = '#293951'
VIEW = (28, 32, 220, 192)
N = Image.Resampling.NEAREST
HOLD = 30
# pelvis, forward pitch, delayed head height; offsets repeat per stride.
BODY = [(146,34, 2), (151,39, 6), (150,40, 8), (147,38, 6),
        (143,34, 2), (140,31,-2), (142,31,-1)]
# Knee, rear sole x, toe pitch, clearance. Samples 0:5 plant first heel, then ball.
LEG = [(147,158,145,-16,0), (146,163,135,0,0), (140,165,125,0,0),
       (130,166,115,11,0), (117,162,105,30,0), (111,155,96,46,5),
       (110,153,88,60,10), (113,156,86,75,11), (121,159,92,87,12),
       (130,159,104,84,13), (141,154,119,62,15), (147,147,132,30,16),
       (148,144,146,0,13), (148,150,153,-22,7)]
# Rear hand x, y relative to belt; blade angle below left horizontal. Long arm on drive.
HAND = [(103,-14,13),(104,-13,8),(106,-12,5),(109,-8,6),(112,-5,10),(115,-4,11),
        (117,-6,8),(118,-9,2),(118,-11,-4),(116,-12,-6),(113,-12,-3),(110,-12,4),
        (107,-13,11),(104,-14,15)]
# Elbow and fist positions of the free, far arm, relative to the waist line.
SWING = [(162,-3,180,-16), (162,-3,181,-14), (159,-2,179,-8), (153,-1,174,-1),
         (146,0,167,5), (139,-1,160,8), (132,-3,151,10), (126,-5,143,7),
         (125,-6,141,5), (127,-5,144,7), (135,-2,154,8), (144,0,164,4),
         (153,-1,174,-3), (159,-3,179,-10)]

def rotate(pic, center, target, degrees_cw):
    a = radians(degrees_cw)
    c,s = cos(a),sin(a)
    x,y = target
    u,v = center
    return pic.transform(SIZE, Image.Transform.AFFINE,
        (c,s,u+.5-c*(x+.5)-s*(y+.5),-s,c,v+.5+s*(x+.5)-c*(y+.5)), N)

def axis(p, q):
    u,v=q[0]-p[0],q[1]-p[1]
    d=hypot(u,v)
    u,v=u/d,v/d
    return lambda a,b:xy((p[0]+u*a-v*b,p[1]+v*a+u*b)), d, degrees(atan2(v,u))

def leg(side, step, waist, anchors):
    near = side=='R'
    remap = None if near else h4.shade
    def shade(k):return k if near else h4.shade.get(k,k)
    floor=180 if near else 179
    x,y,hx,angle,clearance=LEG[step]
    knee = (x,y-(not near))
    hip = (128+round(2*cos(step*pi/7)),waist+4-(not near))
    raw=empty()
    stamp(raw,100,120,h4.shoe,remap)
    offset=round((1-cos(radians(angle)))*11) if step in (3,4) else 0
    boot=rotate(raw,(103,128),(hx+offset,150),angle)
    dy=floor-clearance-boot.getbbox()[3]
    boot=moved(boot,0,dy)
    sole_y=150+dy
    def sole(d):return xy((hx+offset+d*cos(radians(angle)),sole_y+1+d*sin(radians(angle))))
    heel,ball=sole(0),sole(11)
    ankle=xy((heel[0]+3*cos(radians(angle))+5*sin(radians(angle)),
              heel[1]+3*sin(radians(angle))-5*cos(radians(angle))))
    p,length,a=axis(ankle,knee)
    cuff=p(length*.54,0)
    shin=empty()
    for width,k in [(12,'k'),(10,'s'),(8,'t')]:line(shin,shade(k),knee,cuff,width)
    stamp(shin,x-8,knee[1]-6,'''
.....kkkkkkkk
..kktttttttsk
..kstpppppppptk
.kstpppppuuuupk
kstpppppuuuuupsk
kstpppppppppppsk
ksttppppppppptsk
kssstttttttttssk
.krssstttttssrk
..krrssssssrrk
...kkrrrrrrkk
.....kkkkkk
''',remap)
    for width,k in [(13,'H'),(11,'I'),(8,'U'),(4,'T')]:
        line(shin,shade(k),p(0,0),p(length*.54,0),width)
    band=empty()
    stamp(band,100,120,'''
.QQhhhhhhhhhhQQ
QghllllllllllhhQ
QghhllllllllhhgQ
.QghhhhhhhhhggQ
..QggggggggggQ
...QQQQQQQQQQ
''',remap)
    shin=over(shin,boot,rotate(band,(107,123),cuff,a+90))
    # Heel and forefoot lock in the world. Pixel addresses refer to the lower
    # edge, at the actual extremum after rolling the boot, never its axis.
    if step in (0,1,2):heel=(hx-2,floor)
    if step in (1,2,3,4):ball=(hx+13,floor)
    shin.paste((0,0,0,0),(0,floor,SIZE[0],SIZE[1]))
    p,length,_=axis(hip,knee)
    hem=max(5,length-5)
    for k,r,s in [('Z',9,hem),('X',8,hem-1),('Y',7,hem-2),('C',6,hem-3),('B',4,hem-4)]:
        fill(shin,shade(k),p(0,-r),p(s-1,-r),p(s,-r+3),p(s,r-2),p(s-1,r),p(0,r))
        oval(shin,shade(k),*hip,r,r)
    line(shin,shade('B'),p(hem-2,-7),p(hem-2,6),2)
    line(shin,shade('V'),p(hem-2,-6),p(hem-2,3),2)
    for n,v in [('hip',hip),('knee',knee),('ankle',ankle),('heel',heel),('ball',ball)]:
        anchors[n+'.'+side]=v
    return shin,boot

def arm(side, shoulder, elbow, hand, anchors):
    near=side=='R'
    arm=empty()
    for ink,u,e,w,shift in [('k',8,6,5,0),('r',7,5,4,0),('s',7,5,4,-1),
                             ('t',6,4,3,-2),('p',5,3,2,-3),('u',3,2,1,-4)]:
        col=ink if near else h4.shade.get(ink,ink)
        a,b,c=(add(p,(0,shift)) for p in (shoulder,elbow,hand))
        oval(arm,col,*a,u,u)
        oval(arm,col,*b,e,e)
        for left,right,r1,r2 in [(a,b,u,e),(b,c,e,w)]:
            p,length,_=axis(left,right)
            fill(arm,col,p(0,r1),p(length,r2),p(length,-r2),p(0,-r1))
    p,l,a=axis(hand,elbow)
    band=empty()
    stamp(band,100,120,'''
..QQQQQ
.Q45542Q
Q4555421Q
Q4555421Q
Q4554321Q
Q3443321Q
Q3443321Q
Q3332211Q
Q2332211Q
.Q22211Q
.Q11111Q
..QQQQQ
''',None if near else {'5':'4','4':'3','3':'2','2':'1'})
    wrist=p(8,0)
    fist=empty()
    stamp(fist,hand[0]-4,hand[1]-5,'''
..kkkkk
.kpuuupk
kpuuuuupk
kptpppptk
ktptppptk
ktppptpsk
.ktpstssk
.ktptssk
..kssrk
...kkk
''',None if near else h4.shade)
    for n,v in [('shoulder',shoulder),('elbow',elbow),('wrist',wrist),('hand',hand)]:
        anchors[n+'.'+side]=v
    return over(arm,rotate(band,(104,125),wrist,(a+90)%180-90),fist),fist

def weapon(hand,angle,anchors):
    blade=empty()
    for x in range(0,59):
        h=min(3,(x+2)//3)
        for y in range(-h,h+1):
            blade.putpixel((50+x,120+y),C['0543210'[y+3] if abs(y)<h else '0'])
    for ink,w in [('0',5),('6',3),('9',1)]:line(blade,ink,(108,120),(126,120),w)
    stamp(blade,124,118,'''
.000
04320
05420
03210
.000
''')
    stamp(blade,105,113,'''
.00
0540
0340
0130
01340
.0340
.03440
.01350
..0120
..01340
...0340
...0230
...01340
....0340
.....00
''')
    for k,d in [('Guard',-5),('Tip',-63),('Grip_Main',0),('Pommel',13)]:
        anchors[k]=xy((hand[0]+d*cos(radians(angle)),hand[1]-d*sin(radians(angle))))
    anchors['Grip_Off']=None
    out=rotate(blade,(113,120),hand,-angle)
    out.putpixel(anchors['Tip'],C['0'])
    return out

def draw(i):
    i%=14
    j=i%7
    waist,pitch,bob=BODY[j]
    anchors={'waist':(128,waist),'buckle':(136,waist)}
    legs={}
    boots={}
    for side,step in [('L',(i+7)%14), ('R',i)]:
        legs[side],boots[side]=leg(side,step,waist,anchors)
    belt=moved(h4.belt,0,waist-143)
    vest=rotate(h4.vest,(128,143),(128,waist),pitch)
    a,b,c,d=SWING[i]
    far,_=arm('L',(146,waist-14),(a,waist+b),(c,waist+d),anchors)
    x,offset,angle=HAND[i]
    hand=(x,waist+offset)
    near,fist=arm('R',(137,waist-17),((x+137)//2-3,waist-10+offset//2),hand,anchors)
    sword=weapon(hand,angle,anchors)
    neck=(152+(pitch-34)//3,123+bob)
    hd=rotate(h4.head,(136,120),neck,7)
    ex=rotate(h4.expr,(136,120),neck,7)
    for k,v in h4.art_anchor.items():
        if k in anchors:continue
        if v is None:anchors[k]=None;continue
        dx,dy=v[0]-136,v[1]-120
        a=radians(7)
        anchors[k]=add(neck,xy((dx*cos(a)-dy*sin(a),dx*sin(a)+dy*cos(a))))
    result=over(legs['L'],legs['R'],far,vest,belt,near,hd,ex,sword,fist)
    return result,anchors,boots,sword,fist

def display(im):
    c=Image.new('RGB',SIZE,BG)
    ImageDraw.Draw(c).ellipse((87,178,169,182),fill='#1d2b43')
    c.paste(im,(0,0),im)
    return c.crop(VIEW)

def render():
    frames=[]
    rows=[]
    folder=OUT/'frames'
    folder.mkdir(exist_ok=True)
    for i in range(14):
        im,anchors,boots,sword,fist=draw(i)
        t=i*HOLD
        im.save(folder/f'{t:03d}.png')
        frames.append(display(im))
        j=i%7
        side='R' if i<7 else 'L'
        phase=('touch','compress','pass','drive','toe-off','flight','reach')[j]
        contacts=[]
        if j<=2:contacts.append('heel.'+side)
        if 1<=j<=4:contacts.append('ball.'+side)
        rows.append(dict(t_ms=t,hold_ms=HOLD,frame=f'frames/{t:03d}.png',phase=phase,
            plant=side if contacts else 'air',contacts=contacts,root_offset=[0,0],
            sole_bottom_exclusive={s:b.getbbox()[3] for s,b in boots.items()},anchors=anchors))
    sheet=Image.new('RGB',(192*7,320),BG)
    for i,frame in enumerate(frames):sheet.paste(frame,((i%7)*192,i//7*160))
    sheet.save(OUT/'native.png')
    detail=Image.new('RGB',(384,320),BG)
    for n,i in enumerate((0,4,8,12)):
        detail.paste(frames[i],((n%2)*192,n//2*160))
    detail.resize((1536,1280),N).save(OUT/'detail.png')
    sheet=Image.new('RGB',(192*4,160*2),'#243148')
    for n,i in enumerate((0,1,4,5,7,8,11,12)):
        sheet.paste(frames[i],((n%4)*192,n//4*160))
    sheet.resize((sheet.width*2,sheet.height*2),N).save(OUT/'keys.png')
    large=[f.resize((576,480),N) for f in frames]
    large[0].save(OUT/'real.gif',save_all=True,append_images=large[1:],duration=HOLD,
                  disposal=2,optimize=False,loop=0)
    (OUT/'anchors.json').write_text(json.dumps(dict(canvas=SIZE,pivot=[128,192],ground=[128,179.5],
        ppu=32,period_ms=14*HOLD,preview_crop=VIEW,preview_scale=3,hand='R',loop=True,
        convention='x right, y down; contact edges are lower exclusive, blade anchors are pixel indices',
        illustrative_dx_per_frame_px=10,frames=rows),indent=2)+'\n','utf8')
    with (OUT/'timeline.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['t_ms','hold_ms','frame','phase','plant','contacts','R_bottom','L_bottom'])
        for row in rows:
            writer.writerow([row[k] for k in ('t_ms','hold_ms','frame','phase','plant')]+
                ['|'.join(row['contacts']),row['sole_bottom_exclusive']['R'],row['sole_bottom_exclusive']['L']])

if __name__=='__main__':render()
