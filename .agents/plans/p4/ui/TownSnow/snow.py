"""Bake the native winter scenery. python -B snow.py [--check]"""
from pathlib import Path
import sys
SNOW=Path(__file__).resolve().parent
sys.path.insert(0,str(SNOW.parent/'TownSwitch'))
from paint import *

R=Random(29037)
pine=palette('192e46 183d54 27556b 356d80 5496a1 75aebc')
ice=palette('476785 628fb3 8bb5d1 abcfe6 c6e3ee e4f4f6 fffdf1')
wood=palette('372638 5b3440 864b41 ac6748 e99959 fbd788')
fire=palette('7f2932 c9472c f3722b ffb943 ffef94 fffcd5')


def fir(im,x,y,h):
    d=ImageDraw.Draw(im)
    d.ellipse((x-h//4,y-h//10,x+h//3,y+3),ice[2])
    d.rectangle((x-2,y-12,x+2,y),wood[0])
    d.line((x-1,y-12,x-1,y-1),wood[3])
    layers=R.randint(4,5)
    for j in range(layers,0,-1):
        w=max(4,round(h*(.07+.245*j/layers)))
        edge=y-h+round(h*j*.88/layers)
        top=edge-round(w*.85)-5
        r=R.randint(0,1)
        for u in range(-w,w+1):
            t=abs(u)/w
            k=round(1.3*sin(u*.9)+.9*cos(u*.41))
            roof=round(top+(edge-top-3)*(t**.82))+k//2
            lip=round(edge-3*t)+k
            snow=round(roof+max(1,(lip-roof)*(.22+.16*sin(u*.33))))
            light=2 if u<-w*.25 else 1 if u<w*.15 else 0
            d.line((x+u,roof,x+u,lip+2),pine[0])
            d.line((x+u,roof,x+u,lip),pine[min(5,light+r+(u%4==0))])
            d.line((x+u,roof,x+u,snow+1),ice[1+light])
            d.line((x+u,roof,x+u,snow),ice[3+light])
            if t<.7 or u<0: d.point((x+u,roof),ice[4+light])


def snow_forest(base):
    foliage=layers[14].getchannel('A')
    back=tone(layers[14],'1a314c 345473 6694ae 9dbfd2 dcffff edfcf5',[0,50,86,115,167,255])
    base.alpha_composite(back)
    tops=sheet()
    for j in range(0,H+36,17):
        for i in range(-14,W+28,24):
            x,y=i+R.randint(-8,8),j+R.randint(-7,7)
            h=R.randint(34,66)
            if not foliage.getpixel((max(0,min(W-1,x)),max(0,min(H-1,y-8)))): continue
            if y>100 and 175<x<1400 and y<700: h=R.randint(27,42)
            fir(tops,x,y,h)
    # Snowbanks stop before the union of the broken-bridge and repaired-bridge lanes.
    tops.paste((0,0,0,0),mask=lanes)
    base.alpha_composite(tops)


def stove(im,x,y):
    falloff(im,x,y+2,39,18,(255,172,85),.6)
    d=ImageDraw.Draw(im)
    d.ellipse((x-10,y-4,x+11,y+3),ice[1])
    d.rectangle((x-7,y-13,x+7,y-1),wood[0])
    d.rectangle((x-5,y-12,x+5,y-3),wood[2])
    for i in range(-4,6,3): d.line((x+i,y-9,x+i,y-5),fire[4],2)
    d.rounded_rectangle((x-10,y-15,x+10,y-10),2,wood[0]); d.line((x-8,y-13,x+8,y-13),wood[4])
    for n in range(6):
        w=8-n
        d.polygon([(x-w,y-15),(x-w+2,y-23+n),(x-2,y-18),(x-3+n,y-32+n*3),
                   (x+3,y-23+n),(x+w-1,y-24),(x+w,y-15)],fire[n])
    for i in range(4):
        xx=x+R.randint(-6,6); yy=y-R.randint(29,36)
        d.line((xx,yy,xx,yy+1),fire[2+i%3])


def cabin(im,x,y,bottom,n):
    d=ImageDraw.Draw(im)
    # Masonry flue and vent, sized independently from the timber gable.
    if n in (7,8,9): y+=14
    if n==5: y+=6
    cx=x+(27 if n%3 else -29)
    d.rectangle((cx-6,y-13,cx+6,bottom-7),wood[0])
    for j in range(7):
        top=y-12+j*4
        d.rectangle((cx-5,top,cx+5,top+2),wood[2]);d.line((cx-5,top,cx+1,top),wood[4])
        d.line((cx-2+4*(j%2),top,cx-2+4*(j%2),top+2),wood[1])
    d.rounded_rectangle((cx-8,y-17,cx+8,y-12),1,ice[1]);d.rounded_rectangle((cx-8,y-18,cx+7,y-15),1,ice[6])
    # Front-facing A-frame over the old eave, with a warm leaded attic and a central iron brace.
    apex=y-(13 if n in (5,7,8,9) else 17+(n%4)*2)
    d.polygon([(x-45,bottom),(x-30,y-5),(x+30,y-5),(x+45,bottom)],ice[1],wood[0])
    for u in range(-44,45):
        t=abs(u)/44
        top=bottom-34+int(10*t+14*t**6)
        depth=R.randint(0,2) + (R.randint(2,8) if R.random()<.09 else 0)
        d.line((x+u,top,x+u,bottom+depth),ice[1]); d.line((x+u,top,x+u,bottom-3),ice[4 if u>0 else 5]);
        if depth>4: d.line((x+u,bottom+1,x+u,bottom+depth-1),ice[5])
        d.line((x+u,top,x+u,top+2),ice[6]);
    for yy in range(apex,bottom+5):
        w=round((yy-apex)*.57)
        d.line((x-w,yy,x+w,yy),wood[[1,3,2,2][yy%4]])
    for a in (-1,1):
        for dy,c in [(5,wood[0]),(3,wood[4]),(1,wood[1]),(-1,ice[1]),(-3,ice[4]),(-6,ice[6])]:
            d.line((x,apex+dy,x+a*31,bottom+dy+1),c,3)
    d.rectangle((x-10,bottom-20,x+10,bottom+2),wood[0]);d.rectangle((x-8,bottom-18,x+8,bottom),wood[4])
    for a in (-1,1):
        for row in (0,1):
            xx=x+5*a; yy=bottom-14+row*8
            d.rectangle((xx-3,yy-3,xx+3,yy+3),fire[3+row]);d.line((xx-3,yy+3,xx+3,yy+3),fire[5])
    d.line((x,bottom-19,x,bottom+1),wood[1],2); d.line((x-9,bottom-10,x+9,bottom-10),wood[1],2)
    d.rectangle((x-12,bottom+2,x+12,bottom+5),wood[0]);d.line((x-11,bottom+2,x+11,bottom+2),ice[6],2)
    falloff(im,x,bottom-9,23,19,(255,176,52),.26)


def winter():
    base=tone(stack(*layers[:2]),'708fb2 9fbdd8 cde5f0 e7f5fa fbfdf4 fffdf5',[0,120,153,170,190,255])
    base.alpha_composite(tone(layers[2],'38547a 6d8ca8 8eafc7 a4c1d3 b8d0db c4ddeb d5e8ea e5f4f7',
                              [0,110,165,187,198,215,220,255]))
    base.alpha_composite(tone(layers[3],'42657f 6984a4 b1c6cf dcf4fa f7ffff',[0,115,178,215,255]))
    plaza(base,True)
    base.alpha_composite(tone(layers[4],'345079 83a3c1 d1e9f2 f5fff4',[0,104,180,255]))
    water=tone(layers[5],'263758 355975 4c92b5 77c0d1 a7dfea effefb',[0,75,110,133,161,255])
    d=ImageDraw.Draw(water)
    for i in range(310):
        x,y=R.randint(94,260),R.randint(0,H-1)
        if not water.getpixel((x,y))[3] or not (y<398 or y>520): continue
        w=R.randint(3,21); h=max(2,w//4)
        p=[(x-w,y),(x-w//2,y-h),(x+w-3,y-h),(x+w,y),(x+w//3,y+h),(x-w//2,y+h)]
        d.polygon([(u,v+2) for u,v in p],ice[1]); d.polygon(p,ice[R.randint(4,6)])
    base.alpha_composite(water)
    base.alpha_composite(tone(layers[6],'3e5378 6b8cb5 abc6dc e4f7ff',[0,100,163,255]))
    d=ImageDraw.Draw(base)
    for x,y,dx,dy,n in [(708,837,0,-6,21),(720,716,4,-6,13),(244,456,7,-1,17),(406,237,-2,-5,8),(1102,632,1,-6,10)]:
        for i in range(n):
            u=x+i*dx+(-2 if i%2 else 2)+round(2*sin(i*.44));v=y+i*dy
            d.ellipse((u-1,v-2,u+2,v+2),ice[2]); d.line((u-1,v+2,u+1,v+2),ice[4])
    snow_forest(base)
    base.alpha_composite(tone(layers[12],'19354e 456980 6391ae 99c6d4 c6e6eb fdfff3',[0,63,110,142,178,255]))
    buildings=stack(*layers[7:12]); base.alpha_composite(buildings)
    snow=sheet(); d=ImageDraw.Draw(snow)
    # Exposed top edges retain the exact state-layer attachments.
    m=buildings.getchannel('A')
    for x in range(0,W,2):
        for y in range(4,790):
            if not m.getpixel((x,y)) or m.getpixel((x,y-1)): continue
            if not all(m.getpixel((x,y+offset)) for offset in (1,2,3)): continue
            if (1060<x<1140 and 480<y<576) or (1272<x<1335 and 200<y<275): continue
            t=R.choice((1,2,2,3))
            d.rectangle((x,y-t,x+1,y+1),ice[4]); d.line((x,y-t,x+1,y-t),ice[6],2)
    for n,(x,y,z) in enumerate(HOUSES): cabin(snow,x,y,z,n)
    snow.paste((0,0,0,0),mask=lanes);base.alpha_composite(snow)
    for p in [(615,742),(821,742),(307,255),(533,332),(933,690)]:
        if not lanes.getpixel(p): stove(base,*p)
    for p in [(858,165),(851,155),(943,89),(236,135),(391,584),(1032,707)]: falloff(base,*p,41,22,(255,172,68),.45)
    base.alpha_composite(layers[13])
    return base


if __name__=='__main__': finish(SNOW,winter())
