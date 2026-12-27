"""Original Last Bell art. Python 3 + Pillow. All coordinates are on the 2x pixel grid."""
from pathlib import Path
from PIL import Image,ImageDraw
import math,random
here=Path(__file__).parent
out=here/'Resources/P4/finale';out.mkdir(parents=True,exist_ok=True)
ink,v0,v1,v2,v3,v4='#15142c','#231e42','#352958','#51396a','#765989','#a682ad'
m0,m1,m2,m3='#433c65','#817aa3','#c4c3db','#f9f3e1'
g0,g1,g2,g3='#663550','#b46a44','#efab57','#fff097'
ice=['#13507d','#198ea9','#43e4d4','#e8fff2']
fire=['#a72b4e','#e54843','#ff9951','#fff590']
blue=['#4249a4','#627af5','#8de5fc','#f7fbff']
def plane(w,h,c=None):
 global im,d
 im=Image.new('RGBA',(w,h),c);d=ImageDraw.Draw(im)
def p(c,*xy): d.polygon(xy,fill=c)
def l(c,*xy,w=1): d.line(xy,fill=c,width=w)
def r(c,x,y,w,h): d.rectangle((x,y,x+w-1,y+h-1),fill=c)
def o(c,x,y,a,b=None):
 b=a if b is None else b
 d.ellipse((x-a,y-b,x+a,y+b),fill=c)
def spark(x,y,c,s=2):
 p(c,x-s,y,x-1,y-1,x,y-s-1,x+1,y-1,x+s,y,x+1,y+1,x,y+s+1,x-1,y+1)
def side(s,x,y):
 def pts(v):return [(x+s*a,y+b) for a,b in zip(v[::2],v[1::2])]
 return (lambda c,*v:d.polygon(pts(v),fill=c)), (lambda c,*v:d.line(pts(v),fill=c))
def bell(s,x,y,e,openhand):
 P,L=side(s,x,y)
 # A swinging clapper, flared speaker and a mailed, three-fingered hand.
 o(ink,x,y+12,5,6);o(g1,x,y+14,3);o(g3,x-1,y+13,1)
 P(ink,-11,11,-8,5,-7,-6,-4,-11,4,-11,8,-6,9,5,12,11,12,14,-11,14)
 P(g0,-9,12,-6,-6,0,-9,6,-6,9,11)
 P(g2,-8,11,-4,-7,2,-8,-1,11);P(g1,0,11,2,-6,4,-6,6,10)
 P(g3,-7,10,-4,-4,-3,-4,-5,9);P(v0,-10,8,10,8,11,12,-10,12)
 L(g2,-9,9,9,9);L(e[2],-8,11,9,11)
 P(ink,-11,-7,-7,-12,5,-13,11,-8,10,-1,6,3,-5,2,-10,-1)
 P(v3,-9,-6,-6,-10,4,-11,9,-7,8,-3,5,0,-6,0)
 for j in range(3):
  a=-8+j*5; z=(j-1)**2*2 + (4 if openhand else 0)
  P(ink,a,-6,a+5,-6,a+4,z+2,a+2,z+5,a,z+2)
  P(m1,a+1,-5,a+4,-4,a+3,z+2,a+2,z+3)
  L(m3,a+1,-5,a+3,-4,a+2,-1)
 P(ink,-6,-13,2,-17,8,-13,6,-7,-6,-7)
 P(g2,-5,-12,2,-15,6,-12,5,-9,-4,-9);P(g3,-4,-12,2,-15,1,-12)
