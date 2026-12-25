"""H5: pixel key cels. Every coordinate refers to the local 256 x 192 canvas.
Use python -B. Only read the sibling packages, never execute their builds.
"""
from pathlib import Path
import csv, json, math, sys
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1]
H5 = OUT.parent
H7 = H5.parent / 'H7/v02'
sys.dont_write_bytecode = True
sys.path.insert(0, str(H7 / 'B/source'))
import importlib.util
_spec = importlib.util.spec_from_file_location('master_b', H7/'B/source/draw.py')
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)
canvas, compose, C, stamp = B.canvas, B.compose, B.colors, B.stamp
RIG = json.loads((H5/'skeleton.json').read_text())
HEAD, EYE = [Image.open(H7/'B1/pixel'/f'{p}.png').convert('RGBA') for p in ('Head','Expression')]
PARTS = ['Head','Expression','UpperBody','LowerBody','Weapon']
ROWS = list(csv.DictReader((H5/'samples.csv').read_text().splitlines()))

# Art direction across the existing controls: no turn towards camera at apex.
# ms  leading knee x,y   trailing knee x,y   rear boot pitch   lead boot pitch   head lead x,y
# Knee centres are offset from the deep foreshortening of the 3D pants and boots.
CELS = {
     0: (141,159, 119,160,  0, 0, 0, 0),
    20: (145,162, 121,162,  0, 0, 2, 0),
    40: (144,160, 121,161,  2, 1, 1, 1),
    60: (145,157, 121,160,  7, 6, 0, 1),
    80: (146,155, 122,159, 13, 9, 0, 0),
   100: (148,152, 123,158, 20,13, 0, 0),
   120: (150,149, 124,159, 25,15, 0, 0),
   140: (152,147, 124,160, 30,16, 1, 0),
   160: (153,145, 125,160, 33,17, 1, 0),
   180: (154,143, 125,161, 36,17, 1, 0),
   200: (153,142, 124,161, 37,17, 2, 0),
   220: (152,141, 124,161, 38,16, 2, 0),
   240: (151,141, 123,161, 39,16, 2, 0),
   260: (151,140, 123,161, 40,15, 2, 0),
   280: (151,140, 123,161, 40,14, 2, 0),
   300: (151,141, 123,161, 41,13, 2, 0),
   320: (151,142, 123,161, 41,11, 2, 0),
   340: (151,142, 123,161, 41,10, 2, 0),
   360: (152,143, 124,161, 39, 8, 2, 0),
   380: (152,144, 125,161, 38, 7, 2, 0),
   400: (153,146, 125,161, 36, 6, 1, 0),
   420: (153,147, 125,160, 34, 5, 1, 0),
   440: (152,150, 125,160, 30, 5, 1, 0),
   460: (151,152, 125,159, 27, 4, 0, 0),
   480: (149,155, 124,158, 22, 4, 0, 0),
   500: (146,158, 123,158, 16, 3, 0, 0),
   520: (144,159, 122,158, 10, 3, 0, 0),
   540: (142,159, 120,159,  4, 1, 0, 0),
   560: (142,160, 120,160,  0, 0, 1, 0),
   580: (145,162, 122,162,  0, 0, 2, 0),
   600: (146,163, 123,163,  0, 0, 3, 0),
   620: (146,162, 122,162,  0, 0, 3, 0),
   640: (144,161, 121,161,  0, 0, 2, 0),
   660: (143,160, 120,161,  0, 0, 1, 0),
   680: (142,159, 119,160,  0, 0, 0, 0),
   700: (141,159, 119,160,  0, 0, 0, 0),
}

def shifted(pic, x, y):
    dst = canvas(); dst.alpha_composite(pic, (x,y)); return dst

def ramp(dst, rows, x=0, y=0):
    pen = ImageDraw.Draw(dst)
    for c, coords in rows:
        pen.polygon([(x+u,y+v) for u,v in zip(coords[::2],coords[1::2])], fill=C[c[0]], outline=C[c[-1]])

def line(dst, ink, *nodes, width=1):
    ImageDraw.Draw(dst).line(nodes, C[ink], width)

def mix(a,b,u): return tuple(round(i*(1-u) + j*u) for i,j in zip(a,b))

def add(a, x=0, y=0): return (a[0]+x,a[1]+y)

def band(dst, a, b, rows):
    # Local grid along a bone. Integer vertices and hard edges throughout.
    dx,dy = b[0]-a[0], b[1]-a[1]
    n = math.hypot(dx,dy) or 1
    for c, coords in rows:
        points = [(round(a[0]+dx*u-dy*v/n), round(a[1]+dy*u+dx*v/n))
                  for u,v in zip(coords[::2],coords[1::2])]
        ImageDraw.Draw(dst).polygon(points, fill=C[c[0]],outline=C[c[-1]])

