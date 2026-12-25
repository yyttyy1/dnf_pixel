"""Sun through the mountain notch. The crag path widens as it snakes towards us."""
from paint import *

def dawn():
    r=Random(255);im=layer();d=ImageDraw.Draw(im)
    sky=pal('7698b2 97aabb bcb2b0 e3b09d f2b081 f9bd73 ffcd7c ffda86 ffe595 ffe99e')
    for y in range(H):
        k=min(len(sky)-1,y//9)
        h(d,0,y,W,sky[k])
        for j in range(5):
            x=r.randrange(W);h(d,x,y,r.randint(4,25),sky[min(len(sky)-1,k+1)])
    for x,y,w in [(188,17,74),(365,11,110),(99,41,64),(348,47,46),(182,66,42),(304,79,28),(509,32,75)]:
        C=pal('de9082 f3ad82 ffce8c ffe9a8') if y<36 else pal('f8b574 ffcd77 ffe59a fff4bc')
        for a in range(2):
            for j in range(-w,w,5):
                v=y-round((.4+.25*sin(j*.1)+r.uniform(0,.25))*w*.19*(1-abs(j)/w)**.66)
                oval(d,x+j,v,6,max(1,y-v),C[2+a]);oval(d,x+j,v+2,7,max(0,y-v-2),C[a]);
            h(d,x-w-8,y,2*w+15,C[3]);h(d,x-w//2,y+2,1+w//2,C[2]);y+=3;w=int(w*.65)
    for sz,c in [(33,'#ffe795'),(25,'#fff0a8'),(20,'#fff9c7')]:oval(d,263,73,sz,sz,c)
    for x,y,w,c in [(202,66,53,'#ffdf87'),(251,67,9,'#ffdf87'),(269,77,64,'#ffe394'),(245,81,12,'#ffe394'),(219,87,77,'#ffe89c')]: h(d,x,y,w,c)
    return im

def peak(d,pts,r,C,pine=False):
    top=jagged(pts,r,1,2)
    poly(d,top+[(pts[-1][0],185),(pts[0][0],185)],C[1])
    for (x,y),(u,v) in zip(pts,pts[1:]):
        if u<=x:continue
        warm=(v-y)*(258-x)>0
        shade=C[2] if warm else C[0]
        poly(d,[(x,y),(u,v),(u-(u-x)//3,v+r.randrange(4,22)),(x-7,y+36),(x+2,y+15)],shade)
        for j in range(x,u,2):
            t=(j-x)/(u-x);z=round(y+(v-y)*t)
            l=r.randint(2,10)
            line(d,[(j,z),(j-round(l/4),z+l)],shade,r.randint(1,3))
            if pine and r.random()<.45:
                ht=r.randint(3,10);poly(d,[(j-2,z+2),(j,z-ht),(j+2,z+2)],C[0]);line(d,[(j,z-ht//2),(j+2,z)],C[1])
    if not pine:line(d,top,C[2])

def mountains():
    im=layer();d=ImageDraw.Draw(im);r=Random(3260)
    peak(d,[(-2,50),(113,45),(129,36),(145,51),(170,42),(186,54),(200,63),(210,57),(224,70),(240,77),(249,84),(270,94),(296,76),(308,73),(318,56),(327,61),(344,42),(359,52),(383,29),(398,44),(420,35),(536,58),(602,35)],r,pal('d68e74 e9a26d f8b971'))
    peak(d,[(-1,56),(106,37),(131,61),(146,62),(154,71),(160,67),(182,77),(200,80),(211,85),(224,81),(257,105),(281,95),(296,93),(301,88),(327,81),(349,70),(359,61),(365,57),(378,63),(387,70),(428,40),(470,75),(505,47),(601,39)],r,pal('b67972 cc8b72 e79d67'))
    for x,y,w in [(213,89,39),(321,83,39),(274,107,64),(181,78,21),(360,72,20),(203,102,43),(393,90,44)]:
        for j in range(14):
            u=r.randint(-w,w);v=round(3*(1-abs(u)/w));oval(d,x+u,y-v,r.randint(4,15),v,'#ffcd7c')
        h(d,x-w-6,y+2,w+16,'#f8b971')
    peak(d,[(-2,50),(62,36),(92,50),(106,68),(137,79),(158,78),(169,94),(200,97),(225,108),(249,119),(282,116),(312,100),(333,102),(369,89),(392,80),(410,60),(428,63),(445,47),(500,73),(554,59),(603,41)],r,pal('726073 926c72 b3816e'),True)
    peak(d,[(-2,58),(91,63),(111,93),(142,102),(170,100),(187,117),(215,119),(248,133),(260,131),(274,125),(282,129),(318,114),(392,92),(423,99),(460,79),(500,102),(605,79)],r,pal('4f5c69 676572 916d65'),True)
    for x,y,w in [(285,114,33),(222,127,47),(361,103,21),(259,134,56),(184,105,25)]:
        for j in range(12):
            u=r.randint(-w,w);v=round(4*(1-abs(u)/w));oval(d,x+u,y-v,r.randint(4,15),v,'#e7a570')
        h(d,x-w-6,y+2,w+22,'#ffcd7c')
    for x,y,w in [(196,117,33),(267,123,15),(277,120,13),(199,109,8)]:
        h(d,x,y,w,'#e7a570');h(d,x+6,y+1,w//2,'#e7a570')
    return im

def ridge(d,pts,r,C,G,tree=True):
    edge=jagged(pts,r,2,3)
    poly(d,edge+[(pts[-1][0],215),(pts[0][0],215)],C[1]);
    for x,y in edge[1:]:
        dx=r.randint(-6,2);ht=r.randrange(12,38);w=r.randrange(3,13)
        poly(d,[(x,y+2),(x+w,y+2),(x+w+dx,y+ht//2),(x+dx,y+ht)],r.choice(C[:4]));
        line(d,[(x+2,y+2),(x-1,y+ht//3),(x+dx,y+ht*2//3)],C[0])
        if r.random()<.45:
            poly(d,[(x,y),(x+5,y-1),(x+2,y+8),(x-2,y+13)],C[4])
        if tree and r.random()<.28:
            ht=r.randint(9,24);line(d,[(x,y-ht),(x,y+3)],G[0]);
            for j in range(3,ht,3):
                t=y-ht+j;w=max(2,round(j*.26));
                poly(d,[(x-w,t+2),(x,t-4),(x+w,t+2),(x,t+1)],G[1]);line(d,[(x-w,t+1),(x,t-3)],G[3]);h(d,x+1,t,2,G[2]);
    line(d,edge,G[2],7);line(d,shift(edge,0,-2),G[4],3)
    for x,y in edge:
        if r.random()<.49:crown(d,x,y-3,r.randint(4,9),r.randint(3,7),r,G,0,0)

def trail():
    im=layer();d=ImageDraw.Draw(im);r=Random(855)
    ridge(d,[(-1,63),(47,64),(74,81),(134,104),(163,116),(179,131),(209,137),(238,161),(255,194),(263,207)],r,pal('324548 3f5150 49605a 63675a 897653'),pal('2e4950 3d5c50 466b4f 617d48 8d9b4f a9ac52 cabd5a e1c264'))
    ridge(d,[(115,178),(154,161),(211,150),(247,153),(281,138),(300,138),(325,116),(350,110),(365,111),(379,99),(406,110),(422,118),(443,95),(513,85),(554,67),(608,49)],r,pal('334543 405754 506656 636855 967953'),pal('234846 2d5548 3d6847 557d44 77943f 9fa744 bdb852 d7be5d'))
    path=[[(370,102),(368,112),(325,116),(331,124)],[(331,124),(334,130),(388,129),(381,138)],[(381,138),(373,150),(285,142),(285,155)],[(285,155),(284,165),(345,161),(340,173)],[(340,173),(332,190),(263,177),(262,210)]]
    pts=[]
    for p in path:
        for coord in bezier(p,52):
            if not pts or pts[-1]!=coord: pts.append(coord)
    for j,(x,y) in enumerate(pts):
        if j%5:continue
        k=j/len(pts);w=round(12+k*20)
        stone(d,x,y+round(w*1.15),w,round(w*1.25),r,SHALE)
        crown(d,x,y+r.randrange(3,8),w,round(w*.46),r,MOSS)
    for dy,col,ex in [(5,'#485235',6),(3,'#839438',6),(1,'#b9b749',5),(3,'#715339',3),(1,'#bc834a',2),(0,'#efbb66',0)]:
        for i,(x,y) in enumerate(pts):
            w=round(1+(i/len(pts))**2*23)+ex
            oval(d,x,y+dy,w,max(1,w*.37),col)
    for i,(x,y) in enumerate(pts):
        t=i/len(pts);w=1+int(t*t*23);u=x+r.randint(-w,w)
        h(d,u,y,r.randint(1,4),'#ffda85');
        if i>15 and abs(pts[i-1][1]-y)>0 and abs(pts[i-1][0]-x)<3 and y%2==0:
            h(d,x-w+1,y,2*w,'#b78455');h(d,x-w,y-1,2*w,'#f4cd78')
        if i%3==0:
            f=r.choice((-1,1));u=x+f*(w+r.randrange(2,8));v=y+r.randrange(1,5)+w//3
            if abs(pts[i-2][1]-y)<2 and abs(pts[i-2][0]-x)>1:v=y+f*(w//3+r.randrange(2,6));u=x
            crown(d,u,v,r.randint(2,4),r.randint(1,3),r,MOSS,0,0)
    return im
