"""Original 1x rig. A lantern skiff, heron prow, gourd, straw hood and split-bladed scull."""
from pathlib import Path
import json, math
from PIL import Image, ImageDraw, ImageFilter

BASE = Path(__file__).resolve().parents[1]
W,H = 192,160
RAMPS = {
    'ink':'16182f 2b2946 45405e 706080', 'wood':'42283b 6c3640 a4543f d8834d f0ad63',
    'gold':'793932 c97435 f5ab43 ffda75 fff0ab', 'cloth':'172e49 184d62 257684 36a49b 81d6b6',
    'skin':'84444e c16b56 e59163 ffb979 ffd9a6','ice':'465078 7592a7 b6d9d0 e5ecd3 fff8d5',
    'red':'752b45 b63247 f25a3d ff8e4b ffca7a', 'water':'173657 1c6684 33aabc 76eddb e1ffdc'
}
P = {name[0]+str(n): '#'+c for name,colors in RAMPS.items() for n,c in enumerate(colors.split())}
# Both timber and spray start with w; give the skiff its own ramp.
P.update({'b'+str(n):'#'+c for n,c in enumerate(RAMPS['wood'].split())})
P.update({'f'+str(n):'#'+c for n,c in enumerate(RAMPS['ice'].split())})
P.update({'i'+str(n):'#'+c for n,c in enumerate(RAMPS['ink'].split())})

# Body displacement, rising/lowering oar angle, hull roll, pennant lift. Units = native pixels / degrees.
KEYS = [
    [(0,0,25,0,0),(-4,2,4,4,2),(-9,5,-22,9,5)],
    [(-9,5,-22,9,5),(-12,6,-36,10,10),(-9,8,-34,10,7)],
    [(-8,7,-32,10,7),(-14,11,28,11,16),(-7,3,36,3,4)],
    [(-7,3,36,3,4),(6,-4,5,-6,9),(9,-1,-27,-9,13)],
    [(9,-1,-27,-9,13),(13,7,33,-10,20),(3,6,28,-3,8)],
    [(2,6,29,-2,8),(-11,16,31,3,1),(-1,0,25,0,0)],
    [(-5,6,21,2,3),(3,-9,-40,-8,18),(-1,-1,25,0,3)],
    [(-9,7,-32,10,7),(10,6,-54,-5,14),(2,7,23,0,2)],
]
LABELS = ['压舷','锁桨','拍浪','转桨','引返','喘息','换相','短闪失手']


