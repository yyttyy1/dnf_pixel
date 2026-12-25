"""District vernacular: stamped timber, fabric, ceramic roof and stonework details."""
from PIL import Image
from paint import stamp, ramp, IRON, WOOD
from street import DAMASK, LINEN, GREEN
import random, colorsys

STONE=ramp('372536 433647 555063 6e6675 83777a a58d7f b29984 d7b392 e9c99b f7dea5')
BLUE=ramp('1f2339 303051 393e65 425780 476592 517baf 6993bd 8faabd b4c8db d6e7de')
POOL=ramp('1c3044 1f434e 225262 226975 207e87 209b99 3cb3ad 7fd1bd a5e4c7 e7f1c7')
def new(w,h):return Image.new('RGBA',(w,h))
def hue(pic,angle,wash=1):
    def shift(c):
        r,g,b,a=c
        h,s,v=colorsys.rgb_to_hsv(r,g,b)
        if v<80 or not a:return c
        return (*[round(ch) for ch in colorsys.hsv_to_rgb((h+angle/360)%1,s*wash,v)],a)
    colors={c:shift(c) for n,c in pic.getcolors(4096)}
    result=new(*pic.size)
    result.putdata([colors[c] for c in pic.get_flattened_data()])
    return result

def cottage(read,k):
    # Recombine undecorated planes from our own tea house and shed, never whole shops.
    p=new(96,96)
    boards=read('shops/inn-timber.png')
    if k in (1,2,4):
        roof=read('shops/warehouse-gold-roof.png')
        p.alpha_composite(boards.crop((0,35,82,69)),(7,62))
        p.alpha_composite(hue(roof,(0,-19,153,0,189)[k],.78),(6,30))
    else:
        roof=read('shops/inn-jade-roof.png')
        p.alpha_composite(boards,(7,28))
        p.alpha_composite(hue(roof,(-161,0,0,-128,0,-175)[k],.83),(4,0))
        p.alpha_composite(hue(read('shops/inn-awning.png'),(178,0,0,2,0,-9)[k],.85),(4,47))
        p.alpha_composite(read('shops/inn-flower-boxes.png').crop((0,12,83,28)),(7,49))
    stamp(p,37,67,'''
        0000000000000000000000
        0877666666677776766650
        0433333333333333333320
        0532333332023333332320
        0644433343034333343320
        0655433443034433445420
        0655433453034533445420
        0655433453034533445420
        0655433453034533445420
        0655433453034533445420
        0655433453034533445420
        0655433453034533445420
        0655433453034533445420
        0655433453034533445420
        0644333343034333344320
        0655339973039973345420
        0655335743035743345420
        0655433333033333445420
        0655433333033333345420
        0655433333033333345420
        0655433333033333345420
        0644333333033333344420
        0322222222022222222210
        0000000000000000000000''',WOOD)
    stamp(p,34,90,'..0'+'8'*22+'0.. ..0'+'5'*22+'0.. .0'+'3'*24+'0. 0'+'7'*26+'0 0'+'4'*26+'0 '+'0'*28,STONE)
    return p.crop(p.getbbox())

def stonework(n):
    p=new(n*14+4,24)
    r=random.Random(31*n)
    for j in range(3):
        for i in range(n+1):
            x=i*14-7*(j%2)
            shade=r.choice((0,0,1,-1))
            stamp(p,x,6+j*6,'''
                .666655666656.
                57555556555443
                55445555544443
                44444554444443
                43343444444332
                .222322222222.
            ''',[STONE[max(1,min(8,v+shade))] for v in range(10)])
    for i in range(n+1):
        stamp(p,i*14,0,'''
            .000000000000.
            07666676666660
            08988888788876
            06676766676554
            04444444344443
            .1111111111111
        ''',STONE)
    return p

