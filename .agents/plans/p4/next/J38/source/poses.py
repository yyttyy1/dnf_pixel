"""C3 locomotion. Keys are integer pixels on the 256x192 design grid.

Joints below are measured forward from the centre line, not screen x. We
rerender each orientation: the right (key) hand changes depth at the turn.
"""
import importlib.util
from pathlib import Path
from math import atan2, degrees
from PIL import Image, ImageChops, ImageDraw

OUT = Path(__file__).resolve().parents[1]
ART = OUT.parents[3] / 'art'
BASE = ART / 'production-v1/summoner-v01'
SRC = BASE / 'C3/source/model.py'
spec = importlib.util.spec_from_file_location('c3', SRC)
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

FACES = {1: 'right', -1: 'left'}
MS = 100
ROOT = (128, 179.5)
GROUND = (180, 179)
NN = Image.Resampling.NEAREST

# Sole x, clearance, knee x, knee lift. Foot 2 follows four beats later.
# Walk: heel / compress / pass / rise / toe / fold / swing / reach.
# Run: load / sink / thrust / rise through flight / fold / tuck / lead / fly.
LEGS = {
    'walk': [(7,0,4,0),(3,0,3,0),(0,0,1,0),(-4,0,-2,0),
             (-7,0,-3,0),(-7,3,0,1),(-1,5,5,3),(5,3,6,2)],
    'run':  [(6,0,6,0),(0,0,5,0),(-6,0,0,0),(-13,5,-6,3),
             (-14,10,-3,5),(-8,12,5,7),(3,9,10,8),(12,4,10,5)],
}
TRAVEL = {'walk': (4,3,4,3)*2, 'run': (6,)*8}

# Head lead, height shift, hair lag, hem drag. Independent silhouettes;
# pushing the head forward pitches the neck and waist on the same grid.
BODY = {
    'walk': [(1,0,2,1),(1,1,1,0),(2,0,2,1),(2,-1,3,2)],
    'run':  [(5,0,9,4),(5,2,7,3),(6,-1,8,4),(7,-4,11,6)],
}
# Right wrist x, y, key angle from its resting shape, left wrist x, y.
# The low bow swings out of the heel line. A compact elbow leads on lifts.
HANDS = {
    'walk': [(-11,155,11,14,152),(-10,156,12,12,154),(-8,157,13,8,155),(-6,156,12,4,156),
             (-5,155,11,2,157),(-6,156,10,4,156),(-8,156,10,8,155),(-10,155,10,12,153)],
    'run':  [(-14,149,34,18,143),(-13,150,31,16,146),(-11,151,30,10,151),(-9,151,29,4,154),
             (-8,150,29,-1,155),(-9,150,29,3,154),(-10,150,30,10,150),(-13,149,35,16,145)],
}


def companion(action, i, side):
    dx = (43,44,45,45,44,43,42,42)[i % 8] + (8 if action == 'run' else 0)
    y = (141,143,144,143,141,139,138,139)[i % 8] - (6 if action == 'run' else 0)
    return 128-side*dx, y


def rabbit(xy, side, phase):
    x, y = xy
    spirit, fx = C.blank(), C.blank()
    # The C3 rabbit looks towards screen left at rest. Turn its ears and
    # tail towards its route, separate the eye line from the gold glints.
    C.spirit(C.Pen(spirit, x-128, y, -side))
    if phase % 8 in (2,3,4):
        head = spirit.crop((x-11,y-12,x+11,y-6))
        ImageDraw.Draw(spirit).rectangle((x-11,y-12,x+10,y-7), 0)
        spirit.paste(head, (x-11-side, y-12))
    p = C.Pen(fx, x-128, y, -side)
    for a,b,k in [(-10,10,0),(10,-13,3)]:
        r = (2,2,1,0,0,1,1,2)[(phase+k)%8]
        if r:
            q = p.sub(a,b)
            q.p('g4', [0,-r-1,1,-1,r,0,1,1,0,r+1,-1,1,-r,0,-1,-1])
            q.r('w7',0,-1,0,1)
    return [('spirit',5,spirit), ('fx',6,fx)]


def lean_rows(m, cx, top, bottom, drag, scale=1):
    """Move tips without moving their fixed hair ties or belt."""
    out = C.blank()
    a,b,c,d = m.getbbox()
    for y in range(b,d):
        t = min(1,max(0,(y-top)/(bottom-top)))
        strip = m.crop((a,y,c,y+1))
        if scale != 1:
            strip = strip.resize((round((c-a)*scale),1), NN)
        out.paste(strip, (cx+round((a-cx)*scale)-round(drag*t*t),y))
    return out


def key_axis(j, side, turn):
    # Tip = centre of the little gold teeth; grip and star centre are also
    # exported so a different asymmetric implement needn't infer the axis.
    x,y = j['nearHand']
    def point(a,b):
        return C.rot((x+side*a,y+b),(x,y),side*turn)
    tip = point(6,-11)
    return dict(grip=(x,y), gesture=j['farHand'], weaponTip=tip,
                weaponBow=point(-7,11), weaponAngleDeg=round(degrees(atan2(tip[0]-x,y-tip[1])),3),
                weaponTurnDeg=side*turn)


def neutral():
    _, layers, j = C.frame()
    return layers, j, key_axis(j,1,0)


