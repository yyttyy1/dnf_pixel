"""召唤师 · 2D 可编辑模型。形状用局部像素坐标；外部 pose.json 设定关节。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
from math import sin,cos,radians,hypot
import json,io,hashlib
OUT=Path(__file__).resolve().parents[1]
ART=OUT.parents[1]
SW=ART/'swordsman/2026-12-25'
TW=ART/'maps/dusk-town-rework-v1/production-a'
W,H=256,192
NN=Image.Resampling.NEAREST
names=['Head','Expression','UpperBody','LowerBody','Weapon','Spirit','FX']
views=['front','idle','side','back']
col={}
for k,row in dict(
 s='642739 b15047 e37c63 f6936c ffbb95 ffcba8 ffe5c5 fff3da',
 a='18243c 214161 246177 27888c 43b4a9 72d9ba acf5cf e2ffe1',
 b='221633 372143 512f64 764387 9d5ba2 c980b1 f3adbc ffd9d2',
 j='17172f 242245 38335e 534979 776595 a197bb cfc3dc f2e7fa',
 t='132239 113e52 165e69 1b8888 29b4a0 60dbb1 bbfada e1ffea',
 r='421834 78203a b42b44 e54243 fc6b49 ff9a62 ffd180 fff0a4',
 g='492136 8d4431 c06a32 e99739 fbc353 ffe68a fff5c4 fffff1',
 w='3d2940 785664 b18681 d6b499 efdbc2 fff1d2 fffbe9 ffffff',
 e='241632 172551 134b68 127d82 24bca1 8af5b2 edffe4 ffffff',
 o='251131 5b1e41 a1393c e6652b ffad23 ffdd60 fff6aa ffffff').items():
 for i,h in enumerate(row.split()):col[k+str(i)]='#'+h

def blank():return Image.new('RGBA',(W,H))
def scaled(im,n):return im.resize((im.width*n,im.height*n),NN)
def union(arr):
 out=blank()
 for m in arr:out.alpha_composite(m)
 return out

def pts(q):
 a=[int(x) for x in q.split()] if isinstance(q,str) else q
 return list(zip(a[::2],a[1::2]))
class Pen:
 def __init__(self,im,x=0,y=0,flip=1):self.im=im;self.d=ImageDraw.Draw(im);self.x=x+128;self.y=y;self.f=flip
 def sub(self,x,y,f=1):return Pen(self.im,self.x-128+self.f*x,self.y+y,self.f*f)
 def xy(self,x,y):return (self.x+x*self.f,self.y+y)
 def p(self,c,q,l=None):self.d.polygon([self.xy(*a) for a in pts(q)],col[c],outline=col.get(l))
 def l(self,c,q,w=1):self.d.line([self.xy(*a) for a in pts(q)],col[c],w,joint='curve')
 def box(self,x,y,u,v):
  a,b=self.xy(x,y);m,n=self.xy(u,v);return (min(a,m),min(n,b),max(a,m),max(n,b))
 def e(self,c,x,y,u,v,l=None):self.d.ellipse(self.box(x,y,u,v),col[c],outline=col.get(l))
 def r(self,c,x,y,u,v):self.d.rectangle(self.box(x,y,u,v),col[c])
 def gem(self,x,y,n,c='g',b='g0'):
  p=self.sub(x,y);p.p(c+'4',[0,-n,n-1,0,0,n,1-n,0],b);p.l(c+'6',[-n+2,0,0,1-n,0,0]);p.l(c+'2',[0,n-1,n-2,0])
 def art(self,x,y,pal,rows):
  for j,row in enumerate(rows.strip().split()):
   for i,t in enumerate(row):
    if t!='.':self.d.point(self.xy(x+i,y+j),col[pal[int(t,16)]])
 def shape(self,colors,*shapes):
  for c,z in zip(colors.split(),shapes):self.p(c,z)

def rot(p,cen,deg):
 if not deg:return p
 a=radians(deg);c,s=cos(a),sin(a);x,y=[k-n for k,n in zip(p,cen)]
 return round(cen[0]+x*c-y*s),round(cen[1]+x*s+y*c)

def hairback(p,A,v):
 side=v=='side';back=v=='back';front=v=='front';h='a' if A else 'b'
 if A:
  q=p.sub(-4 if side else 0,0,-1 if back else 1)
  q.shape('a0 a1 a2 a3 a4',
  '-25 -5 20 -7 22 18 26 32 31 35 34 34 32 40 27 43 22 43 26 47 18 49 12 46 5 51 -7 52 -15 49 -23 53 -30 52 -35 48 -33 48 -29 45 -36 44 -40 40 -41 35 -39 29 -31 19 -30 14 -32 8',
  '-25 -4 19 -5 20 16 25 33 31 37 32 36 30 40 24 42 19 41 23 46 18 47 13 44 4 49 -6 50 -16 47 -24 52 -29 51 -32 49 -26 44 -36 42 -39 38 -39 34 -37 29 -29 18',
  '-24 0 19 -2 20 20 25 34 30 38 27 40 21 39 16 34 19 44 14 40 9 42 -12 46 -15 40 -20 48 -27 50 -30 49 -23 45 -22 39 -28 42 -36 41 -39 37 -38 32 -28 18',
  '-25 -1 -17 14 -21 27 -31 35 -30 39 -25 39 -30 41 -35 40 -38 36 -37 31 -29 20 -27 11',
  '-28 6 -26 15 -28 23 -36 33 -36 38 -38 35 -37 31 -30 21')
  q.p('a5','-30 22 -31 30 -26 31 -30 34 -34 34 -35 31');q.l('a1','-31 36 -25 37 -21 33 -21 28',2)
  q.p('a4','18 17 21 23 24 33 28 37 25 36 21 32');q.l('a5','-35 32 -32 28 -30 28 -31 31 -35 33')
 else:
  q=p.sub(-17 if not front and not back else -7,-21,-1 if back else 1)
  q.e('b2',-12,-12,12,10,'b0');q.e('b3',-10,-11,9,5);q.e('b4',-9,-10,5,1)
  q.p('b5','-8 -5 -4 -9 2 -9 -2 -7 -3 -5 -5 -6');q.l('b2','-2 -11 1 -10 4 -6 5 -3');q.l('b1','-8 -1 -5 3 1 5');q.l('g1','-9 3 5 -3',4);q.l('g4','-9 2 5 -4',2)
  q.shape('r0 r3 r5','-4 2 -14 -2 -24 -1 -20 4 -11 7 -13 9 -18 18 -9 14 0 5','-5 3 -16 -1 -22 0 -20 2 -8 6 -15 15 -9 12 -3 5','-8 3 -17 0 -20 0 -15 2')
 p.e(h+'2',-27,-25,26,19,h+'0')
 if not A:p.p('b1','-26 -5 -27 8 -30 15 -26 16 -28 21 -20 20 -22 24 -12 22 -7 25 12 22 18 23 24 19 29 18 26 12 26 -4','b0')
 if back:
  p.e(h+'3',-26,-24,25,17);p.e(h+'4',-24,-24,21,9)
  if A:
   p.shape('a3 a4 a5','-25 -1 23 -5 24 19 28 30 21 28 25 35 17 31 12 38 5 40 8 31 -7 45 -14 44 -12 37 -22 40 -27 35 -23 28 -29 28 -24 18','-25 0 22 -7 22 15 26 24 18 19 20 29 16 25 10 34 11 23 0 36 -6 37 -1 27 -13 36 -19 36 -13 22 -26 31 -21 20','-21 -7 -10 -18 6 -20 17 -10 11 -14 -1 -12 -11 -6 -16 5 -17 -1 -24 8')
   p.l('a2','-24 20 -12 15 0 16 9 14 23 8',3);p.l('a6','-21 -7 -15 -14 -9 -16',2)
  else:
   p.p('b3','-25 -5 24 -4 23 9 26 16 17 14 20 19 12 16 8 20 1 16 -5 21 -5 14 -18 20 -17 15 -25 16 -23 7');p.p('b4','-25 -3 -14 -10 21 -6 20 5 22 10 17 7 16 12 9 8 -2 13 -12 6 -21 11 -20 4');p.p('b5','-22 -5 -17 -9 -6 -11 -11 -8 -5 -8 -11 -5 -17 -4 -16 -6')

def face(p,f,A,v):
 if v=='back':return
 side=v=='side';front=v=='front'
 q=p.sub(0 if front else (7 if side else 4),0)
 q.e('s3',-22,-15,22,24,'s0');q.e('s4',-19,-14,20,23);q.e('s5',-17,-10,20,21)
 if side:
  q.p('s5','-9 4 18 2 21 11 20 17 15 22 6 24 -4 22 -10 16','s0');q.e('s5',-12,1,19,21);q.l('s4','-8 20 2 23 9 23 14 22')
 if not front:
  t=q.sub(-15 if side else -20,10);t.e('s4',-6,-4,1,4,'s0');t.e('s5',-5,-3,0,2);t.l('s3','-4 0 -2 -2 0 0 -1 2');t.l('s2','-3 0 -2 -1 -1 -1');t.gem(-3,6,3)
 iris='e' if A else 'o'
 for x,k in ([(-8,1),(8,-1)] if front else [(19,1)] if side else [(-3,1),(19,-1)]):
  t=f.sub(x,10,k);far=not front and k<0
  pal=['e0',iris+'1',iris+'2',iris+'3',iris+'4',iris+'5','w7','w6','s3','s4']
  if A and v=='idle' and far:
   t.l('e0','-3 -2 2 0 -3 2',2);t.l('e0','-2 0 2 0',2);t.l('s2','-2 -5 1 -6 3 -5');t.l('s3','-2 5 2 5',2);continue
  if not far:
   t.l('s0','-3 -6 0 -7 3 -6')
   t.art(-6,-4,pal,'''0..00000..
    .00000000.
    ..06116601
    ..71116611
    ..72112221
    ..72333321
    ..71344431
    ...145554.
    ....4554..
    ''');t.l('s3','-6 6 -2 6',2);t.l('s6','-6 5 -5 5')
  else:
   t.l('s0','-2 -6 1 -7 3 -6');t.art(-3,-4,pal,'''..0000.
   .000000
   .06161.
   .73161.
   .73211.
   .73321.
   ..1441.
   ...54..''')
 x=0 if front else 23 if side else 10
 if side:f.l('s1',[x-2,16,x,18,x+2,18],2)
 else:
  f.art(x-4,15,['s0','r1','r4','w7','s2','s6'],'''0......0.
   .000000..
   ..11110..
   ..12220..
   ...220...
   ....5....''')
  if not A:f.l('w7',[x+1,16,x+2,16,x+1,17]);f.l('s3',[x+8,15,x+11,15],2)

def flower(p):
 for x,y in [(0,-4),(-4,-1),(4,-1),(-2,3),(2,3)]:
  p.e('w6',x-3,y-3,x+3,y+3,'g1');p.l('g5',[x-1,y+1,x+1,y+1])
 p.e('r3',-3,-3,3,3,'g0');p.r('g5',-1,-2,0,-1)

def hairfront(p,A,v):
 side=v=='side';front=v=='front';back=v=='back';h='a' if A else 'b'
 if not back:
  p.shape(h+'0 '+h+'2 '+h+'4',
   '-26 5 -28 0 -27 -9 -23 -16 -16 -22 -7 -26 6 -26 15 -23 22 -18 27 -8 28 1 26 9 23 4 18 0 12 -5 4 -3 -7 1 -15 8 -23 6',
   '-25 4 -27 -3 -24 -13 -15 -21 -6 -25 6 -25 14 -22 22 -16 26 -8 27 1 26 5 15 -4 11 -7 -13 1 -19 6',
   '-24 1 -25 -6 -21 -15 -11 -22 -4 -24 6 -24 15 -21 21 -15 25 -7 24 0 12 -10 -7 -4 -15 1')
  if A:
   q=p.sub(0 if front else 5 if side else 3,0)
   q.shape('a0 a2 a4 a5',
    '-21 -4 -10 -14 8 -16 18 -10 21 -3 20 3 13 -1 10 -6 7 1 1 5 -4 5 0 0 -7 4 -12 5 -15 11 -15 16 -19 14 -22 8',
    '-21 -6 -11 -13 8 -16 18 -10 20 1 13 -3 10 -9 6 0 1 3 -1 3 3 -4 -5 2 -13 4 -17 11 -17 13 -20 10',
    '-21 -8 -9 -17 7 -19 17 -13 19 -2 13 -7 10 -12 5 -1 2 1 5 -6 -6 1 -15 2 -19 9 -20 3',
    '-23 -9 -16 -16 -6 -21 4 -22 11 -18 15 -14 9 -16 3 -7 -9 -2 -4 -7 -16 -3 -18 0 -18 -4 -21 -1')
   q.p('a6','-21 -10 -16 -16 -8 -19 0 -20 -5 -17 -10 -16 -14 -12 -16 -13');q.p('a7','-20 -8 -17 -11 -14 -11 -15 -9 -18 -8');q.p('a6','-13 -10 -10 -12 -6 -12 -9 -10');q.l('a5','12 -16 17 -10 18 -6',2)
   if front:
    p.p('a3','19 -9 26 -1 22 13 25 22 20 19 17 9 18 4 15 1 21 4','a0');p.l('a5','22 -2 20 8 21 14',2)
   else:
    p.shape('a0 a2 a4 a5','-23 -4 -12 -2 -14 10 -10 19 -11 25 -16 29 -22 29 -17 25 -16 21 -20 16 -21 8','-21 -2 -13 -3 -15 11 -11 19 -12 25 -16 28 -19 28 -15 24 -15 21 -19 14','-20 0 -15 2 -17 9 -12 19 -13 24 -14 25 -14 20 -19 12','-20 3 -17 4 -18 10 -15 15 -18 13')
  else:
   p.shape('b0 b2 b4 b3',
   '-23 -7 -10 -15 19 -15 25 -6 26 4 18 3 14 -2 14 3 3 4 0 1 -1 4 -10 5 -11 16 -9 22 -15 20 -18 17 -20 8 -22 5',
   '-22 -8 -11 -16 19 -15 24 -5 25 3 18 2 13 -5 13 2 3 3 0 -2 -2 3 -12 4 -13 16 -11 20 -16 17 -19 8',
   '-23 -10 -9 -21 8 -20 20 -14 24 0 19 0 11 -10 12 0 4 1 0 -7 -3 1 -14 2 -15 13 -18 8',
   '-24 -4 -16 -14 -12 -15 -18 -5 -20 4 -17 13 -14 14 -13 18 -19 15 -23 8')
   p.p('b5','-22 -9 -15 -16 -5 -19 4 -19 8 -16 -3 -16 -10 -13 -9 -11 -13 -11 -15 -7 -17 -9');p.p('b5','-9 -8 -6 -12 -3 -12 -5 -8');p.p('b6','-17 -11 -14 -14 -10 -14 -14 -11');p.l('b5','8 -11 11 -9 12 -6',2)
   if front:p.p('b3','15 -4 22 -2 22 9 17 19 12 22 14 11','b0')
 if A:
  z=p.sub(-5,-23);z.p('a4','-2 -1 -7 -8 -12 -8 -16 -4 -16 -8 -10 -12 -5 -11 0 -7 2 -1 5 -6 10 -6 5 -2 4 1','a0');z.l('a6','-13 -9 -9 -10 -6 -9 -4 -7',2)
  q=p.sub(17 if back else -18 if front else -21,-4,-1 if back else 1)
  q.p('g4','-3 0 -12 -7 -13 -12 -7 -11 -2 -5','g0');q.l('g6','-11 -10 -5 -5',2);q.p('t4','2 -1 4 -10 9 -14 9 -8','t0');q.l('t6','4 -6 8 -12');flower(q);q.l('g2','-4 4 -5 12',2);q.gem(-5,14,4)
 else:
  q=p.sub(21 if back else -20,-2,-1 if back else 1)
  q.l('g0','-6 7 7 -7',4);q.l('g4','-6 7 7 -7',2);q.gem(6,-7,4,'r');q.gem(0,0,4);q.l('r1','-5 4 -6 17',3);q.l('r4','-5 5 -6 17');q.r('g5',-7,11,-5,12);q.l('r3','-8 19 -6 13 -4 19',2)

def stand(A,v):
 side=v=='side';back=v=='back';f=v=='front' or back
 R=(1 if A else -2) if v=='idle' else 0
 B={'root':(0,179.5),'pelvis':(R,145),'neck':(R+(1 if not f else 0),122),'head':(R,100)}
 for i,k in enumerate(['near','far']):
  z=1 if i else -1
  x=((6 if A else 9) if f else (3 if side else (6 if A else 9)))*z+R
  t=((8 if A else 13) if f else (6 if side else (10 if A else 13)))*z
  if not f:t-=2
  B[k+'Hip']=(x,145);B[k+'Knee']=(round((t*2+x)/3)+(1 if not f else 0),160-i);B[k+'Ankle']=(t,171-i);B[k+'Sole']=(t+(0 if f else 2),180-i)
  sx=R+z*(4 if side else 11 if f else 10);B[k+'Shoulder']=(sx,129-i)
  B[k+'Elbow']=(sx+z*6,138);B[k+'Hand']=(sx+z*10,148)
 if v=='idle':
  B.update(nearElbow=(-17,140) if A else (-9,142),nearHand=(-28,140) if A else (5,146),farElbow=(21,138) if A else (19,135),farHand=(33,129) if A else (31,122))
 if side:B.update(nearElbow=(7,142),nearHand=(21,145) if A else (11,146),farElbow=(16,136),farHand=(30,128) if A else (35,125))
 if f:B.update(nearHand=(-28,140) if A else (-24,143),farHand=(23,142))
 if back:B={k:(-x,y) for k,(x,y) in B.items()}
 return B

def rod(p,a,b,w,cs):
 for n,c in enumerate(cs.split()):
  d=w-n;p.l(c,[*a,*b],2*d+1)
  for x,y in (a,b):p.e(c,x-d,y-d,x+d,y+d)

def leg(p,B,A,v,k):
 far=k=='far';a,b,t=[B[k+u] for u in ['Hip','Knee','Ankle']]
 rod(p,a,b,5,'j0 j1 j2');rod(p,b,t,4,'j0 j2 j3' if not far else 'j0 j1 j2');
 q=p.sub(*t,-1 if (k=='near')!=(v=='back') and v in ['front','back'] else 1)
 f=v in ('front','back');toe=6 if f else 10
 q.p('j1',[-6,-6,5,-6,5,0,toe,3,toe,7,toe-2,8,-4,8,-6,6],'j0');q.p('j2' if far else 'j3',[-4,-3,4,-2,4,1,toe-1,4,toe-1,5,-3,5]);q.r('j0',-4,7,toe-2,8);q.r('j2',-3,7,toe-3,7)
 q.p('w4' if A else 'r3','-7 -8 5 -8 6 -4 1 -2 -6 -3','j0');q.l('w6' if A else 'r5','-4 -7 3 -7',2)
 if v!='back':q.gem(1 if f else 4,-4,3);q.l('j4' if far else 'j5',[1,3,toe-3,3,toe-2,4]);q.r('g3',-3,6,toe-2,6)

def bottom(q,A,v):
 side=v=='side';f=v=='front';back=v=='back';x=0 if f or back else 5 if not side else 10
 if A:
  q.shape('t0 t2 t4 t3',
   '-12 -5 10 -5 15 2 23 10 21 14 18 14 17 16 6 17 3 19 -9 18 -13 16 -19 16 -25 12 -21 7',
   '-11 -4 10 -4 21 10 20 13 14 13 15 15 3 17 -8 17 -14 14 -20 14 -23 12',
   '-11 -3 10 -2 20 10 11 11 8 14 -8 13 -14 10 -22 11',
   '-10 -2 -5 2 -15 11 -20 11')
  q.l('g3','-21 12 -14 12 -8 15 2 15 9 13 19 12');q.l('g5','-12 13 -7 15 0 15')
  q.p('w4','-12 -4 10 -4 21 8 14 10 7 8 3 12 -4 13 -10 9 -16 10 -21 8','g1')
  q.p('w6','-11 -3 8 -3 16 7 8 5 2 10 -3 11 -8 7 -14 8 -17 7');q.p('w3','-7 -2 -9 9 -13 8');q.p('w3','6 -2 8 7 5 9');q.gem(x,8,3,'t')
 else:
  for sign in ([1,-1] if not side else [1]):
   r=q.sub(0,0,sign);r.p('j1','-2 -3 12 -3 18 6 16 13 5 15 0 12 -2 6','j0');r.p('j3','2 0 11 -2 16 5 16 9 6 11 4 9');r.p('j4','6 2 12 2 14 6 11 8 8 8');r.l('g3','3 12 9 13 15 11',2)
  q.p('r2','-13 -4 10 -3 5 6 -5 8 -12 11 -16 8','r0');q.p('r3','-12 -2 8 -2 -3 5 -13 7');q.gem(-8,5,3)
  if not back:
   q=q.sub(x-3,0);q.p('w5','-3 0 4 0 3 17 -4 14','g1');q.r('r2',-2,2,2,5);q.l('r3','1 6 -1 8 1 10 -2 12',2)

def jacket(q,A,v):
 back=v=='back';side=v=='side';u=0 if back or v=='front' else 5 if not side else 10
 q.p('t1' if A else 'j1','-7 -6 5 -6 6 0 12 5 11 23 -12 23 -13 8 -11 2 -6 1','j0')
 q.p('t3' if A else 'j3','-9 3 7 4 11 10 9 20 -7 21 -11 15');q.p('w5' if A else 'r3','-7 0 10 1 11 9 5 18 -1 19 -7 11')
 q.r('j1',-12,18,12,23);q.r('g4',-10,19,11,19);q.r('g2',-10,22,10,22);q.gem(u,20,4,'r' if A else 'g')
 if not back:
  q.p('s4',[u-6,-5,u+4,-5,u+4,1,u,6,u-6,2],'s1');q.l('g4',[u-6,7,u,12,u+6,8],2);q.gem(u,12,3,'t' if A else 'g')
 if A:
  q.p('t3',[-15,6,-9,-1,-3,-1,u,6,10,-2,15,3,13,9,u,8,-8,11,-16,10],'t0');q.l('t5',[-13,6,-7,2,u,7,10,1],2);q.l('g5',[-14,9,-8,10,u,7,12,7]);q.gem(u,7,4,'r')
 else:
  q.p('r2',[-20,10,-16,3,-10,1,-11,-4,10,-4,13,2,19,8,17,11,u,9,-14,15],'r0');q.p('r3',[-17,9,-13,3,-9,1,-8,-3,8,-3,10,3,16,8,u,6,-12,12]);q.l('r5',[-14,6,-9,3,u,5,9,2],2);q.l('g4',[-18,10,-13,13,u,7,16,10]);q.gem(u,7,4,'g')
  if back:q.p('g4','-5 4 6 4 0 13','g1');q.gem(0,6,3,'r')

def mantle(q,A,v):
 if A:return
 if v=='back':q=q.sub(0,0,-1)
 q.shape('r0 r2 r3 r4',
 '-7 -1 -13 2 -28 9 -39 7 -33 16 -22 18 -41 26 -31 29 -35 35 -21 33 -6 21 6 12',
 '-9 2 -28 10 -36 9 -31 15 -18 17 -37 26 -28 29 -32 33 -22 32 -4 18',
 '-12 5 -26 12 -33 11 -26 15 -17 14 -12 13 -27 24 -35 26 -25 27 -26 31 -9 20',
 '-13 16 -22 24 -29 26 -24 26 -18 22')
 q.l('g3','-29 24 -26 30',2);q.l('g5','-32 11 -29 15')

def sleeve(p,J,A,v,k):
 a,b,t=tuple(J[k+x] for x in ('Shoulder','Elbow','Hand'));near=k=='near';h='t' if A else 'j'
 rod(p,a,b,6,h+'0 '+h+'2 '+h+'3');x,y=a
 p.e('w4' if A else 'r2',x-7,y-4,x+6,y+7,'t0' if A else 'r0');p.e('w6' if A else 'r4',x-6,y-3,x+3,y+4);p.l('w7' if A else 'r5',[x-5,y+1,x-3,y-2,x,y-2],2)
 rod(p,b,t,4,'s0 s3 s5');d,e=t[0]-b[0],t[1]-b[1];n=max(1,hypot(d,e));d/=n;e/=n
 def fan(l,r):return [round(b[0]+d*l-e*r),round(b[1]+e*l+d*r)]
 m=round(n)-5;w=9 if A else 8
 p.p(h+'2',fan(-5,-4)+fan(m,-w)+fan(m,w)+fan(-3,6),h+'0');p.p(h+'4',fan(-4,-3)+fan(m-1,-w+1)+fan(m-1,0)+fan(-4,3));p.l('g0',fan(m,-w)+fan(m,w),4);p.l('g4',fan(m,-w+1)+fan(m,w-1),2);p.l('g6',fan(m,-w+2)+fan(m,-1),2)

def hand(p,A,k,v):
 if k=='near':
  if A:
   p.e('s4',-4,-4,4,4,'s0');p.e('s5',-3,-3,2,2);p.l('s2','-3 -1 1 -1');p.l('s2','-2 2 1 2');p.l('s6','-2 -3 0 -3');p.l('s3','2 -3 3 0',2)
  else:
   p.p('s4','-5 -2 -2 -3 1 0 5 -1 8 -3 10 -2 9 1 6 4 -2 4 -5 2','s0');p.l('s6','1 2 6 1 8 -1',2);p.e('s5',-3,-5,1,1,'s0');p.l('s6','-2 -3 0 -1')
 elif A:
  p.p('s5','-6 -1 -5 -5 -3 -5 -1 -1 2 -1 7 -4 9 -4 9 -2 6 2 2 4 -3 4 -6 2','s0');p.l('s3','-4 1 -2 3 2 3 7 0',2);p.l('s6','0 0 3 0 7 -3',2)
 else:
  p.p('s4','-5 1 -4 -3 -1 -4 0 -10 2 -10 3 -8 2 -5 7 -9 9 -8 8 -6 4 -2 5 0 1 4 -3 4','s0');p.l('s6','1 -8 1 -3 0 1',2);p.l('s5','3 -3 7 -7',2);p.l('s2','-3 -1 0 -1 2 1');p.l('s6','-3 0 -1 0',2)

def wand(p,v):
 if v in ('back','side'):p=p.sub(0,0,-1)
 for width,c in [(6,'g0'),(4,'g2'),(2,'g5')]:p.l(c,'8 21 -15 -28',width)
 p.l('t1','4 8 -4 -8',5);p.l('t3','3 8 -5 -8',2);p.gem(9,22,5);p.gem(-13,-25,6,'r');p.gem(-7,-14,3)
 q=p.sub(-21,-40)
 for d,c in [(15,'g0'),(14,'g2'),(13,'g4'),(11,'g0')]:q.d.ellipse(q.box(-d,-d,d,d),outline=col[c],width=2)
 q.l('g6','-13 -2 -11 -7 -7 -11 -3 -13',2);q.l('g5','7 11 11 7 13 3',2)
 q.l('g1','0 -12 0 -5',3);q.gem(0,7,4,'r');q.p('g3','-8 5 -5 0 -5 -4 -2 -7 2 -7 5 -4 5 0 8 5','g0');q.p('g5','-6 4 -3 0 -3 -4 0 -6 2 -4 2 0 5 3');q.r('g6',-3,-3,-2,1);q.l('g0','-7 5 7 5',2);q.l('g5','-6 4 6 4');q.gem(0,-14,5,'t');q.p('t4','-3 -15 -12 -14 -18 -21 -10 -20','t0');q.l('t6','-6 -16 -15 -19');q.p('t3','2 -15 6 -22 13 -23 9 -17','t0');q.l('t5','4 -16 10 -21');q.l('r2','6 14 2 19 0 29 5 25 7 21',3);q.l('r4','5 15 2 23',2)

def book(q,v):
 if v=='front':q=q.sub(0,0,-1)
 q.p('j1','-7 -14 8 -12 12 -10 18 -13 33 -16 29 0 14 4 10 4 -3 1','j0')
 for s in [1,-1]:
  p=q.sub(12,-1,s);p.p('b2','1 -9 19 -14 16 0 2 4','j0');p.l('g4','3 -7 16 -11 14 -1 3 2 3 -7');p.gem(9,-4,4,'g');p.p('w3','0 -9 4 -14 20 -18 19 -13 7 -10 0 -7','g0');p.l('w5','1 -10 6 -14 17 -16',2);p.l('w7','2 -11 6 -15 11 -16',1)
 q.r('g1',11,-9,14,4);q.r('g4',12,-8,13,3);q.p('r3','12 -10 15 -10 16 7 12 12 10 6','r0');q.gem(13,4,3);q.l('r5','12 -8 12 0')

def spirit(p,A):
 if A:
  q=p.sub(18,-27)
  q.p('t4','0 -8 -9 -9 -15 -15 -8 -16 -2 -13 0 -10 3 -17 11 -20 9 -13 4 -9','a0');q.l('t6','-11 -14 -4 -12',2);q.l('t5','3 -13 8 -17',2)
  for s in [1,-1]:
   z=q.sub(0,0,s);z.p('a6','7 2 15 -6 20 -5 18 1 15 4 10 5','a0');z.l('a4','10 4 16 1',2)
  q.gem(0,11,4,'g');q.e('t4',-12,-10,12,10,'a0');q.e('t5',-11,-9,9,6);q.e('w6',-10,-6,7,7,'t2');q.l('a0','-7 -1 -7 2',3);q.l('a0','2 -1 2 2',3);q.l('r3','-4 3 -2 4 -1 3',2);q.l('g4','-8 8 7 8',2);q.r('w7',-5,-8,0,-7)
 else:
  q=p.sub(19,-32)
  q.p('r3','-6 5 4 6 12 13 16 9 15 15 7 17 -1 13','r0');q.l('r5','4 10 10 14 13 14',2)
  q.p('r4','-12 -2 -15 -17 -5 -11 1 -10 12 -18 10 -5 15 -1 11 6 1 11 -9 8 -14 3','r0');q.p('g5','-11 -3 -12 -13 -5 -8 3 -7 10 -14 8 -4 12 0 9 5 0 9 -10 5');q.p('w6','-12 1 -7 -5 -1 0 5 -6 11 1 2 7 -6 6');q.p('r2','10 3 20 -7 19 1 16 5 13 6','r0');q.l('o0','-10 -2 -7 0 -6 1',2);q.l('o0','1 1 4 -1 5 -1',2);q.gem(-2,-6,3,'r');q.r('r2',-4,3,-2,4);q.l('r1','-16 -16 -10 -11',2)

def glints(p,A):
 for x,y,a in ([(38,-40,4),(30,-14,3),(6,-11,2)] if A else [(2,-19,3),(38,-45,4),(41,-23,2)]):
  q=p.sub(x,y);q.p('g4' if A else 'r4',[0,-a-1,2,-2,a,0,2,2,0,a+1,-1,2,-a,0,-2,-1]);q.r('w6',-1,-1,1,1)

def model(code='A',v='idle',pose=None,extras=False):
 A=code=='A';J=stand(A,v);layers=[];pose=pose or {};parents={}
 for k in ('near','far'):
  for chain in (('Shoulder','Elbow','Hand'),('Hip','Knee','Ankle','Sole')):
   for i,knot in enumerate(chain[:-1]):
    for stop in chain[i+1:]:J[k+stop]=rot(J[k+stop],J[k+knot],pose.get(k+knot,0))
 def add(name,index,pt=(0,0),joint=None):
  im=blank();layers.append((name,index,im))
  if joint:parents[name]=joint
  return Pen(im,*pt)
 hairback(add('locks',0,J['head'],'neck'),A,v)
 mantle(add('train',2,J['neck']),A,v)
 for k in ('far','near'):leg(add(k+'Boot',3),J,A,v,k)
 bottom(add('hem',3,J['pelvis']),A,v)
 sleeve(add('farSleeve',2),J,A,v,'far')
 jacket(add('bodice',2,J['neck']),A,v)
 sleeve(add('nearSleeve',2),J,A,v,'near')
 p=add('crown',0,J['head'],'neck');f=add('face',1,J['head'],'neck');face(p,f,A,v);hairfront(p,A,v)
 hand(add('sign',2,J['farHand']),A,'far',v)
 (wand if A else book)(add('focus',4,J['nearHand'],'nearHand'),v)
 hand(add('palm',2,J['nearHand']),A,'near',v)
 if extras and v=='idle':
  spirit(add('spirit',5,J['farHand']),A);glints(add('fx',6,J['farHand']),A)
 if v=='back':
  seq='farBoot nearBoot hem farSleeve nearSleeve bodice train sign focus palm locks crown face'
  layers.sort(key=lambda v:seq.split().index(v[0]))
 for n,i,m in layers:
  k=parents.get(n);angle=pose.get(k,0)
  if n=='focus' and A and v=='side':angle+=14
  if angle:m.paste(m.rotate(-angle,NN,center=(128+J[k][0],J[k][1])),(0,0))
 J['head']=rot(J['head'],J['neck'],pose.get('neck',0))
 return union(m for n,i,m in layers),layers,{k:[x+128,y] for k,(x,y) in J.items()}

def default_pose(code,v):
 return json.loads((OUT/'source/pose.json').read_text(encoding='utf-8-sig'))[code] if v=='idle' else {}

def frame(code,v='idle',pose=None,extras=True,original=False):
 if pose is None:pose=default_pose(code,v)
 full,stack,joints=model(code,v,pose,extras)
 if original:return full,stack,joints
 # 108 minus 26 = 82. Retain the shoulder and heel proportions of the 2D master.
 scale=0.72
 def pt(x,y):return [round(128+(x-128)*scale),round(180+(y-180)*scale)]
 af=(1/scale,0,128-128/scale,0,1/scale,180-180/scale)
 out=[(n,i,m.transform((W,H),Image.Transform.AFFINE,af,NN)) for n,i,m in stack]
 j={k:pt(*z) for k,z in joints.items()};j['root']=[128,179.5]
 if v=='idle':
  touch(code,dict((n,m) for n,i,m in out),pose,j)
 return union(m for _,_,m in out),out,j

def touch(code,L,pose,j):
 # Last-pass expression grid in street resolution, parented to the neck.
 A=code=='A';angle=pose.get('neck',0)-(-7 if A else 5)
 m=L['face'];m.paste((0,0,0,0),(0,0,W,H));p=Pen(m,-128,0)
 eye=['e0',*[(('e' if A else 'o')+str(i)) for i in range(1,6)],'w7','w6','s3','s6','s0','r1','r4']
 if A:
  p.art(120,124,eye,'''.....aa..
   ...aa....
   0..0000..
   .0000000.
   ..761661.
   ..711661.
   ...12221.
   ...13441.
   ....455..
   .........
   ..99.....
   ..8888...''')
  p.art(138,123,eye,'''...aa..
   ..a....
   ....00.
   ...00..
   .000...
   000000.
   ....00.
   .......
   .8888..''')
  p.art(130,131,eye,'''.......a
   a...aaa.
   .aaaaba.
   ..abcca.
   ...acc..
   ....9...''')
 else:
  p.art(120,124,eye,'''....aaa..
   ...a...a.
   0..0000..
   .0000000.
   ..711161.
   ..711161.
   ..711221.
   ...12441.
   ...3455..
   .99......
   8888.....''')
  p.art(136,125,eye,'''..aa...
   ....a..
   .0000.0
   .00000.
   .11617.
   .11617.
   .12217.
   .1441..
   ..55...
   .......
   ...88..''')
  p.art(129,132,eye,'''a......a
   .aaaaaa.
   ..ab66a.
   ..abb6a.
   ...acca.
   ....aa..''')
 if angle:m.paste(m.rotate(-angle,NN,center=j['neck']),(0,0))
 if A and angle==0:
  h=Pen(L['crown'],-128,0);h.r('a0',113,98,116,98);h.r('a5',113,99,116,99)
 if not A and pose.get('nearHand',0)==-6:
  b=Pen(L['focus'],j['nearHand'][0]-128,j['nearHand'][1]);b.l('j0','-4 -11 2 -11 8 -9 12 -11 17 -14 20 -14',2);b.l('w7','-4 -10 2 -10 8 -8 12 -10 17 -13 20 -13',2);b.l('g3','8 -8 9 -6',2)
  b.l('w5','-2 -9 2 -9 7 -7 11 -8 18 -11',1)
