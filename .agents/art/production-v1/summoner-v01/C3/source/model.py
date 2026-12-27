"""召唤师 · 2D 可编辑模型。形状用局部像素坐标；外部 pose.json 设定关节。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
from math import sin,cos,radians,hypot
import json,io,hashlib
OUT=Path(__file__).resolve().parents[2]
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

# C3 · 单独以最终像素网格塑形。h: 石榴红，z: 孔雀蓝，k: 杏色，d: 皮靴。
for k,row in dict(
 h='32152d 701836 a41f39 cf2538 ec3a38 ff6050 ff9270 ffd399',
 z='121e37 193453 1b5068 147685 12a299 42d9b0 abfad9 eaffec',
 k='602340 ab4540 e67157 fd9570 ffbb90 ffd1a3 ffe2b8 fff0d5',
 d='24162f 54213b 882538 b63a36 eb5133 ff8451 ffc68d fff2c6',
 u='2a1430 3a1f39 4c2b40 914350 f57070 ff9280 ffaf8a ffc29a').items():
 for i,h in enumerate(row.split()):col[k+str(i)]='#'+h

def rod(p,a,b,w,cs):
 for n,c in enumerate(cs.split()):
  d=w-n;p.l(c,[*a,*b],2*d+1)
  for x,y in (a,b):p.e(c,x-d,y-d,x+d,y+d)

# All head coordinates are in the 50 px crown-to-cheek grid. Layers stay separate.
def bunch(q):
 # Soft low pigtails; the outside tips curl toward the shoulders.
 q.shape('h0 h1 h2 h3 h4',
 '-7 -2 2 -3 7 2 8 8 6 16 7 22 9 25 6 31 2 34 -6 35 -10 33 -5 30 -9 30 -5 24 -5 15 -8 9',
 '-6 0 2 -2 6 3 7 9 5 17 7 24 8 25 5 30 1 33 -6 34 -8 33 -3 29 -7 29 -4 24 -5 9',
 '-4 -1 2 -1 6 5 6 10 4 19 6 26 3 31 -4 33 -1 29 -4 29 -1 24 -3 17 -2 9',
 '0 0 5 4 6 8 3 16 3 21 5 26 2 30 -2 32 1 27 -1 27 0 22 -1 16',
 '1 1 4 5 5 10 2 17 1 12 1 8')
 q.l('h5','3 5 4 8 4 11',2);q.l('h4','4 22 5 26 3 29',2);q.l('h6','4 7 4 9');q.l('h2','-1 30 -4 32')

def bow(q):
 q.p('z3','-2 0 -6 -4 -5 -8 -3 -8 -1 -6 0 -2 2 -6 6 -7 7 -4 6 -1 3 1 5 6 2 5 1 8 -1 4 -5 6 -4 3','z0')
 q.p('z5','-5 -5 -4 -7 -2 -5 -1 -2');q.p('z4','1 -2 3 -5 6 -6 5 -3');q.r('z6',-4,-6,-3,-5);q.l('z6','4 -5 5 -5')
 q.e('g3',-3,-2,3,4,'h0');q.e('g5',-2,-1,2,2);q.r('g0',0,2,0,3);q.r('w7',-1,-1,0,0)

def tails(p,v):
 if v=='idle':return [(20,17,1),(-21,20,-1)]
 if v=='side':return [(-23,20,-1)]
 return [(21,19,1),(-21,19,-1)]

def locks(p,v):
 for t in tails(p,v):bunch(p.sub(*t))
 p.e('h1',-25,4,25,45,'h0')
 p.p('h2','-23 24 -22 38 -25 41 -20 42 -16 41 -17 45 -12 47 0 45 11 47 19 42 24 42 21 35 21 26','h0')
 p.l('h3','-21 33 -20 39 -22 40 -19 40 -17 38',2)

def star(q,shade='g'):
 q.art(-5,-5,[shade+str(i) for i in range(8)],'''
 .....0.....
 ....050....
 ....060....
 ...05640...
 00057654000
 05677544430
 .056554430.
 ..0544430..
 ..0544430..
 .054303330.
 .000...000.''')

def cheeks(p,v):
 side=v=='side';front=v=='front';x=0 if front else 6 if side else 4
 q=p.sub(x,0)
 q.shape('k0 k2 k4 k5',
 '-20 24 -16 16 12 14 19 23 20 31 20 39 18 43 13 47 7 49 -4 49 -11 47 -17 43 -20 38',
 '-19 23 -16 16 11 15 18 23 19 32 19 39 17 42 12 46 6 48 -4 48 -11 46 -17 42 -19 37',
 '-17 24 3 20 17 19 18 26 19 35 19 39 16 43 12 46 6 48 -2 48 -9 46 -15 41 -17 36',
 '-14 26 9 19 17 23 18 32 18 39 16 42 11 46 6 47 -2 47 -9 44 -14 40 -15 36')
 q.p('k6','-10 28 4 20 16 24 17 32 15 39 11 43 4 45 -4 43 -11 38');q.l('k4','-13 43 -9 46 -4 47 1 47');q.l('k6','3 47 8 46')
 if front:
  q.r('k5',-16,29,-13,40);q.p('k6','-16 30 -6 23 -2 39 -13 40 -16 37');q.l('k4','-14 44 -8 47 -5 47')
 if side:
  q.p('k0','16 29 19 29 20 34 21 36 21 38 20 39 17 43 13 47 7 49 0 49');q.p('k5','-8 24 16 26 19 31 19 35 20 36 20 37 18 39 16 43 12 46 7 48 -2 48 -11 40');q.p('k6','-6 29 18 32 18 36 20 37 16 40 12 44 5 46 -8 42')
 if not front:
  t=q.sub(-12 if side else -19,35);t.e('k4',-5,-4,2,4,'k0');t.e('k5',-4,-3,1,2);t.l('k3','-3 0 -2 -1 0 0 -1 2',2);t.l('k1','-2 0 -1 0')
def expression(f,v):
 # Clear whites, bottle-green irises and two unequal catchlights; no lash points.
 eyes={'idle':[(-2,30,1),(17,28,-1)],'front':[(-10,29,1),(10,29,-1)],'side':[(17,29,1)]}
 for x,y,k in eyes[v]:
  t=f.sub(x,y,k);far=k==-1 and v=='idle'
  pal=['u0','e1','e2','z3','z4','z5','w7','k7','k3','k4','k0','u5','k6']
  if far:
   t.l('h1','-3 -3 -1 -4 2 -4')
   t.art(-3,0,pal,'''..0000..
    .000000.
    07111100
    07661110
    07661110
    07112220
    .7133331
    .7243641
    ..24554.
    ...554..''')
  else:
   t.l('h1','-4 -3 -2 -4 1 -4 3 -3');t.l('k3','-4 -2 -2 -3 0 -3')
   t.art(-5,0,pal,'''...00000...
    .000000000.
    00711111100
    .7616611110
    .7716611110
    .7711112210
    .7711223311
    .7713334631
    ..724445542
    ...1255552.
    .....555...''')
  t=f.sub(x-(2 if far else 4)*k,y+11,k)
  t.art(-3,-1,pal,'''..9999.
    .bbbbbb
    .b77bb8
    ..999..''' if not far else '''.999.
    .bbb9
    .b779''')
 if v=='idle':
  # 7/16 town grid: keep glint apart from the whites of the near eye.
  f.r('e1',-3,33,-2,34);f.r('w7',-1,33,0,34);f.r('z5',16,37,18,37);f.r('u5',17,39,19,40);f.r('k7',19,39,19,39)
  f.art(5,39,['k0','h1','w7','u4','u5','k7'],'''.......0
   0..00000
   .0001220
   .011110.
   ..03330.
   ...440..''')
  f.l('k3','-6 39 -6 39');f.l('k2','-3 41 -3 41');f.l('k3','-1 40 -1 40');f.r('k4',9,38,10,38)
 elif v=='front':
  f.art(-4,40,['k0','h1','w7','u4','u5'],'''0.......0
   .0000000.
   .0111220.
   ..01110..
   ..03330..
   ...040...''')
 else:f.l('k0','19 40 20 42 23 42',2);f.l('u4','21 43 22 43')

def dome(p,v):
 p.e('h0',-26,2,25,43);p.e('h2',-25,3,24,41);p.e('h3',-24,3,23,37);p.e('h4',-22,4,20,32)
 p.p('h5','-21 20 -20 13 -15 8 -7 5 4 4 10 6 2 6 -3 8 0 9 -8 11 -15 16');p.l('h6','-15 9 -10 6 -6 6')
 p.p('h0','-7 5 -5 1 -3 0 2 0 7 2 9 5 1 5 -3 6');p.p('h4','-5 4 -3 1 2 1 6 3 5 4 1 3 -1 6');p.l('h5','-3 3 -1 1 2 1');p.p('h3','-5 6 -10 3 -13 3 -13 5 -7 8','h0');p.l('h5','-12 4 -10 4 -6 6')

def shine(p):
 p.shape('h6 h7 h6 h5','-22 18 -19 13 -14 11 -17 15 -15 16 -19 17 -20 19','-20 15 -17 13 -18 15', '-15 16 -12 12 -9 12 -11 15', '-9 15 -6 12 -3 12 -5 14')
 p.l('h6','-9 12 -7 12',2);p.r('h7',-15,13,-14,14);p.l('h5','13 10 16 12 17 14 19 15',2)
def fringe(p,v):
 x={'front':0,'idle':5,'side':10}[v];q=p.sub(x,0)
 q.shape('h0 h2 h3 h4',
 '-24 19 -13 12 3 11 12 16 14 21 14 25 9 24 7 21 7 26 3 27 -2 27 -4 24 -7 27 -12 29 -16 28 -19 35 -20 40 -23 37 -25 32',
 '-23 20 -15 12 5 12 11 16 13 24 9 22 6 18 6 25 0 26 -3 24 -3 21 -9 27 -15 27 -19 31 -21 38 -23 34',
 '-23 18 -15 12 4 9 10 15 12 22 9 20 5 15 5 24 -1 25 -4 21 -5 18 -9 24 -16 26 -20 32 -21 35 -23 31',
 '-22 16 -16 11 1 9 9 12 11 19 7 16 2 12 4 19 3 23 -1 22 -4 15 -8 21 -13 23 -10 19 -16 23 -20 29 -22 27')
 q.p('h5','-15 12 -5 8 3 10 -3 11 -8 17 -7 13 -13 19');q.l('h5','-2 13 0 16 1 19',2);q.p('h5','3 12 7 13 9 17')
 if v!='side':
  r=p.sub(0 if v=='front' else 2,0)
  r.shape('h0 h2 h4','11 12 21 17 23 23 23 33 20 29 18 25 14 24 10 19', '11 13 20 17 22 24 22 30 19 24 14 23 10 17','9 10 16 13 21 20 21 25 17 22 14 21')
  if v=='front':
   r.p('h3','17 21 23 22 22 33 20 40 17 44 18 35 16 28','h0');r.p('h4','18 23 21 25 19 36 17 29')
 else:
  p.p('h3','16 12 24 17 28 23 27 26 24 25 25 29 20 25 15 16','h0');p.p('h4','15 12 22 16 26 22 23 21 23 25 18 21')
 if v!='front':
  t=p.sub(5 if v=='side' else 0,0);t.p('h2','-23 23 -12 18 -9 22 -11 30 -10 38 -7 41 -11 41 -15 38 -16 32 -19 28','h0');t.p('h4','-22 18 -11 17 -10 24 -13 30 -12 38 -15 35 -15 28 -20 26');t.l('h5','-14 25 -14 30 -13 33')

def head(p,f,v):
 dome(p,v)
 if v!='back':
  cheeks(p,v);fringe(p,v);expression(f,v)
 else:
  p.p('h2','-24 25 -19 33 -16 34 -19 26 -10 34 -6 35 -8 30 1 36 7 32 5 36 16 32 19 27 17 34 22 31 19 39 12 42 1 44 -14 42 -21 37');p.l('h3','-17 34 -10 39 -4 39',2);p.l('h3','5 41 13 38 17 34',2)
  p.p('h3','-20 23 -15 24 -9 28 -13 21 -3 28 3 29 8 24 7 28 17 23 21 21 15 30 10 31 1 34 -13 30')
 shine(p)
 for x,y,k in tails(p,v):bow(p.sub(x,y,k))
 if v!='back':
  t=p.sub(-15 if v=='idle' else -15 if v=='front' else -13,14);star(t);t.l('g5','-2 6 4 3',2);t.l('g1','-2 7 4 4')

def pose_base(v):
 front=v in ('front','back');side=v=='side'
 J={'root':(0,179.5),'head':(1 if v=='idle' else 0,98),'neck':(0,139),'pelvis':(0,153)}
 for idx,k in enumerate(('near','far')):
  s=2*idx-1;foot=s*(6 if front else 4 if side else 6)-(0 if front else 1)
  J[k+'Hip']=(s*(4 if not side else 2),155)
  J[k+'Knee']=(s*(4 if not side else 2),165-idx)
  J[k+'Ankle']=(foot,174-idx);J[k+'Sole']=(foot+(0 if front else 2),180-idx)
  J[k+'Shoulder']=(s*(6 if not side else 3),144-idx)
  J[k+'Elbow']=(s*11,151);J[k+'Hand']=(s*13,158)
 if v=='idle':J.update(nearElbow=(-11,151),nearHand=(-12,157),farElbow=(11,150),farHand=(13,156))
 if side:J.update(nearElbow=(-2,150),nearHand=(1,157),farElbow=(8,149),farHand=(9,156))
 if v=='back':J={n:(-x,y) for n,(x,y) in J.items()}
 return J

def boot(p,J,k,v):
 far=k=='far';a,b,c=[J[k+i] for i in ['Hip','Knee','Ankle']];f=v in ('front','back')
 rod(p,a,b,4,'z0 z1 z2');rod(p,b,c,4,'j0 w3 w4' if far else 'j0 w4 w6')
 q=p.sub(*c,-1 if f and (not far)!=(v=='back') else 1)
 q.r('d2',-3,-6,3,-6);q.r('d3',-3,-5,3,-5);q.r('w6',-1,-6,1,-6)
 tip=5 if f else 8
 q.p('d1',[-5,-3,-2,-4,3,-4,4,-2,tip,0,tip+1,3,tip-1,5,-4,5,-5,4],'d0')
 q.p('d3' if far else 'd4',[-4,-2,2,-3,4,-1,tip-1,0,tip,2,tip-2,3,-3,2]);q.r('d2',-4,2,tip-1,3);q.r('d5',-3,3,tip-2,3)
 if v!='back':q.r('d6',tip-4,0,tip-2,0);q.l('d1','-3 -1 2 -2',2);q.r('g5',-2,-2,0,-1)
 else:q.r('d2',-1,-3,1,2);q.r('g4',-1,-3,1,-2)

def skirt(q,v):
 q.shape('z0 w3 w6 z0 z2 z3 z4',
 '-8 -6 7 -5 14 0 18 7 16 11 11 11 7 13 3 13 0 12 -6 13 -9 13 -11 11 -15 11 -19 7 -16 2',
 '-13 1 11 0 17 7 15 10 10 10 7 12 1 11 -8 12 -11 10 -15 10 -18 7',
 '-11 3 10 2 16 7 15 9 8 9 6 11 2 11 0 9 -4 11 -8 11 -12 8 -15 8',
 '-9 -6 8 -6 12 -1 17 6 11 9 8 9 5 10 -5 10 -13 9 -19 6 -15 1',
 '-8 -5 7 -5 15 6 9 8 3 9 -7 9 -16 6',
 '-8 -5 7 -5 14 6 11 6 7 1 8 7 -4 8 -5 2 -10 7 -14 6',
 '-6 -4 4 -4 6 6 -2 6 -1 1 -3 2 -6 5 -11 5')
 q.l('g4','-16 6 -10 8 -4 8 4 8 10 7 15 6');q.l('g5','-9 8 -4 8');q.r('z5',-2,4,0,5)

def dress(q,v):
 # Rounded neckline on the dress itself, with the original jewel fastened below.
 x={'idle':4,'front':0,'side':8,'back':0}[v]
 q.p('z2','-9 1 8 1 11 7 10 12 7 15 -7 15 -11 12 -10 7','z0')
 q.p('z3','-8 3 7 3 9 12 4 14 -6 14 -9 10');q.p('z4','-6 5 6 5 8 11 4 14 -4 14 -7 10')
 q.l('z5','-7 6 -6 9 -4 11');q.l('z2','-9 12 -6 14 5 14 9 12')
 if v=='back':
  q.l('z1','-7 2 -5 5 4 5 7 2',2);q.l('z5','-6 4 -4 6 4 6 6 4');q.l('z3','0 7 0 13');return
 u=q.sub(x,0)
 if v=='side':
  u.p('k3','-5 1 2 1 2 6 -1 6 -4 4','z1');u.l('z5','-6 3 -4 6 -1 7 1 7')
 else:
  u.p('k3','-6 0 5 0 5 4 3 6 0 7 -3 6 -5 4','z1');u.l('k5','-2 5 1 5 3 4');u.l('z5','-6 4 -4 6 -1 8 2 8 5 6 6 4')
 u.gem(0,11,4,'z','z0');u.r('w7',-1,9,0,10);u.r('g5',0,14,0,15)

def sleeve(p,J,k):
 a,b,c=[J[k+i] for i in ['Shoulder','Elbow','Hand']];near=k=='near'
 rod(p,a,b,4,'j0 w2 w4 w5');rod(p,b,c,3,'g0 k3 k5');q=p.sub(*b)
 q.e('w3',-4,-6,4,3,'j0');q.e('w5',-3,-5,3,2);q.e('w6',-3,-5,1,0);q.l('w7','-2 -2 -1 -4 0 -4',2)
 d,e=c[0]-b[0],c[1]-b[1];n=hypot(d,e) or 1;d/=n;e/=n
 def pt(s,t):return [round(c[0]+s*d-t*e),round(c[1]+s*e+t*d)]
 p.l('z0',pt(-4,-4)+pt(-4,4),4);p.l('z3',pt(-4,-4)+pt(-4,4),2);p.l('z5',pt(-4,0)+pt(-4,3),2)

def palm(p):
 p.art(-4,-4,['k0','k2','k4','k5','k6'],'''
 ...0000..
 ..043330.
 .0433230.
 043332200
 033223430
 032333320
 .0232220.
 ..00000..''')

def resting_hand(p):
 # The outside of a softly curled hand. Fingers point toward the hem.
 p.art(-3,-3,['k0','k2','k4','k5','k6'],"""
 .00000.
 0433330
 0433330
 0433320
 0323320
 0203320
 .02320.
 ..020..
 ...0...""")

def key(p):
 # Grip stays close to the body; the key rests diagonally beside the boot.
 for w,c in [(4,'g0'),(3,'g3'),(1,'g6')]:p.l(c,'-7 12 5 -10',w)
 p.p('g4','2 -9 4 -13 8 -12 9 -10 7 -8 9 -7 8 -5 4 -6','g0');p.l('g6','4 -10 5 -12 7 -11')
 p.l('z0','-3 5 3 -5',4);p.l('z4','-3 5 3 -5',2)
 p.p('z3','-2 4 -7 5 -10 1 -9 5 -11 7 -7 7 -3 6','z0');p.l('z5','-9 4 -7 6 -5 6');p.gem(-3,5,3,'g')
 q=p.sub(-7,11)
 q.shape('h0 g3 g5',
 '0 -9 3 -4 9 -3 5 2 6 8 0 5 -6 8 -5 2 -9 -3 -3 -4',
 '0 -7 3 -3 7 -2 4 2 5 6 0 4 -5 6 -4 2 -7 -2 -2 -3',
 '0 -6 2 -2 6 -2 3 1 4 5 0 3 -4 5 -3 1 -6 -2 -2 -2')
 q.l('w7','-6 -2 -2 -3 0 -6',1);q.e('z2',-3,-3,3,3,'g0');q.e('z4',-2,-2,2,2);q.r('z6',0,1,1,1);q.r('w7',-1,-2,0,-1)

def default_pose(code,v):
 return json.loads(Path(__file__).with_name('pose.json').read_text(encoding='utf-8-sig')) if v=='idle' else {}

def frame(code='C3',v='idle',pose=None,extras=True):
 assert code=='C3'
 if pose is None:pose=default_pose(code,v)
 J=pose_base(v);layers=[];parents={}
 for k in ('near','far'):
  for chain in (('Shoulder','Elbow','Hand'),('Hip','Knee','Ankle','Sole')):
   for i,knot in enumerate(chain[:-1]):
    for stop in chain[i+1:]:J[k+stop]=rot(J[k+stop],J[k+knot],pose.get(k+knot,0))
 def add(name,index,pt=(0,0),joint=None,flip=1):
  im=blank();layers.append((name,index,im))
  if joint:parents[name]=joint
  return Pen(im,*pt,flip)
 locks(add('locks',0,J['head'],'neck'),v)
 for k in ('far','near'):boot(add(k+'Boot',3),J,k,v)
 sleeve(add('farSleeve',2),J,'far');skirt(add('hem',3,J['pelvis']),v)
 sleeve(add('nearSleeve',2),J,'near');dress(add('dress',2,J['neck']),v)
 head(add('crown',0,J['head'],'neck'),add('face',1,J['head'],'neck'),v)
 resting_hand(add('rest',2,J['farHand'],'farHand',-1 if v=='back' else 1))
 key(add('focus',4,J['nearHand'],'nearHand',-1 if v=='back' else 1));palm(add('palm',2,J['nearHand'],'nearHand'))
 if extras and v=='idle':
  J['spirit']=(39,145)
  spirit(add('spirit',5,J['spirit']));glints(add('fx',6,J['spirit']))
 if v=='back':
  seq='farBoot nearBoot hem farSleeve nearSleeve dress rest focus palm locks crown face'
  layers.sort(key=lambda v:seq.split().index(v[0]))
 for n,i,m in layers:
  # Shared pixel grids for features of each piece. Foot and hand anchors remain native.
  if n in ('locks','crown','face'):
   cx,cy=J['head'];cx+=128
   tile=m.crop((cx-40,cy,cx+40,cy+64)).resize((70,56),NN)
   m.paste((0,0,0,0),(0,0,W,H));m.paste(tile,(cx-35,cy))
  if n in ('hem','dress','nearBoot','farBoot'):
   at,rx,ry={'hem':('pelvis',.75,1),'dress':('neck',.8,1.16),'nearBoot':('nearAnkle',.81,1),'farBoot':('farAnkle',.81,1)}[n]
   cx,cy=J[at];cx+=128
   m.paste(m.transform((W,H),Image.Transform.AFFINE,(1/rx,0,cx-cx/rx,0,1/ry,cy-cy/ry),NN),(0,0))
  k=parents.get(n);angle=pose.get(k,0)
  if angle:m.paste(m.rotate(-angle,NN,center=(128+J[k][0],J[k][1])),(0,0))
 J['head']=rot(J['head'],J['neck'],pose.get('neck',0))
 return union(m for n,i,m in layers),layers,{k:[x+128,y] for k,(x,y) in J.items()}

def spirit(q):
 # Small independent figure. Catch both eyes on the 7/16 street sample grid.
 q.p('g4','6 -1 10 0 12 -1 11 2 13 4 10 4 9 6 7 4 5 4','g0');q.r('g6',9,1,10,2)
 q.p('z4','-6 -1 -10 -8 -10 -11 -7 -11 -4 -8 -2 -5 1 -6 5 -9 9 -9 10 -7 9 -4 6 -3 4 -4 6 -1','z0')
 q.p('w7','-6 -4 -9 -9 -9 -10 -7 -10 -3 -5 3 -5 6 -8 9 -8 9 -6 7 -4 6 -6 4 -4');q.l('z4','-8 -9 -6 -6');q.l('z4','4 -5 7 -7 7 -5')
 q.e('z4',-8,-6,7,6,'z0');q.e('z6',-7,-5,6,5);q.e('w7',-7,-5,5,3)
 q.r('z0',-5,-2,-4,0);q.r('z0',1,-2,2,0);q.r('u5',-7,1,-5,1);q.r('u5',2,1,4,1);q.l('h1','-3 1 -2 2 -1 2 0 1')
 q.gem(-2,-5,2);q.r('g6',-2,-6,-2,-5)
 for x in (-5,1):
  q.r('z1',x-1,4,x+2,6);q.r('w7',x,3,x+1,5)

def glints(p):
 for x,y,a in [(-11,10,2),(9,-13,2)]:
  q=p.sub(x,y);q.p('g4',[0,-a-1,1,-1,a,0,1,1,0,a+1,-1,1,-a,0,-1,-1]);q.r('w7',0,-1,0,1)