def actor(row,k):
 plane(128,120);rnd=random.Random(15)
 phase=(0,1,2,1,0,-1,-2,-1)[k]; lift=(0,1,2,4,5,4,2,1)[k]
 e=(ice,ice,fire,fire,blue,ice,fire,fire)[row]
 center=64; y=51+phase+(4 if row==6 else 0); b=y+14
 if row==7:y+=k;b+=k
 # broken zodiac halo and two tuning forks
 for j in range(12):
  a=j*30+3+(k*3 if row in (2,4,5) else phase*2)
  if j in (2,3,7,11): continue
  for z,c,w in ((42,ink,5),(41,g1,3),(41,g3,1),(36,g1,1)):
   d.arc((64-z,y-z,64+z,y+z),a,a+22,c,width=w)
  a=math.radians(a)
  x0=64+round(40*math.cos(a));y0=y+round(40*math.sin(a))
  o(g0,x0,y0,3);o(g2,x0,y0,2);o(g3,x0-1,y0-1,1)
 for s in (-1,1):
  P,L=side(s,64,y)
  P(ink,2,5,20,-9,29,-26,30,-9,41,-16,36,0,23,16,36,38,24,34,29,48,9,37)
  P(v2,3,8,20,-6,27,-19,27,-4,37,-11,29,5,20,15,32,34,20,29,25,43,10,28)
  P(v0,10,5,26,-11,25,0,32,-5,19,17,23,38,8,28)
  L(g2,12,2,22,-8,28,-22,29,-6,38,-13)
  L(v4,30,32,22,27,16,20);L(g1,11,31,23,41,18,27)
  P(ink,0,4,16,7,14,27,18,37,10,35,6,50,0,57)
  P(v1,0,11,14,9,11,22,15,34,8,30,5,46,0,53)
  P(v3,0,16,10,16,6,23,5,36,0,48);P(v0,0,22,7,24,3,36,0,51)
  L(g2,1,46,4,42,8,27,13,31)
  if row in (4,5):
   q=phase if row==4 else -phase
   P(e[0],32,-21+q,42,-12+q,35,5+q,31,-4+q);L(e[2],32,-21+q,42,-12+q,35,3+q)
   P(e[3],35,-18+q,39,-12+q,35,-6+q)
  # clock-hands swing independently; at pulse both crash down together
  dy=([4,2,-1,-5,-8,-12,-16,-20][k] if row==2 else
      [14,13,10,7,6,5,3,3][k] if row==3 else
      -10+lift if row==0 and s<0 or row==1 and s>0 else
      -16+lift if row in (4,5) and (s==-1)==(row==4) else
      12+phase if row in (6,7) else 3-lift)
  dx=38+(6 if row in (2,3,6) else lift)
  P(ink,11,2,24,-5,dx,dy,dx+8,dy+15,dx-9,dy+24,20,20,11,14)
  P(v1,13,2,24,-2,dx,dy+1,dx+5,dy+14,dx-9,dy+21,21,18,14,12)
  P(v3,14,3,25,0,dx,dy+4,27,11,17,8)
  P(v0,18,11,dx-1,dy+8,dx-5,dy+18,21,15)
  P(ink,10,3,20,-9,30,-7,34,1,27,11,15,9)
  P(g1,12,3,21,-7,29,-5,32,0,26,9,16,7)
  P(g3,12,3,21,-7,29,-5,24,-4,17,4);P(v1,16,4,24,-4,30,0,26,7)
  P(e[2],21,3,25,-1,27,1,25,4)
  bell(s,64+s*dx,y+dy+13,e,row==6)
 # Silver fractured death mask, black eye void, copper horns.
 for s in (-1,1):
  P,L=side(s,64,y)
  P(ink,0,-31,12,-28,21,-36,20,-21,14,-16,12,-5,0,7)
  P(m1,0,-29,11,-26,19,-32,17,-21,12,-16,10,-5,0,4)
  P(m3 if s==-1 else m2,0,-28,10,-24,16,-28,14,-21,9,-16,6,-6,0,2)
  P(g0,12,-24,20,-32,24,-43,25,-26,16,-13,12,-14)
  P(g2,13,-24,20,-30,23,-37,22,-27,16,-17)
  L(g3,13,-23,20,-29,23,-36)
  P(v0,0,-16,12,-19,8,-12,0,-8);L(e[2],2,-13,7,-15,9,-15)
  L(m1,3,-22,6,-24,9,-24);L(v0,2,-3,4,-7,7,-9)
 l(v0,61,y-29,66,y-23,62,y-18,64,y-14,63,y-8,66,y-5,64,y+4)
 l(g2,64,y-30,67,y-23,64,y-20)
 # Pupil expands only when the shell can be hit.
 h=10 if row in (6,7) else 7
 for s in (-1,1):
  P,L=side(s,64,b)
  P(ink,0,-10,10,-12,20,-9,14,8,2,17,0,18)
  P(g1,0,-8,17,-9,13,6,0,16);P(g3,0,-6,16,-8,11,-3,0,14)
  P(v0,0,-6,12,-6,10,4,0,12)
 o(ink,64,b,h+3);o(e[0],64,b,h+1)
 a=1+k//3 if row in (0,1) else h-1
 o(e[2],64,b,h,a);o(e[3],64,b,h-2,max(0,a-2))
 if a>=5:
  o(v0,64,b,2,a-1);r(e[3],63,b-a,2,3)
 if row==6:
  l(g3,55,b-4,50,b-13,44,b-15,40,b-22,w=2);l(g3,71,b-7,79,b-12,82,b-19,w=2)
  p(e[3],64,b-13,65,b-1,79,b,65,b+1,64,b+12,63,b+1,49,b,63,b-1)
 for j in range(8):
  ax=64+(-1)**j*rnd.randrange(17,55);ay=14+(rnd.randrange(86)-k*2)%86
  spark(ax,ay,e[2] if j%2 else g3,1 if j%3 else 2)
 if row==7:
  old=im.copy();plane(128,120)
  for j in range(0,120,4):
   for i in range(0,128,4):
    if rnd.randrange(7)<k: continue
    im.alpha_composite(old.crop((i,j,i+4,j+4)),(i+rnd.randint(-1,1)*k,j-rnd.randint(0,2)*k))
  for _ in range(3+k*3): spark(rnd.randrange(10,118),rnd.randrange(20,100),rnd.choice([g2,g3,m3]),1)
  o(g2,64,95,4);p(g3,58,95,60,92,60,87,64,84,68,87,68,92,70,95)
 return im

