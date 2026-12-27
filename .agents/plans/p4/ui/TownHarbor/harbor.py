"""Bake a coastal town from DuskTown's native planes. python -B harbor.py [--check]"""
from pathlib import Path
import sys
PORT=Path(__file__).resolve().parent
sys.path.insert(0,str(PORT.parent/'TownSwitch'))
from paint import *

R=Random(8671)
sea=palette('17354e 225975 296b84 338a97 439ba3 5eb8b7 8dd6ca c8efe1 f5fbe1')
stone=palette('394558 536375 778589 98a9a9 bccbc3 d3d5c0 efedd4 fdf9e3')
red=palette('582f3b 94373b b73e3a dc5a40 f58353 ffa568')
beam=palette('2a3043 514045 825650 996d54 b88460 d2a06c fed28a fee4af')
tile=palette('103c54 1e5264 246679 297c89 3a99a1 57bbc1 95d8ca d4f2d9')


def ocean():
    # Sea around the breakwaters, not an alternate navigation mask.
    water=Image.new('RGBA',SIZE,sea[3]);d=ImageDraw.Draw(water)
    for i in range(15000):
        x,y=R.randrange(W),R.randrange(H)
        if x>300 and x<1370 and y>180 and y<660: continue
        n=R.choice((2,3,4,4,5))
        length=R.randint(8,55)
        d.line((x,y,x+length,y),sea[n],R.choice((1,2,3)))
        if R.random()<.22:
            d.line((x+3,y-1,x+10,y-1),sea[R.choice((5,6,7))]);d.line((x+13,y-2,x+16,y-2),sea[5])
    coast=mask();p=ImageDraw.Draw(coast)
    p.polygon([(-5,-5),(W+5,-5),(W+5,H+5),(-5,H+5)],fill=255)
    # Original west stream is continuous with the northern and southern bays.
    for box in [(0,408,482,512),(184,46,1040,723),(245,114,613,781),(994,131,1454,621),
                (723,38,1223,178),(332,25,1152,113),(901,115,1284,719),(788,480,1095,776),
                (314,448,1230,688),(619,576,786,864),(1320,516,1475,765),(88,255,366,612),
                (1124,580,1416,793),(1340,300,1544,411),(42,416,273,498)]:
        p.rounded_rectangle(box,14,0)
    water_mask=ImageChops.subtract(coast,lanes.filter(ImageFilter.MaxFilter(9)))
    ImageDraw.Draw(water_mask).rectangle((1080,716,1160,795),0)
    # The lower side of every raised edge has a split block, pale capstone, contact and foam.
    def sink(n):
        layer=Image.new('L',SIZE,255);layer.paste(water_mask,(0,n));return layer
    edge=ImageChops.subtract(water_mask,sink(11));ledge=ImageChops.subtract(water_mask,sink(3))
    foam=ImageChops.subtract(water_mask,water_mask.filter(ImageFilter.MinFilter(7)))
    water.paste(sea[6],mask=foam)
    wall=sheet();d=ImageDraw.Draw(wall)
    for y in range(0,H,6):
        for x in range(-6+(y%12),W,12):
            v=R.randint(2,3);d.rectangle((x,y,x+11,y+5),stone[v],stone[1]);d.line((x+1,y+1,x+9,y+1),stone[v+1])
    water.paste(wall,mask=edge);water.paste(stone[5],mask=ledge)
    return water,water_mask


