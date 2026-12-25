"""Legs: follow the knees at the cuff; the shoe tread belongs to the ball, never the hip."""
import draw as b
from art import colors,canvas

def mix(a,b,w):return round(a+(b-a)*max(0,min(w,1)))

def leg(src,kx,ky,tx,ty,sy):
    # Front and rear shoes have different silhouettes. Move the ankle wraps through
    # the incline of the shin, keeping the last six sole rows absolutely stationary.
    out=canvas();l,t,r,f=src.getbbox()
    for y in range(t+ky,f+ty):
        lean=(y-sy-ty+3)/12
        x=l+mix(kx,tx,lean)
        iy=y-mix(ky,ty,lean)
        if iy>=sy and y<sy+ty:iy=sy-1
        if y>=sy+ty:iy=y-ty
        out.paste(src.crop((l,iy,r,iy+1)),(x,y))
    return out

def legs(p):
    t=p['time_ms'];j=p['joints']; px,py=p['waist_delta']
    if 285<=t<=373:return b.near,b.far,b.pants,b.belt
    xr,yr=j['knee.R'];xl,yl=j['knee.L'];fx,fy=j['ball.L']
    near=leg(b.near,xr-121,yr-161,0,0,162)
    far=leg(b.far,xl-146,yl-159,fx-150,fy-179,161)
    pants=canvas();belt=canvas()
    belt.paste(b.belt,(px,py));pants.paste(b.pants.crop((114,140,152,147)),(114+px,140+py))
    # The near thigh crosses the far thigh while loading. Draw the folds in two passes,
    # with the same belt and dark seam, then move the hems to their respective knees.
    for left,right,dx,dy in [(135,152,xl-146,yl-159),(114,135,xr-121,yr-161)]:
        for y in range(147+py,161+dy):
            weight=(y-147-py)/(12+dy-py)
            ox=mix(px,dx,weight);sy=y-mix(py,dy,weight)
            strip=b.pants.crop((left,sy,right,sy+1))
            pants.paste(strip,(left+ox,y),strip)
    for xy,k in {80:{(132,165):'s'},190:{(135,157):'Z'},225:{(134,153):'Z'}}.get(t,{}).items():
        pants.putpixel(xy,colors[k])
    return near,far,pants,belt

def coat(p):
    t=p['time_ms'];dx,dy=p['head_delta'];px,py=p['waist_delta']
    top=canvas()
    if 285<=t<=373:
        top.paste(b.vest,(dx,dy)); return top
    # Turning from the left pocket reveals the linen front. The indigo panel
    # travels with the shoulder, closing down over the far seam at the right hip.
    turn=max(0,min(1,(p['chest_yaw']+55)/90))
    for y in range(116+dy,143+py):
        w=(y-116-dy)/(26+py-dy); iy=y-mix(dy,py,w)
        ox=mix(dx,px,w)
        for x in range(118,145):
            c=b.vest.getpixel((x,iy))
            if not c[3]:continue
            if c in [colors[k] for k in 'KLMNOghlfJ'] and 121<=iy<140:
                edge=round(132+10*(1-turn))
                if 132<=x<edge and c in [colors[k] for k in 'ghlf']:
                    c=colors['M' if x<edge-3 else 'N' if x<edge-1 else 'J']
                if x==131 and edge>132 and c==colors['J']:c=colors['M']
            top.putpixel((x+ox,y),c)
    return top
