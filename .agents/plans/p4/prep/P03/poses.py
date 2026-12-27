"""P03: pose the project's original pencil strokes on the same 64 px grid."""
from pathlib import Path
from runpy import run_path
from types import FunctionType

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[1] / 'familiar'
ART = run_path(str(BASE / 'paint.py'))
Brush, INK = ART['Brush'], ART['INK']


class Strokes:
    """Record the local lines of each original part, *before* outline and shading accents."""
    def __init__(self):
        self.image = []

    def shift(self, x, y): self.image.append([])
    def p(self, color, *xy): self.image[-1].append(('p', color, xy))
    def l(self, color, *xy): self.image[-1].append(('l', color, xy))
    def r(self, color, *xy): self.image[-1].append(('r', color, xy))
    def bell(self, x, y): pass  # redrawn from original Brush at its new knot
    def finish(self): pass
    def glint(self, *args): pass


def parts(name, frame, counts):
    painter = ART[name]
    capture = FunctionType(painter.__code__, {**painter.__globals__, 'Brush': Strokes})
    lines = capture(frame, False)
    assert tuple(map(len, lines)) == counts, f'Check source joints: {name}'
    return lines


FOX = parts('ember', 0, (6, 2, 6, 7, 3, 23))
OWL = parts('mist', 3, (7, 12, 7, 3, 20))  # spread pose, zero flap
ARM = parts('stone', 0, (6, 4, 9, 9, 3, 33, 9, 14))


def paint(b, strokes, x=0, y=0, pose=None):
    b.shift(x, y)
    for pen, color, xy in strokes:
        if pose:
            xy = [n for u, v in zip(xy[::2], xy[1::2]) for n in pose(u, v)]
        getattr(b, pen)(color, *xy)


def unit(t): return max(0, min(t, 1))


def leg(b, strokes, hip, foot, bend, root=0, boot=51):
    """Pin the paw, bend the joint in between; never rotate the toe pixels."""
    def joint(u, v):
        t = unit((v - 44) / (boot - 44))
        x = hip[0] + t * (foot[0] - hip[0]) + bend * 4 * t * (1 - t)
        y = hip[1] + t * (foot[1] - hip[1])
        return u + round(x), v + round(y)
    paint(b, strokes, root, pose=joint)


def feet(clip, f, steps, phases, rally, recover):
    # Near rear, near fore, far rear, far fore. Feet in stance recede
    # exactly one travel interval between keys; free paws pass in an arc.
    if clip == 'follow':
        return [steps[(f+i) % 8] for i in phases]
    return (rally if clip == 'rally' else recover)[f]


STILL = (0, 0)
REST = (STILL,) * 4


