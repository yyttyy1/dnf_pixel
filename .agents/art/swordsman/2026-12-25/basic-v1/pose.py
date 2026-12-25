"""Authoring controls: X forward, Y anatomical right, Z up. Times in ms."""
from math import sin,cos,radians,sqrt,dist
import json,csv,sys
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
# ms, hipX, height, hip yaw, chest yaw, lean, grip forward/right/height (relative to chest), blade yaw/elevation, rear heel lift
KEYS=[(0,-3,30,12,42,0, 9,16,4,126,15,0),
      (135,-5,29,21,56,-2, 6,17,7,142,19,0),
      (200,-2,28,0,39,3, 13,15,1,108,12,1),
      (224,1,27,-7,21,7, 19,10,-5,63,5,2),
      (249,4,26,-13,1,10, 23,0,-9,6,-3,4),
      (279,6,25,-21,-32,11, 16,-13,-12,-56,-7,5),
      (325,7,25,-27,-54,10, 6,-17,-14,-141,-12,5),
      (360,7,25,-26,-57,9, 3,-17,-13,-159,-14,5),
      (425,5,27,-16,-45,6, 8,-15,-11,-134,-12,3),
      (520,0,31,0,-8,1, 15,-4,-12,-22,-21,0)]
SAMPLES=[('A',135),('A1',200),('B',249),('B1',279),('C',360)]
def plus(a,b):return tuple(i+j for i,j in zip(a,b))
def mul(a,k):return tuple(i*k for i in a)
def sub(a,b):return plus(a,mul(b,-1))
def dot(a,b):return sum(i*j for i,j in zip(a,b))
def unit(v):return mul(v,1/sqrt(dot(v,v)))
def side(deg):return (-sin(radians(deg)),cos(radians(deg)),0)
def axis(deg,el):
 a=radians(deg);b=radians(el);return (cos(a)*cos(b),sin(a)*cos(b),sin(b))
def ik(a,b,pole,L,M):
 v=unit(sub(b,a));d=dist(a,b);t=(d*d+L*L-M*M)/(2*d)
 if t>L:raise ValueError((a,b,d,L+M))
 k=unit(sub(pole,mul(v,dot(pole,v))))
 return plus(plus(a,mul(v,t)),mul(k,sqrt(L*L-t*t)))
def at(ms):
 for one,two in zip(KEYS,KEYS[1:]):
  if ms<=two[0]:
   f=(ms-one[0])/(two[0]-one[0]);return [u+(v-u)*f for u,v in zip(one,two)]
def pose(ms):
 _,x,z,hy,cy,lean,gx,gy,gz,angle,elev,lift=at(ms)
 p=(x,0,z);c=plus(p,(lean,0,sqrt(22**2-lean**2)));g=plus(c,(gx,gy,gz));v=axis(angle,elev)
 j={'pelvis':p,'chest':c,'neck':plus(c,(1,0,6)),'head':plus(c,(lean*.28+1,0,31)),'grip':g}
 for key,d in [('guard',9),('tip',70),('pommel',-10)]:j[key]=plus(g,mul(v,d))
 for s,h,foot in [(1,'.R',-16),(-1,'.L',21)]:
  sh=j['shoulder'+h]=plus(c,mul(side(cy),s*10));w=j['wrist'+h]=plus(g,mul(v,s*4))
  j['elbow'+h]=ik(sh,w,(-.65,1.25*s,-1),16,16)
  hip=j['hip'+h]=plus(p,mul(side(hy),s*6));dz=lift if s==1 else 0
  a=j['ankle'+h]=(foot+dz*.45,8*s,6+dz);j['toe'+h]=(foot+9,8*s,2)
  j['knee'+h]=ik(hip,a,(1,.38*s,.05),18,17)
 return j
if __name__=='__main__':
 frames=[(ms,pose(ms)) for ms in sorted(set(range(0,521,8))|{k[0] for k in KEYS})]
 with (OUT/'samples.csv').open('w',newline='') as out:
  w=csv.writer(out);w.writerow(['ms']+[k+'.'+a for k in frames[0][1] for a in 'xyz'])
  for ms,j in frames:w.writerow([ms]+[round(t,4) for v in j.values() for t in v])
 print(len(frames),'samples');print([(s,pose(ms)['tip']) for s,ms in SAMPLES])
 if (OUT/'to_glb.py').exists():
  import to_glb
  to_glb.export(OUT/'swing.glb',frames)

