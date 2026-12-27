from ink import *


def siphon(m,flood=False):
    d=Ink(128,128); O=d.oval; P=d.poly; L=d.stroke
    a=m.rise; b=m.smash; k=m.hurt
    x=round(-2-3*a+4*k+m.s*(1+m.walk)); y=round(50+m.bob+9*a-10*b-13*k)
    # basalt pedestal with outward flukes and a tide gauge
    for sign in (-1,1):
        d.shard(sign*14,6,sign*(31+4*flood),17,-4*sign,5,B)
        P(0,0,B[1],sign*20,0,sign*26,4,sign*20,16,sign*11,22,sign*10,2,edge=K)
        L(0,0,B[3],2,sign*24,5,sign*18,15,sign*13,17)
        d.shard(sign*11,14,sign*(24+4*b),38+3*a,-3*sign,5,J)
    O(0,7,20,6,K); P(0,0,B[2],-20,8,-14,23,14,23,19,8,0,3,edge=K)
    P(0,0,B[1],3,6,5,23,14,23,18,8)
    for h in (11,17): L(0,h,A[2],2,-17,0,-1,-4,16,-1)
    d.band(0,17,x,y-9,10,J)
    for q in range(4):
        h=19+round(q*(y-26)/4); O(0,h,12,4,A[1],K); L(0,h,A[3],2,-10,1,-4,-1,7,0)
    d.jewel(0,16,6,10,A); d.jewel(0,17,3,6,F)
    # Valve fans reveal a second pair of shell plates for deep water.
    for sign in (-1,1):
        for j in reversed(range(2+flood)):
            v=round(x+sign*(23+4*flood+5*j+(14-5*j)*a-5*k+4*b))
            h=round(y+23-18*j+2*sign*m.c+3*a-6*b)
            d.band(x+sign*10,y+3,v,h,4,B)
            d.shard(v,h-10,v+sign*6,h+14,-3*sign,7,J if j else A)
            d.ball(v,h-6,5,A); d.jewel(v,h-6,3,4,F if not a else W)
            if j==0: d.shard(v,h+1,v+sign*5,h+20,2*sign,4,W)
    # ribbed sea-shell body with an iris in the hollow.
    O(x,y,23,20,K); O(x,y+2,21,17,J[1]); O(x+1,y+4,20,15,J[2])
    for j in range(6):
        t=.22+pi*j/7; u=round(x+cos(t)*18); v=round(y+sin(t)*16)
        d.shard(x,y+2,u,v+5,1,5,J); L(u,v,A[3],2,-1,0,1,3)
    O(x-4,y,16,16,K); d.ring(x-4,y,18,17,A); O(x-5,y,12,12,V)
    h=round((9+2*a-3*b)*(1-k)); h=max(2,h)
    O(x-7,y,9,h,F[1]); O(x-8,y,7,h-1,F[3] if not a else A[3]); O(x-9,y,3,max(1,h-3),V)
    if h>5: O(x-12,y+3,2,2,WHITE)
    P(x,y,J[2],-20,8,-16,19,-6,23,5,20,14,11,3,13,-7,8,-14,12,edge=K)
    L(x,y,J[4],2,-18,10,-13,18,-6,20,0,19)
    d.shard(x-3,y+18,x+3,y+34+3*a,4,5,A); d.jewel(x-5,y+16,6,8,A); d.jewel(x-5,y+16,3,5,F)
    # upward drops converge into the eye only in warning, never imply the radius
    if m.warn or m.hit:
        for j in range(6):
            t=pi*j/3+m.t*1.8; s=1.0-m.t*.3 if m.warn else 1.0-m.t*.55
            d.spark(x-5+round(cos(t)*34*s),y+round(sin(t)*29*s),2+(j+m.i)%3,F[4] if j%2 else A[4])
        if m.hit: d.spark(x-8,y,round(12-9*m.t))
    return d.finish()