def pose(action, side, i, blend=1.0, spirit=None, run_weight=None):
    """Build a live stack. Blend is used only for planted start/stop keys."""
    i %= 8
    def sample(table, idx):
        if run_weight is None:
            return table[action][idx]
        return tuple(round(a+(b-a)*run_weight) for a,b in zip(table['walk'][idx],table['run'][idx]))
    shift, bob, lag, hem = sample(BODY,i%4)
    rx,ry,angle,lx,ly = sample(HANDS,i)
    def weight(extent, rest=0):
        return round(rest + (extent-rest)*blend)
    shift,bob,lag,hem,angle = map(weight,(shift,bob,lag,hem,angle))
    j = {'root': (0,179.5),'head': (shift,98+bob), 'neck': (shift//2,139+bob),
         'pelvis': (0,153+bob), 'nearHand': (weight(rx,-12*side),weight(ry,157)+bob),
         'farHand': (weight(lx,13*side),weight(ly,156)+bob)}
    # Keep physical right arm under nearHand for the wardrobe API. Left look
    # draws this arm at the rear, even though the naming comes from idle.
    j['nearShoulder'] = (shift//2-weight(4,6*side),144+bob)
    j['farShoulder'] = (shift//2+weight(4,6*side),143+bob)
    j['nearElbow'] = (weight(min(-7,rx-1),-11*side),150+bob-int(action=='run'))
    j['farElbow'] = (weight(round(lx*.78),11*side),149+bob)
    for z,k in enumerate(('near','far')):
        x,h,bend,lift = sample(LEGS,(i+4*z)%8)
        x = weight(x, (-5 if z == 0 else 7)*side)
        y = GROUND[z]-weight(h)-(2 if z==0 and 0<blend<1 else 0)
        j[k+'Hip'] = (-2 if z == 0 else 2,155+bob)
        j[k+'Knee'] = (weight(bend,-4 if z == 0 else 4),165-z+min(1,bob)-weight(lift))
        j[k+'Ankle'] = (x-2,y-6)
        j[k+'Sole'] = (x,y)
    layers = []
    def put(name, group, loc=(0,0), facing=side):
        m = C.blank()
        layers.append((name,group,m))
        return C.Pen(m,loc[0]*side,loc[1],facing)
    def replace(m):
        layers[-1] = (*layers[-1][:2], m)

    # Use the model's absolute head grid before shrinking. Keep the same light
    # source on both sides, with the barrette at a different depth on the left.
    view = ('front' if side < 0 else 'idle') if blend < .52 else 'side'
    hx,hy = j['head']
    centre = 128+hx*side
    def size_head(m):
        tile = m.crop((centre-40,hy,centre+40,hy+64)).resize((70,56),NN)
        out = C.blank()
        out.paste(tile,(centre-35,hy))
        return out
    p = put('locks',0,j['head'])
    if view == 'side':
        # Second, darker curl behind the near ribbon.
        C.bunch(p.sub(-16,23,-1))
    C.locks(p,view)
    replace(lean_rows(size_head(p.im),centre,hy+20,hy+49,lag*side))
    for k in ('far','near'):
        p = put(k+'Boot',3)
        C.boot(p,j,k,'side')
        ax,ay = j[k+'Ankle']
        replace(lean_rows(p.im,128+side*ax,ay,ay+1,0,.81))
    def free_arm():
        C.sleeve(put('farSleeve',2),j,'far')
        C.resting_hand(put('rest',2,j['farHand']))
    def grip_arm():
        C.sleeve(put('nearSleeve',2),j,'near')
        p = put('focus',4,j['nearHand'])
        C.key(p)
        replace(p.im.rotate(-angle*side,NN,center=p.xy(0,0)))
        C.palm(put('palm',2,j['nearHand']))
    arm_front = side==1 or blend < .67
    (free_arm if arm_front else grip_arm)()
    p = put('hem',3,j['pelvis'])
    C.skirt(p,view)
    replace(lean_rows(p.im,128,151+bob,166+bob,hem*side,.75))
    p = put('dress',2,j['neck'])
    C.dress(p,view)
    cx,cy = p.xy(0,0)
    replace(p.im.transform((256,192),Image.Transform.AFFINE,(1.25,0,-cx*.25,0,1/1.16,cy-cy/1.16),NN))
    (grip_arm if arm_front else free_arm)()
    p = put('crown',0,j['head'])
    f = put('face',1,j['head'])
    C.dome(p,view)
    C.cheeks(p,view)
    C.fringe(p,view)
    C.expression(f,view)
    C.shine(C.Pen(p.im,centre-128,hy))
    for x,y,s in C.tails(p,view):
        C.bow(p.sub(x,y,s))
    t = p.sub(-13 if side==1 else -11,14 if side==1 else 13)
    C.star(t)
    t.l('g5','-2 6 4 3',2)
    t.l('g1','-2 7 4 4')
    for n in (-2,-1):
        layers[n] = (*layers[n][:2], size_head(layers[n][2]))
    j = {k:(128+x*side,y) for k,(x,y) in j.items()}
    if run_weight is not None:
        spirit = tuple(round(a+(b-a)*run_weight) for a,b in zip(companion('walk',i,side),companion('run',i,side)))
    j['spirit'] = spirit or companion(action,i,side)
    layers.extend(rabbit(j['spirit'],side,i))
    return layers, j, key_axis(j,side,angle)


def composite(data):
    return C.union(m for _,_,m in data[0])


if __name__ == '__main__':
    sheet = Image.new('RGBA',(8*136,4*106),'#364262')
    for row,(a,d) in enumerate([('walk',1),('run',1),('walk',-1),('run',-1)]):
        for i in range(8):
            layers, j, meta = data = pose(a,d,i)
            x,y = 136*i,106*row
            ImageDraw.Draw(sheet).line((x,y+97,x+135,y+97),'#536781')
            sheet.alpha_composite(composite(data).crop((60,83,196,189)),(x,y))
    C.scaled(sheet,2).save(OUT.parents[3]/'tmp/p4-j38/probe/stride.png')
