from paint import *

def cord(d,a,b,z,c):
    n=max(abs(b[0]-a[0]),abs(b[1]-a[1]))
    line(d,[(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])+4*t*(1-t)*z) for t in [i/n for i in range(n+1)]],c)

def bell(d,x,y):
    C=WOOD
    for a,w,k in [(0,1,1),(1,3,0),(2,4,0),(4,4,0),(6,6,0),(7,6,0),(8,5,0),(9,1,0)]: h(d,x-w,y+a,w*2+1,C[k])
    d.rectangle([x-3,y+3,x+3,y+6],C[3]);h(d,x-2,y+2,5,C[5]);h(d,x-3,y+3,5,C[5]);h(d,x-3,y+4,4,C[6]);
    h(d,x-2,y+3,2,'#ffec92');h(d,x-5,y+7,11,C[5]);h(d,x-4,y+7,6,C[7]);h(d,x-1,y+9,2,C[6]);
    line(d,[(x,y+10),(x,y+14),(x+3,y+17)],RED[1],2);line(d,[(x,y+11),(x+1,y+13),(x+4,y+14)],RED[3]);

def bough(d,p,lo,hi,r):
    C=WOOD;pts=list(bezier(p,95));
    for side,k in [(1.06,0),(.94,1),(.74,2),(.51,3),(.27,4)]:
        for j,(x,y) in enumerate(pts):
            w=(lo+(hi-lo)*j/95);z=w*side
            oval(d,x+(w-z)*.84,y-(w-z)*.48,z,z,C[k])
    for i in range(max(4,round(lo))):
        start=r.randrange(70);off=r.uniform(-.8,.75)
        line(d,[(x+off*(lo+(hi-lo)*i/95)+sin(i*.12+off*5),y-.45*off*(lo+(hi-lo)*i/95)) for i,(x,y) in enumerate(pts) if start<=i<start+r.randint(8,29)],r.choice([C[1],C[2],C[3]]))

