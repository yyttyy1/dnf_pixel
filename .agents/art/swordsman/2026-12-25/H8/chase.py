"""H8 A: an independent 380 ms diagonal countercut on the shared v04 convention.

The input at t=0 is the actual X pose 51 ms beyond its contact.  Only animate
the body around ROOT; all travel belongs to BattleSimulation.AdvancePlayer.
"""
from pathlib import Path
import sys
from math import radians, degrees, sin, cos, sqrt, dist
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
BASE=OUT.parent/'horizontal-draw-v2'
SOURCE=BASE/'action'/'v04'
sys.path.insert(0,str(SOURCE))
import pose as basic
from pose import (add,sub,mul,dot,cross,unit,forward,side,ease,ik,blade_axis,
                  basis,horizontal_elevation,REST_BASIS,Z,project)

START=300
IMPACT=128.5
END=380
# time, pelvis x,z, hips, shoulders, spine lean, hands (dx,dy,dz relative to chest),
# blade yaw, pitch wrt projected level, heel roll, head, R/L elbow swivel, knee yaw, lift R/L
KEYS=[
 (0,*basic.controls(START),56-30*ease(START,275,385),0,basic.controls(START)[2],0,0),
 (  32, 3,34, 38, 48, 7, 12, 18,-10, 56, -8, 11,11, 40, 0, 29,0,0),
 (  62, 4,31, 34, 53, 9,  9, 20,-11, 80,-19, 17, 8, 34, 0, 19,0,1),
 (  78, 4,30, 26, 49,10, 11, 19,-11, 78,-21, 20, 6, 32, 0, 13,0,2),
 (  90, 5,30, 17, 41,11, 14, 18,-12, 69,-20, 19, 4, 35, 0,  9,1,1),
 ( 110, 6,30,  5, 25,11, 19, 13,-13, 37,-13, 16, 2, 45, 0,  6,1,0),
 (128.5,6,29, -5,  7,11, 23,  5,-14, -2, -3, 12, 0, 51, 0,  2,0,0),
 ( 149, 6,29,-14, -8,10, 22, -2,-15,-19,  6, 10,-2, 40, 0, -3,0,0),
 ( 175, 5,30,-20,-19, 9, 21, -7,-16,-28, 15,  8,-4, 30, 0, -5,0,0),
 ( 200, 4,30,-21,-23, 8, 20,-10,-16,-32, 20,  7,-5, 25, 0, -6,0,0),
 ( 236, 3,31,-19,-22, 7, 20, -9,-16,-30, 18,  4,-4, 26, 0, -5,0,0),
 ( 280, 2,33,-10,-12, 6, 21, -3,-17,-22,  8,  1,-1, 37, 0, -3,0,0),
 ( 340, 1,35,  4,  5, 5, 21,  3,-18, -6, -5,  0, 1, 48, 0,  3,0,0),
 ( 380, 1,35,  8, 10, 5, 20,  5,-18,  6,-11,  0, 2, 50, 0,  7,0,0),
]
# Reuse v04's non-overshooting Hermite interpolation in a private function scope.
from types import FunctionType
scope={'KEYS':KEYS,'DURATION_MS':END}
scope['tangent']=FunctionType(basic.tangent.__code__,scope)
controls=FunctionType(basic.controls.__code__,scope)

TIMES=[0,16,32,48,62,78,86,90,100,110,120,128.5,138,149,161,175,188,200,216,236,256,280,310,340,360,380]
X_TIMES=[235,249,260,270,285]
MARKS={0:'X 300 / link',62:'wind back',90:'strike / rule clamp',128.5:'contact',200:'brake',380:'guard'}

def pose(ms,two=True,swivel_r=None,roll=None,open_knee=0):
    assert two
    (x,z,hy,cy,lean,gx,gy,gz,yaw,pitch,heel,head,r,l,ky,lift_r,lift_l)=controls(ms)
    pelvis=(x,0.,z); chest=add(pelvis,(lean,0.,sqrt(22**2-lean**2)))
    grip=add(chest,(gx,gy,gz)); axis=blade_axis(yaw,horizontal_elevation(yaw)+pitch)
    if swivel_r is not None:r=swivel_r
    if roll is None:roll=-34*(ease(ms,65,158)-ease(ms,212,345))
    open_knee+=.57*ease(ms,95,230)
    width=add(mul(basis(axis,Z)[2],cos(radians(roll))),mul(basis(axis,Z)[1],-sin(radians(roll))))
    p=dict(pelvis=pelvis,chest=chest,grip=grip,blade_yaw=yaw,blade_axis=axis,
           blade_width=width,hip_yaw=hy,chest_yaw=cy,head_yaw=head)
    for k,d in [('tip',70),('guard',9),('pommel',-10)]:p[k]=add(grip,mul(axis,d))
    for key in ('shoulder','palm','wrist','elbow','elbow_pole','hip','knee','knee_pole',
                'support','foot_forward','foot_up','ankle','toe','heel'):p[key]={}
    for s in (1,-1):
        main=s==1
        sh=p['shoulder'][s]=add(chest,mul(side(cy),s*10))
        palm=p['palm'][s]=add(grip,mul(axis,4*s))
        spin=radians((12 if main else 29)+roll)
        hand=basis(axis,add(mul(basis(axis,Z)[1],cos(spin)),mul(basis(axis,Z)[2],sin(spin))))
        off=(0.,1.35,3.38) if main else (0.,-sqrt(13.25),0.)
        offset=tuple(sum(dot(a,off)*b[i] for a,b in zip(REST_BASIS,hand)) for i in range(3))
        wr=p['wrist'][s]=add(palm,offset)
        ep=add(add(mul(forward(cy),-.38 if main else .72),mul(side(cy),1.1 if main else -1)),(0,0,-.72 if main else -.88))
        swivel=radians(r if main else l)
        ep=add(mul(ep,cos(swivel)),mul(cross(unit(sub(wr,sh)),ep),sin(swivel)))
        p['elbow_pole'][s]=add(sh,mul(ep,18));p['elbow'][s]=ik(sh,wr,ep,18,18)
        hip=p['hip'][s]=add(pelvis,mul(side(hy),6*s))
        ball=p['support'][s]=(-1 if main else 21,7*s,lift_r if main else lift_l)
        a=radians(heel if main else 0)
        p['foot_forward'][s]=(cos(a),0,-sin(a));p['foot_up'][s]=(sin(a),0,cos(a))
        def shoe(dx,dz):return add(ball,(dx*cos(a)+dz*sin(a),0,dz*cos(a)-dx*sin(a)))
        ankle=p['ankle'][s]=shoe(-8,5);p['toe'][s]=shoe(0,3);p['heel'][s]=shoe(-11,0)
        spread=.48+(.065*heel if main else 0.)+open_knee
        kp=add(add(forward(ky),mul(side(ky),spread*s)),(0,0,.05))
        p['knee_pole'][s]=add(hip,mul(kp,18));p['knee'][s]=ik(hip,ankle,kp,18,17)
    return p

if __name__=='__main__':
    for t in TIMES:
        q=pose(t);print(t, [round(x,1) for x in q['tip']], [round(dist(q['shoulder'][s],q['wrist'][s]),2) for s in (1,-1)])
