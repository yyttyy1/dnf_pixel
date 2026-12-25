"""Horizontal draw blocking: X forward, Y anatomical right, Z up, 1 unit ~1 px.
The 520 ms pose is a deliberate low stop, never an artificial loop closure.
"""
from math import atan2, cos, degrees, dist, radians, sin, sqrt
from pathlib import Path

OUT = Path(__file__).resolve().parent
HIT_MS, DURATION_MS = 249, 520
CAMERA_K, CAMERA_DOWN = .29, .085
CAMERA_U = sqrt(1.0 - CAMERA_K ** 2)
N = sqrt(1+CAMERA_DOWN**2)
ORIGIN = (128, 179.5)
# t, COG X, Z, hip yaw, chest yaw, lean X, handle from chest XYZ,
# blade yaw, residual pitch after camera compensation, heel rotation, head yaw
KEYS = [
    (  0, -1, 36, -20, -37,  3,   11,-19,  -9, -166,  0,  0, -4),
    ( 80, -2, 35, -26, -48,  4,    9,-20,  -9, -169,  0,  0, -6),
    (145, -2, 34, -29, -55,  5,    9,-21,  -9, -173,  0,  0, -7),
    (176, -1, 34, -14, -51,  5,   11,-20,  -9, -169,  0,  1, -5),
    (190,  0, 34,  -3, -40,  5,   14,-18,  -9, -156,  0,  2, -3),
    (220,  1, 35,  14, -16,  6,   22,-10,  -6,  -64,  0,  5,  0),
    (249,  2, 35,  24,   9,  6,   22,  2,  -6,  -17,  0,  7,  4),
    (270,  3, 35,  29,  22,  6,   20,  8,  -7,    1,  0,  8,  6),
    (285,  3, 35,  32,  29,  6,   18, 11,  -8,   11,  0,  8,  8),
    (315,  3, 35,  35,  41,  5,   15, 15, -10,   30,  0,  7, 11),
    (340,  3, 35,  36,  50,  5,   11, 18, -12,   49,  0,  6, 13),
    (373,  3, 35,  36,  57,  5,    6, 20, -13,   82,  0,  5, 13),
    (420,  3, 35,  34,  58,  4,    1, 20, -14,   97,  0,  4, 12),
    (490,  2, 36,  32,  55,  4,    0, 19, -15,  100,  0,  2, 10),
    (520,  2, 36,  32,  55,  4,    0, 19, -15,  100,  0,  2, 10),
]
SAMPLE_IDS = [(0,'left load'), (80,'coil'), (145,'set'), (176,'drive'),
              (190,'turn'), (220,'draw'), (249,'hit'), (270,'carry'),
              (285,'pass'), (315,'follow through'), (328,'carry grip'), (340,'turn'), (362,'foreshortening'), (373,'brake'), (420,'right hip'),
              (490,'settle'), (520,'stop')]

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,t): return tuple(x*t for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def unit(v): return mul(v, 1 / sqrt(dot(v,v)))
def forward(yaw): return cos(radians(yaw)),sin(radians(yaw)),0.
def side(yaw): return -sin(radians(yaw)),cos(radians(yaw)),0.
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def mix(a,b,u): return add(mul(a,1-u),mul(b,u))
def ease(t,a,b):
    u=min(1,max(0,(t-a)/(b-a)))
    return u*u*(3-2*u)

Z=(0.,0.,1.)
E=(CAMERA_U,-CAMERA_K,0.)
D=(CAMERA_K,CAMERA_U,0.)
A=mul(sub(Z,mul(D,CAMERA_DOWN)),1/N)
IDLE_WIDTH=unit(add(mul(E,34),mul(A,26)))
def basis(axis,width):
    v=unit(cross(axis,width));return axis,cross(v,axis),v
REST_BASIS=basis(unit((1,0,CAMERA_DOWN*CAMERA_K)),Z)
def screen_vector(v):
    x,y,z=v
    return CAMERA_U*x-CAMERA_K*y, (-z+CAMERA_DOWN*(CAMERA_K*x+CAMERA_U*y))/N

def project(v, view='game'):
    x,y,z=v
    if view=='top': return 128+x,96+y,z
    if view=='side': return 128-y,96+83.5*N-z,x
    u,w=screen_vector(v)
    return ORIGIN[0]+u, ORIGIN[1]+w, CAMERA_K*x+CAMERA_U*y+CAMERA_DOWN*z

def horizontal_elevation(yaw):
    x,y,_ = forward(yaw)
    return degrees(atan2(CAMERA_DOWN * (CAMERA_K*x+CAMERA_U*y),1))

def blade_axis(yaw,elev):
    x,y,_ = forward(yaw)
    return x*cos(radians(elev)),y*cos(radians(elev)),sin(radians(elev))

# Time-aware Hermite splines: monotone around knees of the curve, smooth
# nonzero velocity through impact. Extremes and endpoints are stationary.
def tangent(i,j):
    if not 0 < i < len(KEYS)-1: return 0
    prev,cur,nxt=KEYS[i-1:i+2]
    a,b=cur[0]-prev[0],nxt[0]-cur[0]
    m,n=(cur[j]-prev[j])/a,(nxt[j]-cur[j])/b
    return 0 if m*n<=0 else 3*(a+b)/((2*b+a)/m+(b+2*a)/n)

def controls(t):
    if not 0 <= t <= DURATION_MS: raise ValueError(t)
    for i,(a,b) in enumerate(zip(KEYS,KEYS[1:])):
        if t<=b[0]:
            h=b[0]-a[0]; u=(t-a[0])/h
            return tuple(a[j]+u*u*(3-2*u)*(b[j]-a[j]) +
                         h*u*(1-u)*((1-u)*tangent(i,j)-u*tangent(i+1,j))
                         for j in range(1,len(a)))

def ik(a,b,pole,upper,lower):
    d=dist(a,b)
    if not abs(upper-lower) < d < upper+lower: raise ValueError(('reach',d,a,b))
    v=unit(sub(b,a)); u=unit(sub(pole,mul(v,dot(v,pole))))
    t=(d*d + upper*upper - lower*lower)/(2*d)
    return add(add(a,mul(v,t)),mul(u,sqrt(upper*upper-t*t)))

def correct(ms):
    drop=3.6*(1-ease(ms,229,305))
    rt=-1 + 33*ease(ms,190,216) - 36*ease(ms,218,244)+4*ease(ms,268,304)
    lt=-20-6*ease(ms,0,93)+22*ease(ms,180,201)+4*ease(ms,201,215)
    return (drop,rt,lt)

def grip_correct(ms):
    return (0,-2.2*(1-ease(ms,171,195)),-(1.5+6.4*ease(ms,186,212))*(1-ease(ms,222,249)))

def left_drop(ms):return 3.5*(1-ease(ms,199,224))

def pose(ms, two_hands=True):
    (x,z,hy,cy,lean,gx,gy,gz,yaw,pitch,heel,head_yaw)=controls(ms)
    pelvis=(x,0.,z); chest=add(pelvis,(lean,0.,sqrt(22**2-lean**2)))
    grip=add(add(chest,(gx,gy,gz)),grip_correct(ms)); elev=horizontal_elevation(yaw)+pitch
    axis=blade_axis(yaw,elev)
    sw=basis(axis,Z)
    # Turn the blade flat through the cut while its centreline stays level.
    roll=radians(90)
    sw=basis(axis,add(mul(sw[1],cos(roll)),mul(sw[2],sin(roll))))
    head=add(chest,(0.,0.,30.5))
    j=dict(time_ms=ms, pelvis=pelvis,chest=chest,neck=add(chest,(1,0,6)),head=head,
           grip=grip,guard=add(grip,mul(axis,9)),tip=add(grip,mul(axis,70)),
           pommel=add(grip,mul(axis,-10)), blade_axis=axis,blade_width=sw[1],blade_roll=degrees(roll),blade_yaw=yaw,
           blade_elevation=elev, hip_yaw=hy,chest_yaw=cy,head_yaw=head_yaw,
           chest_lean=lean,root_x=x,rear_heel_angle=heel)
    for key in ['shoulder','elbow','wrist','palm','hip','knee','ankle','toe','support','heel',
                'elbow_pole','knee_pole','foot_forward','foot_up']:
        j[key]={}
    drop,rt,lt=correct(ms)
    for s in (-1,1):
        shoulder=j['shoulder'][s]=add(chest,mul(side(cy),s*10))
        depth=drop if s==1 else left_drop(ms)
        if depth:
            shoulder=j['shoulder'][s]=add(chest,add(mul(side(cy),s*sqrt(100-depth**2)),mul(Z,-depth)))
        palm=add(grip,mul(axis,4*s))
        spin=radians(12 if s==1 else 29)
        hand=basis(axis,Z)
        hand=basis(axis,add(mul(hand[1],cos(spin)),mul(hand[2],sin(spin))))
        offset=tuple(sum(dot(a,((0.,1.35,3.38) if s==1 else (0.,-sqrt(13.25),0.)))*b[i] for a,b in zip(REST_BASIS,hand)) for i in range(3))
        if s==-1 and not two_hands:
            palm=add(chest,add(mul(side(cy),-19),(8,0,-16)))
            offset=mul(Z,sqrt(13.25))
        j['palm'][s]=palm
        # Grasp angles are constant in sword space. Elbows orbit around the wrists.
        wrist=j['wrist'][s]=add(palm,offset)
        elbow_pole=add(add(mul(forward(cy),-.38 if s==1 else .72),
                           mul(side(cy),1.1 if s==1 else -1.)),(0,0,-.72 if s==1 else -.88))
        if not two_hands and s==-1:
            elbow_pole=add(add(mul(forward(cy),-.5),mul(side(cy),-.8)),(0.,0.,-1.2))
        turn=radians((83+3*ease(ms,175,202)-30*ease(ms,216,250)-30*ease(ms,275,385)) if s==1 else 50*(1-ease(ms,180,222)))
        turn+=radians(rt if s==1 else lt)
        arm=unit(sub(wrist,shoulder))
        elbow_pole=add(mul(elbow_pole,cos(turn)),mul(cross(arm,elbow_pole),sin(turn)))
        j['elbow_pole'][s]=add(shoulder,mul(elbow_pole,18))
        j['elbow'][s]=ik(shoulder,wrist,elbow_pole,18,18)
        hip=j['hip'][s]=add(pelvis,mul(side(hy),6*s))
        # Contact anchors remain fixed, with the trailing heel rolling over its ball.
        step=ease(ms,115,216)
        support=j['support'][s]=((-9 if s==1 else 8+5*step)+8,7*s,0. if s==1 else 1.5*sin(step*3.14159))
        fwd=(1,0,0)
        a=radians(heel if s==1 else 0)
        j['foot_forward'][s]=add(mul(fwd,cos(a)),mul(Z,-sin(a)))
        j['foot_up'][s]=add(mul(fwd,sin(a)),mul(Z,cos(a)))
        def shoe(dx,dz): return add(support,add(mul(fwd,dx*cos(a)+dz*sin(a)),mul(Z,dz*cos(a)-dx*sin(a))))
        ankle=j['ankle'][s]=shoe(-8,5); j['toe'][s]=shoe(0,3); j['heel'][s]=shoe(-11,0)
        # Open the trailing knee as the heel rolls, keeping it above the ankle.
        spread=.48 + (.065*heel if s==1 else 0.)
        knee_pole=add(add(forward(hy),mul(side(hy),spread*s)),(0,0,.05))
        j['knee_pole'][s]=add(hip,mul(knee_pole,18))
        j['knee'][s]=ik(hip,ankle,knee_pole,18,17)
    j['rear_heel_lift']=j['heel'][1][2]
    return j

def projected_blade_slope(ms):
    sx,sy=screen_vector(pose(ms)['blade_axis']);return abs(sy/sx)

def segment_distance(a,b,c,d):
    u,v,w=sub(b,a),sub(d,c),sub(a,c)
    aa,bb,cc=dot(u,u),dot(u,v),dot(v,v)
    dd,ee=dot(u,w),dot(v,w); den=aa*cc-bb*bb
    s=0 if den<1e-10 else max(0,min(1,(bb*ee-cc*dd)/den))
    t=max(0,min(1,(bb*s+ee)/cc)) if cc>1e-10 else 0
    s=max(0,min(1,(bb*t-dd)/aa)) if aa>1e-10 else 0
    return dist(add(a,mul(u,s)),add(c,mul(v,t)))

def leg_clearance(ms):
    p=pose(ms)
    return min(segment_distance(p['pommel'],p['tip'],p[a][s],p[b][s])
               for a,b in [('hip','knee'),('knee','ankle'),('ankle','toe')] for s in (-1,1))

if __name__=='__main__':
    for t,name in SAMPLE_IDS:
        p=pose(t)
        print(name,t,'grip',tuple(round(q,1) for q in p['grip']),
              'tip',tuple(round(q,1) for q in p['tip']), 'legs',round(leg_clearance(t),2))
