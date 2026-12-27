from ink import *


def sluice(d,x,y,m,phase):
    """Behind the spirit: a brass wheel in its jamb, breaking at half health."""
    P=d.poly; L=d.stroke; O=d.oval
    # Engraved rotating spillway and brackets.
    d.ring(x,y,46,46,A); d.ring(x,y,40,40,J)
    t=(m.i%8)*pi/32 if m.row<2 else (m.rise+m.smash)*pi/2
    for n in range(8):
        a=n*pi/4+t; u=cos(a); v=sin(a)
        d.band(x+u*12,y+v*12,x+u*36,y+v*36,3,A)
        d.ball(x+u*42,y+v*42,5,A); O(x+u*42,y+v*42,2,2,F[3] if phase else J[0])
    # Portcullis swings apart into pair of oversized mechanical fins
    for s in (-1,1):
        spread=phase*(18+m.s*3)+m.rise*9; h=round(y+45+phase*9+m.rise*4)
        u=round(x+s*(35+spread)); v=round(x+s*28)
        d.band(v,y-18,u,h,8,B)
        d.band(v+s*3,y-18,u+s*3,h,3,J)
        d.shard(u,h-5,u+s*(9+13*phase),h+13,4*s,7,A)
        d.jewel(u,h-1,6,8,F)
        for j in range(3 if phase else 2):
            ax=round(v+(u-v)*(.88-.22*j)); ay=h-14-14*j
            d.shard(ax,ay,ax+s*(19+phase*13-j*3),ay+14-j*6,-2*s,7,F if phase else J)
            d.shard(ax,ay-3,ax+s*(14+phase*8-j*2),ay+4-j*3,-1*s,3,A)
            d.ball(ax,ay,5,A)
        if phase:
            for n in range(3):
                q=(n/3+m.i/8)%1; px=u+s*(8+sin(q*pi*2)*5); py=h-34+q*49
                d.jewel(px,py,3,6,F)


