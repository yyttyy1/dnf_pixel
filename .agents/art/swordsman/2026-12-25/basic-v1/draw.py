from pose import *
from PIL import Image, ImageDraw, ImageFilter, ImageColor
from functools import lru_cache
from math import ceil
INK='#252039'
RAMPS={k:['#'+s for s in ramp.split()] for k,ramp in {
 'blue':'19224a 28346a 364f95 466bc4 6193e3','steel':'404264 696f90 9aabc6 d7e6fa fffaff',
 'skin':'973e42 ca6452 f39770 ffc797 ffe1b5','vest':'283355 43527c 647ca5 86a3cb b3c6de',
 'gold':'733b37 b6633f e9a54d ffd474 fff2b3','cloth':'594e64 a69aaa d1c8c1 f5ebd1 fff8ea',
 'dark':'191a33 24223e 403750 625171 7f7396','boot':'282543 403c62 626484 9fa8c4 c4d6e0',
 'right':'7a3528 a54e30 f18039 ffaa43 ffd692','left':'22426d 2066a0 269ad7 59c4fa adebff',
 'white':'484c69 7e829a abaec3 d1d6e1 f8f7ed'}.items()}
SIZE=(256,192)
@lru_cache(None)
def rgb(c):return ImageColor.getrgb(c)+(255,)
def proj(a,mode='game'):
 x,y,z=a
 if mode=='top':return 108+x,96+y,z
 k=.29 if mode=='game' else 0
 u=(1-k*k)**.5;d=x*k+y*u
 return 128+u*x-k*y,182-z+.085*d,d+.085*z

def frame(j,mode='game',look='rig'):
 im=Image.new('RGBA',SIZE);pixels=im.load();depth=[-1e4]*(256*192)
 def put(x,y,z,color):
  if not 0<=x<256 or not 0<=y<192: raise ValueError(('clip',x,y))
  if z>=depth[y*256+x]:pixels[x,y]=color;depth[y*256+x]=z
 def paint(a,b,r,R,mat,flat=1):
  x,y,z=proj(a,mode);X,Y,Z=proj(b,mode);dx=X-x;dy=Y-y;dd=dx*dx+dy*dy
  rad=max(r,R)+1
  for v in range(int(min(y,Y)-rad),ceil(max(y,Y)+rad)):
   for u in range(int(min(x,X)-rad),ceil(max(x,X)+rad)):
    t=min(1,max(0,((u-x)*dx+(v-y)*dy)/(dd or .01)));rr=r+(R-r)*t
    n=(u-x-dx*t)/rr;m=(v-y-dy*t)/(rr*flat);k=n*n+m*m
    if k>1:continue
    q=sqrt(1-k);lum=-.45*n-.66*m+.54*q
    shade=0 if k>.94 else 1 if lum<-.11 else 2 if lum<.32 else 3 if lum<.78 else 4
    col=RAMPS['white' if look=='white' else mat][shade]
    put(u,v,z+t*(Z-z)+rr*q,rgb(col))
 def line(a,b,r,R,col):paint(j[a],j[b],r,R,col)
 def part(a,b,t):return plus(a,mul(sub(b,a),t))
 line('pelvis','chest',10,12,'vest');line('neck','head',6,5,'skin')
 paint(plus(j['pelvis'],(6,1,0)),plus(j['chest'],(6,1,-1)),6,7,'cloth')
 for s in ['.L','.R']:
  sidecolor='right' if s=='.R' else 'left';skin=sidecolor if look=='rig' else 'skin'
  sh,e,w,h,k,a,f=[j[q+s] for q in ['shoulder','elbow','wrist','hip','knee','ankle','toe']]
  paint(h,k,7.2,6.1,'blue');paint(h,part(h,k,.8),8,7.5,'blue');paint(k,a,4.9,4.1,skin)
  paint(part(k,a,.21),a,5.8,4.8,'boot');paint(part(k,a,.17),part(k,a,.26),6,6,'steel')
  paint(a,plus(f,(0,0,1)),5,4,'boot',.76);paint(part(a,f,.7),f,3,3,'steel',.7)
  paint(sh,e,4.9,4.1,skin);paint(e,w,4.1,3.7,skin);paint(sh,part(sh,e,.2),5.7,5.6,'vest')
  paint(part(e,w,.32),part(e,w,.77),4.8,4.6,'steel');paint(w,w,4.9,4.9,skin)
 paint(j['pelvis'],j['pelvis'],11.5,11.5,'blue',.64)
 paint(plus(j['pelvis'],(0,0,4)),plus(j['pelvis'],(0,0,5)),11.6,11.6,'dark',.23)
 paint(plus(j['pelvis'],(7,7,5)),plus(j['pelvis'],(8,7,5)),2.5,2.5,'gold')
 h=j['head']
 if look=='pixel' and mode!='top':
  head=Image.open(OUT/'identity/head.png').convert('RGBA');x,y,z=proj(h,mode)
  for u in range(head.width):
   for v in range(head.height):
    c=head.getpixel((u,v))
    if c[3]:put(round(x+u-28),round(y+v-27),z+12,c)
 else:
  paint(h,h,23,23,'white',1.12 if mode!='top' else 1)
  if mode!='top':
   for v in [6,19]:paint(plus(h,(v,21,-7)),plus(h,(v,21,-11)),1.8,1.8,'dark')
 g=j['guard'];v=unit(sub(j['tip'],g));n=unit((-v[0]*v[2],-v[1]*v[2],1-v[2]*v[2]))
 paint(j['pommel'],g,1.8,1.7,'dark');paint(j['pommel'],j['pommel'],3,3,'gold')
 paint(plus(g,mul(n,-10)),plus(g,mul(n,10)),2.3,2.3,'gold');paint(g,g,3.8,3.8,'blue')
 point=part(g,j['tip'],.82);paint(plus(g,mul(v,2)),point,4,3.5,'steel');paint(point,j['tip'],3.5,.65,'steel')
 if look=='rig':
  d=ImageDraw.Draw(im)
  for id,col in [('wrist.R','#ff8839'),('wrist.L','#31afff'),('guard','#ffdd58'),('tip','#f13756')]:
   x,y,_=proj(j[id],mode);d.ellipse((x-2,y-2,x+2,y+2),col,INK)
 mask=im.getchannel('A').filter(ImageFilter.MaxFilter(3));back=Image.new('RGBA',SIZE,INK);back.putalpha(mask);back.alpha_composite(im)
 return back

