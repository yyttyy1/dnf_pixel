"""Break blocking in motion space (+X ahead, +Y right, +Z up). 1 frame = 1 ms."""
from pathlib import Path
from math import radians, sin, cos, sqrt, dist, degrees, acos
import sys
sys.dont_write_bytecode=True

BASE=Path(__file__).resolve().parent
REF=BASE.parent/'horizontal-draw-v2'
sys.path.insert(0,str(REF/'action/v04'))
import pose as v04
from pose import add, sub, mul, dot, unit, ik, forward, side, project, Z

# Controls are in character space. The root stays fixed throughout. Right hand
# below the guard, left at the pommel. Angles specify the cut plane & pitch.
# ms  COG-x z   hips chest lean    grip wrt chest xyz    yaw pitch  heel head
KEYS=[
 (  0,   0,34,    9,  11,  3,      19,  5,-13,          12, -16,    0,  0),
 ( 65,  -2,31,   13,  16,  4,      19,  8,-13,          16, -10,    0,  1),
 (137,  -4,30,   19,  25,  1,      22, 10, -5,          10,  52,    0,  3),
 (215,  -5,31,   20,  23, -3,      26,  9,  1,           4,  84,    0,  5),
 (256,  -5,31,   15,  19, -4,      27,  7,  2,          -1,  90,    0,  4),
 (280,  -3,32,    8,  15, -3,      27,  7,  2,          -2,  90,    2,  3),
 (307,   1,32,    0,   8,  2,      26,  6,  1,          -4,  68,    5,  1),
 (326,   3,31,   -6,  -3,  7,      26,  2, -1,           7,  25,    8, -1),
 (343,   5,29,   -9, -10, 10,      25, -1, -8,          14, -22,   10, -3),
 (369,   6,27,  -10, -15, 11,      23, -3,-11,          12, -25,   11, -4),
 (395,   6,26,   -9, -13, 11,      21, -4,-12,          10, -25,   10, -4),
 (420,   6,26,   -9, -12, 11,      20, -4,-12,          10, -24,    9, -4),
 (477,   5,27,   -5,  -8,  9,      19, -2,-13,           9, -21,    6, -2),
 (550,   2,31,    4,   5,  5,      18,  3,-14,          10, -17,    1,  0),
 (600,   0,34,    9,  11,  3,      19,  5,-13,          12, -16,    0,  0),
]
MARKS={0:'ready',65:'sink',137:'lift',215:'set',256:'load',280:'drive',307:'release',
       326:'cut',343:'contact',369:'press',395:'stop',420:'recover',477:'pull',550:'rise',600:'ready'}
PLAY=[0,30,65,90,115,137,160,185,215,235,256,280,294,307,317,326,334,343,353,
      369,383,395,420,447,477,502,526,550,575,600]
# Import only the shared interpolation and vector math; replace the entire pose
# path in this private process. No existing arm pose or pole is evaluated.
v04.KEYS=KEYS
v04.DURATION_MS=600
SIDES=[('R',1),('L',-1)]

def pose(t):
    x,z,hy,cy,lean,gx,gy,gz,yaw,pitch,heel,head=v04.controls(t)
    pel=(x,0,z); chest=add(pel,(lean,0,sqrt(22**2-lean**2)))
    grip=add(chest,(gx,gy,gz))
    # Carry the width axis continuously past vertical, without an up-vector flip.
    axis=v04.blade_axis(yaw,pitch); width=v04.blade_axis(yaw,pitch+90)
    g=dict(pelvis=pel,chest=chest,hy=hy,cy=cy,head_yaw_delta=head,
           grip=grip,axis=axis,width=width,pitch=pitch, yaw=yaw)
    for k,s in SIDES:
        shoulder=add(chest,mul(side(cy),10*s)); hand=add(grip,mul(axis,4*s))
        # Keep both wrists rigid with respect to Sword_CTRL even at the crest.
        roll=radians(76 if s==1 else 82)
        across=add(mul(width,cos(roll)),mul(side(yaw),sin(roll)*s))
        along=-.60 if s==1 else -1.35
        offset=add(mul(across,sqrt((13.2469 if s==1 else 13.25)-along**2)),mul(axis,along))
        wrist=add(hand,offset)
        weight=v04.ease(t,105,197)*(1-v04.ease(t,321,353)) if s==1 else 0
        elbow_dir=add(mul(side(cy),s),add(mul(forward(cy),-.37),(0,0,-.65-.72*weight)))
        elbow=ik(shoulder,wrist,elbow_dir,18,18)
        hip=add(pel,mul(side(hy),6*s))
        # H4 shoe convention: roll the trailing heel about a fixed ball. Front
        # foot is planted at the v04 post-step anchor for the entire cut.
        ball=(-1 if s==1 else 21,7*s,0)
        angle=radians(heel if s==1 else 0)
        direction=(cos(angle),0,-sin(angle)); up=(sin(angle),0,cos(angle))
        ankle=add(sub(ball,mul(direction,8)),mul(up,5))
        knee_dir=add(forward(hy),add(mul(side(hy),s*.67),(0,0,.05)))
        knee=ik(hip,ankle,knee_dir,18,17)
        g[k]=dict(shoulder=shoulder,hand=hand,wrist=wrist,elbow=elbow,
            elbowPole=add(shoulder,mul(elbow_dir,18)),hip=hip,knee=knee,
            kneePole=add(hip,mul(knee_dir,18)),ankle=ankle,direction=direction,
            foot_up=up,ball=ball,heel=sub(ball,mul(direction,11)),toe=add(ball,mul(up,3)))
    return g

def angle(a,b,c):
    return degrees(acos(min(1,max(-1,dot(unit(sub(b,a)),unit(sub(c,b)))))))

if __name__=='__main__':
    for t in range(601):
        p=pose(t)
        if t not in MARKS:continue
        tip=add(p['grip'],mul(p['axis'],70))
        print(t,'tip',tuple(round(x) for x in tip),'elbow/wrist/knee',
            [[round(angle(*(p[k][n] for n in group.split()))) for group in
            ('shoulder elbow wrist','elbow wrist hand','hip knee ankle')] for k,s in SIDES])
