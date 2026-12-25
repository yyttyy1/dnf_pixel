from pose import *
from math import *
from pathlib import Path
src=Path('pose.py').read_text(encoding='utf8').replace('        arm=unit','        if s<0:turn+=radians(Pole)\n        arm=unit').replace('        hand=basis(axis,Z)','        if s<0:spin+=radians(Angle)\n        hand=basis(axis,Z)')
exec(compile(src,'pose.py','exec'))
for t in [0,40,80,110,145,176,190,200]:
 vals=[]
 for Angle in range(-120,120,5):
  for Pole in range(-100,110,5):
   p=pose(t)
   pm,g=p['pommel'],p['guard'];w,e,sh=[p[k][-1] for k in ['wrist','elbow','shoulder']]
   f=mix(e,w,.92);m=mix(e,w,.59)
   q=segment_distance(f,m,pm,g)-4.1
   k=segment_distance(m,e,pm,g)-4.8
   b=segment_distance(w,e,pm,pm)-4.8
   c=segment_distance(e,w,p['pelvis'],p['chest'])-10.5
   l=segment_distance(e,w,p['elbow'][1],p['wrist'][1])-6
   h=e[2]-sh[2]
   g0=add(g,mul(p['blade_width'],-7));g1=add(g,mul(p['blade_width'],7))
   a=segment_distance(e,w,g0,g1)-5
   r=segment_distance(e,w,p['palm'][1],p['palm'][1])-6.5
   if -18<h<1 and c>0 and a>0 and l>0:
    vals.append((round(min(q,b,k),2),abs(Angle)+abs(Pole),Angle,Pole,round(h,1),round(l,1),round(a,1),round(r,1),round(c,1)))
 print(t,max(vals,default=None), min((i for i in vals if i[0]>-.14 and i[7]>0),key=lambda x:x[1],default=None),min((i for i in vals if i[0]>-.14),key=lambda x:x[1],default=None))
