"""Native, static spring town. python -B spring.py [--check]"""
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image, ImageDraw, ImageChops, ImageOps, ImageFilter
from math import sin, cos, pi, sqrt, hypot, floor
from hashlib import sha256
from random import Random
import json
import sys

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[3]
ART = AGENTS / 'art/maps/dusk-town-rework-v1/production-a/layers-v02'
ROOT = AGENTS / 'tmp/p4-j34/Project/Assets/Resources/TownV02'
TEMP = AGENTS / 'tmp/p4-ui-townspring'
SIZE = (1536, 864)
W, H = SIZE
R = Random(703003)


def read_layers():
    """Read individual materials from the tabular Tiled source, not the flattened image."""
    tree = ET.parse(ART/'tiled/DuskTown.tmx')
    tiles = [None]
    for ts in tree.findall('tileset'):
        assert int(ts.get('firstgid')) == len(tiles)
        source = ART/'tiled'/ts.get('source')
        bank = Image.open(source.parent/ET.parse(source).find('image').get('source')).convert('RGBA')
        for y in range(0, bank.height, 8):
            for x in range(0, bank.width, 8):
                tiles.append(bank.crop((x,y,x+8,y+8)))
    images = []
    for layer in tree.findall('layer')[:15]:
        page = Image.new('RGBA', SIZE)
        for n, tile in enumerate(map(int, layer.find('data').text.strip().split(','))):
            if tile:
                page.paste(tiles[tile], (n%192*8,n//192*8))
        images.append(page)
    return images


def stack(*pages):
    out = Image.new('RGBA', SIZE)
    for page in pages:
        out.alpha_composite(page)
    return out


def solid(m):
    return m.point(lambda v: 255 if v else 0)


def rgb(s):
    return tuple(bytes.fromhex(s)) if isinstance(s,str) else s


def mix(a,b,t):
    return tuple(round(x+(y-x)*t) for x,y in zip(rgb(a),rgb(b)))


def palette(colors):
    return [rgb(s) for s in colors.split()]


def tone(img, colors, stops=None):
    ramp = palette(colors)
    stops = stops or [round(i*255/(len(ramp)-1)) for i in range(len(ramp))]
    table = []
    for a,b,u,v in zip(stops,stops[1:],ramp,ramp[1:]):
        for i in range(b-a):
            table.append(mix(u,v,i/(b-a)))
    table.append(ramp[-1])
    lum = img.convert('L')
    value = Image.merge('RGB',[lum.point(values) for values in zip(*table)])
    value.putalpha(img.getchannel('A'))
    return value


def crop_views(im):
    for x,y,name in [(400,504,'south'),(0,245,'creek'),(225,0,'dojo'),(880,340,'inn'),(991,24,'clock')]:
        im.crop((x,y,x+640,y+360)).resize((1280,720),Image.Resampling.NEAREST).save(TEMP/(name+'.png'))


PETALS = palette('56334d 893e60 b95171 db6b88 ee829b ff9cad ffb6be ffd1c6 ffe6d9 fff5d9')
CREAM = palette('424055 595364 8a7b79 bca08d cdbda4 e0d2b6 f2e3c0 fff4db fff9dc')
JADE = palette('312339 34364c 38505c 337579 52a69b 79c9b0 b4e6bf e4f5ba fff9dc')


def pave():
    stone = tone(layers[2], '664750 a57975 c6a89b d2b5a1 e6cdb1 f2dec3 f7e5c7 fff3d6',
                 [0,110,168,181,193,216,220,255])
    field = stack(*layers[:2])
    meadow = tone(field, '173f43 347069 73a86b 91c675 a6d37e c3e58b fff0a7', [0,90,132,155,168,190,255])
    water = layers[5].copy()
    pix = water.load()
    aqua = tone(water, '14344b 295566 2b868b 4cb8ad 72d7c3 a1edce e3ffda', [0,85,118,132,146,177,255]).load()
    for y in range(H):
        for x in (*range(70,285), *range(1160,1360)):
            r,g,b,a = pix[x,y]
            if a and b > r+10 and g > r+20:
                # The blossom reflection gathers along either bank; broken at the ripple line.
                key = 4*sin(y*.27)+sin(y*1.2)*3 + R.randrange(3)
                d = 12 + 10*sin(.04*y) + 5*cos(.067*y) + key
                edge = not all(0<=x+dx<W and pix[x+dx,y][3] for dx in (int(d),-int(d)))
                if edge and R.random() < .96:
                    pix[x,y]=mix(aqua[x,y][:3],'ee96bb' if y%9<4 else 'd2aac9',.28+.16*sin(y*2))+(255,)
                else:
                    pix[x,y]=aqua[x,y]
    base = stack(meadow,stone,tone(layers[3],'693c51 98655a c69378 ebbe96 fde2b6'),layers[4],water)
    art = ImageDraw.Draw(base)
    # Engrave the old compass as a five-petal inlaid cherry blossom.
    for radius,col in [(64,'b27e6b'),(62,'fff0c8'),(59,'dbae8b'),(56,'ac7965'),(55,'f7d9ae')]:
        h = round(radius*.47)
        art.ellipse((703-radius,448-h,703+radius,448+h),rgb(col))
    def xy(u,v):
        return round(703+u*cos(t)-v*sin(t)),round(448+(u*sin(t)+v*cos(t))*.47)
    for n in range(5):
        t = n*2*pi/5
        for shift,ink,amount in [(1,'fff6d3',1),(0,'b5796c',1),(0,'eaa994',.92),(0,'f8c8ab',.7)]:
            petal = [xy(u*amount,v*amount) for u,v in [(0,0),(-11,-14),(-16,-27),(-15,-40),(-10,-48),(-5,-49),(0,-43),(5,-49),(10,-48),(15,-40),(16,-27),(11,-14)]]
            art.polygon([(u,v+shift) for u,v in petal],rgb(ink))
        for p in (-6,6):
            art.line([xy(0,-4),xy(p,-28)],rgb('c78475'))
            x,y = xy(p,-28)
            art.rectangle((x-1,y-1,x+1,y),rgb('ffefb9'))
        art.polygon([xy(20,-26),xy(20,-36),xy(30,-41),xy(30,-33)],rgb('92ac8b'))
    art.ellipse((693,443,713,453),rgb('b6795a'))
    art.ellipse((695,444,711,451),rgb('f7cc77'))
    art.ellipse((699,445,706,448),rgb('fff3be'))
    return base


def petal(d,x,y,col,size=1):
    d.line((x,y,x+size,y),col)
    d.line((x-1,y+1,x+size-1,y+1),col)


def crown(d,x,y,w,h,boost):
    # Curves in local coordinates shape the edges of a spray; local light is
    # evaluated per small clump, with light falling away at the lower fringe.
    p,q = R.random()*6.3,R.random()*6.3
    bounds = []
    for i in range(70):
        t = i*.08976
        r = 1+.09*sin(t*5+p)+.08*sin(t*12+q)+.05*sin(t*21+p)
        bounds.append((round(x+w*cos(t)*r),round(y+h*sin(t)*r)))
    d.polygon(bounds,PETALS[1+boost],outline=PETALS[boost])
    lumps = []
    for i in range(round(w*h*.26)):
        a = R.uniform(-1,1)
        b = R.uniform(-1,1)
        if a*a+b*b>.87: continue
        z = sqrt(1-a*a-b*b)
        lum = floor(3.1 + boost + 1.35*z -1.8*a - 2.5*b + R.uniform(-.7,.7))
        lumps.append((b*.4+a*.2+z*.7,round(x+w*a),round(y+h*b),max(2,min(8,lum))))
    for _,u,v,k in sorted(lumps):
        s = R.randrange(2,5)
        d.ellipse((u-s,v-s+2,u+s,v+s),PETALS[k-2])
        d.ellipse((u-s-1,v-s,u+s-1,v+s-2),PETALS[k])
        petal(d,u+R.randrange(-s,1),v-s,PETALS[k+1],R.randrange(1,3))
        if R.random()<.4: petal(d,u+2,v,PETALS[k-1])


def tree(d,x,y,s,facing):
    def pos(i,j):
        return (x+round(i*s*facing), y+round(j*s))
    for path in [[(0,0),(-3,-11),(1,-27),(0,-42),(4,-59)], [(-3,-11),(-9,-19),(-12,-31),(-30,-41),(-34,-51)],
                 [(1,-26),(16,-33),(29,-36),(38,-43),(43,-50)], [(14,-33),(17,-42),(23,-51)],
                 [(-13,-30),(-19,-47),(-18,-57)], [(-29,-41),(-43,-43)], [(37,-42),(51,-41)]]:
        lines = [pos(i,j) for i,j in path]
        for i,(a,b) in enumerate(zip(lines,lines[1:])):
            width = max(1,round((len(path)-i)*s*(2 if path[0]==(0,0) else 1.1)))
            d.line((a,b),rgb('462a40'),width+2)
            d.line((a,b),rgb('905255'),width)
            d.line([(cx-width//3,cy) for cx,cy in (a,b)],rgb('cf8263'),max(width//5,1))
    for i,j,w,h in [(-39,-46,14,10),(-29,-52,20,14),(39,-54,18,12),(26,-59,18,12),(-18,-65,22,16),(6,-69,22,16),
                     (2,-49,21,14),(-25,-43,14,10),(24,-45,11,9),(51,-43,11,8),(-11,-33,11,7),(-2,-61,16,12)]:
        crown(d,*pos(i+R.randint(-3,3),j+R.randint(-4,3)),max(5,round(s*w)),max(4,round(s*h)),int(j<=-50))


def orchard():
    trees = Image.new('RGBA',SIZE)
    d = ImageDraw.Draw(trees)
    positions = [(518,750,1.03,-1),(596,742,.71,-1),(865,751,.86,1),(903,745,.62,1),(380,755,.92,1),
                 (297,750,.6,-1),(345,93,.75,-1),(532,96,1,1),(733,127,.84,1),(899,67,.91,1),
                 (1057,99,.81,-1),(1222,74,.78,1),(1342,140,.77,-1),(251,80,.79,1),
                 (33,215,.89,1),(45,395,1,1),(34,573,.82,-1),(30,680,1.1,1),(60,779,1.24,1),
                 (205,385,.62,1),(1491,351,.83,1),(1491,522,1.03,1),
                 (126,850,.85,-1),(298,829,.75,1),(443,867,.89,1),(570,857,.91,1),(856,871,1,-1),
                 (1077,845,.92,1),(1243,856,.71,1),(1436,837,1.27,1), (1340,653,.59,-1),
                 (1160,701,.64,-1),(1048,367,.94,-1),(442,339,.78,-1),(604,292,.64,-1),(878,297,.62,-1)]
    for x,y,s,q in sorted(positions,key=lambda entry:entry[1]):
        tree(d,x,y,s,q)
    for x,y,s in [(3,60,1.7),(128,8,1.1),(474,4,1.8),(678,4,1.75),(854,11,1.15),(1145,0,1.25),(1457,17,1.86),(1516,148,1.12)]:
        for i in range(12):
            crown(d,x+round(R.randint(-47,46)*s),y+R.randint(-20,19),round(19*s),round(12*s),i//8)
    # Keep the play lane entirely free of newly placed scenery.
    trees.paste((0,0,0,0),mask=lanes)
    return trees


def garden(base):
    groves = tone(layers[14],'1a303d 1f4a47 226957 458560 6cb667 98cf6d c6e97c e5f6ac', [0,42,72,98,128,165,198,255])
    # Existing fruiting species retain their foliage shape, now in blossom.
    fruit = tone(layers[14],'4b2c44 663249 8e4462 c7557b f2829e ffb9bb fff3cc',[0,45,80,114,150,191,255])
    red = ImageChops.subtract(layers[14].getchannel(0),layers[14].getchannel(1))
    groves.paste(fruit,mask=red.point(lambda v:255 if v>5 else 0))
    trees = orchard()
    f = stack(base,layers[6],groves,layers[12])
    shadow = Image.new('L',SIZE)
    shadow.paste(trees.getchannel(3),(9,11))
    f.paste((44,32,61,255),mask=shadow.point(lambda x:x*56//255))
    d = ImageDraw.Draw(f)
    for i in range(200):
        x0 = R.randrange(W); y0 = R.randrange(H)
        for j in range(R.randrange(5,16)):
            x,y = x0+R.randint(-50,50),y0+R.randint(-11,11)
            if not(0<=x<W and 0<=y<H): continue
            if lanes.getpixel((x,y)) and R.random()<.7: continue
            if groves.getpixel((x,y))[3]: continue
            if layers[5].getpixel((x,y))[3]:
                d.line((x-5,y+2,x+4,y+2),rgb('99e5d2'))
            elif not lanes.getpixel((x,y)):
                petal(d,x+1,y+1,rgb('b27072'))
            petal(d,x,y,PETALS[R.randint(5,9)],R.choice((1,1,2)))
    f.alpha_composite(trees)
    return f,trees


HOUSES = [(242,61,88),(653,77,104),(967,43,70),(1171,82,109),(1421,203,230),(385,293,320),
          (864,293,320),(386,507,534),(895,486,513),(1038,629,656),(1402,675,702)]


def roof(surface,x,y,bottom,clay,half=46):
    d=ImageDraw.Draw(surface)
    # Splayed eaves: each course flattens and each raised tile widens at the lip.
    top = y-4
    pitch = bottom-top
    for v in range(pitch+1):
        u = v/pitch
        span = int(half*(.53+.32*u+.15*u**3))
        for dx in range(-span,span+1):
            t = dx/span
            rise = round(-4*u*abs(t)**5 + 1 - 2*(abs(t)**6)*(1-u))
            ch = (dx*8/span)%1
            step = (3,6,7,6,5,4)[int(ch*6)] + (0 if t<.61 else -1)
            if v%6==0: step-=2
            if v%6==1: step+=1
            if abs(dx)==span: step=0
            if abs(dx)==span-1: step=7
            if v>=pitch-2: step = (2,3,0)[v-pitch+2]
            d.point((x+dx,top+v+rise),clay[max(0,min(8,step))])
    for sx in [-1,1]:
        for u in (.53,1):
            xx = x+int(sx*u*half)
            yy = (top-1 if u<1 else bottom-4)
            d.ellipse((xx-3,yy-4,xx+3,yy+2),rgb('db9561'),rgb('492839'))
            d.line((xx-1,yy-2,xx+1,yy-2),rgb('ffeeb2'))
            if u==1:
                d.line((xx,yy+3,xx,yy+14),rgb('863243'))
                d.ellipse((xx-2,yy+5,xx+2,yy+9),rgb('ffe696'),rgb('8a4545'))
                d.line((xx-1,yy+10,xx-1,yy+14),rgb('ef665c'))
    for row,color in enumerate(('342738','efce98','af7559','4f3943')):
        d.line((x-half//2+1,top-2+row,x+half//2-1,top-2+row),rgb(color))
    for sign in (-1,1):
        for n in range(6):
            px=x+sign*(21+R.randrange(13)); py=bottom-R.randrange(3,12)
            petal(d,px,py,PETALS[R.randint(5,9)])


def spring():
    field,trees = garden(pave())
    buildings = stack(*layers[7:12])
    detail = Image.new('RGBA',SIZE)
    for i,(x,y,z) in enumerate(HOUSES):
        roof(detail,x,y,z, JADE if i in (2,4,7) else CREAM)
    # Match the little porches to the main roofs without losing the crest, bell or inn sign.
    for x,y in [(242,114),(653,130),(385,346),(386,560),(1038,683)]:
        d=ImageDraw.Draw(detail)
        for i in range(-41,42):
            for h in range(-6,7):
                if abs(i)>36+(h+6)//2: continue
                shade=(2,4,6,5,3)[int((i*41)/(39+h/2))%5] if h not in (-6,0,6) else 2
                d.point((x+i,y+h),JADE[shade])
    # Dojo, clock and southern portals preserve their respective original icons.
    tint = tone(buildings,'231831 34314a 446673 6fa896 bbe0b2 fff3c1', [0,50,90,143,190,255])
    for a,b,c,d in [(349,97,469,119),(350,118,391,136),(429,118,466,136),(1273,171,1338,207),(624,731,673,745),(765,731,816,745)]:
        cut=tint.crop((a,b,c,d))
        buildings.paste(cut,(a,b),cut)
    detail.paste((0,0,0,0),mask=lanes)
    front = Image.new('RGBA',SIZE)
    front.paste(trees.crop((290,655,600,739)),(290,655))
    return stack(field,buildings,detail,front,layers[13]).convert('RGB')


def publish(dst,final):
    from io import BytesIO
    data = BytesIO()
    final.save(data,format='PNG')
    path=dst/'town_base.png'
    if '--check' in sys.argv:
        assert path.read_bytes()==data.getvalue(), 'Not reproducible'
    elif '--draft' not in sys.argv:
        path.write_bytes(data.getvalue())
    print('native',final.size,final.mode,sha256(data.getvalue()).hexdigest())


if __name__ == '__main__':
    TEMP.mkdir(exist_ok=True)
    layers = read_layers()
    reference = stack(*layers)
    assert reference.tobytes() == Image.open(ROOT/'town_base.bytes').convert('RGBA').tobytes()
    notes = json.loads((ART/'provenance.json').read_bytes())
    street = notes['streetLampCenters'] + notes['gateLampCenters']
    lanes = solid(ImageChops.lighter(*[Image.frombytes('L',SIZE,(ROOT/f'{n}.bytes').read_bytes()) for n in ('broken','repaired')]))
    if '--inspect' in sys.argv:
        for n,img in enumerate(layers):
            mask = img.getchannel('A')
            print(n, mask.getbbox(), sorted(enumerate(img.convert('L').histogram(mask)),key=lambda x:-x[1])[:6])
        crop_views(reference)
        stack(*layers[7:12]).save(TEMP/'objects.png')
        sys.exit()
    final = spring()
    final.save(TEMP/'review.png')
    crop_views(final)
    publish(HERE,final)
