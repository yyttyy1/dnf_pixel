"""候钟埠 original pixel cuts. Run via build.py. All artwork is native scale."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageColor
from functools import lru_cache
from math import sin, cos, radians, sqrt, pi
import random, json, hashlib

PACK = Path(__file__).resolve().parents[1]
ROOT = PACK.parents[4]
ART = ROOT/'.agents/art/maps/dusk-town-rework-v1/production-a'
TEMP = ROOT/'.agents/tmp/p4-j41'
PREP = PACK.parents[1]/'prep'
RENDER = PACK/'render'
TILED = PACK/'tiled'
SPEC = json.loads((RENDER/'bell_quay_objects.json').read_text('utf8'))
SIZE = tuple(SPEC['size'])
USED = {}

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def blank(w=640,h=360): return Image.new('RGBA',(w,h))
def palette(s): return [ImageColor.getrgb('#'+i)+(255,) for i in s.split()]
TEAK = palette('331f32 4a2834 653635 834635 9c573c b76e42 cc834b e39f5a f5c078 ffde90')
CEDAR = palette('694035 86523e 9c6043 b97550 c98955 d89860 e3a869 ecba79 f1cb87 ffdf9a')
GOLD = palette('382236 5c2f36 824333 a65b2f c57a35 dd923b f8ad45 ffc857 ffe988 fff4c6')
SILK = palette('291932 501e36 782033 962036 bb2734 d43b31 e75036 f47540 ffab65 ffde8b')
STONE = palette('292038 373249 474057 5c5266 716574 8b777b a58b83 c6a592 e2c69b f8e0b1')
TIDE = palette('1c2239 213549 215062 216276 217d88 22978f 32b9ac 78d9bd abecce fff3c6')
MOON = palette('202138 2d2e4f 3b4772 475d92 4e78aa 609dc9 7bc2de 99d8e6 c1eff0 fff7cb')
CLOUD = palette('506593 627cac 7197be 82b0ca 96c8d6 aae0df c1ede3 d5f2e6 edf9df fff4ce')
PEAK = palette('28345a 33476a 3f5979 496989 547c93 5a9399 69a9a8 7cbfb0 a1dad1 bae3cd')
ROPE = palette('422636 674036 8c603e aa7e4f d6a35f f0ce81 ffe4a7 fff4c6 fff8df ffffff')

def stamp(im,x,y,rows,pal=TEAK):
    """Text pixels are hand-authored shade indices; dots leave the previous layer intact."""
    rows=rows.split() if isinstance(rows,str) else rows
    for j,row in enumerate(rows,y):
        if 0<=j<im.height:
            for i,c in enumerate(row,x):
                if c!='.' and 0<=i<im.width: im.putpixel((i,j),pal[int(c)])

@lru_cache(None)
def asset(file):
    path=ART/(file+'.png')
    USED[path.relative_to(ROOT).as_posix()]=digest(path)
    im=Image.open(path).convert('RGBA')
    im.putalpha(im.getchannel('A').point(lambda v:255 if v>=128 else 0))
    return im

def put(im,file,x,y,crop=None,flip=False):
    src=asset(file)
    if crop: src=src.crop(crop)
    if flip: src=ImageOps.mirror(src)
    im.alpha_composite(src,(x,y))

def rope(im,x,y,x2,y2,dip=0,palette=ROPE):
    d=ImageDraw.Draw(im); n=max(abs(x2-x),abs(y2-y),1)
    pts=[]
    for i in range(n+1):
        t=i/n
        pts.append((round(x+(x2-x)*t),round(y+(y2-y)*t+4*dip*t*(1-t))))
    sx,sy=(0,1) if abs(x2-x)>abs(y2-y) else (1,0)
    for j,tone in [(1,0),(-1,1),(0,4)]:d.line([(a+j*sx,b+j*sy) for a,b in pts],fill=palette[tone])
    for i,(a,b) in enumerate(pts):
        if i%4==1:d.point((a,b),palette[5])
    return pts

def clouds():
    """Cut cloud banks by stepped profiles; the three tonal planes recede into haze."""
    im=blank(); d=ImageDraw.Draw(im); r=random.Random(526)
    for y in range(360): d.line((0,y,639,y),CLOUD[2+int(y>33)+int(y>68)])
    profile=(0,1,1,2,2,2,3,5,5,5,4,4,3,4,6,7,8,8,8,7,7,5,4,4,5,5,5,4,3,3,3,2,1,1,1,0)
    def bank(x,y,scale,step,light):
        n=len(profile); pts=profile[::r.choice((-1,1))]
        for q,height in enumerate(pts):
            a=x+q*scale; top=y-height*step; b=a+scale-1
            d.rectangle((a,top,b,y+step),fill=CLOUD[light-2])
            d.rectangle((a,top,b,top+step*2),fill=CLOUD[light-1])
            d.rectangle((a,top,b,top+(step if q<n/2 else 0)),fill=CLOUD[light])
    for y in range(22,390,36):
        for x in range(-70,650,77):bank(x+r.randrange(-18,25),y+r.randrange(-10,11),r.randrange(2,5),r.choice([3,4,6]),r.choice([7,8,9]))
    for x,y,h in [(-4,24,136),(225,14,110),(403,33,97),(645,16,161),(169,224,149),(498,229,114),(-6,229,180),(599,265,122)]:
        # Split, mossy basalt columns under the cloud line, shaded in cliff facets.
        for shift,drop,w in [(15,28,27),(-23,43,31),(-7,0,17),(6,9,9)]:
            edge=-1
            for j in range(h-drop):
                v=j/(h-drop); k=max(0,round(1.75*w*(v**.72))-1); t=min(6,round(v*5))
                a,b=x+shift-k,x+shift+k//2
                if edge!=k and r.random()<.14: k+=3
                edge=k
                d.line((a,y+j+drop,b,y+j+drop),PEAK[min(9,t+2)])
                d.line((a,y+j+drop,a+k//2,y+j+drop),PEAK[min(9,t+4)])
                if k>=6:d.line((a+k//2+1,y+j+drop,a+k//2+k//6,y+j+drop),PEAK[t+3])
                if j in (0,1,3,5):d.line((a-1,y+j+drop,b+3,y+j+drop),PEAK[6])
        for i in range(3):bank(x-72+r.randrange(-16,16),y+h-22+10*i,4,3,8)
    for i in range(120):
        x=r.randrange(640); y=r.randrange(355); ln=r.randrange(5,35)
        d.line((x,y,x+ln,y),CLOUD[r.choice([6,7,8])])
        if ln>22:d.line((x+6,y-2,x+ln-5,y-2),CLOUD[7])
    return im

# The accessible wood floor follows the actual bridge shoulders. Inset the 15×15
# foot ONCE. The stair to the north starts immediately under the threshold.
FLOOR=[(83,76),(192,76),(204,85),(204,106),(223,120),(246,120),(268,103),(268,78),
       (372,78),(372,103),(394,120),(417,120),(436,106),(436,85),(448,76),(557,76),
       (557,253),(463,253),(444,242),(444,218),(421,205),(403,205),(386,219),(386,247),
       (366,247),(366,301),(352,307),(288,307),(274,301),(274,247),(254,247),(254,219),
       (237,205),(219,205),(196,218),(196,242),(177,253),(83,253)]
DECK=[(19,56),(203,56),(214,66),(214,100),(228,111),(241,111),(255,100),(255,48),
       (385,48),(385,100),(399,111),(412,111),(426,100),(426,66),(437,56),(621,56),
       (621,246),(598,263),(459,263),(435,248),(435,223),(417,213),(406,213),(395,223),
       (395,298),(365,320),(275,320),(245,298),(245,223),(234,213),(223,213),(205,223),
       (205,248),(181,263),(42,263),(19,246)]

def deck_mask():
    m=Image.new('L',SIZE); ImageDraw.Draw(m).polygon(DECK,255);return m

def beams():
    im=blank();d=ImageDraw.Draw(im)
    for x,y,t in [(21,238,78),(66,249,55),(123,250,80),(173,248,33),(257,286,55),(290,311,62),
                  (345,311,62),(377,289,42),(449,238,55),(496,250,60),(559,250,35),(602,230,96)]:
        for dx in (-1,1):
            for i,p in enumerate([0,2,4,4,3,1]): d.line((x+4,y+40+i,x+4+dx*16,y+11+i),TEAK[p])
        stamp(im,x,y,(['056434322010','057443322110','065344322010']*(t//3))+['04533221200.','0352321110..','002110100...'],TEAK)
        for j in (21,t-10): stamp(im,x-1,y+j,'02222222221210 06756665443320 05343432332110 01212121211110',STONE)
    for dy,p in [(18,0),(16,1),(13,2),(12,0),(9,4),(5,3),(2,2)]:
        im.paste(TEAK[p],(0,dy,640,360+dy),deck_mask())
    for a,b,y in [(28,178,265),(281,359,321),(463,609,265),(216,240,222),(400,424,222)]:
        for i in range(a,b,12):stamp(im,i,y,'11212111002 57766533104 35434322103 34333212102 11121111001 00000000000')
    return im

def floorboards():
    im=blank(); d=ImageDraw.Draw(im);r=random.Random(92)
    for y in range(48,329,8):
        x=-r.randrange(61)
        while x<640:
            w=r.randrange(42,91); bump=r.choice([0,0,0,-1,1]);midtone=5+bump
            for yy,t in enumerate([1,midtone+2,midtone,midtone,midtone,midtone,midtone,midtone-1]):
                d.line((x,y+yy,x+w-1,y+yy),CEDAR[t]);d.point((x,y+yy),CEDAR[1]);d.point((x+1,y+yy),CEDAR[t+1])
            for pin in [x+3,x+w-4]:stamp(im,pin,y+3,'42 67',CEDAR)
            for a in range(3):
                i=x+r.randrange(3,w-18); j=y+r.randrange(2,7)
                d.line((i,j,i+r.randrange(3,13),j),CEDAR[midtone+(-1 if a==1 else 1)])
            if r.random()<.25:stamp(im,x+w//2-7,y+2,'....555555.... ..443333334... 43456654434444 ...4555554....',CEDAR)
            x+=w
    im.putalpha(deck_mask())
    d.line(DECK+[DECK[0]],TEAK[0],width=3)
    d.line(DECK+[DECK[0]],TEAK[7])
    for x in [86,193,263,373,441,548]:
        for j in range(78 if x not in [263,373] else 85,245,12):
            stamp(im,x,j,'3453 5743 4643 4653 4643 4643 5643 4643 4643 4643 4643 5643',CEDAR)
    return im

def inlays():
    """Half-depth brass grooves, not emitted light. A sanded wind vane with inlaid points."""
    im=blank();d=ImageDraw.Draw(im)
    # Four distinct brass inlays in front of the physical doors.
    for site,pal in zip(SPEC['sites'],[GOLD,TEAK,TIDE,MOON]):
        x,y=site['center']; s=1 if x<320 else -1
        if site['id']=='echo_mine':
            for i in range(-38,15,9): stamp(im,x+i,y-13,('3653 5742 4642 3642 '*6)+'2431 1220',TEAK)
            for j in (-9,8):
                stamp(im,x-40,y+j,' '.join(str(c)*58 for c in [1,8,5,2]),STONE)
                for i in range(-38,15,9):stamp(im,x+i,y+j,'69 43',GOLD)
        elif site['id']=='echo_rift':
            for j in (-8,5):
                for i in range(4):stamp(im,x-13+i*12,y+j,'....67886... ...583345... 56634..45565 2332.....323',TIDE)
        else:
            for j in (-8,6):
                for i in range(-34,10,8):
                    stamp(im,x+s*i,y+j,'..764... 75535677 44365344 ..432...',pal)
        for dx in (13,23):
            arrow='...6 ..67 .684 584. 35.. 584. .684 ..67 ...6'.split()
            stamp(im,x+s*dx,y-4,arrow if s>0 else [k[::-1] for k in arrow],pal)
    for y in (94,106,222):
        for x in [297,337]:stamp(im,x,y,'...8... ..898.. .89478. 8945478 34...43',GOLD)
    # Eight compass points, long rays aligned with the primary walkable axes.
    for i in range(8):
        a=i*pi/4; dx=cos(a);dy=sin(a);size=57 if i%2==0 else 36
        for p in range(6,size):
            w=max(0,round(10*(size-p)/(size-6)))
            for k in range(-w,w+1):
                x=round(320+p*dx-k*dy);y=round(165+.60*(p*dy+k*dx))
                tone=(3 if abs(k)==w else 6 if k>=0 else 5)
                if not (tone==5 and (y%8 in [0,1])):d.point((x,y),CEDAR[tone])
    def belt(x,y,rx,ry,steps):
        for yp in range(-ry,ry+1):
            for xp in range(-rx,rx+1):
                f=sqrt((xp/rx)**2+(yp/ry)**2)
                n=round((1-f)*rx)
                if f>1 or n>=len(steps):continue
                k=steps[n];pal=GOLD if k>=0 else TIDE
                d.point((x+xp,y+yp),pal[max(0,min(9,abs(k)+int(yp<0)-int(xp>0 and yp>0)))])
    belt(320,165,40,24,[3,6,6,4,4,3]);belt(320,165,15,9,[3,6,5,4]);belt(320,165,7,4,[3,6,5,-3,-4,-5,-6,-7])
    for i in range(8):
        a=i*pi/4; stamp(im,round(318+40*cos(a)),round(163+24*sin(a)), '..4.. .684. 79354 .664. ..4..',GOLD)
    # Copper setting matches the 65 × 29 P01 idle/response slot at (320,280).
    belt(320,282,36,17,[1,2,1,2,3,3,2,1]);belt(320,280,36,17,[1,4,6,6,3,2,-2,-3,-2,4,6,3,2,-3,-3,-4,-3,-3,-4,-4,-4,-4,-5,-5,-5,-5,-5,-5,-5,-5,-5,-5,-5,-5,-5,-5,-5])
    for i in range(12):
        a=i*pi/6;x=round(320+31*cos(a));y=round(280+14*sin(a))
        stamp(im,x-2,y-2,'..3.. .784. 89452 .653. ..2..',GOLD)
    stamp(im,308,276,'...........66........... .........679976......... .......6785445876....... .....67854466445876..... ...678433568865334876... ...223456785587654322... .......254....452....... .......23......32.......',GOLD)
    return im

def crown(im,x,y):
    stamp(im,x-5,y-6,'....00.... ...0790... ..097740.. .07876420. 0766654320 0855433210 0366654320 .02111110. ..000000..',GOLD)

def column(im,x,y,h,tone=TEAK):
    head='000000000 088777650 075543431 031221120 087676530 054433320'.split()
    trunk='066544320 076544320 065543320 065443320 075443320 066433320'.split()
    foot='013323320 088777650 055432320 031212110 022211220 000000000'.split()
    stamp(im,x,y,head+[trunk[i%6] for i in range(h-12)]+foot,tone)
    stamp(im,x-2,y+h-5,'.01111111110. 0787767676650 0554543424330 0343332222210 0111221211210 0000000000000',STONE)

def lintel(im,x,y,n):
    stamp(im,x,y,[('0'*n),('89678766'*n)[:n],('66545344'*n)[:n],('23233321'*n)[:n],('11221121'*n)[:n],('0'*n)])
    for q in [x+3,x+n-10]:stamp(im,q,y,'0156510 0787640 0545430 0754320 0123210 0011100',GOLD)

def bell(im,cx,y,side=0,small=False):
    # A flared lip, a hammered shoulder, two bands of carving and a free clapper.
    normal='''
        ...........00000...........
        ..........0897850..........
        ..........0600040..........
        .........023556420.........
        ........07898776440........
        .......0766433344430.......
        ......067899888776430......
        .....06987555444455320.....
        ....0789856656544443320....
        ....0676554434333234320....
        ....0367788777766654430....
        ...079976543343222456420...
        ...078766554565344433320...
        ...078766655676544433320...
        ...078766656898644433320...
        ...078766565787654433320...
        ..07897665456765444433320..
        ..07876555555654443333320..
        ..06755544444333333222220..
        .0788888999888887777665430.
        .0555654443333333322233320.
        078998888888888777776664320
        056665555544444444443332210
        .0232222211111111111122210.
        ..00000000034443000000000..
        ..........0765420..........
        ...........04530...........
        ............000............
    '''
    little='''
        .......00000.......
        ......0887640......
        ......0600030......
        .....024555420.....
        ....07899887630....
        ...0787643344320...
        ...0776777765430...
        ..079865565443320..
        ..077665676544320..
        ..078656898644320..
        ..077665676543320..
        .07866555654433220.
        .06654443333322220.
        0789998888777666540
        0655544333333222210
        .02221111111111220.
        ..000000545000000..
        .......07540.......
        ........020........
    '''
    rows=(little if small else normal).split();w=len(rows[0]);h=len(rows)
    for j,s in enumerate(rows):
        x0=cx-w//2+round(side*(j/h)*4)
        for i,n in enumerate(s):
            if n!='.':im.putpixel((x0+i,y+j-round(side*(i-w//2)/6)),GOLD[int(n)])

def twins(phase):
    im=blank(); side=1 if phase else -1
    bell(im,292,44,side);bell(im,348,46,-side,True)
    return im

def summit():
    im=blank();d=ImageDraw.Draw(im)
    put(im,'buildings/dojo-hall',269,14)
    for x in [292,348]:
        for j in range(31):
            w=min(18,11+j*2)
            stamp(im,x-w,40+j,['1'+('2334423'*6)[:w*2-2]+'1'],STONE)
        rope(im,x,34,x,49)
    for x in (265,316,367): column(im,x,31,48,SILK if x==316 else TEAK)
    for i in range(3):stamp(im,276-i*3,75+3*i,['0'+'8'*(89+6*i)+'0','0'+('76667576'*14)[:89+6*i]+'0','0'+'3'*(89+6*i)+'0'],STONE)
    lintel(im,261,36,118)
    put(im,'buildings/dojo-ridge',258,-11)
    put(im,'landmarks/west-eaves',297,13)
    for x in (264,375):
        stamp(im,x-3,40,'0554320 0776540 '+'0654320 0644320 '*7+'0766530 0564320 0442220 022.210 01...10',SILK)
        stamp(im,x-2,45,'..9.. .777. 77.77 .777. ..7..',GOLD)
    # Central red prayer knot above the passage; tails split in the middle.
    stamp(im,307,34,'''
        ..0000..............0000..
        .0876500...0000...0077640.
        076554320.077650.075444320
        06510.054076555407540.0230
        07520..0255488543540..0430
        075400..06766665550..02430
        .0576430574355424755554320
        ..02366652035530264544320.
        ...002221057667502332200..
        .....02457654456754420....
        ....0467644255344465420...
        ...067652035765402465420..
        ..076542006788650.0465420.
        ..055420.02766520..045320.
        .063120...044420....02530.
        .04..0.....0440......0.20.
        .0........076530........0.
        ..........055430..........
        ..........032220..........
        ..........01.110..........
    ''',SILK)
    for x in (246,378):put(im,'props/parts/bell-lamp',x,50)
    return im

def cottages():
    im=blank();d=ImageDraw.Draw(im)
    for x,roof,window in [(112,'warehouse-gold-roof',55),(445,'inn-jade-roof',8)]:
        put(im,'shops/inn-timber',x,5)
        put(im,'shops/'+roof,x-2,-13)
        put(im,'shops/inn-upper-flowers',x+7,32)
        put(im,'shops/inn-counter',x+29,46,(0,0,26,24))
        # A face and a raised hand are seen through the rice-paper window.
        stamp(im,x+window+4,44,'''
              ...2222.... ..222222... ..222222... ..22222.... ...222.....
              ...222...22 ..22222222. .2222222... 22222222... 22222222...
              ''',TEAK)
        for a in [x+window+6,x+window+12]:d.line((a,43,a,58),TEAK[0])
    for x in (88,148):column(im,x,38,35)
    cord=rope(im,91,41,151,41,6)
    for k,p in [(6,MOON),(24,SILK),(41,TIDE)]:
        x,y=cord[k]
        stamp(im,x,y-1,'''
            ..01......01... .05610..01550.. 06576500567560.
            075577676655560 065665545565540 055466546555530
            034065545550230 010.65544550.00 ....66545550...
            ....64445450... ....86667650... ....34443420...
            ''',p)
        for j in (2,10):stamp(im,x+j,y-3,'10 40 33 20',ROPE)
    # Bunched fish net between the second house and the moon observatory.
    column(im,537,33,39);cord=rope(im,487,39,541,34,9)
    for k in range(1,len(cord)):
        x,y=cord[k];h=round(8+16*sin(k*pi/55))
        for j in range(1,h+1):
            if (k+j)%6 and (k-j)%6:continue
            px,py=x+round((514-x)*j/52),y+j
            d.point((px,py+1),TIDE[1]);d.point((px,py),TIDE[7 if k%3 else 5])
        if k%6==3:stamp(im,px-1,py,'.1. 575 242 .1.',GOLD)
    put(im,'props/parts/split-oak-rail',501,55)
    put(im,'shops/warehouse-freight',152,57,(0,0,48,21))
    return im

def chamber(im,x,y,p):
    # The same deep portico is visible beneath all four different rooflines.
    stamp(im,x,y,['0'+('122321223'*7)+'0']*52,p)
    for iy in range(6,50,10):
        for dx in range(0,56,11):stamp(im,x+dx+3,y+iy,'..4.... ..34... ..342.. .2432.. ..32... ..2....',p)
    for a in (x-3,x+59):column(im,a,y-2,57)
    lintel(im,x-8,y-3,81)
    for j in range(2):stamp(im,x-2*j,y+52+4*j,[s*(65+4*j) for s in '8651'],STONE)

def road():
    im=blank();chamber(im,13,57,TEAK)
    put(im,'shops/inn-awning',1,36)
    put(im,'buildings/board-roof',18,24)
    rope(im,43,55,43,64);bell(im,43,60)
    put(im,'landmarks/wall-blocks',-34,91)
    put(im,'landmarks/wall-blocks',-46,76)
    rope(im,9,84,43,86,6)
    stamp(im,35,85,'.......3... ......553.. .....76643. ......543.. ....46532.. ...575320.. ..574320... .564330.... .542.2..... .3...1.....',SILK)
    put(im,'landmarks/east-pennant',69,53)
    return im

def mine():
    im=blank();chamber(im,13,163,STONE)
    for x in [15,62]:column(im,x,136,35,STONE);crown(im,x+4,137)
    for y in [144,158]:lintel(im,8,y,72)
    for x in (19,66):
        stamp(im,x-7,144,'''
          ....0000000.... ..00677666500.. .0764311133650.
          .0631176711130. 064017656701350 053011565110140
          042001111100240 .0442111112330. ..03444444430..
          ....0000000....''',GOLD)
    for x,s in [(19,1),(66,-1)]:rope(im,x,150,x+s*8,180)
    stamp(im,23,174,'''
        ...0000000000000000000000000000000000...
        .00666777888899999988888777776666654400.
        0754421133321111222222211111232111223440
        0653211111111111111111111111111111112330
        0988889999999998888888888777777777766650
        0776766555555555555555555544444444444430
        0343333333333332222322222222222222222210
        .07874567776547555555467555434534454430.
        .07873456766536555444366444433433444330.
        ..067334566653655544436644443343344330..
        ..067334566653655544436644443343344330..
        ...0632456665345544443654444334334330...
        ...0432456655345544443654544334334330...
        ....04345565534544444365444333433430....
        ....07787887888887777877777666665540....
        .....044444433333334433333333333330.....
        ......0333333333333333332222222210......
        .......00000000000000000000000000.......
    ''',GOLD)
    stamp(im,31,176,'..0000.... .0787650.. 057656550. 056556540. 056446530. 076446530. 045446530. 054543530. 024554430. .0111110..',MOON)
    for x in [20,43]:put(im,'props/parts/split-oak-rail',x,204)
    return im

def court():
    im=blank();d=ImageDraw.Draw(im);chamber(im,563,57,MOON)
    put(im,'landmarks/tower-spire',565,24)
    for x in (557,621):put(im,'landmarks/west-pennant',x,54)
    cx,cy=598,75
    for j in range(-17,18):
        for k in range(-17,18):
            r=round(sqrt(j*j+k*k))
            if r>17:continue
            if r>=13:color=GOLD[[3,6,8,5,0][r-13]-int(j+k>0 and r<17)]
            else:
                cover=(j+4)**2+(k-5)**2<122
                color=MOON[(3+int(j>2)+int(k-j in [6,7,9,10,11])) if cover else (9 if r<11 else 7)]
            d.point((cx+k,cy+j),color)
    for deg in range(-90,91,15):
        t=radians(deg); c,s=cos(t),sin(t)
        def pt(n):return round(cx+c*n),round(cy+s*n)
        if deg<90:d.line([pt(20),(round(cx+cos(t+pi/12)*20),round(cy+sin(t+pi/12)*20))],GOLD[4])
        d.line([pt(18),pt(24 if deg%30==0 else 21)],GOLD[8])
    d.line((594,79,614,62),SILK[0],3);d.line((594,78,614,61),SILK[6]);crown(im,598,77)
    stamp(im,589,61,'.9. 999 .9.',MOON)
    return im

def tide():
    im=blank();chamber(im,563,163,TIDE)
    put(im,'shops/inn-jade-roof',553,124)
    put(im,'landmarks/east-pennant',556,157)
    # Gauge sits apart from the cut in the wave, read vertically against a dark well.
    for i in range(40):
        stamp(im,603,164+i,['099999998871' if i%4 else '033359998871' if i%8 else '022222258871'],MOON)
    stamp(im,600,162,'01111111111111110 06555545556655440 03333333333333330',GOLD)
    stamp(im,598,176,'21........ 4521...... 5776521... 575321.... 32........',SILK)
    wave='''
        ..........98889.....
        ........99777889....
        ......99775676889...
        .....977655547789...
        ....976654432.779...
        ...976654432..89....
        ..9766554432........
        .9866556443221......
        98665556544332221111
        77555445665544444445
        65553434455667778887
        55443443344445555555
        33443333333334444444
        22222222222222222222
        11111111111111111111
    '''
    for x in [575,607]:stamp(im,x,186,wave,TIDE)
    stamp(im,594,183,'...7... ..797.. .79997. .59875. ..455.. ...3...',MOON)
    for x in (564,582,600):stamp(im,x,209,'....98778....... ..987667778888.. 7876543455666789 6654332333445567 4332222222333344 2221111111222233 1111111111111111',TIDE)
    return im

def rail(im,pts):
    for (x,y),(a,b) in zip(pts,pts[1:]):
        for k in [8,17]:rope(im,x,y-k,a,b-k,dip=max(2,abs(a-x)//10))
    for x,y in pts:
        column(im,x-4,y-22,21)
        crown(im,x,y-20)
        stamp(im,x-5,y-18,'02334233420 04656564430 03213213210',ROPE)

def rails():
    im=blank()
    for points in [[(18,56),(47,38),(94,49),(125,60)],[(185,68),(209,90),(225,116),(244,116),(262,98)],
                   [(378,98),(396,116),(415,116),(431,90),(455,68)],[(515,60),(546,49),(593,38),(622,56)],
                   [(24,126),(24,161),(24,207)],[(618,126),(618,161),(618,207)]]:
        rail(im,points)
    for x in [206,411]:put(im,'shops/inn-upper-flowers',x,100,(0,0,26,14))
    # Right lip under the always-visible home glyph. Keep this rail behind the markers.
    rail(im,[(364,320),(391,301),(391,266),(402,231)])
    return im

def foreground():
    im=blank()
    # Rails are on the outer lip; their top knots must remain outside the walking mask.
    for points in [[(28,254),(70,274),(117,275),(167,275),(203,253),(209,231),(238,231),(249,266),(249,301),(276,320)],
                   [(402,231),(431,231),(437,253),(473,275),(523,275),(570,274),(612,254)]]:
        rail(im,points)
    for x in [246,378]:put(im,'props/parts/bell-lamp',x,284)
    for x in (264,376):
        stamp(im,x-6,307,('0787655654320 0654554543320 '*14)+'0544320.14330 054320...0430 0420......020 00.........00',SILK)
        stamp(im,x-4,315,'....9.... ...888... ..77.77.. .67...76. 67..9..76 .67...76. ..77.77.. ...888... ....9....',GOLD)
    put(im,'props/parts/west-bank-bloom',-27,216)
    put(im,'props/parts/west-bank-bloom',615,216,flip=True)
    put(im,'props/parts/southwest-canopy',-130,328)
    put(im,'props/parts/southeast-canopy',487,320)
    put(im,'props/parts/southwest-bloom',-90,307)
    put(im,'props/parts/southeast-bloom',583,302)
    return im

PLAQUES=[(51,127),(58,235),(582,235),(589,127),(222,74),(320,319)]
def signs():
    im=blank();font=ImageFont.truetype('simsun.ttc',12)
    for entry,(cx,cy) in zip(SPEC['sites'],PLAQUES):
        text=entry['label'];w=12*len(text)+12;x=cx-w//2;y=cy-10
        for a in [x+6,x+w-7]:
            stamp(im,a,y-7,'06430 06430 '*5)
        stamp(im,x,y,['.'+'0'*(w-2)+'.']+['0'+('87567'*15)[:w-2]+'0','05'+'4'*(w-4)+'50']+['041'+'0'*(w-6)+'140']*14+['05'+'4'*(w-4)+'50','0'+('32343'*15)[:w-2]+'0','.'+'0'*(w-2)+'.'],TEAK)
        for a in (x+1,x+w-4):stamp(im,a,y+8,'.8. 986 .5.',GOLD)
        letters=Image.new('1',(w,20));ctx=ImageDraw.Draw(letters);ctx.fontmode='1'
        ctx.text((w//2,10),text,font=font,anchor='mm',fill=1)
        im.paste(GOLD[9],(x,y,x+w,y+20),letters)
    return im

def shade():
    im=blank();r=random.Random(402)
    for a,b,y,h in [(106,196,74,6),(448,537,74,6),(263,378,80,9),
                    (9,88,114,10),(14,89,222,13),(558,638,114,10),(555,635,222,13)]:
        for j in range(h):
            for i in range(a+j//2,b-j//3):
                if j>h-3 and (i+j)%2:continue
                im.putpixel((i,y+j),TEAK[2+int(j>h*.48)+int(r.random()>.9)])
    return im

def layers():
    return {'01_云海':clouds(),'02_桥梁':beams(),'03_栈板':floorboards(),'04_嵌铜纹':inlays(),'04b_檐影':shade(),
            '05_绳栏':rails(),'06_背屋':cottages(),'07_悬铃棚':road(),'08_吊斗房':mine(),
            '09_潮尺亭':tide(),'10_月镜窗':court(),'11_双钟院':summit(),'12_门牌':signs(),
            '13_钟摆甲':twins(0),'14_钟摆乙':twins(1),'15_前景':foreground()}
