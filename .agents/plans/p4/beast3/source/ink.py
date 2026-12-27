"""Original art for Rift Vale. Draw in whole pixels, x right, y up from the feet."""
from math import sin, cos, pi, atan2, hypot
from PIL import Image, ImageDraw, ImageFilter

K='#19182f'; V='#322744'; V1='#50375c'; V2='#7e5877'
A=('#4a2b43','#8d453e','#cf713a','#f9ad4c','#ffe99a') # bronze
R=('#481f3a','#802637','#bd3837','#f46b46','#ffbc6b') # lacquer
J=('#15334c','#175267','#15847f','#4bcbad','#c5f5bf') # malachite
B=('#202340','#373d62','#57628a','#8e9cb7','#c5d1d3') # basalt
F=('#243459','#235f89','#309fc6','#70ebe1','#e4fffa') # tide
W=('#342e55','#625b84','#9897b6','#d4d1cd','#fff0cc') # pearl
WHITE='#ffffea'

class Ink:
    def __init__(self,w,h):
        self.im=Image.new('RGBA',(w,h)); self.d=ImageDraw.Draw(self.im)
        self.x=w//2; self.y=h-15
    def pts(self,x,y,vertices):
        return [(round(self.x+x+i),round(self.y-y-j)) for i,j in vertices]
    def poly(self,x,y,c,*coords,edge=None):
        vertices=tuple(zip(coords[0::2],coords[1::2]))
        self.d.polygon(self.pts(x,y,vertices),fill=c,outline=edge)
    def stroke(self,x,y,c,w,*coords):
        v=tuple(zip(coords[::2],coords[1::2]))
        self.d.line(self.pts(x,y,v),fill=c,width=w,joint='curve')
    def oval(self,x,y,a,b,c,edge=None):
        self.d.ellipse(self.pts(x,y,[(-a,b),(a,-b)]),c,edge)
    def ball(self,x,y,r,p):
        self.oval(x,y,r,r,p[1],K)
        self.oval(x,y+1,r-1,r-2,p[2]); self.oval(x-1,y+r//3,r-2,r//2,p[3]); self.oval(x-r//3,y+r//2,max(1,r//3),1,p[4])
    def spark(self,x,y,r,c=WHITE):
        self.poly(x,y,c,0,r,1,1,r-1,0,1,-1,0,-r,-1,-1,-r+1,0,-1,1)
    def band(self,x,y,u,v,r,p):
        dx=u-x; dy=v-y; a=atan2(dy,dx); s=sin(a); c=cos(a)
        def seg(off,width,color):
            self.stroke(x-s*off,y+c*off,color,width,0,0,dx,dy)
        seg(0,2*r+3,K); seg(0,2*r,p[1]); seg(r*.2,round(1.4*r),p[2]); seg(r*.62,max(1,r//2),p[3]); seg(r*.74,1,p[4])
    def shard(self,x,y,u,v,t,w,p):
        # Tapered hooked blade/fin, with a crease where the colour changes.
        dx=u-x; dy=v-y; a=atan2(dy,dx); s=-sin(a); c=cos(a)
        i=dx*.48+s*t; j=dy*.48+c*t
        self.poly(x,y,p[1],-s*w,-c*w,i-s*w,j-c*w,dx,dy,i+s*w,j+c*w,s*w,c*w,edge=K)
        self.poly(x,y,p[2],0,0,i,j,dx,dy,i+s*(w-1),j+c*(w-1),s*(w-1),c*(w-1))
        self.stroke(x,y,p[3],2,s*(w-1),c*(w-1),i+s*(w-1),j+c*(w-1),dx,dy)
        self.stroke(x,y,p[4],1,i+s*(w-1),j+c*(w-1),dx,dy)
    def jewel(self,x,y,a,b,p):
        self.poly(x,y,K,-a,0,0,b,a,0,0,-b)
        self.poly(x,y,p[1],-a+1,0,0,b-2,a-1,0,0,2-b)
        self.poly(x,y,p[2],-a+1,0,0,b-2,a-1,0,0,-1)
        self.poly(x,y,p[3],-a+1,0,0,b-2,-1,0,0,2-b)
        self.stroke(x,y,p[4],1,-a+2,0,0,b-3,2,b-5)
    def ring(self,x,y,a,b,p):
        for i,col in enumerate((K,p[1],p[2],p[3],p[1],K)):
            self.oval(x,y,a-i,b-i,None,col)
        self.stroke(x,y,p[4],1,-a+5,b*.48,-a*.56,b-5,-a*.3,b-3)
    def boot(self,x,y,p,s=1):
        def shoe(col,*v): self.poly(x,y,col,*[i*s for i in v])
        shoe(K,-14,0,-14,5,-7,9,-6,15,6,15,10,5,9,0)
        shoe(p[1],-12,2,-12,5,-5,9,-5,14,5,14,7,2)
        shoe(p[2],-12,5,-5,10,-4,13,5,12,3,6)
        shoe(p[3],-11,5,-6,9,2,8,4,6)
        shoe(A[3],-6,12,-5,14,5,14,6,12)
        for off in (-12,-6,0): shoe(W[3],off-2,2,off+1,6,off+3,6,off+4,2)
    def finish(self):
        a=self.im.getchannel('A'); outline=Image.new('RGBA',self.im.size,K)
        outline.putalpha(a.filter(ImageFilter.MaxFilter(5)))
        outline.alpha_composite(self.im); return outline

class Pose:
    def __init__(self,row,i):
        self.i=i; self.row=row; self.t=i/7; self.c=cos(pi*i/4); self.s=sin(pi*i/4)
        self.walk=int(row==1); self.warn=int(row==2); self.hit=int(row==3); self.recover=int(row==4); self.stun=int(row==5)
        self.rise=self.warn*[.06,.22,.42,.68,.83,.95,.97,1][i]
        self.smash=self.hit*[.78,1,1,.99,.99,.97,.96,.95][i]+self.recover*[.94,.88,.7,.49,.29,.14,.05,0][i]
        self.hurt=self.stun*[.8,.98,.95,.81,.76,.68,.38,.1][i]
        self.bob=round((2*self.s if not self.walk else -3*abs(self.s)))
