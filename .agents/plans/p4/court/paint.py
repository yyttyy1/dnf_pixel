"""Original C4 Moon Court artwork. Rebuild with python -B paint.py (Pillow)."""
from pathlib import Path
from random import Random
from math import sin,cos,pi,sqrt
from PIL import Image, ImageDraw, ImageColor

HERE=Path(__file__).resolve().parent
DEST=HERE/'Resources'/'P4'/'court'
W,H=597,336
def c(s): return ImageColor.getrgb('#'+s) if isinstance(s,str) else s
def ramp(s): return [c(x) for x in s.split()]
def mix(a,b,t): return tuple(round(i+(j-i)*max(0,min(1,t))) for i,j in zip(c(a),c(b)))
def box(x,y,r,b,k): d.rectangle((x,y,r,b),c(k))
def line(points,k,n=1): d.line(points,c(k),n)
def poly(points,k): d.polygon(points,c(k))
def dot(x,y,k): d.point((x,y),c(k))
def oval(x,y,r,h,k): d.ellipse((x-r,y-h,x+r,y+h),c(k))
def ring(x,y,r,h,k,n=1): d.ellipse((x-r,y-h,x+r,y+h),outline=c(k),width=n)
def gem(x,y,r,h,k): poly([(x,y-h),(x+r,y),(x,y+h),(x-r,y)],k)
def burst(x,y,r,k):
    line((x-r,y,x+r,y),k);line((x,y-r-1,x,y+r+1),k)
    if r>=3: gem(x,y,2,2,k)

def heavens():
    mx,my,rad=(298,87,36) if boss else (221,73,30)
    sky=ramp('202046 373561 625183 996d8e d68d91 ffb585' if not boss else '191935 282851 444376 5c69a2 7897ba a4c4cf')
    for y in range(184):
        h=min(y/29,4.999); j=int(h)
        tone=mix(sky[j],sky[j+1],round((h-j)*4)/4)
        line((0,y,W,y),tone)
        for _ in range(4):
            x=R.randrange(W); line((x,y,x+R.randint(4,31),y),mix(tone,sky[j],.3))
    for i in range(125):
        x,y=R.randrange(0,W),R.randrange(6,92)
        if i%21==0: burst(x,y,2,'ddc5b4')
        else: dot(x,y,R.choice(['a994b5','ae98bd','796c95']))
    pale='b8e0ee' if boss else 'ffc692'
    for y in range(161):
        for x in range(mx-94,mx+95):
            m=max(0,1-((x-mx)**2+(y-my)**2)**.5/94)
            if m: dot(x,y,mix(im.getpixel((x,y)),pale,m*m*.83))
    for r,col in [(rad+1,pale),(rad,'d9e7e5' if boss else 'ffeecc')]: oval(mx,my,r,r,col)
    for i in range(17):
        x,y=R.randint(-22,22),R.randint(-23,23)
        if x*x+y*y<(rad-6)**2 and x-y<0: oval(mx+x,my+y,R.randint(2,5),R.randint(1,4),mix(pale,'efead8',.57))
    for i in range(26):
        x,y=R.randrange(-100,570),R.randint(35,132)
        if abs(x+38-mx)<49 and y<my+12: continue
        k=mix(im.getpixel((max(x,0),y)),'666598' if boss else '8b6188',.45)
        edge=mix(k,pale,.22)
        w=R.randint(18,92)
        line((x-9,y,x+w+9,y),edge)
        for z in range(6):
            off=R.randint(2,w-2); h=R.randint(1,6); r=R.randint(5,15)
            oval(x+off,y-h,r,h,edge); oval(x+off-2,y-h+1,r,h,k)
        line((x-4,y+1,x+w,y+1),k);line((x+23,y+3,x+w+13,y+3),edge)

def ridge(ys,palette):
    pts=[]
    for (x1,y1),(x2,y2) in zip(ys,ys[1:]):
        for x in range(x1,x2,2):
            y=y1+(y2-y1)*(x-x1)/(x2-x1)+sin(x/5)*1.7+R.random()*1.9
            pts.append((x,int(y)))
    poly(pts+[(600,181),(0,181)],palette[0])
    for i,(x,y) in enumerate(pts[::5]):
        if i%3!=1: poly([(x,y+1),(x+5,y+5),(x+10,y+10),(x+14,y+21),(x-9,y+30),(x-4,y+17)],palette[1])

