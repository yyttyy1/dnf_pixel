"""Native-size, deterministic Dusk Town district artwork. Run: python -B build.py."""
from pathlib import Path
import sys, hashlib, json, math, random
from PIL import Image, ImageDraw, ImageChops, ImageFilter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT/'props'), str(ROOT/'roomier-v01')]
from paint import stamp, ramp, puff, g, WOOD, IRON
import street
from ornaments import cottage, stonework, rails, awning, pennant, well, target

data = json.loads((HERE/'sites.json').read_bytes())
size = W,H = data['width'],data['height']
route = [tuple(p) for p in data['route']]
rng = random.Random(1873)
sources = {}
def source(name):
    target = ROOT/name
    sources[name] = hashlib.sha256(target.read_bytes()).hexdigest()
    return target
for filename in ['props/paint.py','props/grove.py','roomier-v01/street.py']:
    source(filename)
def read(name): return Image.open(source(name)).convert('RGBA')
def empty(): return Image.new('RGBA',size)
def mask(): return Image.new('L',size)
def poly(image,points,color): ImageDraw.Draw(image).polygon(points,fill=color)
def oval(image,x,y,w,h,color): ImageDraw.Draw(image).ellipse((x-w,y-h,x+w,y+h),fill=color)
def trail(image,pts,w,h,color=255):
    for (a,b),(c,d) in zip(pts,pts[1:]):
        n=max(1,math.ceil(math.hypot(a-c,b-d)/4))
        for j in range(n+1): oval(image,round(a+(c-a)*j/n),round(b+(d-b)*j/n),w,h,color)