def shoe(near, ball, angle):
    # Only the boot and linen sock from B; the knee has a separate hinge.
    out = canvas()
    original, left, top, base, toe = (B.near,110,162,180,125) if near else (B.far,136,161,179,150)
    for y in range(top, base):
        for x in range(left,left+22):
            p = original.getpixel((x,y))
            if p in [C[k] for k in 'QlhgfHIUTR']:
                out.putpixel((x,y),p)
    if angle:
        out = out.rotate(-angle,resample=Image.Resampling.NEAREST,center=(toe,base))
    x,y = ball
    # A rounded sole is registered at the exterior edge, not the ankle.
    out = shifted(out,x-toe+(3 if near else 1),y-out.getbbox()[3])
    x0,y0,x1,y1 = out.getbbox()
    centre = [p for p in range(x0,x1) if out.getpixel((p,y-1))[3]]
    collar = [(u,v) for v in range(y0,y1) for u in range(x0,x1) if out.getpixel((u,v)) in LINEN]
    return out, (min(centre,key=lambda px:abs(px-x)), y), tuple(round(sum(a)/len(a)) for a in zip(*collar))

KNEE = '''
.....kkkkkkkk
...kktttttttsk
..kstppppppptsk
.kstppppppppptk
.kstpppppuuuuptk
kstpppppuuuuupptk
kstpppppuuuuupptk
kstppppppppppptsk
kssstppppppppttsk
krsssttttttttssk
.krrsssssssssrk
..kkrrrrrrrrkk
....kkkkkkkk
'''
FAR_KNEE = KNEE.translate(str.maketrans('upts','ptss'))
LINEN = {C[k] for k in 'lhgf'}

def leg(near, hip, knee, boot, ankle):
    shin = canvas()
    band(shin,knee,ankle,[('sk' if near else 'rk',(-.1,-6, .98,-4, 1,3, .8,4, -.1,6)),
                          ('t' if near else 's',(0,-5, .8,-3, .85,0, .4,3, 0,3))])
    stamp(shin,knee[0]-8,knee[1]-6,KNEE if near else FAR_KNEE)
    pants = canvas()
    band(pants,hip,knee,[('XZ',(-.25,-5, -.08,-8, .60,-8, .81,-6, .88,-1, .83,5, .67,8, .58,9, .12,9, -.22,6)),
                        ('Y',(-.16,-4, .03,-7, .63,-7, .74,-5, .74,4, .61,8, .1,8, -.12,5)),
                        ('C',(.01,-5, .45,-6, .61,-4, .62,5, .43,7, .15,6)),
                        ('B' if near else 'C',(.16,-5, .46,-5, .49,3, .4,6, .22,6))])
    if near:
        band(pants,hip,knee,[('V',(.45,8, .53,5, .55,1, .52,-4, .58,-4, .69,1, .68,5, .6,8))])
    return compose(shin,boot,pants)

def shorts(p, near, far):
    x,y = p
    crotch = canvas()
    ramp(crotch,[('XZ',(-11,-4, 10,-4, 11,5, 4,9, -8,9, -12,5)),
                 ('Y',(-10,-1, 9,-1, 8,5, -1,7, -10,5)),
                 ('C',(-9,1, 3,0, 0,5, -10,5))],x,y)
    belt = shifted(B.belt,x-131,y-144)
    return compose(far,crotch,near,belt), belt

def torso(p, chest):
    # Re-register the neckline and belt separately, keeping the linen edge intact.
    q = canvas()
    for y in range(116,143):
        x0 = mix((chest[0]-135,0),(p[0]-131,0),(y-116)/26)[0]
        q.paste(B.vest.crop((118,y,144,y+1)),(118+x0,y+p[1]-145))
    return q

FIST = '''
...kkkkk
..kpppppk
.kpuuuuupk
kpuuuuuupk
kpuupppppk
kppstppptk
ktppptttsk
.ktttsssrk
..kssrrrk
...kkkkk
'''
FAR_HAND = '''
..kkkkk
.ktttppk
kptpppuuk
kpttppppk
ktstttttk
ksrstsssk
.krrssrk
..kkkkk
'''
CUFF = '''
..QQQQQQQ
.Q4455553Q
Q345555543Q
Q344444433Q
Q233333332Q
Q122222221Q
.Q1111111Q
..QQQQQQQ
'''