def ember(clip, f):
    b = Brush()
    tail, far, back, near, collar, face = FOX
    # pelvis xy, snout xy relative to pelvis, ear sweep, tail lead/drop, bell swing
    x,y,h,k,ear,lead,drop,swing = {
        'follow': [(0,0,2,0,3,-1,2,-1), (0,1,2,0,2,-2,1,0), (0,0,2,1,2,-1,-1,1),
                   (0,-1,3,1,4,0,0,0), (0,0,3,0,4,0,3,-1), (0,1,2,0,3,-1,5,-2),
                   (0,0,2,1,3,0,6,-2), (0,-1,2,1,4,0,4,-1)],
        'rally': [(0,0,-1,-1,0,1,0,1), (-1,1,-1,-2,0,3,-1,2), (-2,2,0,-1,2,5,-2,2),
                  (-3,2,0,1,4,6,-2,1), (-2,1,0,1,3,5,0,-1), (-1,0,1,0,1,3,2,-2),
                  (0,-1,0,0,0,2,2,-1), (0,0,0,0,0,1,1,0)],
        'recover': [(1,1,1,1,2,-1,0,-1), (1,1,1,2,3,-2,2,1), (0,2,1,1,3,-2,4,2),
                    (0,1,0,1,2,0,5,2), (-1,0,0,0,1,2,3,1), (0,-1,0,0,0,2,0,0),
                    (0,0,0,-1,0,1,-2,-1), (0,0,0,0,1,0,-1,-1)],
    }[clip][f]

    rear, fore, rear2, fore2 = feet(clip, f,
        [(6,0),(2,0),(-2,0),(-6,0),(-7,-2),(-3,-4),(3,-5),(7,-3)], (4,0,0,4),
        [REST, (STILL,(-1,-2),STILL,STILL), (STILL,(-3,-5),STILL,(-1,-1)),
         (STILL,(-4,-4),STILL,(-2,0)), (STILL,(-3,-2),STILL,(-2,0)),
         (STILL,(0,-1),STILL,(-1,-1)), REST, REST],
        [((1,0),(1,0),(1,0),(1,0)), ((0,-2),(1,0),(1,0),(1,0)),
         ((-1,-2),(1,0),(0,-1),(1,0)), (STILL,(1,0),STILL,(0,-1)),
         (STILL,(2,-2),STILL,STILL), (STILL,(1,-1),STILL,STILL), REST, REST])

    def flick(u,v):
        t = unit((43-v)/24)
        return u+round(lead*t), v+round(drop*t)

    paint(b, tail, x,y,flick)
    leg(b, far[:1], (x,y), rear2, 1)
    leg(b, far[1:], (x,y), fore2, -1)
    paint(b, back, x,y)
    leg(b, near[:2]+near[6:], (x,y), rear, 2 if rear[1] else 0, boot=50)
    leg(b, near[2:6], (x,y), fore, -2 if fore[1] else 0, boot=50)
    # The idle cheek hides the top stitch; keep the exposed stitch on the visible ramp.
    paint(b, collar[:2], x,y)
    b.l('#ff8033',*collar[2][2])
    b.bell(40+x+swing,41+y+int(k>0))

    def listen(u,v): return u-round(ear*unit((24-v)/10)), v
    paint(b, face[:3], x+h,y+k,listen)
    paint(b, face[3:6], x+h,y+k)
    paint(b, face[6:11], x+h,y+k,listen)
    paint(b, face[11:17], x+h,y+k)
    if clip=='recover' and f in (2,3):
        b.l(INK,38,31,40,32,43,31)
    else:
        paint(b, face[17:22], x+h,y+k)
    paint(b, face[22:], x+h,y+k)
    b.finish()
    u,v = flick(6,25)
    b.glint(u+x, v+y, ART['GOLD'], 2)
    return b.image


def mist(clip, f):
    b = Brush()
    far, torso, near, scarf, face = OWL
    # pelvis xy, face lead, near/far wrist stroke, primary lag, spread %, tail tilt, bell
    x,y,h,a,c,lag,fan,t,swing = {
        'follow': [(0,0,2,-10,-8,1,94,-2,-2), (0,2,2,-14,-12,-1,86,-3,-1),
                   (0,3,3,-7,-3,-4,94,-4,0), (0,2,3,5,9,-4,100,-4,1),
                   (0,0,3,15,16,-2,100,-2,1), (0,-2,2,19,16,1,91,1,0),
                   (0,-3,2,10,6,4,80,2,-1), (0,-2,2,-2,-4,3,84,1,-2)],
        'rally': [(0,-1,-1,-9,-7,1,96,1,-1), (-1,-2,-1,-5,-10,-2,93,2,0),
                  (-2,-3,-1,3,-9,-3,88,3,2), (-2,-2,-1,14,-3,-3,74,3,2),
                  (-1,0,-1,19,5,1,67,1,1), (0,2,0,12,7,3,74,0,-1),
                  (0,1,1,1,-1,3,88,-1,-2), (0,0,0,-7,-7,1,96,0,-1)],
        'recover': [(0,1,1,6,5,0,96,0,1), (0,2,1,10,8,-1,89,-1,2),
                    (0,2,0,13,11,0,80,-2,2), (0,1,0,10,7,2,75,-1,1),
                    (-1,0,0,4,1,3,79,1,0), (-1,-1,0,-4,-6,3,85,2,-1),
                    (0,-1,0,-10,-10,2,92,1,-2), (0,0,0,-10,-9,0,98,0,-1)],
    }[clip][f]

    def wing(strokes, hinge, stroke):
        def feather(u,v):
            reach = abs(u)
            length = (1-abs(stroke)/54)*fan/100
            return (round(u*length), v+round(reach*stroke/18+lag*unit((reach-10)/9)))
        paint(b, strokes, hinge+x, 33+y, feather)

    wing(far, 42, c)
    def stream(u,v):
        weight = unit((30-u)/13)
        return u-round(max(0,h)*weight), v+round(t*weight)
    paint(b, torso[:3], x,y,stream)
    paint(b, torso[3:8], x,y)
    paint(b, torso[8:], x-int(h>1), y-int(h>1))
    wing(near, 23, a)
    paint(b, scarf, x,y,stream)
    b.bell(37+x+swing,38+y)
    hy = y-round(y/3)
    paint(b, face[:9], x+h,hy)
    if clip=='recover' and f in (2,3):
        for u,w in ((28,6),(40,4)):
            b.l('#273062',u,26,u+2,27,u+w,26)
    else:
        paint(b, face[9:17], x+h,hy)
    paint(b, face[17:], x+h,hy)
    b.finish()
    u,v = stream(25,50)
    b.glint(u+x, v+y, '#9de9ff', 2)
    return b.image