def field(dawn):
 rnd=random.Random(617);rand=rnd.randrange
 sky=['#222544','#32395e','#4c5577','#646287','#87688c','#aa7482','#d49383']
 if dawn: sky=['#544779','#7a618e','#ad7996','#e0908f','#f5ae87','#ffce93','#ffe0a2']
 plane(597,336,sky[0]);mid=298
 for i,c in enumerate(sky):r(c,0,54+i*15,597,165)
 for j in range(44):
  x=rand(597);y=rand(62,142);w=rand(10,65);c=sky[(y-60)//15]
  o(c,x,y,w,rand(1,5));r(c,x-w-8,y+1,w+20,2)
 for j in range(3):
  col=(['#966884','#785674','#544664'] if dawn else ['#685978','#534d6c','#434462'])[j]
  x=-30
  while x<600:
   w=rand(32,108); h=rand(22,51);y=152+j*14
   p(col,x,y,x+w//4,y-h//3,x+w//2,y-h,x+2*w//3,y-h*3//4,x+w,y,x+w,228,x,228)
   l(sky[j+2],x+w//4,y-h//3,x+w//2,y-h,x+w//2+7,y-h+7)
   x+=w//2
 # Bell towers and stepped roofs beneath an aqueduct. No flat dramatic lights in playable zone.
 for j in range(2):
  for x in range(22,590,24):
   x+=rand(7);y=rand(120,169)+j*12; w=rand(7,15);c=['#444160','#333551'][j]
   r(c,x-w,y,w*2,209-y);p(c,x-w-4,y,x,y-17,x+w+4,y)
   l('#91647b',x-w-2,y-2,x,y-17,x+w+3,y-2)
   if x%3==0: l(c,x,y-17,x,y-28);o('#bc8384',x,y-28,1)
   for v in range(y+2,199,9):
    for z in range(x-w+3,x+w-2,6):
     lit=rand(7);r((g3 if dawn else '#c08271') if lit<3 else '#554464',z,v,2,4)
 for x in range(0,615,33):
  r('#30334f',x,180,34,6);r('#25283e',x,184,8,27)
  p('#30334f',x+8,184,x+13,184,x+8,192);p('#30334f',x+33,184,x+26,184,x+33,192)
  l('#7c6081',x,180,x+32,180)
 # Floor: irregular locked ashlar with a soft long band in the centre.
 r('#242740',0,199,597,137);r('#765674',0,198,597,2);r('#413a58',0,202,597,3)
 for y,y1 in zip([206,216,231,251,276,308],[216,231,251,276,308,336]):
  x=-rand(24,105)
  while x<597:
   w=rand(55,127);h=y1-y;z=round((x-298)*h*.0018);c=rnd.choice(['#3d3c58','#383951','#3d3a56','#37374f'])
   p(c,x,y,x+w-2,y,x+w-2+z,y1-2,x+z,y1-2);l('#4a4762',x+3,y,x+w-3,y)
   for _ in range(4):r('#45425d',x+rand(6,w-12),y+rand(2,h-2),rand(1,10),1)
   x+=w
 for rad in [75,85,161,170,178]:
  d.ellipse((mid-rad,250-rad//4,mid+rad,250+rad//4),outline='#5b5268',width=1)
 for j in range(24):
  a=math.tau*j/24; x=mid+round(165*math.cos(a));y=250+round(41*math.sin(a))
  p('#6a576a',x-7,y,x,y-3,x+7,y,x,y+3);r('#3a3a53',x-2,y,5,1)
 # Bronze gongs in the side towers and heavy chains anchor the composition.
 for s in (-1,1):
  P,L=side(s,mid,0)
  for a,z in ((180,151),(237,134)):
   x=mid+s*a
   for y in range(8,z-20,7):
    o('#2f253d',x,y,2,5);o('#80556a',x-1,y,1,3);r('#241d34',x,y-2,1,4)
   o('#44324d',x,z-22,6);o('#ba7967',x,z-22,3)
   P('#261e36',a-15,z+14,a-11,z+5,a-10,z-11,a-4,z-20,a+4,z-20,a+10,z-11,a+11,z+5,a+15,z+14)
   P('#795268',a-12,z+11,a-7,z-12,a-2,z-18,a+5,z-15,a+10,z+11)
   P('#49314f',a-4,z+10,a-2,z-16,a+4,z-14,a+10,z+10)
   L('#c88870',a-10,z+7,a-6,z-10,a-2,z-16)
   o('#e69863' if dawn else '#ab6960',x,z+14,4);r(ink,x-14,z+10,29,4);r('#dda071' if dawn else '#ac756e',x-13,z+11,27,1)
   if dawn:spark(x,z+15,g3,4)
  for a in (198,265):
   x=mid+s*a
   r('#29263f',x-13,0,27,207);r('#4f405f',x-10,0,17,202);r('#72506c',x-8,0,3,202)
   for y in [73,91,159,181,191]:
    r('#241f39',x-18,y,37,10);r('#54405a',x-16,y+1,33,5);r('#b77967',x-15,y+1,30,1)
   P('#30263d',a-8,125,a,100,a+8,125,a,153);P('#a56d64',a-4,125,a,109,a+4,125,a,142)
   L('#ecad75',a,117,a,133)
  P('#2a263f',163,0,298,0,298,195,277,122,252,63,212,51,163,37)
  for a in range(0,151,10):
   y=int(67+32*math.sin(a/150*math.pi));x=mid+s*(143+a)
   o('#35253b',x,y,6,3);o('#af726c',x,y-1,4,1)
  P('#24233b',205,336,234,317,256,317,277,292,298,287,298,336)
  P('#272339',0,336,0,327,94,325,120,315,149,319,172,313,207,336)
  L('#785373',0,327,94,325,120,315,149,319,172,313,207,336)
  for j in range(32):
   dx=rand(246,300); y=rand(291,338);P('#30273d',dx,y,dx+rand(-17,8),y-rand(8,28),dx+4,y)
   if j%3==0:spark(mid+s*dx,y-20,g2 if dawn else '#91566d',1)
 return im.convert('RGB').resize((1194,672),0)

def render():
 a=Image.new('RGBA',(2048,1920));poses=Image.new('RGB',(1024,480),'#393854');pictures=[]
 for mode in (False,True):
  bg=field(mode);bg.save(out/('dawn.png' if mode else 'twilight.png'))
  if not mode:base=bg
 for j in range(8):
  for k in range(8):
   f=actor(j,k).resize((256,240),0);assert f.getbbox() and f.getbbox()[0]>0 and f.getbbox()[2]<256, (j,k,f.getbbox())
   a.paste(f,(256*k,240*j));g=(bg if j==7 and k>4 else base).copy()
   x,y=(620,444) if j==4 else (755,444) if j==5 else (620,500)
   g.paste(f,(x-128,y-228),f);pictures.append(g.crop((300,176,972,600)))
   if k==5: poses.paste(f,(j%4*256,j//4*240),f)
 a.save(out/'silencer.png');poses.save(here/'poses.png');pictures[0].save(here/'phases.webp',save_all=True,append_images=pictures[1:],lossless=True,duration=94,loop=0)
 plane(144,32);o((14,13,30,88),72,16,70,14);o((14,13,30,130),72,16,46,9);im.save(out/'shade.png')
 plane(72,72);d.ellipse((1,2,70,69),outline='white',width=2);d.ellipse((6,7,65,64),outline=(255,255,255,95),width=2);im.save(out/'ring.png')
 print('64 frames, two skies, ground sprites')
if __name__=='__main__': render()