def ship(im,x,y,s,sign,sail):
    d=ImageDraw.Draw(im)
    def pt(a,b): return x+round(sign*s*a),y+round(s*b)
    def pts(*coordinates): return [pt(a,b) for a,b in coordinates]
    # Broken reflection reads the height of the sail, then the gunwale's wider dark band.
    for j in range(19):
        u=R.randint(-19,18);w=R.randrange(3,14)
        d.line((*pt(u,j+4),*pt(u+w,j+4)),sea[2 if j<7 else R.choice((4,5,6))])
    d.ellipse((x-round(34*s),y-round(3*s),x+round(34*s),y+round(5*s)),sea[1]);
    d.polygon(pts((-30,-11),(6,-10),(36,-15),(28,-5),(17,1),(-18,1),(-28,-4)),beam[2],beam[0])
    d.line(pts((-27,-8),(11,-8),(31,-12)),beam[6],2)
    d.line(pts((-22,-5),(13,-4),(26,-7)),beam[4])
    d.line(pts((-4,-9),(-4,-61)),beam[0],3); d.line(pts((-5,-12),(-5,-60)),beam[5]);
    d.line(pts((-28,-11),(-4,-57),(33,-14)),beam[1])
    d.polygon(pts((-5,-61),(-5,-54),(-24,-58)),red[3],red[1])
    d.line(pts((-18,-49),(13,-51)),beam[0],2)
    for j in range(34):
        t=j/33
        a=-17+round(4*t)-round(4*sin(t*pi));b=12+round(5*t)+round(7*sin(t*pi))
        for i in range(a,b+1):
            u=(i-a)/(b-a);v=-48+j-round(2*u)+round(2*sin(pi*u)*t)
            stripe=(int(u*5)%2==0 and sail)
            ramp=red if stripe else stone
            k=2 if u>.8 else 3 if u>.57 else 5 if u>.15 else 4
            c=ramp[min(len(ramp)-1,k+(0 if stripe else 2))]
            d.line([pt(i,v-1),pt(i,v+1)],c)
    d.polygon(pts((15,-40),(18,-16),(29,-17)),stone[6],stone[4])
    d.line(pts((-15,-15),(1,-13),(20,-17)),beam[1],2)
    for i in (-21,-15,10,17): d.line(pts((i,-11),(i,-14)),beam[6],2)


def piling(d,x,y):
    d.rectangle((x-3,y-13,x+3,y+2),beam[0]);d.rectangle((x-2,y-12,x+1,y),beam[3])
    d.line((x-1,y-12,x-1,y-1),beam[5]);d.ellipse((x-3,y-14,x+3,y-11),beam[6],beam[1])
    for i in (-9,-7): d.line((x-3,y+i,x+3,y+i),stone[6]);


def pier(im,x,y,n):
    d=ImageDraw.Draw(im)
    d.rectangle((x-20,y,x+22,y+n+7),sea[1]);
    for start in range(0,n,6):
        k=R.randint(3,5);shift=R.randint(-1,1);j=y+start
        d.rectangle((x-20+shift,j,x+20,j+5),beam[k],beam[1]);d.line((x-18,j+1,x+19,j+1),beam[k+1])
        d.line((x+R.randint(-15,-3),j+3,x+R.randrange(3,16),j+3),beam[k-1]);
        for i in (-17,17): d.point((x+i,j+2),beam[1])
    for j in (y+6,y+n-2):
        for i in (-19,19): piling(d,x+i,j)


def pennant(d,x,y,sign):
    d.line((x,y,x,y-25),beam[0],2);d.line((x+1,y,x+1,y-25),beam[5]);
    d.ellipse((x-2,y-28,x+2,y-24),beam[6],beam[0])
    d.polygon([(x,y-24),(x+sign*19,y-21),(x+sign*13,y-18),(x+sign*18,y-15),(x,y-14)],red[3],red[0])
    d.line((x+4*sign,y-22,x+4*sign,y-15),stone[7],2)


