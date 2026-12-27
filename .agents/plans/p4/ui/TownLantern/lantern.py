"""Lantern Fair · pixel material bake on the same Tiled grid as Spring. python -B lantern.py [--check]."""
import sys
from pathlib import Path
from math import sin, cos, pi, hypot, sqrt
from random import Random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageChops

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/'TownSpring'))
from spring import read_layers, stack, tone, rgb, palette, mix, HOUSES, SIZE, W, H, ROOT, AGENTS, publish, solid

TEMP = AGENTS / 'tmp/p4-ui-townlantern'
TEMP.mkdir(exist_ok=True)
R = Random(808015)
ROOF = palette('120f29 1a1a3d 232849 353762 3b5275 496987 5889a0 87bec2 aee5d9')
RED = palette('401c38 65223b 862446 b7354c e35143 f9803f ffaa4b ffd267 ffe999')
INK = rgb('160f28')
GOLD = rgb('ffc377')
lights = []


def lamp(x,y,w=6,cream=False):
    """Fluted paper lantern; lacquered metal ends, silk tassel and one internal light."""
    h=round(w*1.2)
    color=RED if not cream else palette('7a3741 ad5836 e07b43 fca749 fec359 ffda7d ffe995 fff2ad fff9cd')
    d.ellipse((x-w-1,y-h-1,x+w+1,y+h+1),INK)
    for i in range(-h,h+1):
        for j in range(-w,w+1):
            r = (j/w)**2 + (i/h)**2
            if r>1: continue
            shade = 7-4*r-.8*(i/h) + .35*cos(j*pi*.68) - (.9 if i%3==1 else 0)
            d.point((x+j,y+i),color[max(1,min(8,round(shade)))])
    for v in (-1,1):
        k= y+v*h
        d.rectangle((x-w//2,k-1,x+w//2,k+1),INK)
        d.line((x-w//2+1,k,x+w//2,k),rgb('c56d36'))
    d.line((x,y+h+2,x,y+h+6),rgb('ef6055'))
    d.line((x-1,y+h+3,x-1,y+h+5),GOLD)
    d.point((x,y+h+3),rgb('fff097'))
    lights.append((x,y,5*w,5*w,.83 if not cream else .64))


def string(a,b,n,sag,w):
    x,y=a; X,Y=b
    for u,v in (a,b):
        if u in (112,260,1321,1219,275,478,456,1071,993):
            d.rectangle((u-2,v-4,u+2,v+22),INK)
            d.line((u-1,v-3,u-1,v+21),rgb('b25948'))
            d.ellipse((u-3,v-6,u+3,v),GOLD,INK)
            d.line((u-2,v+4,u+2,v+4),GOLD)
    def point(t): return round(x+t*(X-x)),round(y+t*(Y-y)+4*t*(1-t)*sag)
    path = [point(i/30) for i in range(31)]
    d.line(path,INK,3)
    d.line(path,rgb('9d6450'))
    for i in range(n):
        u,v=point((i+.5)/n)
        d.line((u,v,u,v+6),rgb('db7d43'))
        lamp(u,v+w+5,w if i%2==0 else w-1,i%3==1)


def pagoda(x,a,b,style):
    """Add a second roof with a raised copper finial above the original silhouette."""
    a-=2
    colors = ROOF if style%3 else palette('190f26 2b1739 442044 57214c 773058 933759 c84c5b df715d f5a660')
    def tier(y,span,h,top):
        for v in range(h+1):
            f=v/h
            u = int(top+(span-top)*(f**1.54))
            for i in range(-u,u+1):
                t = abs(i/u)
                # Upcurved corners and receding rib width.
                rise = round(6*(t**4)*f)
                ridge = int((i/u*span/5)%1*6)
                col = (2,5,7,5,4,3)[ridge] + (1 if i<0 else 0)
                if v%4==0: col-=2
                paint = colors[max(0,min(8,col))]
                if v==h-2: paint = rgb('d78a4f') if i%4 else GOLD
                if v==h-1: paint = rgb('682842')
                if abs(i)==u or v==h: paint=INK
                d.point((x+i,y+v-rise),paint)
        for sign in (-1,1):
            xx=x+sign*span
            d.line([(xx-sign*12,y+h-4),(xx,y+h-9),(xx+sign*2,y+h-12)],INK,3)
            d.line([(xx-sign*12,y+h-5),(xx,y+h-10),(xx+sign*2,y+h-12)],GOLD)
            d.ellipse((xx-2,y+h-13,xx+2,y+h-9),GOLD,INK)
    # Half storey with its own row of glowing transoms.
    tall=x not in (385,386,895,1038)
    if tall:
        d.rectangle((x-20,a-12,x+20,a+6),INK)
        for j in range(-4,5):
            d.rectangle((x+j*4-1,a-10,x+j*4+1,a+2),rgb('fc8845'))
            d.line((x+j*4,a-7,x+j*4,a-3),rgb('ffe392'))
    tier(a,46,b-a+1,25)
    if tall:
        tier(a-21,27,14,7)
        d.line((x,a-29,x,a-20),GOLD,2)
        d.ellipse((x-3,a-28,x+3,a-22),rgb('ffac54'),INK)
        d.line((x-2,a-26,x,a-27),rgb('fff4ca'))
    else:
        d.rectangle((x-27,a-2,x+27,a+2),INK)
        d.line((x-27,a-1,x+27,a-1),GOLD)
        for j in (-1,1):
            u=x+j*25
            d.ellipse((u-3,a-3,u+3,a+3),rgb('fea450'),INK)
    for sign in (-1,1):
        px=x+sign*42
        d.line((px,b-6,px,b+4),INK,2)
        lamp(px,b+6,5)
    lights.extend([(x,b+16,57,35,.67),(x,b+34,49,17,.52)])
    if tall: lights.append((x,a-4,33,17,.43))


def moon(plaza):
    # An inlaid brass crescent and a running jade rabbit, in the foreshortened ground plane.
    p=ImageDraw.Draw(plaza)
    for r,c in [(70,'523954'),(68,'d59168'),(66,'664562'),(63,'a5746e'),(62,'504264'),(60,'655178')]:
        h=round(r*.48)
        p.ellipse((703-r,448-h,703+r,448+h),rgb(c))
    for i in range(15):
        t=i*2*pi/15
        x,y=703+round(52*cos(t)),448+round(23*sin(t))
        p.line((x-1,y,x+1,y),rgb('ffc072'))
    p.ellipse((659,426,748,470),rgb('e6aa6a'))
    p.ellipse((675,423,753,465),rgb('655178'))
    rabbit=rgb('ece0c6'); low=rgb('ab8c93')
    for poly in [[(712,438),(725,428),(732,428),(730,432),(716,441)],[(709,438),(711,426),(715,425),(719,428),(715,438)]]:
        p.polygon(poly,rabbit,low)
    for x,y,w,h in [(728,455,6,3),(701,450,18,7),(719,449,8,6),(709,442,13,6),(690,454,8,4),(701,456,11,2)]:
        p.ellipse((x-w,y-h,x+w,y+h),rabbit)
    p.ellipse((702,440,705,442),rgb('663741'))
    p.line((695,443,699,443),rgb('db8170'))
    p.line((694,455,709,455),low)
    p.arc((705,443,725,455),270,370,low)
    for x,y in [(673,435),(735,440),(680,445),(722,461)]:
        p.line((x-3,y,x+3,y),rgb('fac680')); p.line((x,y-1,x,y+1),GOLD)


def light_water(page):
    """Floating lotuses, with broken reflected streaks following the canal."""
    ink=ImageDraw.Draw(page)
    for x,y,m in [(143,93,1),(115,210,2),(136,355,1),(160,511,1),(145,608,2),(216,774,2),(1254,717,2),(1307,751,1)]:
        for i in range(m):
            u,v=x+i*16,y+i*7
            for j in range(2,26):
                if R.randrange(4)==0: continue
                off=R.randint(-4,4)
                dy=v+j
                for k in range(-R.randint(3,7),R.randint(3,7)):
                    dx=u+k+off
                    r,g,b,a=layers[5].getpixel((dx,dy))
                    if a and g>r and b>r:
                        fade = max(.01,.82-j/34-abs(k)*.05)
                        ink.point((dx,dy),mix(page.getpixel((dx,dy))[:3],'ffab6b',fade))
            ink.ellipse((u-7,v-2,u+7,v+2),rgb('4f2149'))
            ink.ellipse((u-6,v-3,u+6,v+1),rgb('f3646c'))
            for j in (-4,0,4):
                ink.polygon([(u+j-3,v-2),(u+j,v-5),(u+j+2,v-2)],rgb('ff9974'))
            ink.line((u,v-8,u,v-3),rgb('ffb454'),3)
            ink.line((u,v-7,u,v-4),rgb('fffcc9'),2)
            lights.append((u,v,29,20,.75))


@lru_cache(maxsize=48)
def lamp_mask(w,h):
    image=Image.new('L',(2*w+1,2*h+1))
    image.putdata([int(255*max(0,1-hypot(x/w,y/h))**1.7) for y in range(-h,h+1) for x in range(-w,w+1)])
    return image


def illuminate(source):
    irradiance=Image.new('L',SIZE)
    for x,y,w,h,power in lights:
        box = (x-w,y-h,x+w+1,y+h+1)
        radiance=lamp_mask(w,h).point(lambda v:round(v*power))
        old=irradiance.crop(box)
        irradiance.paste(ImageChops.screen(old,radiance),box)
    # The green channel of the warm bounce falls off more sharply than red.
    middle=Image.merge('RGB',[irradiance.point(lambda k: min(255,int((k/255)**gamma*v))) for v,gamma in [(181,.85),(82,1.25),(17,1.55)]])
    return ImageChops.screen(source.convert('RGB'),middle)


def paper_arch(x, y, span):
    # A freestanding lantern frame set behind the two wings of the entrance.
    for sign in (-1,1):
        u=x+sign*span
        d.rectangle((u-4,y-46,u+4,y),INK)
        d.rectangle((u-2,y-46,u+2,y),rgb('9e353a'))
        d.line((u-2,y-46,u-2,y),rgb('df7846'))
        for k in (6,16,35):
            d.rectangle((u-3,y-k-1,u+3,y-k+1),rgb('c96745'),INK)
        d.line([(u,y-34),(u-sign*14,y-46)],INK,5)
        d.line([(u,y-34),(u-sign*14,y-46)],rgb('d27845'),2)
        d.rectangle((u-6,y-5,u+6,y),rgb('5d4763'),INK)
        d.rectangle((u-6,y-8,u+6,y-5),rgb('856475'),INK)
    for z in range(-span-8,span+9):
        a=y-52-round(6*(abs(z)/(span+8))**6)
        d.line((x+z,a,x+z,a+7),ROOF[6 if z%4==0 else 3])
        d.line((x+z,a+8,x+z,a+12),rgb('9f3940'))
        d.point((x+z,a),GOLD)
        d.point((x+z,a+7),rgb('db7649'))
        d.point((x+z,a+12),INK)
    for i in (-1,0,1):
        xx=x+i*(span//2+2)
        lamp(xx,y-28+(3 if not i else 0),9 if not i else 6,i==0)
    lights.append((x,y-5,span+19,27,.75))


def stalls():
    for x,y,w in [(471,339,24),(608,534,24),(983,525,24),(1396,439,24),(1131,676,23),(816,519,18)]:
        d.rectangle((x-w,y-4,x+w,y+2),INK)
        for n in range(-w,w):
            z=round(n*n/w**2*3)
            d.line((x+n,y-7-z,x+n,y+1-z),RED[3+n%4])
            d.point((x+n,y-z),GOLD)
        for n in (-w,w):
            lamp(x+n,y+7,4,True)
        lights.append((x,y+23,59,33,.89))


def town():
    grass=tone(stack(*layers[:2]),'13132c 182440 204558 2e6068 558a85',[0,105,162,205,255])
    street=tone(layers[2],'282333 423a5e 574c70 655d81 7c74a0 9886a9',[0,125,172,192,216,255])
    ring=tone(layers[3],'322746 4e3652 896172 a97c75 d9a775')
    edge=tone(layers[4],'19243d 292d51 576180 858aa0')
    river=tone(layers[5],'100f2b 1a2449 1e4764 307491 4ca4a2 9bdfd3',[0,90,132,147,169,255])
    canopy=tone(layers[14],'100e25 151433 1b2141 1c3e57 2b6171 66ada9',[0,50,90,137,193,255])
    # Keep selected copper leaves carmine in the moonlight.
    red=ImageChops.subtract(layers[14].getchannel(0),layers[14].getchannel(1))
    canopy.paste(tone(layers[14],'19122e 3d173c 742449 943757 d55b67'),mask=red.point(lambda v:255 if v>7 else 0))
    blossoms=tone(layers[12],'151231 1d1a3d 283254 31647b 8cc0aa')
    red=ImageChops.subtract(layers[12].getchannel(0),layers[12].getchannel(1))
    blossoms.paste(tone(layers[12],'1d0c2d 561844 9f2650 ef7057 f9c067'),mask=red.point(lambda v:255 if v>10 else 0))
    shadow=tone(layers[6],'0a071d 1f1735 352b4a 554f72 8c7fa2')
    ground=stack(grass,street,ring,edge,river,shadow,canopy,blossoms)
    moon(ground)
    light_water(ground)
    original=stack(*layers[7:12])
    houses=tone(original,'0e0a20 1a1230 392043 65314d 914957 cd804b f5bc74 fff2aa',[0,43,75,108,140,170,207,255])
    cold=tone(original,'0c0921 181435 292745 373a60 45668a 78acbc afdec2')
    houses.paste(cold,mask=ImageChops.subtract(original.getchannel(2),original.getchannel(0)).point(lambda v:255 if v>4 else 0))
    # Warm window paper. Vertical dividers stay unlit.
    p=houses.load()
    for x,y,z in HOUSES:
        for u in range(x-41,x+41):
            for v in range(z+3,z+25):
                r,g,b,a=original.getpixel((u,v))
                if a and r>165 and g>111 and r>b:
                    p[u,v]=mix((251,111,51),(255,244,141),min(1,(g-100)/113))+(255,)
    return stack(ground,houses)


if __name__=='__main__':
    layers=read_layers()
    assert stack(*layers).tobytes()==Image.open(ROOT/'town_base.bytes').convert('RGBA').tobytes()
    foundation=town()
    decor=Image.new('RGBA',SIZE)
    d=ImageDraw.Draw(decor)
    for i,(x,y,z) in enumerate(HOUSES):
        pagoda(x,y,z,i)
    stalls()
    paper_arch(551,751,41)
    paper_arch(887,751,41)
    # Always run behind the game's unlit quest lights, tower, bell, inn and repairable wall.
    for a,b,n,sag,w in [((285,91),(369,100),4,10,5),((449,102),(619,99),7,7,5),
            ((688,106),(829,97),5,16,6),((906,105),(1025,125),5,10,5),
            ((1090,126),(1136,109),2,7,5),((1208,104),(1321,133),4,7,6),
            ((424,307),(601,274),7,18,6),((993,281),(1071,293),3,13,7),
            ((961,511),(1063,487),5,14,5),((1134,489),(1191,499),3,11,6),
            ((112,283),(260,287),6,11,5),((275,689),(478,681),8,14,6),
            ((1219,636),(1363,666),6,14,6),((464,699),(509,697),2,5,6)]:
        string(a,b,n,sag,w)
    for x,y in [(352,143),(466,143),(1011,171),(1092,172),(1064,518),(1142,518),(616,300),(658,300),(834,140)]:
        lamp(x,y,6,True)
    for x,y,rx,ry in [(407,167,83,58),(880,161,67,44),(1053,182,68,50),(1104,548,82,61),
                      (633,324,46,33),(1304,243,47,43),(155,466,36,25),(227,466,36,25)]:
        lights.append((x,y,rx,ry,.84))
    # Spell out clearance for *both* walking states, including the repaired bridge.
    lanes=solid(ImageChops.lighter(*[Image.frombytes('L',SIZE,(ROOT/f'{n}.bytes').read_bytes()) for n in ('broken','repaired')]))
    decor.paste((0,0,0,0),mask=lanes)
    assert not ImageChops.multiply(decor.getchannel(3),lanes).getbbox()
    result=illuminate(stack(foundation,decor)).convert('RGBA')
    result.alpha_composite(layers[13])
    result=result.convert('RGB')
    result.save(TEMP/'review.png')
    print('light sources',len(lights))
    publish(HERE,result)