def crest(d,x,y,m,phase):
    """Tidal dragon's face. Twin hooked brows and whiskers point into the attack."""
    P=d.poly; L=d.stroke; O=d.oval; fan=F if phase else W
    for s in (1,-1):
        hx=x+12*s; hy=y+14
        dx=s*(20+6*phase); dy=22+3*phase
        d.shard(hx,hy,hx+dx,hy+dy,-8*s,6,A)
        if phase:
            d.shard(hx+s*14,hy+9,hx+s*12,hy+28,3*s,4,W)
            d.shard(hx+s*16,hy+11,hx+s*31,hy+13,1*s,4,A)
        L(hx,hy,A[4],1,0,0,s*15,6,s*19,12)
    # loose crest curls follow the spine
    for i in reversed(range(5)):
        u=x+30+round((3-abs(2-i))*5+4*m.s); v=y+31-i*16+round(m.c*4)
        d.shard(x+12,y+15-7*i,u,v,-5,8,fan)
        d.shard(x+16,y+13-7*i,u-5,v-6,-3,4,J)
    O(x,y,25,23,K); O(x,y+3,24,21,J[1]); O(x-4,y+4,19,16,J[2]); O(x-6,y+7,17,12,J[3])
    # The crest and far eye
    P(x,y,K,-25,11,-10,4,4,9,17,6,8,-9,-11,-13,-25,-4)
    eyelight=F[3] if m.rise==0 or not m.long else A[4]
    if m.hurt<.65:
        P(x,y,eyelight,-24,6,-15,1,-16,-2,-22,0)
        P(x,y,eyelight,-10,0,4,6,9,5,3,-2,-8,-6)
        P(x,y,WHITE,-8,0,1,3,-1,0,-7,-3)
        L(x,y,F[1],1,-3,1,-3,-2)
    else: L(x,y,J[2],2,-10,-4,5,0)
    # hammered eyebrows
    P(x,y,A[1],-27,16,-18,10,-11,8,-9,2,-23,8,edge=K)
    P(x,y,A[3],-26,16,-19,12,-11,9,-10,6,-22,10)
    P(x,y,A[1],-12,4,-1,14,12,16,23,23,17,12,7,8,-9,0,edge=K)
    P(x,y,A[3],-10,5,0,13,14,15,21,21,15,13,5,12)
    L(x,y,A[4],1,-6,9,1,14,15,16,21,21)
    # Pearl seated in the forehead, ornamental helmet.
    P(x,y,A[2],-23,17,-13,26,5,23,13,17,-3,15,-12,7,-14,13,edge=K)
    d.jewel(x-11,y+20,8,13,A); d.jewel(x-11,y+20,5,9,F)
    # Muzzle with dark mouth, forked white whiskers.
    jaw=round(4*m.rise+7*m.smash+2*m.s)
    P(x,y,K,-33,-13,-17,-8,8,-8,1,-21-jaw,-14,-25-jaw,-32,-20-jaw)
    P(x,y,R[1],-29,-17,-6,-13,-2,-16-jaw,-15,-22-jaw,-26,-19-jaw)
    P(x,y,J[1],-32,-18-jaw,-17,-20-jaw,3,-15-jaw,-4,-25-jaw,-18,-27-jaw,-28,-23-jaw)
    L(x,y,J[3],2,-32,-19-jaw,-19,-23-jaw,-8,-21-jaw)
    for n in (-28,-19,-7): P(x+n,y,W[4],-3,-13,3,-12,-1,-21+(n%3))
    P(x,y,J[2],-36,-6,-28,-1,-19,-4,-12,-8,5,-8,-10,-15,-29,-16,-36,-12,edge=K)
    L(x,y,J[3],3,-34,-6,-28,-4,-16,-9,-7,-10)
    O(x-32,y-8,2,2,K); O(x-24,y-8,2,2,K); O(x-27,y-5,2,1,J[4])
    for n in (0,1):
        tx=x-32+n*21; ty=y-13; L(tx,ty,K,5,0,0,-12,-2,-19,-10,-28,-9+round(m.c*3),-33,-3)
        L(tx,ty,A[3],3,0,0,-12,-2,-19,-10,-28,-9+round(m.c*3),-33,-3)
        L(tx,ty,A[4],1,-12,-1,-19,-9,-28,-8+round(m.c*3))
    # side guard & flowing beard
    d.shard(x+12,y,x+30,y+15,-4,7,J); d.ball(x+15,y-2,8,A); d.jewel(x+15,y-2,5,7,R)
    d.shard(x+13,y-8,x+29,y-30+round(m.s*4),6,7,fan)
    d.shard(x-9,y-24-jaw,x+2,y-38-jaw+round(m.c*3),-5,6,fan)


def gauntlet(d,x,y,s,u,v,m,phase):
    # Hinged arms of the lock, far and near, dragged by the tide.
    L=d.stroke; P=d.poly; O=d.oval
    ax=x+27*s; ay=y+8; ex=(ax+u)//2+9*s; ey=(ay+v)//2-12
    d.band(ax,ay,ex,ey,10,B); d.ball(ex,ey,11,A)
    d.band(ex,ey,u,v,10,J)
    for k in range(3):
        ratio=.15+k*.29; i=round(ex+(u-ex)*ratio); j=round(ey+(v-ey)*ratio)
        d.ball(i,j,11,J if k!=1 else A)
    d.ball(ax,ay,17,A)
    d.shard(ax+5*s,ay+3,ax+20*s,ay+16,-4*s,8,F if phase else R)
    d.ball(ax,ay,13,R); d.jewel(ax,ay,8,11,A); d.jewel(ax,ay,4,7,F)
    # Splayed fingers around the pearl vs a closed frontal wave-slap
    grasp=m.long and (m.warn or m.hit or m.recover and m.i<4)
    sx=-s if grasp else -1; sy=1 if grasp else -1
    for n in range(3):
        dx=round((n-1)*7); dy=round(3-abs(n-1)*3)
        reach=23 if grasp else 18+round(7*m.smash*(1-int(m.long)))
        tx=u+sx*(reach+dy); ty=v+sy*(11+dy if grasp else 5+dy)+dx
        d.shard(u,v+dx,tx,ty,4*sx,4,A if phase else W)
    d.ball(u,v,14,J)
    if phase:
        for n in range(3):
            d.shard(u+6-n*2,v+8-n*6,u+18+n*3,v+20-n*7+round(m.s*2),-4,4,F)
    d.ball(u-2,v+2,9,A); d.jewel(u-3,v+3,6,8,F if phase or m.rise>0 else R)


