"""Old tower, S2. Editable integer pixel masks; no image inputs to the background."""
from pathlib import Path
from PIL import Image, ImageDraw
from random import Random
from math import sin, cos, pi, atan2, sqrt, hypot, floor
import struct, zlib

OUT=Path(__file__).resolve().parent
W,H=597,336
C=298
FULL=(W*2,H*2)
R=Random(31404)
pick,ri=R.choice,R.randint
layers={}
def layer(name):
    global im,d
    im=layers[name]=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(im)
def ramp(hexes):return ['#'+c for c in hexes.split()]
def box(a,b,c,e,k):d.rectangle((a,b,c,e),k)
def pt(x,y,k):d.point((x,y),k)
def path(pts,k,w=1):d.line(pts,k,width=w,joint='curve')
def pg(pts,k):d.polygon(pts,k)
def oval(x,y,rx,ry,k):d.ellipse((x-rx,y-ry,x+rx,y+ry),k)
def line(x,y,a,b,k,w=1):path([(x,y),(a,b)],k,w)
def ring(x,y,r,k,w=1):d.ellipse((x-r,y-r,x+r,y+r),outline=k,width=w)
def coord(x,y,a,r,z=None):return (round(x+r*cos(a)),round(y+(r if z is None else z)*sin(a)))
def mirror(pts,x=C):return [(x+i,j) for i,j in pts]+[(x-i,j) for i,j in reversed(pts)]
def cover(x,y,w,h,k):box(x,y,x+w-1,y+h-1,k)
def bolt(x,y,mat):
    oval(x,y+1,2,2,mat[0]);oval(x,y,2,2,mat[2]);oval(x,y,1,1,mat[4]);line(x-1,y-1,x,y-1,mat[6]);pt(x-1,y,mat[5])

# The darkest values belong to the passage and near-frame leaves, not the arena.
S=ramp('202035 2b2944 353450 414364 51567a 626e90 7688a0 93a6b3 b9c4c2 e3d5b8')
N=ramp('201b32 272442 302e56 363d70 41548b 506da7 6596c5 99bed6 c4e1da')
B=ramp('371e2d 552c34 753c39 995139 bf713c dd9547 f4bb63 ffdd8c ffe7ae')
T=ramp('232338 353049 4a3c4b 664c4c 835f4b a57a53 cb9e69 e2bf81')
J=ramp('202239 223245 24474c 2d5a53 357359 5a9158 8ca952 b6c458 d9d975')
F=ramp('615966 6f666e 7d7477 8a807e 948985 9a908b a1968f a99e95 b1a69a b8ac9e c5b5a1')
P=ramp('54334a 783744 963f40 c1503b e27546 f5a45b ffd678')

layer('00-dusk')
for y,c in [(0,'7769a0'),(27,'9b7fab'),(47,'c493a4'),(61,'e79988'),(74,'f9ae80'),(86,'ffc880'),(101,'ffda93')]:
    box(0,y,W-1,190,'#'+c)
def cloud(x,y,w,h):
    for _ in range(15):
        a=ri(x,x+w); b=ri(y-h,y); l=ri(3,22)
        line(a,b,a+l,b,'#ffcb91');line(a+2,b+1,a+l+ri(1,6),b+1,'#ffe0a2')
    for _ in range(6):
        a=ri(x,x+w-22);b=ri(y-h,y);oval(a,b,ri(8,20),ri(1,4),'#ffce9a')
    line(x+3,y+3,x+w-4,y+3,'#ffe8ad',2)
for a in [(47,69,58,7),(121,85,66,9),(445,79,49,6),(492,63,56,9)]:cloud(*a)
oval(468,93,13,13,'#ffe5a3');oval(468,93,10,10,'#fff0ba')
for x,y,s in [(100,90,1),(115,84,2),(127,90,1),(503,98,1),(510,89,1)]:
    path([(x-2*s,y-s),(x,y+1),(x+2*s,y-2*s)],'#865977')

def ridge(points,base,cap,shade):
    contour=[]
    for (x0,y0),(x1,y1) in zip(points,points[1:]):
        for x in range(x0,x1,2):
            y=round(y0+(y1-y0)*(x-x0)/(x1-x0))+ri(-1,1)
            contour.extend([(x,y),(x+1,y)])
            box(x,y,x+1,182,base)
            if y1<y0:box(x,y,x+1,y+ri(1,4),cap)
            elif x%6:box(x,y,x+1,y+ri(5,9),shade)
    path(contour,cap)