def silhouette(pic,c):
    out=Image.new('RGBA',pic.size,c)
    out.putalpha(pic.getchannel('A').point(lambda v: v*c[3]//255))
    return out

atlas = json.loads(source('terrain/atlas.json').read_bytes())['motifs']
sheet = read('terrain/tiles/terrain.png')
tiles = {k:sheet.crop((8*t['col'],8*t['row'],8*(t['col']+t['cols']),8*(t['row']+t['rows']))) for k,t in atlas.items()}
def tile(dst,what,x,y): dst.alpha_composite(tiles[what],(x,y))
def field(prefix,n,weight=1):
    target=empty()
    u,v=tiles[prefix+'0'].size
    for j in range(0,H,v):
        for i in range(0,W,u):
            if weight==1 or rng.random()<weight: tile(target,prefix+str(rng.randrange(n)),i,j)
    return target

# A looping street surrounds a lower east lane. The western trail skirts the stream.
streets = mask()
for points,w,h in [
    (route,48,34), ([(720,885),(720,585),(705,462)],57,44),
    ([(205,468),(426,468),(599,449),(816,446),(958,456),(1116,433),(1300,402)],64,43),
    ([(705,454),(744,314),(777,226)],44,30), ([(975,454),(960,356),(963,228)],34,25),
    ([(1141,434),(1158,372),(1211,303)],32,29), ([(370,460),(361,559),(406,635),(496,639),(594,605),(724,611)],40,29),
    ([(281,409),(348,397),(434,398),(442,463)],29,20), ([(242,470),(237,536),(259,618),(329,660),(406,634)],27,22),
    ([(570,231),(577,310),(550,387),(502,458)],29,22),
    ([(720,593),(608,594),(541,563),(521,458)],32,26),
    ([(1251,482),(1364,493),(1404,562),(1405,611)],29,20),
    ([(949,617),(951,704),(1004,734),(1128,719),(1206,618)],28,22),
    ([(401,238),(399,145)],49,24), ([(843,211),(850,147)],48,28),
    ([(719,368),(615,356)],49,27), ([(913,447),(869,360),(864,337)],37,25),
    ([(545,587),(544,546)],33,23), ([(1269,337),(1411,315),(1424,239)],39,29),
    ([(1084,615),(1090,547)],56,29), ([(1051,247),(1052,161)],48,27),
    ([(311,302),(234,252),(229,169),(269,135)],24,19),
    ([(863,602),(860,562)],39,27), ([(1245,259),(1246,174),(1175,140)],28,19),
    ([(403,222),(506,185),(603,214),(658,156)],29,20),
    ([(892,211),(959,117),(959,68)],24,15),
    ([(0,472),(143,468)],22,23),
]: trail(streets,points,w,h)
for x,y,w,h in [(704,448,170,100),(429,207,119,67),(637,343,73,49),(853,176,90,66),
                (1068,205,99,65),(1306,305,117,88),(1100,597,120,60),(393,604,72,59),
                (715,747,81,43),(908,585,80,47),(1413,250,49,45)]: oval(streets,x,y,w,h,255)

def ground():
    grass=field('grass',8)
    grass.alpha_composite(field('blades',6,.23))
    soil=field('soil',8)
    paving=empty()
    for y in range(-5,H,24):
        shift=rng.choice([0,4,8,12,16,20,24,28])
        for x in range(-shift,W-16,32):
            if streets.getpixel((x+16,min(y+12,H-1))) and rng.random()<.91:
                tile(paving,'paving'+str(rng.randrange(12)),x,y)
    # Scalloped shoulders, with individual cobbles sitting over the broken turf.
    edge=ImageChops.subtract(streets.filter(ImageFilter.MaxFilter(5)), streets)
    edge_px=edge.load()
    for y in range(0,H,2):
        for x in range((y//2)%2,W,2):
            if edge_px[x,y] and rng.random()<.44:
                oval(streets,x,y,rng.randint(2,6),rng.randint(1,3),rng.choice((0,82,166,220,255)))
    dust=mask()
    for pts in [route,[(713,900),(720,625)],[(444,470),(708,446),(999,453),(1287,402)]]:
        trail(dust,pts,20,11,42)
    soil.paste((255,241,172,255),mask=dust)
    grass.paste(soil,mask=streets)
    grass.alpha_composite(paving)
    grass.alpha_composite(street.plaza_border(),(592,392))
    tile(grass,'bellflower',616,404)
    return grass

def river(dst):
    water=field('current',4)
    banks=empty()
    bay=(120,410)
    # Source bank rocks are 24 px wide and overlap the running water by 3 px.
    bends=[(0,97,205),(70,70,160),(160,83,160),(251,102,160),(303,74,149),
           (373,92,178),(410,120,160),(521,120,160),(596,87,164),(663,92,193),
           (712,143,246),(780,180,259),(870,129,206)]
    for (y0,l0,r0),(y1,l1,r1) in zip(bends,bends[1:]):
        for y in range(y0,min(y1,H)):
            t=(y-y0)/(y1-y0)
            a,b=round(l0+(l1-l0)*t),round(r0+(r1-r0)*t)
            if 410<=y<522: continue
            dst.paste(water.crop((a+12,y,b+13,y+1)),(a+12,y))
            for x,k in [(a,0),(b,4)]:
                strip=tiles['bank'+str(k+(y//16*3+y//37+k)%4)]
                banks.alpha_composite(strip.crop((0,y%16,24,y%16+1)),(x,y))
                if y%47==29: banks.alpha_composite(street.reeds(),(x+5,y-9))
    dst.alpha_composite(banks)
    tile(dst,'broken-bay',*bay)
    # East tea garden: a shallow stone-lined pond. Individual shore stones tint
    # from wet moss to dry sandstone, reeds share the west river's light.
    moss=ramp('283d34 364c3c 435b44 566b4e 67794c 7f8856 9b9862 b3ad76 cdc38a e3dc98')
    pond=mask()
    shore=[]
    small=random.Random(28)
    for j in range(56):
        t=math.tau*j/56
        w=89+8*math.sin(3*t)+6*math.sin(5*t)
        x=round(1254+w*math.cos(t)); y=round(744+.59*w*math.sin(t))
        shore.append((x,y))
    poly(pond,shore,255)
    dst.paste(water,mask=pond)
    for x,y in sorted(shore,key=lambda a:a[1]):
        shade=small.choice((0,-1,0,1))
        stone=small.choice(['''
            .....000000....
            ...0089887700..
            ..087787777650.
            .0877777665550.
            067766666655430
            056666655554430
            045555554443320
            .0334443333220.
            ..00122222100..
            .....00000.....''','''
            ....00000....
            ...08777700..
            ..0786887650.
            .08777776550.
            .07665565540.
            0666545554420
            0455544443320
            .03444443320.
            ..022222220..
            ...0000000...'''])
        stamp(dst,x-7,y-5,stone,[moss[min(9,max(0,c+shade))] for c in range(10)])
        if small.randrange(6)==0: dst.alpha_composite(street.reeds(),(x-8,y-16))
    for x,y in [(1218,737),(1228,741),(1283,762),(1288,753),(1299,756),(1306,742),
                (137,55),(146,50),(119,164),(128,168),(114,586),(128,601),(167,693),(176,688),(194,789)]:
        stamp(dst,x,y,'...555554... .7678876633. 685677623442 577766544432 .4566655543. ...222222...',foliage[0])
        if (x+y)%3==0:stamp(dst,x+3,y-3,g.FLOWERS[small.randrange(3)],street.PETALS[1])
    # Treads continue into the clock terrace; curb ends turn toward the viewer.
    for x,y,n in [(1191,350,5),(1347,350,4),(337,192,2),(437,191,2),(1012,209,4),
                  (508,490,4),(837,486,5),(487,375,2),(594,597,2),(798,588,4),
                  (552,684,4),(830,684,4),(248,497,3),(953,282,3)]:
        for j in range(n):tile(dst,'edging'+str((j+x)%4),x+j*16,y)
    for y,k in [(347,1),(353,0),(359,2)]:
        tile(dst,'step'+str(k),1258,y);tile(dst,'step'+str((k+1)%3),1306,y)
    for x,y in [(109,386),(177,402),(108,540),(146,321),(1161,744),(1181,768),(1308,783),(1338,742)]:
        dst.alpha_composite(street.reeds(),(x,y))

# Anchor coordinates are original world pixels, not pivots measured from a resized image.
anchors={'dojo':(118,138),'board':(232,176),'workshop':(310,138),'warehouse':(426,172),
         'tower':(584,154),'inn':(520,230),'west':(262,308),'east':(374,308),'wall':(562,265),'bridge':(0,192)}
pins={'dojo':(408,196),'board':(635,341),'workshop':(850,184),'warehouse':(1052,202),
      'tower':(1304,292),'inn':(1100,575),'west':(648,767),'east':(792,767),'wall':(1395,576),'bridge':(120,410)}
groups={k:[] for k in pins}
for name in ['buildings','workshop','shops','landmarks','bridge']:
    for row in json.loads(source(name+'/placement.json').read_bytes()):
        if int(row['layer'][:2])>=15: continue
        key=row['file'].split('-')[0]
        groups[key].append((read(name+'/'+row['file']),row['x'],row['y']))
groups['tower'].append((read('states/town_clock_stopped.png'),0,0))
def main_structures(dst):
    for key,(x,y) in pins.items():
        a,b=anchors[key]
        for img,i,j in groups[key]: dst.alpha_composite(img,(i+x-a,j+y-b))

foliage = [ramp(k) for k in g.FOREST] + [
    ramp('163f3e 15493b 195346 246451 337c55 489157 5aa55c 77b964 a1ce71 d5e082'),
    ramp('573339 723e36 8a4435 a95734 c56c35 d9903c e4aa41 eebf4b f2d760 f9e985'),
    ramp('562d3a 702e32 863237 993d32 af4831 c56035 d87838 e6933c f2a04c faba5f')]
def tree(pic,x,y,k,col,light=0):
    stamp(pic,x+11,y+21,g.BARK,WOOD)
    for a,b,t,flip,sun in g.TREES[k]: puff(pic,x+a,y+b,t,flip,sun+light,foliage[col])
def grove(dst):
    # Irregular forest shoulders and deliberate view corridors between buildings.
    zones=[
      [(-30,-34),(96,-34),(36,93),(55,194),(74,238),(25,311),(81,410),(21,429),(-30,406)],
      [(-24,504),(63,499),(94,528),(39,602),(84,706),(166,799),(73,898),(-34,894)],
      [(194,-44),(1564,-44),(1564,900),(1198,900),(1258,793),(1435,737),(1490,581),(1485,483),(1391,402),(1501,331),(1466,206),(1378,174),(1337,109),(1162,96),(1080,59),(939,65),(846,38),(747,89),(667,53),(587,126),(507,57),(378,48),(262,77),(173,43)],
      [(243,900),(271,849),(309,761),(371,786),(421,737),(479,730),(559,688),(608,703),(587,761),(647,869),(648,900)],
      [(808,900),(777,806),(855,799),(902,745),(1032,812),(1153,762),(1260,791),(1250,881)],
      [(368,294),(453,278),(492,297),(469,336),(369,342),(351,331)],
      [(974,303),(1049,271),(1109,298),(1090,354),(1020,376),(984,349)],
      [(577,253),(642,241),(683,254),(648,281),(595,274)],
      [(788,268),(834,250),(895,274),(905,298),(807,300)],
      [(1264,611),(1318,543),(1343,587),(1390,615),(1322,663)],
      [(1120,662),(1178,647),(1196,664),(1144,685)],
      [(430,524),(454,503),(458,530),(451,548)],
    ]
    coverage=mask()
    for shape in zones: poly(coverage,shape,255)
    coords=[]
    for y in range(-17,H+36,16):
        for x in range(-12,W+20,23):
            a,b=x+rng.randint(-6,7),y+rng.randint(-5,6)
            if coverage.getpixel((max(0,min(W-1,a)),max(0,min(H-1,b)))):
                coords.append((a-20,b-22,-1 if rng.randrange(4) else -2))
    for x,y,n in [(222,43,3),(302,79,3),(482,104,3),(695,108,4),(736,66,3),
        (978,60,2),(1107,64,3),(1254,105,4),(1331,136,4),(1431,122,3),
        (173,301,2),(193,340,2),(273,106,1),(379,265,2),(467,284,2),
        (506,262,2),(589,255,1),(876,264,1),(999,334,2),(1045,356,3),
        (1420,367,2),(1317,498,2),(1434,591,3),(1298,628,2),(1153,491,1),
        (197,544,1),(303,548,1),(290,674,4),(318,731,3),(481,656,2),
        (576,741,2),(365,685,2),(784,699,2),(828,724,2),(945,751,1),
        (1070,665,2),(1189,761,2),(804,505,1),(457,531,1),(357,285,1)]:
        for i in range(n): coords.append((x+19*i,y+rng.randint(-10,11),0))
    leaves=empty()
    for x,y,light in sorted(coords,key=lambda p:p[1]):
        warm=(math.sin(x/83)+math.cos(y/38)>1.55 and y<590) or (955<x<1100 and 250<y<420) or (242<x<428 and 650<y<746)
        tone=rng.choice([4,4,5,2] if warm else [0,1,2,2,3] if light==0 else [2,0,3,3])
        tree(leaves,x,y,rng.randrange(3),tone,light)
        if rng.randrange(3)==0:
            puff(leaves,x+rng.randrange(22),y+22,rng.randrange(4),rng.randrange(2),light,rng.choice(foliage[:3]))
    dst.alpha_composite(silhouette(leaves,(36,45,42,57)),(7,6))
    dst.alpha_composite(leaves)

street_parts={n:read('props/parts/'+n+'.png') for n in ['bell-lamp','river-seat','split-oak-rail','dojo-garden','forge-garden','west-bank-bloom','southwest-bloom','southeast-bloom']}
street_parts.update({f'tub{i}':read(f'roomier-v01/tub-{i}.png') for i in range(3)})
street_parts.update(cart=read('roomier-v01/cart.png'),freight=read('shops/warehouse-freight.png'))
def decor(dst):
    def put(art,x,y,cast=3):
        if isinstance(art,str): art=street_parts[art]
        dst.alpha_composite(silhouette(art,(54,32,55,64)),(x+cast,y+cast))
        dst.alpha_composite(art,(x,y))
    for x,y,n in [(464,741,12),(807,741,8),(1220,178,10),(1322,192,8),(298,107,5),
                  (463,107,6),(393,341,5),(964,365,7),(1078,364,3),(1364,556,2),(1421,556,3)]:
        put(stonework(n),x,y)
    for x,y,n in [(211,300,2),(76,429,2),(71,491,2),(236,717,3),(426,684,4),(562,133,3),
                  (1025,117,4),(940,514,3),(1014,663,3),(308,538,2),(1163,500,2),(1370,339,3)]:
        put(rails(n),x,y)
    for name,x,y in [('dojo-garden',450,120),('forge-garden',1116,84),('west-bank-bloom',181,371),
        ('southwest-bloom',386,662),('southeast-bloom',773,644),('west-bank-bloom',595,683),
        ('dojo-garden',968,501),('west-bank-bloom',1153,507),('forge-garden',842,240),
        ('forge-garden',1306,189),('dojo-garden',526,300),('southwest-bloom',984,653),
        ('west-bank-bloom',464,335),('southwest-bloom',1370,628),('west-bank-bloom',194,155),
        ('west-bank-bloom',263,668),('west-bank-bloom',431,543),('dojo-garden',1345,363)]:
        put(name,x,y,2)
    for x,y,k in [(242,153,0),(653,169,3),(966,105,4),(1171,144,1),(1421,265,2),
                  (385,385,5),(863,355,2),(386,599,3),(1038,721,0),(1402,738,4),(895,549,1)]:
        pic=cottage(read,k);put(pic,x-pic.width//2,y-pic.height,5)
    for x,y,style in [(446,382,1),(582,577,2),(958,568,0),(1104,719,1),(1369,482,0)]:
        put(awning(style),x,y-43)
    for x,y in [(929,163),(1116,188),(924,93),(478,586),(287,715),(1138,149),(1362,510)]:
        put('freight',x,y,2)
    put('cart',792,518)
    for x,y in [(202,216),(529,173),(661,348),(476,400),(198,488),(326,625),(386,651),
                (1237,255),(1357,306),(1017,551),(984,394),(884,386),(628,662),
                (937,536),(853,544),(992,725),(662,544),(556,566)]:
        put('tub'+str((x+y)%3),x,y,2)
    for x,y in [(78,461),(210,425),(225,269),(275,632),(375,401),(511,395),(560,366),(804,379),
                (609,511),(826,628),(1210,252),(1234,661),(1016,462),(520,650),(1350,427),(1384,591)]:
        put('river-seat',x,y,2)
    for x,y in [(237,377),(111,392),(329,172),(475,168),(578,316),(680,317),(545,380),
                (778,356),(790,144),(912,153),(979,162),(1102,181),(1257,244),(1341,259),
                (1038,542),(1164,542),(329,579),(455,587),(573,515),(773,506),(353,395),
                (902,335),(1129,341),(1169,367),(1162,687),(962,654),(1412,504),(803,627),
                (317,346),(651,685),(774,685),(536,125),(253,568)]: put('bell-lamp',x,y,2)
    for x,y in [(600,709),(834,709),(1184,191),(1368,253),(313,151),(494,150),(761,124),(1103,124)]:
        put(pennant((x+y)%3),x,y)
    for x,y in [(286,192),(264,196),(294,158),(568,155)]: put(target(),x,y)
    for x,y in [(531,519),(1216,137),(1300,452)]: put(well(),x,y)

def verges(base,objects):
    # Gaps in a flower bank lead down to the last house and pond.
    small=random.Random(718)
    for points in [[(1144,724),(1158,696),(1235,685),(1305,692),(1362,725),(1408,747)],
                   [(338,667),(327,689),(296,712)],[(558,640),(587,666),(642,696)],
                   [(937,643),(905,666),(892,689)],[(1336,529),(1361,579),(1402,601)],
                   [(212,242),(225,297),(235,313)]]:
        for (x,y),(u,v) in zip(points,points[1:]):
            n=math.ceil(math.hypot(u-x,v-y)/12)
            for i in range(n):
                a,b=round(x+(u-x)*i/n),round(y+(v-y)*i/n)
                for j in range(3):
                    dx,dy=small.randint(-7,7),small.randint(-6,6)
                    oval(base,a+dx,b+dy,small.randint(3,7),small.randint(2,4),(194,181,104,255))
                    if j==1:
                        oval(base,a+dx,b+dy,5,3,(146,143,69,255))
                        oval(base,a+dx,b+dy-1,5,3,(214,197,130,255))
                        oval(base,a+dx-1,b+dy-2,4,1,(231,210,146,255))
    for x,y,n in [(164,110,3),(264,58,5),(399,61,6),(470,78,3),(679,68,4),(742,100,4),
        (1003,83,6),(1217,88,4),(1262,143,7),(1391,145,5),(1403,302,4),(897,316,2),
        (274,97,2),(573,269,5),(313,323,3),(119,558,2),(198,569,3),
        (282,533,2),(413,502,3),(477,529,2),(963,483,5),(989,321,3),(1191,532,2),
        (1346,543,4),(1214,634,4),(1248,678,3),(1370,757,6),(1357,676,4),(1420,764,3),
        (861,734,5),(478,765,5),(576,771,3),(838,768,5),(346,744,5),(504,699,6),
        (179,655,4),(327,620,2),(982,664,3),(268,748,2),(606,793,3),(790,821,3),
        (188,44,3),(23,493,2),(30,414,3),(727,128,2),(1196,351,2)]:
        hue=small.randrange(3)
        for j in range(n):
            a=x+13*j+small.randrange(-3,3); b=y+small.randrange(-5,5)
            k=small.randrange(3)
            if small.random()<.33:
                puff(objects,a,b-4,k,j%2,0,foliage[small.randrange(3)])
            else:
                stamp(objects,a,b,g.LEAF_FANS[k],foliage[small.randrange(3)])
                for _ in range(small.randrange(3)):
                    stamp(objects,a+small.randrange(9),b+small.randrange(-2,3),g.FLOWERS[small.randrange(5)],street.PETALS[hue])

def check_path(actors):
    assert all((s['x'],s['y']) in route for s in data['sites'])
    assert route[0]==route[-1]
    steps=0
    bounds=actors.getchannel('A').point(lambda a:255 if a>127 else 0)
    issues=[]
    for (x,y),(u,v) in zip(route,route[1:]):
        n=max(abs(x-u),abs(y-v))
        for i in range(n):
            a,b=round(x+(u-x)*i/n),round(y+(v-y)*i/n)
            steps+=1
            hit=bounds.crop((a-10,b-30,a+11,b+4)).getbbox()
            if hit:
                issues.append((a,b,a-10+hit[0],b-30+hit[1]))
            assert streets.getpixel((a,b))>=220
    print('path:',steps,'pixel steps;',len(issues),'occluded',issues[::12])
    return steps,issues

def output(world,steps):
    assert world.getchannel('A').getextrema()==(255,255)
    world.save(HERE/'world.png')
    assert Image.open(HERE/'world.png').tobytes()==world.tobytes()
    detail=Image.new('RGB',(1280,920))
    for y,box in [(0,(65,370,385,505)),(540,(563,693,883,788))]:
        p=world.crop(box)
        detail.paste(p.resize((4*p.width,4*p.height),Image.Resampling.NEAREST),(0,y))
    detail.save(HERE/'detail.png')
    stamps={k:hashlib.sha256((HERE/k).read_bytes()).hexdigest() for k in ['world.png','detail.png','sites.json','build.py','ornaments.py']}
    info={'size':size,'camera':[640,360],'districtStops':len(data['sites']), 'footSamples':steps,
          'routeLengthPixels':round(sum(math.dist(a,b) for a,b in zip(route,route[1:])),2),
          'viewMask':{'left':-10,'right':10,'top':-30,'bottom':3,'minOpacity':128,'overlaps':0},
          'structureFootAnchors':pins,'sourceSha256RelativeToParent':sources,'filesSha256':stamps}
    (HERE/'provenance.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
    print(len(sources),'sources;',stamps['world.png'])

if __name__=='__main__':
    base=ground()
    river(base)
    actors=empty()
    grove(actors)
    verges(base,actors)
    decor(actors)
    main_structures(actors)
    steps,issues=check_path(actors)
    assert not issues, 'See overlapping foreground coordinates above'
    base.alpha_composite(actors)
    output(base,steps)