def lockmaster(m,phase=0,long=False):
    m.long=long
    d=Ink(256,224); P=d.poly; O=d.oval; L=d.stroke
    a=m.rise; b=m.smash; k=m.hurt; l=int(long)
    x=round(4+(9-11*l)*a-(16-11*l)*b+10*k-3*m.walk); y=round(57+m.bob+(16*l-6)*a-(8+10*l)*b-16*k)
    # tail swims up from the lower right, held clearly outside the rear boot.
    tx=round(80+6*m.s-6*b); ty=round(22+5*m.c+6*a+5*phase)
    d.shard(tx,ty,tx+12,ty+25,-6,9,F if phase else J)
    d.shard(tx,ty,tx+22,ty+9,-5,7,J)
    for i in range(8,-1,-1):
        t=i/8; px=x+round((tx-x)*t); py=round(ty+(1-t)*(y-ty-14)-14*sin(t*pi)); r=round(14-8*t)
        d.ball(px,max(r+1,py),r,J if i%3 else A)
    sluice(d,x+9,y+22,m,phase)
    for s in (-1,1):
        h=round(6*max(0,s*m.c*m.walk)); u=round(s*(18+4*a+6*b)+14*s*m.walk*m.s)
        d.band(u,h+10,x+s*12,y-15,11,B); d.ball(u,h+19,11,A); d.boot(u,h,J,1.55)
    # Long casts lift both arms towards the pearl then drive them into the gate.
    hu=round(x-42-23*a*l-21*b+7*k); hv=round(y-9+round(18*a)+51*a*l-6*b-5*k+3*m.s)
    uu=round(x+31+(15+6*l)*a-(98-114*l)*b-12*k); uv=round(y-14+(10+61*l)*a+round((6-13*l)*b)-6*k+2*m.c)
    gauntlet(d,x,y,-1,hu,hv,m,phase)
    # below the chest: torn scarlet sash and segmented scale mail
    for s in (-1,1):
        for q in range(2):
            d.shard(x+s*10,y-8-q*7,x+s*(40+6*q),max(5,y-30-15*q+round(5*m.c)),3*s,7,R)
    O(x,y,30,32,K); O(x,y,28,30,J[1]); O(x-4,y+4,23,23,J[2])
    for i in range(3):
        h=y-14+i*10
        P(x,h,J[2],-28,8,-9,1,26,9,22,-4,-6,-12,-24,-6,edge=K)
        L(x,h,J[3],2,-23,3,-8,-4,19,3); L(x,h,A[3],2,-23,-4,-6,-10,21,-2)
    L(x,y,R[1],8,-22,-16,-6,-22,21,-13); L(x,y,R[3],3,-22,-14,-6,-20,21,-11)
    d.jewel(x-4,y-21,9,10,A); d.jewel(x-4,y-21,5,6,F)
    hx=round(x-13-6*b+4*k); hy=round(y+38+4*a*l-8*b-12*k)
    crest(d,hx,hy,m,phase)
    gauntlet(d,x,y,1,uu,uv,m,phase)
    # On the short tell blue seams gather around the closing hand. On the long
    # tell the open gate draws a bright pearl high above the helmet instead.
    if m.warn or m.hit:
        if long:
            px=x-1; py=round(y+82+15*a) if m.warn else max(15,round(y+25-42*m.t))
            r=round(5+12*a) if m.warn else round(16-13*m.t)
            d.ball(px,py,r,A); d.ball(px-1,py+1,max(2,r-4),F); d.spark(px-3,py+3,max(3,r//2))
            for i in range(8):
                t=pi*(i*.25+m.t*.8); rr=r+7+round(3*sin(t*3))
                d.spark(px+round(cos(t)*rr),max(2,py+round(sin(t)*rr)),2+(i+m.i)%3,A[4] if i%2 else F[4])
        else:
            for i in range(4):
                t=i*pi/2+pi*m.t
                d.spark(uu+round(cos(t)*19),uv+round(sin(t)*18),2+i%3,F[3])
            d.spark(uu-3,uv+3,round(4+6*a+3*b))
    return d.finish()