def pine():
    im=layer();d=ImageDraw.Draw(im);r=Random(929)
    for p,lo,hi in [([(38,155),(70,132),(74,102),(109,107)],9,2),([(86,108),(89,89),(108,102),(118,75)],4,1),
      ([(37,151),(18,117),(-13,112),(-16,65)],14,7),([(39,158),(16,117),(91,85),(34,40)],17,7),
      ([(26,160),(38,127),(56,113),(48,80)],10,4),([(57,98),(56,79),(105,70),(105,31)],9,3),
      ([(86,65),(111,51),(141,70),(163,47)],5,1),([(122,58),(133,61),(145,43),(173,43)],3,1),
      ([(60,79),(37,81),(20,68),(10,45)],6,1),([(20,161),(37,145),(21,159),(51,126)],6,3),
      ([(34,147),(37,167),(70,153),(91,174)],7,1),([(42,138),(67,149),(42,162),(75,175)],5,1)]:bough(d,p,lo,hi,r)
    # Knotted red votive band, on the wood rather than on the play plane.
    for a,c in [(0,RED[0]),(-2,RED[3]),(-6,RED[2]),(-8,RED[1]),(-9,WOOD[6])]:
        line(d,[(23,134+a),(28,138+a),(43,141+a),(53,139+a)],c,2)
    poly(d,[(42,136),(59,128),(73,132),(88,130),(75,137),(58,133),(44,140)],RED[2]);
    line(d,[(43,136),(59,128),(73,132),(88,130)],RED[4]);
    cord(d,(73,63),(151,53),17,WOOD[0]);cord(d,(74,62),(151,52),17,WOOD[5]);
    for x,y,n in [(113,75,8),(133,68,10),(150,55,10)]:
        line(d,[(x,y),(x,y+n)],WOOD[1]);bell(d,x,y+n)
    for x,y,w,z in [(86,99,20,9),(12,71,44,15),(31,57,24,14),(59,30,62,30),(118,25,50,19),(143,37,40,14),(163,19,34,17),(193,16,20,12),(16,9,65,33),(84,0,55,22)]:
        crown(d,x,y,w,z,r,DEEP)
        for _ in range(w//4):
            u=r.randint(-w,w);v=r.randint(-z,1);a=r.randint(6,16)
            crown(d,x+u,y+v,a,r.randint(5,11),r,PINE if u>0 else DEEP,0)
    for x,y,w,z in [(20,170,28,15),(48,176,17,14),(4,179,25,17),(89,179,16,11)]:stone(d,x,y,w,z,r,SHALE)
    for x in range(4,80,8):frond(d,x,168+r.randrange(8),r.randint(7,14),r)
    return im

def beam(d,x,y,u,v,w=6):
    for a,c in [(w,WOOD[0]),(w-2,WOOD[2]),(max(1,w-4),WOOD[4])]:line(d,[(x,y),(u,v)],c,a)
    if abs(x-u)>abs(y-v):line(d,[(x,y-w//2+1),(u,v-w//2+1)],WOOD[6])
    else:line(d,[(x-w//2+1,y),(u-w//2+1,v)],WOOD[6])

def banner(d,x,y,c):
    beam(d,x,y+3,x,y-57);beam(d,x-3,y-52,x+26,y-52,4)
    oval(d,x,y-59,3,3,WOOD[0]);oval(d,x,y-59,2,2,WOOD[5]);h(d,x-1,y-60,2,WOOD[7])
    for u in [x+4,x+19]:line(d,[(u,y-51),(u,y-45)],WOOD[7],2)
    for i in range(37):
        u=x+4+round(sin(i*.18)*1.6)+max(0,i-26)//2;v=y-49+i
        w=17-max(0,i-29)*2
        h(d,u-1,v,w+2,c[0]);h(d,u,v,w,c[2 if i<5 else 3]);h(d,u+1,v,1,c[5]);h(d,u+w-2,v,1,c[5]);
        if w>12:h(d,u+4,v,4,c[4]);h(d,u+w-5,v,2,c[2])
    for s,k in [(6,6),(4,1),(2,5)]:
        poly(d,[(x+12,y-33-s),(x+12+s,y-33),(x+12,y-33+s),(x+12-s,y-33)],c[k]);
    h(d,x-3,y-8,7,WOOD[6]);h(d,x-3,y-9,7,WOOD[0]);

def lookout():
    im=layer();d=ImageDraw.Draw(im);r=Random(392)
    # The restored timber crossing runs to the look-out. Suspension cables are static.
    for x in range(369,453,4):
        t=(x-369)/82;y=round(100+4*t*(1-t)*9-3*t)
        d.rectangle((x,y,x+3,y+6),WOOD[1]);d.rectangle((x,y,x+2,y+4),WOOD[r.choice([4,5])]);h(d,x,y,3,WOOD[7]);
        if (x-369)%12==0:line(d,[(x,y-8),(x,y+5)],WOOD[1]);
    for a,b,c in [(0,1,1),(0,0,5),(5,0,0),(5,-1,4),(15,0,0),(15,-1,4)]:
        cord(d,(369,90+a+b),(450,87+a+b),9,WOOD[c]);
    for x in [369,448]: beam(d,x,87,x,108,4)
    for x in (436,464,488):
        for y in (128,116,105):stone(d,x,y,19,14,r,SHALE,False)
    for x in [439,492]:
        beam(d,x-1,104,x+2,54,7);beam(d,x-4,96,x+5,96,5)
    beam(d,443,98,483,64);beam(d,489,100,446,64);beam(d,431,83,503,83,5)
    d.rectangle((442,55,490,69),WOOD[1]);
    for x in [443,461,477]:
        d.rectangle((x,56,x+10,68),WOOD[5]);d.rectangle((x,60,x+10,65),WOOD[7]);
        for i in (0,5,10):line(d,[(x+i,56),(x+i,68)],WOOD[2]);
    for x in range(431,503,8):beam(d,x,74,x,66,4)
    beam(d,426,75,505,75);beam(d,426,67,505,67,4);beam(d,433,53,498,53)
    # Individual bowed rafters run to two lifted corners.
    C=BLUE
    for i in range(-10,11):
        x=465+round(i*4.4);y=round(51-7*(i/10)**4)
        p=[(465+i*.65,27),(465+i*2.1,40),(465+i*2.8,47),(x,y)]
        line(d,list(bezier(p)),C[0],6);line(d,list(bezier(p)),C[3 if i<0 else 2],4)
        line(d,shift(list(bezier(p)),-1,0),C[5 if i<0 else 4]);
    for i,c in [(2,C[0]),(1,C[1]),(0,C[4]),(-1,WOOD[6])]:
        line(d,[(465+x,round(51-8*(x/46)**4)+i) for x in range(-46,47)],c)
    for x,y in [(420,43),(510,43),(465,25)]:
        oval(d,x,y,3,3,WOOD[0]);oval(d,x,y,2,2,WOOD[5]);h(d,x-1,y-1,2,WOOD[7]);
    # Keep roof ridge below the M3 key settings button (logical lower edge y=65).
    lowered=layer();lowered.alpha_composite(im,(0,11));return lowered

def fence(d,x,y,n):
    for k in range(n):
        u=x+k*29
        beam(d,u,y-11,u+30,y-9,5);beam(d,u,y-23,u+29,y-21,4)
    for k in range(n+1):
        u=x+k*29
        beam(d,u,y-26,u,y,7)
        for a in [10,22]:
            for b in [-2,0,2]:line(d,[(u-3,y-a+b),(u+3,y-a+b+2)],WOOD[6 if b else 1])
        h(d,u-3,y-26,7,WOOD[6]);h(d,u-2,y-25,5,WOOD[5]);

def room(kind):
    im=layer();d=ImageDraw.Draw(im);r=Random(166)
    if kind==1:
        fence(d,137,187,2);fence(d,452,184,3)
        banner(d,431,182,RED)
        for x,y in [(430,185),(444,188),(531,190)]:stone(d,x,y,15,10,r,SHALE)
    if kind==2:
        for x in (168,414):
            banner(d,x-36 if x<250 else x+47,164,BLUE);fence(d,x-23,187,2)
            for z,n in [(185,5),(172,4),(160,3),(149,2),(140,1)]:
                for j in range(n):
                    u=x+16+(j-(n-1)/2)*20
                    stone(d,round(u),z,13,r.randint(14,18),r,SHALE,False)
        fence(d,491,183,2)
    if kind==3:
        for x in [165,463]:
            banner(d,x,165,RED);banner(d,x+33,183,BLUE)
            fence(d,x-19,182,3)
            for i in range(4):stone(d,x+19*i-8,187,11,10,r,CRAG)
        for x in (103,398):fence(d,x,184,2)
    return im