def warden(m):
    d=Ink(128,128); P=d.poly; O=d.oval; L=d.stroke
    a=m.rise; b=m.smash; k=m.hurt
    x=round(2+5*a-7*b+7*k-m.walk*2); y=round(39+m.bob-6*a-4*b-11*k)
    for sign in (-1,1):
        stride=m.walk*m.s+m.hit*sin(m.i*pi/2)
        step=sign*stride; u=round(sign*(12+5*a+2*b)+8*step); h=round(max(0,sign*(m.c*m.walk+cos(m.i*pi/2)*m.hit)*6))
        d.band(u,h+10,x+sign*8,y-10,6,B); d.boot(u,h,B)
    # layered shell, stone dam on its back, loose rope and pennant
    for off in (0,1):
        u=x+18+off*9; v=y+30-off*9
        P(u,v,B[1],-12,-33,-12,-5,-7,3,4,2,8,-33,edge=K)
        P(u,v,B[2],-10,-19,-10,-4,-6,1,2,1,3,-18)
        L(u,v,B[4],2,-10,-5,-6,1,1,1); L(u,v,A[2],3,-11,-9,3,-6)
    # A rear sluice vents foam to propel the locked thrust. The effect stays on the body.
    if m.hit or (m.recover and m.i<3):
        for n in range(3):
            v=y+11-n*11; tx=round(x+49+5*sin(pi*(m.i+n)/2)-11*m.recover)
            d.shard(x+25,v,tx,v+5-n*3,3,5,F)
            d.spark(tx+4,v+7-n*3,2,F[4])
    O(x+8,y,26,21,K); O(x+7,y,24,19,R[1]); O(x+8,y+4,22,16,R[2]); O(x+11,y+8,17,9,R[3])
    L(x,y,A[3],3,-8,12,6,0,26,7,31,5); L(x,y,A[1],2,1,-6,6,-12,26,-6)
    for j in range(3): d.shard(x+20,y+9-j*9,x+35+j*2,y+17-j*11,-2,5,R)
    # under-plate
    P(x,y,B[0],-20,-3,-15,-16,-3,-22,11,-16,10,5,-13,8,edge=K)
    for j in (0,1,2): L(x,y-j*5,J[2],3,-17,0,-7,-5,4,-3)
    # helmet with one serrated frontal horn and tide gauge
    hx=x-12; hy=y+12-4*b-4*k
    O(hx,hy,17,16,K); O(hx,hy+5,17,14,R[1],K); O(hx-2,hy+8,15,10,R[2]); O(hx-5,hy+10,10,7,R[3])
    d.shard(hx-7,hy+14,hx-23,hy+25,5,5,A)
    L(hx,hy,A[3],3,-17,5,-9,4,-5,1,8,6,16,6)
    P(hx,hy,F[3] if not m.warn else A[4],-15,1,-9,-2,-10,-5,-14,-4)
    P(hx,hy,F[3] if not m.warn else A[4],-6,-3,6,1,3,-4,-4,-6)
    if k>.45: L(hx,hy,V,3,-15,-4,4,-3)
    P(hx,hy,R[1],-17,-5,-5,-10,10,-4,13,-10,-3,-17,-14,-12,edge=K)
    L(hx,hy,R[3],2,-15,-7,-5,-12,7,-8); d.ball(hx+12,hy+1,6,A)
    # Arm winds over shoulder, then locks horizontally for the charge.
    ux=round(-30+55*a-12*b+8*k); uy=round(27+51*a+3*b-10*k+m.bob-13*sin(pi*a))
    d.band(x+9,y-3,ux+8,uy,8,B)
    d.ball(x+14,y-2,12,A); d.ball(x+14,y-2,8,R); d.jewel(x+14,y-2,4,6,W)
    d.band(ux+12,uy-15,ux-2,uy+9,3,A)
    P(ux,uy,K,-15,15,5,16,13,7,11,-10,3,-15,-15,-14)
    P(ux,uy,B[2],-12,13,5,13,11,7,9,-9,3,-13,-12,-12)
    P(ux,uy,B[1],-11,-6,4,-4,10,4,9,-9,3,-13,-11,-12)
    P(ux,uy,B[3],-12,13,4,13,8,9,-9,8)
    for shift in (-10,4):
        L(ux+shift,uy,A[1],5,0,-13,1,14); L(ux+shift,uy,A[3],2,0,-11,1,12)
    L(ux,uy,B[4],1,-13,13,4,13,8,9)
    d.jewel(ux-2,uy,6,9,F if a+b>.4 else J)
    if m.warn and a>.6: d.spark(ux-3,uy,3+m.i%4)
    return d.finish()
