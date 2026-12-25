from pose import *
from math import *
def turn(v,axis,angle):
 r=radians(angle);return add(add(mul(v,cos(r)),mul(cross(axis,v),sin(r))),mul(axis,dot(axis,v)*(1-cos(r))))
def stats(q,s,a):
 sh,w=q['shoulder'][s],q['wrist'][s]
 axis=unit(sub(w,sh))
 e=add(sh,turn(sub(q['elbow'][s],sh),axis,a))
 pom,guard=q['pommel'],q['guard']
 cuff=mix(e,w,.81 if s==1 else .92)
 mid=mix(e,w,.59)
 return (segment_distance(cuff,mid,pom,guard),segment_distance(e,w,pom,pom),e[2]-sh[2],segment_distance(e,w,q['pelvis'],q['chest']),segment_distance(mix(e,w,.9),e,pom,guard))
for s in (1,-1):
 print('R' if s==1 else 'L')
 for t in range(0,521,20):
  p=pose(t)
  values=[(a, *stats(p,s,a)) for a in range(-180,181,5)]
  valid=[(a,round(d,1)) for a,d,r,h,c,f in values if d>4.8 and r>4.7 and -16<h< -1.5 and c>11.2 and f>3.6]
  print(t,' '.join(f'{x:.1f}' for x in stats(p,s,0)),min(valid,key=lambda k:abs(k[0]),default=None),max(valid,key=lambda k:k[1],default=None))