def house(im,x,y,z,index):
    d=ImageDraw.Draw(im)
    # Windward villas: stone cornices, stepped gables, round brass attic, glazed tile hoods.
    col=tile if index%4!=3 else palette('462f40 734648 955044 ad543d ce683c dd8553 ebaa69 ffdf92')
    for j in range(-3,30):
        w=29+max(0,j)//2
        d.line((x-w,y+j,x+w,y+j),col[1],2)
        for i in range(-w+1,w):
            u=int(44*i/w);rib=(u+4*(j//6))%8
            k=(2,4,5,5,4,4,3,2)[rib]
            if j%6==0: k=1
            if j%6==1: k+=1
            d.point((x+i,y+j),col[k])
    for j,c in enumerate((beam[0],beam[6],beam[4],beam[0])): d.line((x-43,z+j,x+43,z+j),c)
    sx=x+(-9 if index%2 else 8); top=y-6 if index in (5,7,8,9) else y-R.randint(12,19)
    for j in range(4):
        w=19-j*4;yy=top+(3-j)*6
        d.rectangle((sx-w,yy,sx+w,z+2),stone[5],stone[0])
        d.rectangle((sx-w+2,yy+2,sx+w-3,z),stone[6]);
        d.rectangle((sx-w-1,yy-1,sx+w+1,yy+1),col[1]);d.line((sx-w,yy,sx+w,yy),col[5]);
    for i,c in enumerate([stone[1],beam[6],beam[4],beam[0],tile[1],tile[2],tile[3],tile[4]]):
        r=9-i; d.ellipse((sx-r,z-11-r,sx+r,z-11+r),c)
    d.line((sx-5,z-11,sx+5,z-11),stone[5]);d.line((sx,z-16,sx,z-6),stone[5]);
    d.line((sx-3,z-14,sx-1,z-15),stone[7]);
    if index in (0,4,6,10): pennant(d,sx,top,-1)
    for s in (-1,1):
        xx=x+s*31
        d.rectangle((xx-3,z+4,xx+4,z+22),tile[0],beam[0]);d.line((xx-2,z+4,xx-2,z+21),tile[5]);
        for j in range(5): d.line((xx-1,z+6+j*3,xx+3,z+6+j*3),tile[3]);


def harbor():
    base=tone(stack(*layers[:2]),'203d4f 386961 74aa9d 9dc2a2 c2d1a8 e7dfb4',[0,86,145,173,191,255])
    base.alpha_composite(tone(layers[2],'334454 627981 85a0a9 9fb9ba b9c8c2 cbd2bf dadac5 f1e7c8',[0,110,165,186,198,215,220,255]))
    base.alpha_composite(tone(layers[3],'1f3c4c 416975 8da89f e7d195 ffe7b9',[0,112,171,215,255]))
    plaza(base,False)
    water,mask_sea=ocean()
    # Hand-laid planks for the entry pier; keep the walkable width dictated by the existing mask.
    d=ImageDraw.Draw(base)
    for y in range(742,864,8):
        for x in (662,720):
            k=R.choice((4,5));
            d.rectangle((x,y,x+57,y+7),beam[k],beam[2]);d.line((x+1,y+1,x+56,y+1),beam[6])
            d.line((x+R.randint(5,21),y+4,x+R.randint(22,43),y+4),beam[4]);
            for i in (3,54):d.point((x+i,y+2),beam[1])
    base.paste(water,mask=mask_sea)
    base.alpha_composite(tone(layers[4],'375763 78989f cad1bc faf1c9',[0,104,180,255]))
    river=tone(layers[5],'19384e 235770 287a90 459d9e 88d2be e4ffea',[0,75,110,133,161,255])
    base.alpha_composite(river)
    base.alpha_composite(tone(layers[6],'263d56 5b827f 879f96 c2d6bb',[0,100,166,255]))
    leaves=stack(layers[14],layers[12]);leaves.paste((0,0,0,0),mask=mask_sea)
    leaves.paste((0,0,0,0),(662,768,778,864))
    base.alpha_composite(tone(leaves,'19384e 1f5863 388678 67a37f afca86 e3e39b ffe7ad',[0,52,97,134,177,214,255]))
    for x,y,n in [(337,769,42),(503,766,53),(909,766,56),(1491,407,83)]: pier(base,x,y,n)
    for a in [(409,829,1,1,1),(558,845,1,-1,0),(839,839,1,1,1),(1008,827,1,-1,0),
              (118,317,1,1,1),(134,650,1,-1,0),(1500,214,1,-1,0),(1500,610,1,-1,1),(1097,831,1,1,1)]: ship(base,*a)
    for x,y in [(45,171),(40,318),(1512,128),(1458,80),(482,842),(954,815),(1207,850),(1458,824)]:
        for i in range(R.randint(2,4)):
            xx=x+R.randint(-20,21);yy=y+R.randint(-13,12)
            d.line([(xx-5,yy-2),(xx-2,yy-2),(xx,yy),(xx+3,yy-3),(xx+6,yy-3)],stone[7],2)
    buildings=stack(*layers[7:12])
    cool=tone(buildings,'1e2335 283c4c 2b5d70 248c98 94d0be e9ecc7 fff2c4',[0,50,94,135,166,223,255])
    for x,y,r,b in [(343,97,475,121),(346,121,394,138),(426,121,475,138),(1000,124,1101,164),
                    (1272,171,1338,206),(814,96,867,131),(622,729,675,746),(763,729,817,746)]:
        buildings.paste(cool.crop((x,y,r,b)),(x,y))
    base.alpha_composite(buildings)
    villas=sheet()
    for n,(x,y,z) in enumerate(HOUSES): house(villas,x,y,z,n)
    villas.paste((0,0,0,0),mask=lanes);base.alpha_composite(villas)
    for x in (662,778):
        for y in (784,820,856): piling(d,x,y)
    for x,y in [(558,746),(875,747),(221,314),(1427,354),(260,731),(323,685)]: pennant(d,x,y,1)
    base.alpha_composite(layers[13])
    return base


if __name__=='__main__': finish(PORT,harbor())