def arm(near, shoulder, elbow, hand):
    flesh, palm = canvas(), canvas()
    a,b,c,d = ('r','t','p','u') if near else ('r','s','t','p')
    edge = 7 if near else 6
    h = mix(hand,elbow, min(.70,7/(math.dist(hand,elbow) or 1)))
    def dot(q, r, fill, outline):
        x,y=q
        ImageDraw.Draw(flesh).ellipse((x-r,y-r,x+r,y+r),fill=C[fill],outline=C[outline])
    # Broad shoulder, inner bend and a narrower forearm. Paint the exterior as one contour.
    line(flesh,'k',shoulder,elbow,width=edge*2+1)
    line(flesh,'k',elbow,hand,width=edge*2-2)
    dot(shoulder,edge,b,'k'); dot(elbow,edge,a,'k')
    line(flesh,b,shoulder,elbow,width=edge*2-2)
    line(flesh,a,elbow,hand,width=edge*2-5)
    dot(shoulder,edge-1,c,b)
    dot(elbow,edge-1,b,a)
    line(flesh,c,add(shoulder,1),add(elbow,1,-2),width=edge+2)
    dot(add(shoulder,1,-1),edge-3,d,c)
    line(flesh,d,add(shoulder,1,-1),mix(shoulder,elbow,.55),width=edge-3)
    dot(add(elbow,0,-1),edge-3,c,b)
    line(flesh,c,add(elbow,0,-1),add(hand,0,-1),width=edge+1)
    line(flesh,d,add(elbow,0,-2),add(h,0,-2),width=edge-3)
    # Cuff follows the wrist; silver face stays lit on the upper edge.
    if abs(elbow[0]-hand[0]) > abs(elbow[1]-hand[1]):
        stamp(flesh,h[0]-4,h[1]-5,'''
..QQQQ
.Q5454Q
Q555554Q
Q555554Q
Q444443Q
Q444443Q
Q333332Q
Q222221Q
Q111111Q
.Q1111Q
..QQQQ
''')
    else: stamp(flesh,h[0]-5,h[1]-4,CUFF)
    stamp(palm,hand[0]-(5 if near else 4),hand[1]-(5 if near else 4),FIST if near else FAR_HAND)
    return compose(flesh,palm),palm,h

def sword(pommel, guard, tip):
    blade = canvas()
    guard = mix(guard,tip,.09)  # clear the padded hand, preserve the wrist and tip locks
    line(blade,'6',pommel,guard,width=5)
    line(blade,'9',pommel,guard,width=3)
    line(blade,'8',pommel,guard,width=1)
    stamp(blade,pommel[0]-2,pommel[1]-2,'.000.\n05430\n04330\n01210\n.000.')
    # Convex broadside tapers, with a hard dark rim and a broken two-value bevel.
    band(blade,guard,tip,[('10',(0,-3,.68,-3,.88,-2,1,0,.88,2,.68,3,0,3)),
                           ('3',(.01,-2,.67,-2,.89,-1,.96,0,.9,1,.68,1,.02,2)),
                           ('4',(.08,-2,.40,-2,.22,1,.07,1)),
                           ('4',(.55,-2,.68,-2,.87,-1,.77,0,.47,0))])
    line(blade,'5',mix(guard,tip,.08),mix(guard,tip,.93))
    band(blade,guard,tip,[('20',(-.04,-7,.02,-7,.055,-5,.055,5,.02,7,-.04,7,-.07,5,-.07,-5)),
                           ('4',(-.03,-6,.01,-6,.02,5,-.02,5))])
    stamp(blade,guard[0]-2,guard[1]-2,'.000.\n04540\n03430\n01210\n.000.')
    return blade,guard

def cel(t):
    rig = RIG[str(t)]
    def point(k,dy=-5): return add(tuple(map(round,rig[k]['screen'])),0,dy)
    lx,ly,rx,ry,ra,la,hx,hy = CELS[t]
    p = point('Pelvis'); chest = point('Chest')
    move = (chest[0]-135+hx, chest[1]-123+hy)
    head,expr = shifted(HEAD,*move),shifted(EYE,*move)
    shirt = torso(p,chest)
    near,ballR,collarR = shoe(True,point('ball.R',-1),ra)
    far,ballL,collarL = shoe(False,point('ball.L',-1),la)
    R = leg(True,add(p,-6,-1),(rx,ry),near,collarR)
    L = leg(False,add(p,6,-1),(lx,ly),far,collarL)
    lower,belt = shorts(p,R,L)
    lift = max(0,min(2,(146-ly)//2))
    grip,free = point('Grip_Main'),point('hand.L',-5-lift)
    front,hand,cuff = arm(True,point('shoulder.R'),point('elbow.R'),grip)
    back,_,brace = arm(False,point('shoulder.L'),point('elbow.L',-5-lift),free)
    upper = compose(back,shirt,front)
    weapon,guard = sword(point('Pommel'),point('Guard'),point('Tip'))
    parts = dict(zip(PARTS,[head,expr,upper,lower,weapon]))
    order = [(4,lower),(3,upper),(4,belt),(3,front),(1,head),(2,expr),(5,weapon),(3,hand)]
    owner = Image.new('L',head.size)
    result = canvas()
    for idx,img in order:
        owner.paste(idx,mask=img.getchannel('A'));result.alpha_composite(img)
    anchors = {k:point(k) for k in ('Grip_Main','Grip_Off','Guard','Tip','Pommel','hand.R','hand.L',
               'elbow.R','elbow.L','shoulder.R','shoulder.L','Pelvis','Chest')}
    anchors.update({'Guard':guard,'elbow.L':point('elbow.L',-5-lift),'hand.L':free,
                    'wrist.R':cuff,'wrist.L':brace,'ball.R':ballR,'ball.L':ballL,'knee.R':(rx,ry),
                    'knee.L':(lx,ly),'near_eye':add((155,105),*move),'neck':add((136,120),*move),
                    'chin':add((148,121),*move),'buckle':add(p,8,-1),'head_delta':move,'hand.R':grip})
    return result,parts,owner,anchors
