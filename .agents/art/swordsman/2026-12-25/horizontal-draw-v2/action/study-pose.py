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
    (  0,  0, 30,  52,  51,  0,  -9.3844430595,34.8089500538,-17.2234970876,46.9847432308,-31.0316140826,0,0),
    ( 80, -3, 27,  36,  55,  3,    4, 24, -15,   51, -12,  0,  4),
    (145, -5, 24,  22,  39,  6,   17, 16, -11,   47,   0,  0,  8),
    (176, -4, 23,  10,  36,  7,   18, 16,  -9,   46,   0,  3,  5),
    (200, -1, 23,  -7,  22,  8,   21, 14,  -7,   36,   0,  9,  0),
    (227,  3, 24, -20,   0,  9,   25,  9,  -6,   14,   0, 16, -4),
    (249,  6, 25, -26, -22, 10,   27,  3,  -6,  -15,   0, 21, -6),
    (285,  7, 24, -29, -42, 10,   23, -4,  -9,  -48,   0, 24, -9),
    (340,  6, 24, -25, -43,  8,   20, -5, -15,  -53,   0, 18, -8),
    (420,  2, 27, -12, -24,  5,   20,  0, -16,  -27,   0,  6, -3),
    (490,  0, 29,  -6, -12,  3,   20,  4, -15,   -2,   0,  0,  0),
    (520,  0, 29,  -6, -11,  3,   20,  4, -15,    0,   0,  0,  0),
]
SAMPLE_IDS = [(0,'rest'), (80,'coil'), (145,'set'), (176,'drive'),
              (200,'draw'), (227,'cut'), (249,'hit'), (285,'carry'),
              (340,'brake'), (420,'recover'), (490,'settle'), (520,'stop')]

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

def pose(ms, two_hands=True):
    (x,z,hy,cy,lean,gx,gy,gz,yaw,pitch,heel,head_yaw)=controls(ms)
    pelvis=(x,0.,z); chest=add(pelvis,(lean,0.,sqrt(22**2-lean**2)))
    grip=add(chest,(gx,gy,gz)); elev=horizontal_elevation(yaw)+pitch
    axis=blade_axis(yaw,elev)
    sw=basis(axis,mix(IDLE_WIDTH,Z,ease(ms,0,145)))
    head=add(chest,(0.,0.,30.5))
    j=dict(time_ms=ms, pelvis=pelvis,chest=chest,neck=add(chest,(1,0,6)),head=head,
           grip=grip,guard=add(grip,mul(axis,9)),tip=add(grip,mul(axis,70)),
           pommel=add(grip,mul(axis,-10)), blade_axis=axis,blade_width=sw[1],blade_yaw=yaw,
           blade_elevation=elev, hip_yaw=hy,chest_yaw=cy,head_yaw=head_yaw,
           chest_lean=lean,root_x=x,rear_heel_angle=heel)
    for key in ['shoulder','elbow','wrist','palm','hip','knee','ankle','toe','support','heel',
                'elbow_pole','knee_pole','foot_forward','foot_up']:
        j[key]={}
    for s in (-1,1):
        shoulder=j['shoulder'][s]=add(chest,mul(side(cy),s*10))
        palm=add(grip,mul(axis,4*s))
        offset=tuple(sum(dot(a,(-2,3*s,.5))*b[i] for a,b in zip(REST_BASIS,sw)) for i in range(3))
        if s==-1:
            # The approved rest is single-handed. Reach under the handle, then
            # close the left fingers by 145 ms. Both previews start identically.
            clench=ease(ms,66,145) if two_hands else 0
            free=mix((25.09999294,19.03917946,-19.22251705),(20,6,-18),ease(ms,0,116))
            if not two_hands:
                free=mix(free,add(mul(side(cy),-19),(8,0,-16)),ease(ms,100,240))
            palm=mix(add(chest,free),palm,clench)
            offset=mul(unit(mix(Z,unit(offset),clench)),sqrt(13.25))
        j['palm'][s]=palm
        # Knuckles wrap around the handle as it turns; keep the wrist off its axis.
        wrist=j['wrist'][s]=add(palm,offset)
        elbow_pole=add(add(mul(forward(cy),-.38 if s==1 else .72),
                           mul(side(cy),1.1 if s==1 else -1.)),(0,0,-.72 if s==1 else -.88))
        if not two_hands and s==-1:
            elbow_pole=add(add(mul(forward(cy),-.5),mul(side(cy),-.8)),(0.,0.,-1.2))
        elbow_pole=mix(add(mul(E,-.85*s),mul(Z,-.46)),elbow_pole,ease(ms,0,145))
        j['elbow_pole'][s]=add(shoulder,mul(elbow_pole,18))
        j['elbow'][s]=ik(shoulder,wrist,elbow_pole,18,18)
        hip=j['hip'][s]=add(pelvis,mul(side(hy),6*s))
        # Set the forward shoe first; the rear shoe then steps out before the drive.
        step=ease(ms,84,160) if s==1 else ease(ms,0,80)
        start=add(mul(E,-9.5 if s==1 else 11.3),mul(D,5.5*s))
        direction=unit(add(mul(D,.88),mul(E,.21 if s==1 else .69)))
        contact=mix(add(start,mul(direction,8)),((-13 if s==1 else 16)+8,9*s,0.),step)
        support=j['support'][s]=add(contact,(0,0,12*step*(1-step)))
        fwd=unit(mix(direction,(1,0,0),step))
        a=radians(heel if s==1 else 0)
        j['foot_forward'][s]=add(mul(fwd,cos(a)),mul(Z,-sin(a)))
        j['foot_up'][s]=add(mul(fwd,sin(a)),mul(Z,cos(a)))
        def shoe(dx,dz): return add(support,add(mul(fwd,dx*cos(a)+dz*sin(a)),mul(Z,dz*cos(a)-dx*sin(a))))
        ankle=j['ankle'][s]=shoe(-8,5); j['toe'][s]=shoe(0,3); j['heel'][s]=shoe(-11,0)
        # Open the trailing knee as the heel rolls, keeping it above the ankle.
        spread=.48 + (.065*heel if s==1 else 0.)
        knee_pole=add(add(forward(hy),mul(side(hy),spread*s)),(0,0,.05))
        knee_pole=mix(add(D,mul(E,-.09*s)),knee_pole,ease(ms,0,145))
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