def stone(clip, f):
    b = Brush()
    belly, far, hind, front, scarf, shell, face, helm = ARM
    # pelvis xy, muzzle xy, shell tilt at front, copper tail, bell swing
    x,y,h,k,tilt,tip,swing = {
        'follow': [(0,0,1,1,1,-1,0), (0,1,1,1,1,-3,1), (0,0,2,1,0,-4,1),
                   (0,-1,2,1,-1,-2,0), (0,0,2,0,-1,1,-1), (0,1,1,0,-1,3,-2),
                   (0,0,1,0,0,3,-2), (0,-1,1,1,1,1,-1)],
        'rally': [(0,0,-1,-1,0,0,1), (-1,0,-1,-2,-1,2,1), (-2,0,-2,-2,-1,3,2),
                  (-2,1,-2,0,-1,2,2), (-1,2,-2,1,0,-1,1), (-1,1,-1,1,1,-3,0),
                  (0,0,0,0,1,-2,-1), (0,0,0,0,0,0,-1)],
        'recover': [(1,0,0,1,1,1,0), (1,1,-1,1,1,0,1), (0,2,-1,2,1,-2,2),
                    (0,2,-1,2,0,-4,1), (-1,1,-1,1,-1,-3,0), (0,0,0,1,-1,0,-1),
                    (0,-1,0,0,0,2,-1), (0,0,0,0,0,1,0)],
    }[clip][f]
    rear, fore, rear2, fore2 = feet(clip, f,
        [(6,0),(3,0),(0,0),(-3,0),(-6,0),(-5,-2),(0,-4),(5,-3)], (3,0,7,4),
        [REST, (STILL,(-1,-2),STILL,STILL), (STILL,(-3,-4),STILL,STILL),
         (STILL,(-4,-3),STILL,(-2,-1)), (STILL,(-3,-1),STILL,(-2,0)),
         (STILL,(-2,-2),STILL,(-2,0)), (STILL,(0,-1),STILL,(0,-1)), REST],
        [((1,0),(1,0),(1,0),(1,0)), ((0,-1),(1,0),(1,0),(1,0)),
         (STILL,(1,0),(0,-1),(1,0)), (STILL,(1,0),STILL,STILL),
         (STILL,(0,-2),STILL,STILL), REST, REST, REST])

    def tail(u,v): return u,v+round(tip*unit((20-u)/12))
    paint(b, belly[:4], x,y,tail)
    paint(b, belly[4:], x,y)
    leg(b, far[:2], (x,y), rear2, 1)
    leg(b, far[2:], (x,y), fore2, -1)
    leg(b, hind, (x,y), rear, int(rear[1]<0), 18, 49)
    leg(b, front, (x,y), fore, -int(fore[1]<0), 34, 49)
    paint(b, scarf, x,y)
    b.bell(41+x+swing,46+y)

    def roll(u,v): return u, v+round(tilt*(u-25)/16)
    paint(b, shell, x,y,roll)
    paint(b, face, x+h, y+k)
    paint(b, helm, x+h, y+k)
    b.finish()
    return b.image


PETS = {'ember': ember, 'mist': mist, 'stone': stone}