def spire(x,y,r,h,tone,lit,style):
    box(x-r,y,x+r,184,tone);box(x+2,y,x+r-1,178,lit)
    if style%2==0:
        oval(x,y,r+1,r+2,tone);poly([(x-3,y-r+1),(x,y-h),(x+3,y-r+1)],tone)
    else:
        poly([(x-r-3,y),(x-3,y-h//2),(x,y-h),(x+3,y-h//2),(x+r+3,y)],tone)
        poly([(x,y-h),(x+3,y-h//2),(x+r+2,y-1),(x+2,y-1)],lit)
    line((x,y-h-5,x,y-h+2),tone);dot(x,y-h-5,'ffdbad')
    for z in (1,6): box(x-r-2,y+z,x+r+2,y+z+1,tone)
    for a in range(y+11,169,12):
        for b in range(x-r+2,x+r-1,5):
            line((b,a,b,a+R.randint(1,4)),R.choice([lit,lit,tone,'e2b397' if not boss else '9ba3cc']))

def horizon():
    pp=ramp('b18398 a97c95 966f90 8f6c91 755d82 86688a 594e76 755b7f' if not boss else '6d83ac 61759e 576697 515f91 474e7e 535986 363a64 49507b')
    ridge([(0,103),(75,62),(135,103),(186,99),(235,132),(314,130 if boss else 90),(358,106),(408,73),(454,93),(530,52),(600,98)],pp)
    ridge([(0,63),(136,116),(174,111),(242,151),(310,148 if boss else 116),(374,128),(466,99),(515,114),(600,78)],pp[2:])
    for x in range(0,W,9):
        h=R.randint(133,151);r=R.randint(3,8)
        box(x,h,x+r*2,178,pp[4]);poly([(x-2,h),(x+r,h-r-1),(x+r*2+2,h)],pp[4])
    towers=[(43,98,9,30),(83,107,7,21),(141,123,6,17),(307,119,5,18),(336,101,10,27),(357,85,11,36),(384,109,8,24),(439,124,4,12),(488,100,10,23),(543,90,9,25)]
    if boss: towers=[(86,93,10,27),(138,104,8,19),(157,79,11,38),(177,112,5,20),(412,117,7,23),(437,96,10,40),(454,108,6,19),(531,82,11,24)]
    for i,t in enumerate(towers): spire(*t,pp[4],pp[5],i)
    y=145
    for x in range(-10,W,38):
        box(x,y+2,x+5,175,pp[6]);d.arc((x+2,y+5,x+41,y+51),180,360,pp[6],4)
        box(x-1,y+1,x+38,y+4,pp[6]);line((x-1,y,x+38,y),pp[7]);box(x,y-2,x+5,y+2,pp[6])
    for y in range(166,191):
        line((0,y,596,y),pp[6]);
        for _ in range(10):
            x=R.randint(0,W);line((x,y,x+R.randint(7,36),y),pp[7])

stone=ramp('21213b 2d2c4b 383959 4b4970 625d83 84799a a699a6')
gold=ramp('493652 6c4e58 916354 b88967 e1ad76 f9d692')
def strip(x,y,r,palette):
    for i,k in enumerate(palette): line((x,y+i,r,y+i),k)

def column(x,r):
    t=stone
    box(x-r,0,x+r,183,t[0]);
    for u in range(-r+1,r):
        f=u/r*(1 if x<298 else -1)
        col=1+int(2.9*max(0,1-((f-.51)*.96)**2))
        line((x+u,47,x+u,171),t[col]);
    for u in range(-r+3,r-1,5):
        s=1 if x<298 else -1
        line((x+u,67,x+u,159),t[1]);line((x+u+s,68,x+u+s,158),t[3 if u*s<0 else 4]);
    for y in [53,154]:
        strip(x-r-2,y,x+r+2,[t[0],gold[3],gold[2],gold[1],t[0],t[2],t[0]])
        gem(x,y+3,5,8,t[0]);gem(x,y+3,4,6,gold[3]);gem(x,y+3,2,4,t[2]);dot(x,y+2,gold[5])
    for i in range(3):
        q=r+2+i*3
        strip(x-q,47-i*5,x+q,[t[0],t[4],t[3],t[2],t[0]])
        strip(x-q,161+i*7,x+q,[t[4],t[3],t[2],t[2],t[1],t[1],t[0]])
    box(x-r-7,181,x+r+7,193,t[1]);strip(x-r-9,190,x+r+9,[t[4],t[2],t[0],t[1],t[0]])

def arch(a,b,h):
    half=(b-a)/2
    for x in range(a,b+1):
        f=(x-a)/half-1
        y=int(78-sqrt(max(0,1-f*f))*h)
        if y<0: continue
        line((x,0,x,y),stone[1]);
        strip(x,y-19,x,[stone[3],stone[2],stone[2],stone[2],stone[3],stone[3],stone[3],stone[3],stone[2],stone[2],stone[0],gold[2],gold[1],stone[0],stone[2],stone[1],stone[0],stone[3],stone[4],stone[5]])
    for i in range(1,14):
        q=pi*i/14; vx=cos(q); vy=-sin(q)
        x,y=round(a+half+half*vx),round(77+h*vy)
        line((x,y-9,x+int(16*vx),y-18),stone[1])
        if i in [3,4,9,11] and y>-8:
            l=R.randint(10,29);line((x,y-5,x,y+l),gold[1]);gem(x,y+l,3,5,gold[3]);gem(x,y+l,1,3,gold[5]);

def drape(x,y,length):
    p=ramp('342342 52264c 733555 8e4565 b36472') if not boss else ramp('201f3e 302354 443073 64468a 876299')
    for dx in range(-9,10):
        z=length-abs(dx);cx=x+dx
        k=p[1+int((cos(dx*.78)+1)*1.45)]
        line((cx,y,cx,y+z),k);dot(cx,y+z,gold[3]);dot(cx,y+z-3,gold[2])
    for dx in [-8,8]: line((x+dx,y,x+dx,y+length-8),gold[2])
    gem(x,y+length-25,6,11,gold[3]);gem(x,y+length-25,5,9,p[1]);burst(x,y+length-25,3,gold[4]);
    strip(x-12,y-1,x+12,[gold[1],gold[4],gold[2],stone[0]])

def dial(x,y,r):
    def pt(t,l):return (x+round(l*sin(t)),y-round(l*cos(t)))
    for radius,width in [(r,6),(r-12,3),(r-26,2)]:
        ring(x,y,radius+1,radius+1,stone[0],width+2)
        ring(x,y,radius,radius,gold[2],width)
        ring(x,y,radius,radius,gold[4]);ring(x,y,radius-width+1,radius-width+1,gold[1]);
    for i in range(48):
        t=i*pi/24
        line([pt(t,r-1),pt(t,r-(12 if i%3==0 else 8))],gold[4 if i%3==0 else 1]);
    for i in range(12):
        t=i*pi/6
        line([pt(t,r-12),pt(t+pi/2,r-12)],gold[2]);
        u,v=pt(t,r-12);oval(u,v,5,5,stone[0]);oval(u,v,4,4,gold[3]);oval(u,v,3,3,stone[2]);
        if i%3==0:gem(u,v,2,3,'fae2b2')
        else: dot(u,v,'c3d8e1')
    for i in range(8):
        t=pi/4*i;end=r-17 if i%2==0 else r-31
        poly([pt(t-.54,12),pt(t,end),pt(t+.54,12),(x,y)],gold[2]);poly([pt(t-.54,12),pt(t,end),(x,y)],gold[4]);
    for k,a in enumerate([16,15,13,11]):oval(x,y,a,a,[stone[0],gold[3],gold[1],stone[1]][k])
    gem(x,y,7,10,'8db5d6');gem(x,y,4,8,'e1ece8');gem(x,y,2,5,'fff7c3');
    for dx in [-1,1]:
        u=x+dx*73
        poly([(u,170),(u+dx*22,170),(u,98),(u-dx*5,121)],stone[1]);
        poly([(u,170),(u-dx*24,170),(u,108)],stone[2]);line((u,107,u,175),gold[2]);
        gem(u,100,5,14,gold[2]);gem(u,100,3,10,gold[4]);gem(u,100,1,7,stone[4]);
        for i in range(3):
            z=R.randint(4,12);line((u+dx*(8+i*8),0,u+dx*(8+i*8),70+z),gold[1]);gem(u+dx*(8+i*8),70+z,2,4,gold[3]);

def gallery():
    box(0,190,W,195,stone[1])
    if boss:
        cols=[(18,19),(100,14),(497,14),(578,19)]; arch(-5,100,78);arch(100,497,119);arch(497,600,78)
        dial(298,87,72)
        for x in (68,130,466,528):drape(x,7,94 if x in (130,466) else 122)
    else:
        cols=[(52,17),(111,8),(401,11),(521,18)];
        for a,b,h in [(-34,52,55),(52,111,44),(111,401,98),(401,521,70),(521,642,63)]:arch(a,b,h)
        drape(83,31,92);drape(428,15,75);drape(493,22,93)
    for q in cols: column(*q)
    for x in range(-5,W,18):
        box(x-3,170,x+3,190,stone[1]);box(x-1,171,x+1,187,stone[3]);
        gem(x,180,6,7,stone[2]);gem(x,180,4,5,stone[4]);gem(x,180,2,3,stone[1])
    strip(0,167,W,[stone[5],stone[4],stone[3],stone[1],stone[0]])
    strip(0,186,W,[stone[4],stone[3],stone[2],stone[1],stone[0],stone[2],stone[1],stone[0]])
    for x in range(13,W,72):
        box(x-6,163,x+6,191,stone[0]);box(x-5,165,x+5,189,stone[2]);box(x-4,167,x+4,187,stone[1]);
        gem(x,177,3,6,gold[2]);gem(x,177,2,4,stone[0]);strip(x-8,162,x+8,[stone[5],stone[3],stone[2],stone[0]]);
        oval(x,158,4,4,stone[1]);oval(x-1,157,3,3,gold[2]);dot(x-2,155,gold[4]);
    if boss:
        for i in range(7):
            r=37+i*5;t=154+6*i
            strip(298-r,t,298+r,[stone[5],stone[4],stone[2],stone[1],stone[1],stone[0]])
            strip(280-i*2,t,316+i*2,['784d6a','673e5a','502e4d','462842','422943','302037'])

def floor():
    # Horizon above the arcade. No bright cracks, circles, or cross marks near the players.
    x0=298 if boss else 232
    face=ramp('565573 5a5976 605e7b 666480 6a6983 706d87 726f88' if not boss else '484c6b 4d516f 515573 555976 595d7a 5b607e 606481')
    box(0,195,W,310,face[0]);
    for j,(y,y2) in enumerate(zip([195,206,218,232,249,268,290],[206,218,232,249,268,290,315])):
        for i in range(-13,13):
            p=i+.5*(j%2);q=p+1
            a,b,e,f=[round(298+u*(v+14)*.162) for u,v in [(p,y),(q,y),(q,y2),(p,y2)]]
            k=int(5.9-abs((a+b)/2-x0)/88-abs(y-241)/35+R.choice([-.5,0,.5]));k=max(1,min(k,6));
            if b<0 or a>=W:continue
            col=face[k]; shade=mix(col,stone[1],.21);lit=mix(col,stone[6],.1)
            poly([(a,y),(b,y),(e,y2),(f,y2)],col)
            line((a,y,b,y),shade);line((a,y,f,y2),shade);line((a+1,y+1,b-1,y+1),lit)
            for _ in range(4):
                x=R.randint(a+5,b-9);yy=R.randint(y+3,y2-3)
                line((x,yy,x+R.randint(2,9),yy),mix(col,R.choice([shade,lit]),.45))
    strip(0,195,W,[stone[1],stone[2],stone[3],stone[2],stone[3],stone[4],stone[2],stone[3]])
    for y in [204,302]:
        strip(0,y,W,[stone[2],gold[2],gold[1],stone[1]])
        for x in range(10,W,24):
            gem(x,y+1,6,2,stone[1]);gem(x,y+1,4,1,gold[3]);dot(x,y+1,stone[2]);
    strip(0,306,W,[stone[2],stone[3],stone[4],stone[3],stone[2],stone[1],stone[2],stone[0]])
    box(0,314,W,335,stone[0]);
    for x in range(-20,W,40):
        box(x,315,x+37,335,stone[1]);gem(x+19,324,15,7,stone[2]);gem(x+19,324,13,6,stone[1]);gem(x+19,324,4,4,gold[1]);

def garden(x,y,r,near=False):
    p=ramp('1b1a37 232542 2f3558 374568 45607a 65829a' if boss else '1f1d39 292942 33375a 394f62 486574 68858a')
    oval(x,y+3,r+4,5,p[0]);oval(x,y+1,r+1,6,p[1]);
    for _ in range(r*2):
        z=x+R.randint(-r,r);off=abs(z-x)/r
        h=R.randint(3,8);v=y-int((1-off)*r*.31+R.random()*5)
        k=R.randint(1,3)-(1 if near else 0)
        oval(z,v,h+2,h,p[k]); oval(z,v-h+2,h-1,3,p[k+1])
        for j in range(4):
            u=z+R.randint(-h,h);b=v+R.randint(-h,2);sx=R.choice([1,-1]);
            poly([(u,b),(u+sx*3,b-5),(u+sx*4,b-5),(u+sx*3,b-1)],p[k+R.randint(0,2)]);
    for off in range(-r,r,4):
        u=x+off;v=y+4+int(1.5*sin(off*.64));s=1 if off>0 else -1
        poly([(u,v),(u-s*4,v-2),(u-s*6,v-8),(u-s*3,v-7)],p[2]);
        line((u,v,u-s*6,v-8),p[3]);line((u-2,v,u+1,v),p[1]);
    for _ in range(r//4):
        u=x+R.randint(-r,r);v=y-R.randint(2,13);s=R.choice([1,-1]);
        line((u,v+9,u+s*2,v+4,u+s*2,v),p[3]);gem(u+s*2,v,2,3,'8c6995' if not boss else '7594bb');gem(u+s*2,v-1,1,2,'dfacb4' if not boss else 'bed2d9')

def finish():
    for x,r in [(0,48),(55,17),(137,27),(183,11),(393,22),(459,11),(540,28),(594,31)]:
        garden(x,192,r)
    for x in [151,445] if boss else [94,502]:
        box(x-3,163,x+3,194,stone[0]);line((x+1,164,x+1,191),gold[2]);
        for rad in range(23,5,-1):
            a=Image.new('RGBA',im.size);ImageDraw.Draw(a).ellipse((x-rad,156-rad,x+rad,156+rad),fill=(255,177,98,5));im.paste(a,(0,0),a)
        gem(x,157,8,17,stone[0]);gem(x,157,6,14,gold[3]);gem(x,157,4,10,gold[5]);gem(x,157,2,7,'fff2c5');line((x-8,157,x+8,157),gold[2]);
        strip(x-6,171,x+6,[gold[3],gold[1],stone[0]])
    for x,r in [(1,55),(52,32),(99,14),(163,23),(372,18),(487,24),(555,50),(600,41)]:
        garden(x,334,r,True)

def render(is_boss):
    global im,d,R,boss
    boss=is_boss
    R=Random(2404+int(boss));im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im)
    heavens();horizon();gallery();floor();finish()
    art=im.quantize(195,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).convert('RGB')
    return art.resize((W*2,H*2),Image.Resampling.NEAREST)

if __name__=='__main__':
    DEST.mkdir(parents=True,exist_ok=True)
    contact=Image.new('RGB',(W,H*2+4),'#201e37')
    for i,name in enumerate(('field','boss')):
        out=render(bool(i));out.save(DEST/(name+'.png'))
        contact.paste(out.resize((W,H),Image.Resampling.NEAREST),(0,i*(H+4)))
    contact.save(HERE/'preview.png')