def rails(n):
    p=new(23*n+9,21)
    for y in (7,12):
        stamp(p,3,y,' '.join(str(k)*(23*n+3) for k in [8,5,3,1]),WOOD)
    for i in range(n+1):
        stamp(p,23*i,0,'''
            ..0000..
            .089870.
            08766760
            06777530
            04543210
            06755210
            07865320
            06765220
            05543210
            06654210
            06654210
            06755320
            06554320
            06543210
            06543210
            06543210
            06543210
            06433210
            03221110
            .000000.
        ''',WOOD)
    return p

def awning(style):
    p=new(57,44)
    for x in (5,46):stamp(p,x,3,'06730 06520 05420 06420 '*10,WOOD)
    for i in range(6):
        pal=LINEN if i%2 else [GREEN,BLUE,DAMASK][style]
        stamp(p,8*i,0,'''
            ........00000000
            .......08778776
            .......68776773
            ......68776773.
            ......78776663.
            .....78776663..
            ....78877763...
            ....78777763...
            ...78776763....
            ...78776763....
            ..78776763.....
            .78878863......
            .78878863......
            79989973.......
            56655653.......
            44444433.......
            .233332........
            ..1111.........
        ''',pal)
    stamp(p,1,29,' '.join(k*5 for k in ('0000000000','8899789988','6666765666','2233232223','1111111111','5434344344','5434344344','3323233233','2221222122','1111111111','0000000000')),WOOD)
    for i in range(10):
        for j in range(2):
            stamp(p,2+5*i,21+j*4,'.654. 69744 78432 54322 .211.',(DAMASK,GREEN,LINEN)[(i//4+style)%3])
    return p

def pennant(tone):
    p=new(21,48)
    stamp(p,1,2,'06720 05520 04520 04420 '*11,WOOD)
    stamp(p,0,0,'..80 .8980 .6750 .3420 0'+'8'*19+'0 0'+'4'*19+'0 '+'0'*21,WOOD)
    stamp(p,6,7,'''
        087666677770
        076544455530
        076545455430
        076544455430
        076544455430
        076544855430
        076548985430
        076489898430
        076898689830
        078986468980
        076898689830
        076489898430
        076548985430
        076544855430
        076544455430
        076544455430
        076544455430
        076544455430
        076544455430
        076589985430
        076890098430
        07890..09830
        0890....0980
        090......090
        00........00''',[GREEN,DAMASK,BLUE][tone])
    stamp(p,0,43,'..7764 .665540 0654430 0433320 0000000',STONE)
    return p

def target():
    p=new(19,33)
    stamp(p,6,3,'076520 065420 054320 043220 '*7,WOOD)
    stamp(p,0,7,'..876654443332112.. 0877766555554453430 0444433333322221110 .00000000000000000.',WOOD)
    stamp(p,2,0,'''
        .....00000.....
        ...008998800...
        ..08875557880..
        .0875333335780.
        .0753467643570.
        086346898643680
        075369535963570
        075379333973570
        075369535963570
        086346898643680
        .0753467643570.
        .0875333335780.
        ..08875557880..
        ...006776600...
        .....00000.....''',DAMASK)
    stamp(p,2,28,'.....6754... ...77655443. .06665454430 0433333222210 0000000000000',WOOD)
    return p

def well():
    p=new(42,40)
    for y in (24,19,14):
        for j,w in enumerate((7,11,14,16,17,17,17,16,14,11,7)):
            stamp(p,21-w,y+j,''.join(str(min(9,max(0,7-j//2-int(x%10==0)*3-x//14))) for x in range(2*w)),STONE)
    for i,w in enumerate((7,10,12,13,12,10,7)):
        stamp(p,21-w,15+i,str(1+i//2)*(2*w),POOL)
    for x in (4,33):stamp(p,x,4,'07620 07520 06520 06420 '*5,WOOD)
    for j in range(9):stamp(p,7-j//2,j,str((2,8,6,5,5,4,7,4,1)[j])*(28+2*(j//2)),BLUE)
    stamp(p,20,8,'41 '*11,WOOD)
    return p