ridge([(0,132),(60,96),(80,113),(104,99),(113,102),(139,88),(180,112),(398,127),(448,86),(482,115),(500,103),(519,109),(554,94),(600,121)],'#b4778a','#e99c89','#a26b89')
ridge([(0,132),(74,103),(100,122),(127,114),(144,108),(199,117),(410,108),(470,128),(511,111),(533,115),(560,93),(600,127)],'#856583','#af7581','#796286')

layer('01-hillside')
def pine(x,y,h,mat):
    line(x,y-h,x,y,mat[0]);
    for i in range(6):
        w=max(2,round(h*(i+3)*.032)); t=y-h+int(i*h*.14)
        pg([(x,t),(x+w,t+h//4),(x+1,t+h//5),(x,t+h//4),(x-w,t+h//4)],mat[0]);line(x,t,x-w,t+h//4,mat[1]);line(x-1,t+3,x-w+2,t+h//4,mat[1])
for i in range(112):pine(ri(0,596),ri(138,154),ri(9,26),['#59557a','#6c6282'])
def house(x,y,w,h):
    cover(x-w,y,2*w,h,'#69506a');cover(x-w,y,w,h,'#956170');cover(x-w,y+3,w,1,'#d28465')
    for i in range(x-w+2,x+w-1,4):cover(i,y+5,2,3,pick(['#ffd68b','#ba785f','#574763']))
    pg(mirror([(0,y-w),(w-2,y-2),(w+3,y-3),(w+1,y),(0,y+1)],x),'#473f60')
    pg([(x,y-w),(x-1,y-2),(x-w-1,y-2)],'#c56757');path([(x-w-2,y-3),(x-w,y-3),(x,y-w),(x+w,y-3)],'#f39859');
    line(x,y-w-4,x,y-w,'#7a4e64');pt(x,y-w-4,'#ffd693')
for a in [(71,140,12,30),(101,133,12,35),(130,127,8,37),(91,149,10,19),(142,151,13,18),(453,140,7,18),(483,134,13,24),(517,129,8,28),(505,145,10,21)]:house(*a)
for x in [57,75,118,136,151,427,449,469,504,530]:pine(x,164,ri(22,45),['#383c61','#655172'])

# Stonework: each course is dressed independently. The exposed upper bevel and
# occasional broken corners preserve one-pixel gaps; shaded foot faces sit flush.
def slab(x,y,r,b,t=5,m=S):
    if r-x<6 or b-y<4:return box(x,y,r,b,m[t-1])
    a=pick([1,1,2,3]);u=ri(1,2)
    pg([(x+a,y),(r-u,y),(r,y+u),(r,b-1),(r-1,b),(x+1,b),(x,b-1),(x,y+a)],m[t-1])
    pg([(x+a,y),(r-u,y),(r-1,y+u),(r-1,b-2),(r-3,b-1),(x+1,b-1),(x,y+a)],m[t])
    line(x+a,y,r-u,y,m[t+1]);line(x,y+a,x+a,y,m[t+2]);line(x,y+a,x,b-2,m[t+1]);
    if r-x>13:
        ex=ri(x+4,r-5);line(ex,y,ex+ri(2,4),y,m[t]);line(x+a+1,y,x+ri(4,6),y,m[t+2])
        if ri(0,2):
            ex=ri(x+2,r-5);yy=ri(y+2,b-2);line(ex,yy,ex+ri(1,3),yy,m[t-1]);line(ex,yy+1,ex+1,yy+1,m[t+1]);pt(ex+3,yy-2,m[t-1])
        if not ri(0,2):
            ex=ri(x+3,r-5);pg([(ex,b-1),(ex+3,b-3),(min(r-1,ex+6),b-3),(min(r,ex+8),b-1)],m[t-1]);line(ex+2,b-2,ex+3,b-3,m[t-2])
def stones(x,y,r,b,h=12,v=5):
    box(x,y,r,b,S[v-3]);j=0
    for yy in range(y,b+1,h):
        xx=x; t=min(6,v+(1 if yy<44 else 0)-(1 if yy>150 else 0))
        while xx<=r:
            end=xx+ri(20,32) if xx!=x or j%2 else xx+ri(10,17)
            if end>r-9:end=r
            slab(xx,yy,end-1,min(b,yy+h-2),t+pick([-1,0,0,0,1]));xx=end+1
        j+=1
def arch(x,y,r,b,k):
    oval(x,y,r,r,k);box(x-r,y,x+r,b,k)
def band(x,y,r,outer,n,m=S,t=5):
    for i in range(n):
        a=pi+i*pi/n; b=a+pi/n
        v=t+pick([-1,0,0,0,1]); p=[coord(x,y,ang,rad) for ang,rad in [(a,r),(a,outer),((a+b)*.5,outer),(b,outer),(b,r),((a+b)*.5,r)]]
        pg(p,m[v]);path([p[5],p[0],p[1]],m[v-2]);path(p[1:4],m[v+2]);line(*p[3],*p[4],m[v-1]);line(*p[4],*p[5],m[v-2]);line(*p[0],*p[1],m[v-3]);
        if i%3==1:line(*coord(x,y,a+.06,r+2),*coord(x,y,a+.06,r+4),m[v+1])
def ledge(x,r,y,m=S,t=5):
    for j,col in enumerate([t-3,t+2,t+1,t,t-2,t-3,t-1,t-2]):line(x+(1 if j==0 else 0),y+j,r-(1 if j==0 else 0),y+j,m[col])
    for i in range(x+10,r-2,19):line(i,y+1,i,y+3,m[t-1]);line(i+1,y+1,i+1,y+2,m[t+2])

layer('02-blue-ashlar')
stones(0,0,596,187)
for x in (110,486):
    arch(x,103,50,152,S[1]);arch(x,103,49,152,S[3]);arch(x,103,47,152,S[2]);arch(x,103,45,151,S[1]);
    arch(x,103,42,145,(0,0,0,0));band(x,103,49,61,17)
    for f in (-1,1):
        c=x+54*f;stones(c-5,103,c+6,150,10);ledge(c-8,c+8,100);ledge(c-7,c+8,139)
    ledge(x-65,x+65,146)
    for i in range(-43,46,11):
        xx=x+i;box(xx-2,135,xx+2,146,S[2]);line(xx-1,135,xx-1,145,S[5]);line(xx,136,xx,144,S[4]);cover(xx-3,136,7,2,S[3]);cover(xx-3,144,7,2,S[4])
    ledge(x-49,x+49,130,S,4)
    for i in range(-41,42,18):
        xx=x+i;pg([(xx-4,155),(xx+4,155),(xx+4,161),(xx,164),(xx-4,161)],S[2]);line(xx-3,155,xx-3,160,S[5]);line(xx-2,160,xx,162,S[4])
ledge(0,596,14);ledge(0,596,171,S,4)
for x in range(-5,595,32):slab(x,179,x+30,186,pick([3,4]))

layer('03-portal')
stones(212,0,384,181,14,4)
arch(C,116,68,187,S[1]);arch(C,116,64,185,S[3]);arch(C,116,61,185,S[2]);arch(C,116,58,185,S[0]);
band(C,116,67,80,21,S,5)
for r,k in [(67,S[1]),(65,S[6]),(64,S[4]),(61,T[4]),(60,T[2])]:
    d.arc((C-r,116-r,C+r,116+r),180,360,k)
for f in (-1,1):
    for i in range(5):
        x=C+f*(36+i*5);box(x-2,120-4*i,x+2,183,T[1]);line(x-2,125-4*i,x-2,181,T[2]);line(x+1,120-4*i,x+1,181,T[0])
    for y in (136,162):
        x=C+f*46;box(x-12,y,x+12,y+4,S[0]);line(x-12,y,x+12,y,S[3]);
        for j in (-7,7):pt(x+j,y+2,T[5])
    c=C+f*73;stones(c-6,116,c+6,183,12,5);ledge(c-8,c+8,111);ledge(c-8,c+8,163,S,4)
    for dx,k in [(67,S[1]),(65,S[5]),(64,S[4]),(61,T[4]),(60,T[2])]:line(C+f*dx,116,C+f*dx,181,k)
# cool, dim passage. Beyond lies a second, much smaller, carved arch.
arch(C,149,33,183,S[1]);arch(C,149,29,181,S[0]);arch(C,149,25,180,N[1]);
for y in range(138,173,9):
    for j in range(-1,2):slab(C+16*j-7,y,C+16*j+7,y+7,2,S)
for i in range(5):
    l=37+i*6;yy=170+i*4;line(C-l,yy,C+l,yy,S[3+i//3]);line(C-l,yy+1,C+l,yy+1,S[2]);line(C-l,yy+2,C+l,yy+2,S[1]);line(C-l,yy+3,C+l,yy+3,S[1]);
    for j in range(-l+5,l,17):pt(C+j,yy,S[2]);

layer('04-piers')
for x in (18,194,402,578):
    edge=x<50 or x>550
    w=16 if edge else 14
    box(x-w-2,0,x+w+3,185,S[1]);stones(x-w,0,x+w,184,16,5)
    for dx in [-w,w-2]:
        a=x+dx;box(a,0,a+2,177,S[4]);line(a,0,a,176,S[7]);line(a+2,0,a+2,177,S[2])
        for y in range(4,177,16):line(a,y,a+2,y,S[3]);line(a,y+1,a+1,y+1,S[6])
    for y in (22,49,143,169):ledge(x-w-3,x+w+3,y,S,5 if y<100 else 4)
    slab(x-w-2,177,x+w+2,185,4)
    if edge:
        # Hanging cloth; a narrow brass-woven return and a notched, frayed point.
        line(x-15,58,x+16,58,B[0],4);line(x-15,57,x+16,57,B[5]);
        flag=[(x-12,58),(x+12,58),(x+12,119),(x+9,115),(x+9,122),(x+5,128),(x+3,127),(x,135),(x-7,125),(x-7,118),(x-9,122),(x-12,117)]
        pg(flag,N[2]);path(flag+[flag[0]],N[0]);box(x-8,60,x-5,116,N[3]);box(x-4,60,x+3,118,N[4]);box(x+4,60,x+7,118,N[3]);
        path([(x-10,59),(x-10,114),(x,127),(x+7,117),(x+8,110),(x+10,110),(x+10,59)],T[5]);
        for i in (-8,-4,3,8):line(x+i,58,x+i,63,N[5]);
        for i in (-1,1):
            path([(x,76),(x+7*i,90),(x,104),(x+4*i,90),(x,84)],T[6]);line(x-1,81,x+1,81,T[6]);
            path([(x,109),(x+5*i,105),(x+5*i,108),(x,114)],T[5]);
        bolt(x,90,B);bolt(x-15,57,B);bolt(x+15,57,B)
    else:
        # Tall recessed gear beds.
        box(x-9,0,x+9,140,S[1]);line(x-10,0,x-10,140,S[3]);line(x+10,0,x+10,140,S[6]);
        for j in (-6,0,6):
            v=x+j;box(v-1,0,v+1,140,T[2]);line(v,0,v,140,T[4]);line(v-1,0,v-1,140,T[5]);
        for y in (18,66,110,136):
            cover(x-10,y,21,4,T[1]);line(x-9,y,x+9,y,T[5]);line(x-9,y+2,x+9,y+2,T[3]);
        for i in (-1,1):line(x+i*7,153,x+i*7,163,S[3],2)
        pg([(x,152),(x+4,157),(x,162),(x-4,157)],S[2]);line(x,154,x,160,T[4]);line(x-2,157,x+2,157,T[5])

layer('05-winding')
def gear(x,y,r,teeth,m=B,phase=0):
    teethpts=[];z=round(.20*r)
    for i in range(teeth):
        for da,t in [(-.25,r),(-.20,r+z),(.20,r+z),(.25,r)]:
            teethpts.append(coord(x,y,(i+da)*2*pi/teeth+phase,t))
    for i in range(0,len(teethpts),4):
        pts=teethpts[i:i+4];pg(pts,m[3]);path(pts,m[1]);line(*pts[1],*pts[2],m[5] if pts[1][1]<y else m[2]);
    for i in range(6):
        a=pi*i/3+phase;p=coord(x,y,a,r-1);line(x,y,*p,m[1],max(3,r//3));line(x,y,*p,m[3],max(1,r//3-2));line(x-1,y-1,p[0]-1,p[1]-1,m[5]);
    ring(x,y,r,m[0],z+2);ring(x,y,r-1,m[3],z);ring(x,y,r-1,m[4]);
    for k in range(4):d.arc((x-r+1+k,y-r+1+k,x+r-k-1,y+r-k-1),202,310,m[5] if k==0 else m[4]);
    oval(x,y,z+2,z+2,m[0]);oval(x,y,z+1,z+1,m[4]);bolt(x,y,m)
for x in (194,402):
    f=1 if x<C else -1
    gear(x-6*f,115,10,10,T,.2);gear(x,85,17,14,B,.13*f);gear(x+f,56,9,9,T,.1)
    path([(x,85),(x+f*10,70),(x+f*29,70),(x+f*40,61)],T[0],6)
    path([(x,84),(x+f*10,69),(x+f*29,69),(x+f*40,60)],T[4],3)
    path([(x,83),(x+f*10,68),(x+f*29,68),(x+f*40,59)],T[6]);bolt(x,85,B);bolt(x+f*28,69,B)

layer('06-glazed-roof')
# A sprung canopy. Courses roll toward the viewer and curl up at both finials.
def eave(x):return 49-round(12*(abs(x-C)/99)**5)
for x in range(C-98,C+99):
    y=eave(x)
    line(x,0,x,y+10,N[0]);line(x,y+4,x,y+8,T[2]);line(x,y+2,x,y+4,T[1]);line(x,y,x,y+1,N[1]);
    pt(x,y+6,T[4]);pt(x,y+3,T[5]);pt(x,y+9,N[2])
for x in range(C-93,C+96,8):
    y=eave(x);cover(x-2,y+3,5,7,T[0]);cover(x-1,y+4,3,4,T[3]);pt(x-1,y+4,T[6]);line(x-2,y+8,x+2,y+8,T[5]);
for row in range(8):
    # shingle strips follow the same pitch; each rib has a dark return.
    w=58+row*5;wy=-12+row*7
    for j in range(-11,11):
        t=pick([4,4,5,5,6]);a=round(j*w/11);b=round((j+1)*w/11)
        for dx in range(a,b):
            x=C+dx;bottom=wy+9+eave(x)-49
            cover(x,bottom-8,1,9,N[t-1]);line(x,bottom-5,x,bottom-2,N[t]);pt(x,bottom-1,N[t-2]);pt(x,bottom,N[2]);
            if dx==a:line(x,bottom-7,x,bottom-1,N[2]);
            if dx==a+1:line(x,bottom-6,x,bottom-2,N[t+1]);
            if dx==a+2:line(x,bottom-6,x,bottom-5,N[6]);
for f in (-1,1):
    pts=[(C+f*x,y) for x,y in [(51,-6),(58,9),(68,21),(83,32),(95,36),(99,34)]]
    for w,col in [(9,T[0]),(7,B[2]),(5,B[3]),(3,B[5]),(1,B[7])]:path(pts,col,w)
    x=C+99*f;y=33
    for r,k in [(6,0),(5,3),(4,5),(3,6),(2,2)]:oval(x,y,r,r,B[k])
    pt(x-1,y-1,B[7]);bolt(x-12*f,36,B)
for dx in range(-97,98):
    x=C+dx;y=eave(x);line(x,y-3,x,y+1,B[1]);pt(x,y-2,B[5]);pt(x,y-1,B[3]);pt(x,y,B[2]);
for j in range(-11,12):
    x=C+round(j*8.5);y=eave(x);oval(x,y-2,3,3,N[1]);oval(x,y-2,2,2,N[4]);line(x-1,y-4,x+1,y-4,N[7]);pt(x-1,y-3,N[6]);pt(x,y-2,N[2]);

# Fixed beam and opposed windlasses. Both variants attach to the same pin.
layer('07-yoke')
for f in (-1,1):
    path([(C+f*39,56),(C+f*43,72),(C+f*61,88)],T[0],7)
    path([(C+f*39,56),(C+f*43,72),(C+f*61,88)],T[4],4)
    path([(C+f*39,56),(C+f*43,71),(C+f*61,87)],T[6])
    x=C+f*43;cover(x-3,55,7,19,T[1]);cover(x-1,55,3,19,T[4]);line(x-1,55,x-1,73,T[6]);
box(C-46,66,C+46,74,T[0]);ledge(C-45,C+45,66,T,4)
for i in (-42,-35,-9,-4,4,9,35,42):
    x=C+i;cover(x-2,65,5,11,B[0]);cover(x-1,65,3,10,B[3]);line(x-1,66,x-1,72,B[5]);bolt(x,70,B)
for i in range(-3,4):
    cover(C+i*4-2,58,4,6,T[2]);line(C+i*4-2,59,C+i*4-2,63,T[5]);
bolt(C,62,B)

def bell(ready):
    m=B if ready else ramp('221c31 302239 413042 59404a 765358 916857 aa805f bc986c c5a379')
    # Turned bronze: the shell is defined by the right hand profile below.
    # The left hand rim catches the opening; the right reflects the cooler wall.
    for f in (-1,1):
        x=C+f*4;oval(x,78,5,6,m[0]);ring(x,78,4,m[5],2);line(x-3,76,x-2,75,m[7])
    cover(C-5,74,11,7,m[2]);cover(C-3,74,7,7,m[4]);line(C-2,75,C-2,80,m[7]);
    profile=[(79,7),(80,10),(81,13),(83,15),(86,17),(89,18),(91,19),(94,18),(101,19),(107,20),(111,22),(115,24),(117,27),(120,28)]
    pg(mirror([(r,y) for y,r in profile]),m[0]);
    for (y0,w0),(y1,w1) in zip(profile,profile[1:]):
        for y in range(y0,y1):
            w=round(w0+(w1-w0)*(y-y0)/(y1-y0))-1
            for u in range(-w,w+1):
                t=u/w
                # quantised response of a round surface, plus the three cast bands
                a=sqrt(max(0,1-t*t));v=round(3+2.8*(a*.83-t*.56))
                if -.74<t<-.51:v+=1
                if .43<t<.67:v-=1
                if .88<t<1:v+=1
                if t<-.9:v-=1
                if y>103:v-=1
                if y in (79,85,91,108,113,117):v+=1
                if y in (87,93,110,115):v-=2
                if y in (88,94,111,116):v-=1
                if y<82:v-=1
                pt(C+u,y,m[min(8,max(1,v))]);
    for r,k in [(28,0),(27,4),(26,5),(25,2),(24,1),(22,0)]:oval(C,120,r,round(r*.21),m[k])
    d.arc((C-26,115,C+26,124),70,166,m[7]);
    for off in (-14,-7,0,7,14):
        x=C+off;y=100+(abs(off)//7);s=5 if not off else 3
        pts=[(x,y-s),(x+s-1,y),(x,y+s),(x-s+1,y),(x,y-s)];path([(a,b+1) for a,b in pts],m[3]);path(pts,m[6 if ready else 5]);pt(x,y,m[7]);
    for j in range(5):line(C-14+j*7,84,C-13+j*7,84,m[6]);
    line(C-14,96,C-14,101,m[7]);line(C-13,96,C-12,96,m[8]);

    cover(C-1,118,3,9,m[2]);line(C-1,118,C-1,126,m[5]);oval(C,126,4,4,m[0]);oval(C,126,3,3,m[3]);oval(C-1,125,2,2,m[5]);line(C-2,125,C-1,124,m[7]);
    if ready:
        cover(C-1,129,3,14,P[2]);
        for j in range(130,143,3):line(C-1,j+1,C+1,j,P[5]);
        for j in (-1,1):
            p=[(C,143),(C+5*j,139),(C+7*j,140),(C+7*j,143),(C+j,144),(C+4*j,148),(C+2*j,154)];path(p,P[2],3);path(p,P[4]);
        bolt(C,143,m);cover(C-1,146,3,7,m[4]);line(C-1,146,C-1,151,m[6]);
    else:
        cover(C-25,114,51,6,T[0]);cover(C-24,115,49,3,S[3]);line(C-24,115,C+24,115,S[5]);
        for i in (-20,-9,9,20):bolt(C+i,117,T)
        cover(C-4,112,9,10,T[1]);cover(C-3,113,7,8,T[4]);bolt(C,117,T)

layer('08-ivy')
def leaf(x,y,f,v):
    g=[(-1,-1),(0,-2),(2,-2),(4,-1),(4,1),(3,2),(2,4),(0,3),(-1,2)]
    pg([(x+f*i,y+j) for i,j in g],J[v-2]);pg([(x+f*i,y+j-1) for i,j in g[1:8]],J[v-1]);
    line(x,y,x+f*2,y+1,J[v]);line(x+1*f,y-1,x+f*3,y-1,J[v]);line(x+f*1,y-2,x+f*2,y-2,J[v+1]);
def ivy(x,y,w,h,v=5):
    for xx in range(x,x+w,5):
        hh=int(h*(.25+.75*sin((xx-x)/w*pi)*R.random()))
        nodes=[(xx+ri(-2,2),j) for j in range(y,y+hh,3)];
        if len(nodes)>1:path(nodes,J[2],2)
        for a,b in reversed(nodes):
            leaf(a,b,pick([-1,1]),max(3,v-(b-y)//10)+pick([-1,0,0,1]))
    for xx in range(x-4,x+w,4):
        a,b=xx+ri(0,2),y+ri(-3,1);leaf(a,b,pick([-1,1]),v+pick([0,0,1]));
    for j in range(w//17):
        xx=ri(x,x+w);yy=ri(y,y+6)
        for dx,dy in [(-2,-1),(1,-2),(0,2)]:
            oval(xx+dx,yy+dy,1,1,P[2]);line(xx+dx-1,yy+dy-1,xx+dx,yy+dy-1,P[4]);pt(xx+dx-1,yy+dy-1,P[6]);
for a in [(0,4,65,55,5),(61,16,18,11,5),(147,16,27,28,5),(397,1,39,30,4),(501,15,45,20,4),(541,5,62,78,5),
          (34,132,27,43,5),(136,146,34,20,4),(424,145,21,14,5),(504,131,40,36,5),(536,132,21,49,4),(156,177,24,11,4),
          (56,178,33,11,4),(411,175,16,10,4),(488,178,17,8,4)]:ivy(*a)

layer('09-flags')
box(0,187,596,336,F[2]);
for row,(y,h) in enumerate([(187,8),(195,11),(206,13),(219,14),(233,16),(249,18),(267,19),(286,20),(306,21)]):
    x=ri(-44,-5)
    while x<W:
        w=ri(28+row,43+2*row);t=pick([5,6,6,6,7]) if row>1 else 3+row
        box(x,y,x+w,y+h-1,F[t-2]);slab(x,y,x+w-2,y+h-2,t,F)
        for _ in range(ri(1,4)):
            xx=ri(x+3,x+w-10);yy=ri(y+2,y+h-3);line(xx,yy,xx+ri(2,7),yy,F[t+pick([-1,1])])
        x+=w
for x in range(W):
    top=188+(4 if abs(x-C)<70 else 1)+(1 if x%69<24 else 0)
    line(x,187,x,top,S[2]);pt(x,top+1,S[3]);pt(x,top+2,S[4])
for x in range(0,W,33):slab(x,202,x+31,206,4,F)
for y in (204,297):
    for j,t in enumerate([3,6,5,4,6]):line(0,y+j,596,y+j,F[t+int(y>240)]);
    for x in range(3,W,24):
        pg([(x,y+2),(x+3,y),(x+6,y+2),(x+3,y+4)],F[4]);line(x+2,y+2,x+4,y+2,F[7])

# Low relief rosette, from the same town masons. A shallow 2:1 stone inlay.
layer('10-sun-dial')
def radial(a,r):return coord(C,251,a,r,r*.406)
def rim(r,k):
    h=round(r*.406);d.ellipse((C-r,251-h,C+r,251+h),outline=F[k])
for r,t in [(99,4),(98,7),(96,5),(93,5),(89,4),(87,7),(81,4),(79,7),(73,5),(31,5),(26,7),(22,4),(20,7),(16,5)]:rim(r,t)
for i in range(32):
    a=i*2*pi/32
    line(*radial(a,82),*radial(a,95),F[5]);line(*radial(a+.012,82),*radial(a+.012,94),F[7])
    if i%2==0:
        pts=[radial(a+.19,26),radial(a+.06,44),radial(a+.19,76),radial(a+.32,44)]
        pg(pts,F[6]);pg(pts[:3],F[5]);path([pts[0],pts[3],pts[2]],F[7]);
    if i%4==0:line(*radial(a,31),*radial(a,71),F[4])
    if i%8==0:
        p=[radial(a,72),radial(a+.06,87),radial(a,105),radial(a-.06,87)]
        pg(p,F[5]);pg(p[0:3],F[7]);path(p+[p[0]],F[4]);
oval(C,251,13,5,F[5]);oval(C,251,10,4,F[7]);
# A cool blue occlusion ramp fades in whole bands: the middle remains unobstructed.
shade=ramp('48455c 544f65 655e6b 756d75 827a7d 908689 9c928f a39894 b1a699 baa99f c5b5a1')
rgb={tuple(bytes.fromhex(k[1:])):i for i,k in enumerate(F)}
base=layers['09-flags'].load();sun=im.load()
for y in range(192,307):
    for x in range(W):
        dist=min(x,W-1-x)
        c=base[x,y];val=rgb.get(c[:3]);
        if val is None:continue
        # Orthographic receding shadows at abutments and stepped landing.
        a=dist+max(0,238-y)//2
        s=(a<68)+(a<50)+(a<43)+(y<201)+(y>292)
        if y<211 and abs(x-C)<73+(y-188):s+=1
        if 206<y<292 and dist>34:val=max(4,min(8,val))
        if s:base[x,y]=tuple(bytes.fromhex(shade[max(2,val-s+1)][1:]))+(255,)
        else:base[x,y]=tuple(bytes.fromhex(F[val][1:]))+(255,)

layer('11-abutments')
for j in (0,1):
    left=0 if j==0 else 563
    x=left+16
    stones(left,174,left+33,315,15,4)
    for i in range(8):slab(left+1,191+14*i,left+30,203+i*14,pick([4,4,5]))
    for a in range(4):
        u=(33-a if j==0 else 563+a);line(u,186,u,311,S[[1,3,4,3][a]])
    for y in (166,182,285):ledge(left,left+33,y,S,4)
    slab(left,173,left+33,181,4)
    for off in (-8,8):bolt(x+off,178,T)
    ivy(x-13,165,25,23,4)
    for y in (207,266):
        box(x-15,y,x+14,y+4,T[1]);line(x-14,y+1,x+13,y+1,T[4]);line(x-14,y+2,x+13,y+2,T[3]);
        for off in (-11,11):bolt(x+off,y+2,T)

layer('12-fissures')
def fracture(pts,w=1):
    path([(x-1,y+1) for x,y in pts],S[6],w);path(pts,S[0],w)
for p in [[(1,218),(7,221),(12,226),(19,225),(15,234),(20,241),(12,248),(13,254),(6,261),(6,265)],
          [(15,234),(26,230),(27,224),(31,220)],[(565,243),(573,239),(580,239),(576,230),(585,225),(580,215),(584,211)],
          [(580,239),(579,248),(585,251),(582,259),(590,266)]]:fracture(p,2)
for p in [[(13,248),(10,243),(3,241),(0,237)],[(20,241),(27,247),(31,247)],[(16,229),(7,232),(5,229)],[(12,254),(18,255),(22,262)],
          [(580,240),(589,235),(591,230),(596,230)],[(584,251),(592,249),(596,244)],[(576,230),(569,226),(564,228)],[(579,246),(570,252),(566,251)]]:fracture(p)
for x,y in [(16,234),(581,238),(19,242),(577,229)]:
    pg([(x-4,y),(x,y-3),(x+2,y-1),(x+3,y+3),(x,y+2)],S[1]);line(x-3,y,x+1,y-1,S[0]);line(x-1,y+2,x+2,y+3,S[6])

layer('13-foreground')
box(0,305,596,335,S[1]);stones(0,314,596,335,13,3);ledge(0,596,304,S,4);
for x in range(-11,W,26):
    slab(x,312,x+24,319,3);slab(x,303,x+24,306,5);line(x,322,x+25,322,T[3]);
for x in (20,146,450,576):
    slab(x-13,302,x+13,336,3);ledge(x-15,x+15,300,S,4);bolt(x,316,T)
for a in [(0,315,77,44),(38,306,27,18),(114,317,58,28),(172,328,41,15),(423,317,39,31),(465,321,53,28),(547,311,65,42),(571,301,23,15)]:ivy(*a,4)

layer('14-bell-available');bell(True)
layer('15-bell-used');bell(False)

def aseprite(art):
    # RGBA, one frame, normal blend, a lossless ZLIB cel per layer. Keep the
    # common 1194x672 registration and make only the spent bell invisible.
    def chunk(kind,data):return struct.pack('<IH',len(data)+6,kind)+data
    meta=[];pixels=[]
    for n,(name,img) in enumerate(art.items()):
        label=name.encode('utf8');flags=2 if name=='15-bell-used' else 3
        meta.append(chunk(0x2004,struct.pack('<HHHHHHB3xH',flags,0,0,0,0,0,255,len(label))+label))
        cel=struct.pack('<HhhBHh5xHH',n,0,0,255,2,0,*FULL)+zlib.compress(img.tobytes(),8)
        pixels.append(chunk(0x2005,cel))
    parts=meta+pixels;body=b''.join(parts)
    scene=struct.pack('<IHHH2xI',16+len(body),0xf1fa,len(parts),100,len(parts))+body
    header=struct.pack('<IHHHHHIHIIB3xHBBhhHH84x',128+len(scene),0xa5e0,1,*FULL,32,1,100,0,0,0,0,1,1,0,0,2,2)
    (OUT/'battle_tower.aseprite').write_bytes(header+scene)

def export():
    for sub in ('layers','preview','checks'):(OUT/sub).mkdir(exist_ok=True)
    art={name:img.resize(FULL,Image.Resampling.NEAREST) for name,img in layers.items()}
    static=Image.new('RGBA',FULL)
    for name,sprite in art.items():
        sprite.save(OUT/'layers'/f'{name}.png')
        if '-bell-' not in name:static.alpha_composite(sprite)
    static.save(OUT/'preview/base.png')
    for key in ['14-bell-available','15-bell-used']:
        Image.alpha_composite(static,art[key]).save(OUT/'preview'/f'{key.split("-")[-1]}.png')
    aseprite(art)

if __name__=='__main__':export()