def cell(row, col):
    k = KEYS[row]
    t = col/8
    def control(i):
        a,b,c = (q[i] for q in k)
        f = 2*t if row not in (2,4) else min(t*3.2,1)+max(0,t-.3125)/.6875
        s = .5-.5*math.cos(math.pi*(f%1))
        return round(a+(b-a)*s if f<1 else b+(c-b)*s)
    lean,drop,angle,roll,flare = map(control,range(5))
    a = math.radians(angle)
    bob = (0,-1,-1,0,1,1,1,0)[col]
    result = Image.new('RGBA',(W,H))
    d = ImageDraw.Draw(result)
    def point(o,p): return round(o[0]+p[0]),round(o[1]+p[1])
    def poly(c,o,*xy):
        d.polygon([point(o,p) for p in xy],P[c])
    def stroke(c,n,o,*xy):
        d.line([point(o,p) for p in xy],P[c],width=n,joint='curve')
    def oval(c,o,x,y,w,h):
        d.ellipse([point(o,(x-w,y-h)),point(o,(x+w,y+h))],P[c])
    def border():
        nonlocal result,d
        alpha=result.getchannel('A').filter(ImageFilter.MaxFilter(3))
        outer=Image.new('RGBA',result.size,P['i0']);outer.putalpha(alpha)
        outer.alpha_composite(result);result=outer;d=ImageDraw.Draw(result)

    # Soot-black stern rack, brass hood lantern, trailing prayer knot.
    stern=(137-round(roll*.4),101-roll)
    stroke('i0',6,stern,(4,4),(14,-41),(27,-45))
    stroke('b2',3,stern,(4,4),(14,-41),(27,-45))
    stroke('g3',2,stern,(12,-36),(15,-36))
    stroke('g2',2,stern,(25,-44),(25,-34))
    lamp=point(stern,(25+(col-4)//2,-25+bob))
    oval('g0',lamp,0,1,9,12);oval('r2',lamp,0,0,8,10);oval('g3',lamp,-1,0,6,9)
    oval('g4',lamp,-2,-2,3,6)
    for y in (-10,8):
        stroke('i0',4,lamp,(-7,y),(7,y));stroke('g2',2,lamp,(-5,y-1),(4,y-1))
    stroke('r1',4,lamp,(0,11),(-1,19),(1,21));stroke('r3',1,lamp,(-1,11),(-2,17))

    # Do not rotate a bitmap: roll every plank, gunwale and inlay in the same local frame.
    def hull(u,v): return (96+u,116+v-round(u*roll/68))
    def plank(c,*points): poly(c,(0,0),*(hull(*p) for p in points))
    plank('b0',(-72,-14),(-53,-5),(-16,-9),(49,-10),(71,-16),(65,5),(51,16),(-45,18),(-69,0))
    plank('b2',(-59,-6),(-16,-10),(51,-11),(64,-9),(46,-5),(-44,-2))
    # Divided coat, windward sash and high collar.
    body=(97+lean,84+drop+bob)
    tail=point(body,(18,1))
    poly('r0',tail,(-4,-8),(18,-8),(30,-15-flare),(48,-15-flare),(41,-7-flare),(49,-4-flare),
         (33,-5-flare),(26,1-flare//2),(13,3),(-6,1))
    poly('r2',tail,(0,-7),(18,-7),(32,-14-flare),(46,-14-flare),(38,-10-flare),(27,-8-flare),
         (21,-3-flare//2),(6,-2))
    stroke('r3',2,tail,(13,-6),(24,-9-flare//2),(30,-12-flare))
    poly('c0',body,(-28,24),(-23,-3),(-12,-13),(12,-14),(29,-4),(38,22),(24,34),(-29,33))
    poly('c1',body,(-25,23),(-19,-5),(-11,-11),(19,-8),(28,8),(33,21),(18,29),(-4,30))
    poly('c2',body,(0,-10),(20,-7),(27,4),(20,22),(15,17),(4,18),(-6,1))
    poly('c3',body,(3,-9),(16,-7),(24,-1),(17,3),(8,1))
    poly('g2',body,(-19,1),(-16,-5),(-1,5),(13,-7),(17,-3),(-1,12))
    stroke('g4',2,body,(-15,-3),(-1,6),(8,-1))
    stroke('i0',7,body,(-21,15),(-5,18),(18,14));stroke('r2',4,body,(-21,14),(-5,17),(18,13))
    oval('g1',body,0,16,5,5);oval('g3',body,0,15,3,3)

    # Face, wind-blown white beard and folded straw reed hood.
    face=point(body,(-7,-26))
    oval('i0',face,0,0,25,23);oval('s1',face,-2,0,22,21)
    poly('s2',face,(-22,-7),(-3,-9),(13,-1),(11,12),(-17,13),(-23,4))
    oval('s1',face,18,1,5,6);oval('s3',face,18,1,3,4)
    poly('f0',face,(8,7),(15,0),(15,11),(23,15),(13,16),(18,20),(6,19),(-2,30),(-4,25),
         (-12,31),(-16,23),(-22,23),(-25,16),(-26,5),(-6,8))
    poly('f1',face,(-23,6),(-10,10),(12,5),(12,11),(18,14),(8,15),(9,18),(2,17),(-1,24),
         (-6,21),(-11,27),(-13,20),(-20,21),(-22,15))
    poly('f2',face,(-23,8),(-4,9),(5,13),(2,15),(-3,18),(-6,16),(-11,23),(-14,17),(-19,19))
    oval('i0',face,-11,12,7,3)
    for x in (-19,-4):
        oval('i0',face,x,0,4,4)
        if row!=5 or col in (0,7):
            stroke('g3',2,face,(x-2,0),(x+1,0));stroke('g4',2,face,(x-2,-1),(x-1,-1))
        else: stroke('s1',3,face,(x-3,-1),(x+2,-1))
    poly('f3',face,(-10,-3),(0,-9),(10,-7),(3,-4),(-7,0))
    poly('f3',face,(-24,-8),(-20,-7),(-14,-2),(-17,-1),(-24,-4))
    poly('f3',face,(-12,6),(-4,4),(5,7),(12,4),(9,11),(-1,12))
    poly('f3',face,(-14,6),(-19,4),(-26,8),(-30,7),(-26,13),(-20,12))
    oval('s1',face,-13,5,6,4);oval('s3',face,-14,4,5,3);oval('s4',face,-16,3,2,1)
    hat=point(face,(0,-8))
    poly('i1',hat,(-44,-3),(-1,-33),(13,-33),(43,-11),(21,0),(6,-3),(-12,-5),(-36,1))
    poly('g0',hat,(-44,-5),(-5,-32),(12,-33),(44,-11),(20,-7),(-8,-7),(-28,-5))
    poly('g1',hat,(-40,-6),(-5,-31),(8,-32),(34,-13),(10,-12),(-10,-11))
    poly('g2',hat,(-36,-8),(-5,-31),(2,-31),(-12,-12))
    for n in range(6):
        stroke('g3' if n<3 else 'g2',2,hat,(-5+n*2,-28),(-33+n*11,-9-n))
    stroke('g3',2,hat,(-43,-5),(-9,-9),(16,-10),(42,-12))
    stroke('g4',2,hat,(-39,-6),(-18,-9))
    poly('i0',hat,(-24,-17),(-17,-22),(9,-26),(23,-23),(30,-18),(13,-20))
    stroke('r2',3,hat,(-21,-18),(-6,-21),(12,-23),(24,-21))
    oval('g0',hat,10,-23,6,6);oval('g3',hat,10,-23,5,5);oval('c0',hat,10,-23,3,3)
    stroke('c4',2,hat,(9,-24),(11,-24))
    # Hull front over legs; brass heron beak and three inset portholes.
    plank('i0',(-76,-17),(-63,-21),(-58,-10),(-37,0),(20,2),(54,-4),(74,-16),(70,3),
          (58,16),(31,24),(-37,24),(-54,15),(-65,3))
    plank('b1',(-70,-12),(-54,-4),(-32,2),(31,2),(54,-2),(71,-12),(67,1),(51,15),(32,21),(-37,20),(-51,12))
    plank('b2',(-65,-9),(-41,1),(22,5),(55,0),(67,-7),(57,7),(32,12),(-25,12),(-54,4))
    plank('g2',(-76,-17),(-66,-22),(-61,-22),(-57,-11),(-46,-5),(-54,-5),(-64,-14),(-69,-16))
    plank('g4',(-75,-17),(-65,-21),(-61,-21),(-64,-18))
    plank('c0',(-58,-2),(-25,5),(30,5),(59,-2),(67,-8),(61,4),(43,11),(4,16),(-42,11))
    plank('c2',(-49,4),(-19,8),(33,7),(57,2),(47,7),(29,12),(5,14),(-28,10))
    for side in (-1,1):
        stroke('g2',3,(0,0),hull(61*side,-6),hull(45*side,0),hull(22*side,4),hull(0,4))
        stroke('g4',1,(0,0),hull(57*side,-4),hull(44*side,0),hull(22*side,3))
    for x in (-38,0,38):
        o=hull(x,13-abs(x)//9)
        oval('i0',o,0,0,6,6);oval('g2',o,0,0,5,5);oval('b0',o,0,0,3,3);oval('g4',o,-2,-3,2,1)
    # Scull rotates around the midpoint between hands. Both wrists follow this transform.
    grip=(94+round(lean*.58),93+round(drop*.6)+bob)
    def shaft(s,n=0): return point(grip,(-s*math.cos(a)+n*math.sin(a),s*math.sin(a)+n*math.cos(a)))
    def blade(c,*ps): poly(c,(0,0),*(shaft(*p) for p in ps))
    for i,sign in enumerate((-1,1)):
        shoulder=point(body,(-16*sign+2,-3));hand=shaft(20*sign)
        elbow=point(shoulder,(-14*sign,11))
        for n,c in [(21,'i0'),(18,'c1'),(13,'c2'),(7,'c3')]:
            stroke(c,n,(0,0),shoulder,elbow,hand)
            oval(c,elbow,0,0,n//2,n//2)
        oval('g0',hand,0,0,10,10);oval('g2',hand,0,-1,9,8)
    stroke('i0',8,(0,0),shaft(-54),shaft(56))
    stroke('b2',5,(0,0),shaft(-53),shaft(56))
    stroke('b4',2,(0,0),shaft(-53,-1),shaft(56,-1))
    for s in [-51,-46,34,38,42]:
        blade('g2',(s,-3),(s+2,-3),(s+2,3),(s,3))
    blade('i0',(41,-4),(55,-10),(72,-11),(80,-8),(76,0),(80,8),(52,9),(41,5))
    blade('c1',(43,-3),(56,-8),(76,-9),(73,0),(77,6),(55,7),(43,3))
    blade('c3',(45,-3),(54,-7),(75,-8),(71,-2),(58,0))
    blade('c4',(54,-6),(71,-8),(69,-6),(56,-4))
    blade('g2',(43,-3),(56,0),(72,0),(56,3),(43,2))
    blade('g4',(51,-1),(61,0),(53,1))
    for s in (-20,20):
        o=shaft(s)
        oval('i0',o,0,0,8,7);oval('s1',o,0,0,7,6);oval('s3',o,-1,-2,6,4)
        for j in (-3,0,3): stroke('s2',1,o,(j,-1),(j+1,3))
        oval('s4',o,-3,-3,2,1)
    border()
    # Breaker spray and wake: only the dry hull is inked.
    for i in range(4):
        x=31+i*34+(3*col+i*2)%7
        y=139+round((96-x)*roll/85)+(col+i)%3
        o=(x,y)
        poly('w1',o,(-8,0),(-1,-4),(5,-1),(18,0),(27,-3),(35,-2),(25,3),(6,4))
        stroke('w2',2,o,(-5,0),(0,-3),(9,0),(22,0),(29,-2))
        stroke('w4',2,o,(-1,-3),(3,-2),(6,0))
    if row in (2,4) and 2<=col<=6:
        for i in range(5):
            u=(15*col+i*16)%48
            o=(25+i*8-col*2,141-round(32*math.sin(u*math.pi/48)))
            poly('w2',o,(-2,-4),(1,-4),(4,0),(5,7),(0,3))
            stroke('w4',2,o,(-2,-4),(1,-2),(2,0))
    if row==7 and col<5:
        for i in range(5):
            phi=math.pi*.4*i
            dr=12+col*3
            o=point(shaft(59),(round(math.cos(phi)*dr),round(math.sin(phi)*dr)))
            poly('g4',o,(0,-5),(-1,-1),(-4,0),(-1,1),(0,5),(1,1),(4,0),(1,-1))
    return result


def atlas():
    sheet=Image.new('RGBA',(8*W,8*H))
    index=[]
    for i in range(64):
        row,col=divmod(i,8)
        image=cell(row,col)
        x,y=col*W,row*H
        sheet.paste(image,(x,y))
        index.append(dict(pose=i,action=LABELS[row],x=x,y=y,bounds=list(image.getbbox())))
    return sheet,{'origin':'top-left','cell':[W,H],'pivot':[96,148],'ppu':32,'facing':-1,'frames':index}


if __name__=='__main__':
    sheet,metadata=atlas()
    dest=BASE/'Art';dest.mkdir(exist_ok=True)
    sheet.save(dest/'pilot.png')
    (dest/'pilot.json').write_bytes((json.dumps(metadata,ensure_ascii=False,indent=2)+'\n').encode())