def sheet():
 result=Image.new('RGB',(5*236,378),'#152036');d=ImageDraw.Draw(result)
 for i,(label,ms) in enumerate(SAMPLES):
  j=pose(ms);x=i*236
  d.rectangle((x+2,2,x+233,374),'#233049' if i!=2 else '#214957')
  d.text((x+10,10),label+'    /    '+str(ms)+' ms','#f1d698')
  for k,mode in enumerate(('game','top')):
   tile=frame(j,mode).crop((10,0,246,192));y=4+k*182
   if k==0:d.line((x+9,y+183,x+227,y+183),'#4f637a')
   if k==1:
    d.line((x+7,y+96,x+230,y+96),'#51697b');d.line((x+98,y+18,x+98,y+176),'#51697b')
   result.paste(tile,(x,y),tile)
 result.save(OUT/'direction.png')

def preview():
 shots=[];times=list(range(0,520,20));times[12]=249
 for t in times:
  tile=frame(pose(t),look='pixel');bg=Image.new('RGB',SIZE,'#253049');bg.paste(tile,(0,0),tile)
  shots.append(bg.crop((6,56,250,192)).resize((732,408),0))
 for rate,name in [(1,'attack'),(4,'slow')]:
  dur=[round((b-a)*rate/10)*10 for a,b in zip(times,times[1:]+[520])]
  shots[0].save(OUT/(name+'.gif'),save_all=True,append_images=shots[1:],duration=dur,loop=0,disposal=2,optimize=False)
 for label,ms in SAMPLES:
  for style in ['white','pixel']:
   tile=frame(pose(ms),look=style);tile.save(OUT/(label+'-'+style+'.png'))
   if style=='white':
    mask=Image.new('RGBA',SIZE,'#101523');mask.putalpha(tile.getchannel('A'));mask.save(OUT/(label+'-silhouette.png'))
 montage=Image.new('RGB',(3*245,154),'#263451')
 for i,(label,ms) in enumerate(SAMPLES[::2]):
  tile=frame(pose(ms),look='pixel').crop((5,45,250,192));montage.paste(tile,(i*245,0),tile)
 montage.resize((1470,308),0).save(OUT/'poses.png')
if __name__=='__main__':
 sheet()
 if (OUT/'identity/head.png').exists():preview()
