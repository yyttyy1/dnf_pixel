"""The East Street shops. Native pixel marks; no external images or font."""
from pathlib import Path
import json
from PIL import Image

ROOT = Path(__file__).resolve().parent
SIZE = (640, 360)
colors = {}
def ramp(keys, steps):
    for name, rgb in zip(keys, steps.split(), strict=True):
        colors[name] = tuple(bytes.fromhex(rgb)) + (255,)

# Street timber, plaster and footings in the workshop's inks.
ramp('0123456789','241926 3b2232 532c30 6b3831 955037 b76b3f dd894c ffaf5c ffd782 fff0b4')
ramp('ABCDEFGHI','302139 503241 774749 986351 ba8360 d69e70 e6b783 f6d09b ffe5b2')
ramp('JKLMNOPQR','282036 412c42 594254 755966 997270 b38a77 d2ae8c f2cf9f ffe8b7')
ramp('STUVWXYZ','242039 393350 4d4861 66657a 8792a0 a5b6bb cbd8cd f7e7ba')
ramp('abcdefghij','201931 3a2940 573039 824031 aa5727 d67929 f59b32 ffbe48 ffd977 fff0b4')
ramp('klmnopqrst','201931 352039 5c2632 8f3029 b94325 da5722 f4772c fe9447 ffb25a ffd992')
ramp('uvwxyz!?@#','1c1931 292440 1d3e4d 1b565c 1d7171 238b7c 32aa88 5bc8a0 a0dfb1 dbf4b9')
ramp('αβγδεζη','183b3c 295648 417644 7ba146 bbd252 e9f488 fff8b3')
ramp('θικλμνξ','522138 982336 d53742 f45546 ff8491 ffbac0 ffe8bb')
ramp('οϖρστυφ','593336 b43e28 e6481e ff7524 ffad25 ffdb48 fff384')
for k, a in zip('χψωΩ', (57, 92, 127, 158)):
    colors[k] = (51, 25, 44, a)

layers = {}
def layer(name, plane):
    global image, surface
    image = Image.new('RGBA', SIZE)
    surface = image.load()
    layers[name] = (plane, image)

def row(x, y, s):
    for i, key in enumerate(s, x):
        if key not in '. ':
            surface[i,y] = colors[key]

def mark(x, y, s, table=None, mirror=False):
    for j, line in enumerate(s.strip('\n').splitlines(), y):
        if table:
            line = line.translate(str.maketrans(*table))
        row(x, j, line[::-1] if mirror else line)

def rail(x, y, n, tones):
    for j, c in enumerate(tones, y):
        row(x, j, c*n)

def stripe(x, y, h, strokes):
    for j in range(h):
        row(x, y+j, strokes[j % len(strokes)])

def shadow(edges):
    for y, left, right, depth in edges:
        row(left, y, 'χψ'+depth*(right-left-3)+'ψχ')

def roof(cx, top, edges, n, key, mask):
    """The edges are the roof profile, measured from the middle outwards.
    A course is projected between adjacent ribs, the terminal tiles and
    bronze ends are distinct pixel marks. Different spans fan independently.
    """
    for y, radius in enumerate(edges):
        w = radius-3
        seams = [round(-w + 2*w*i/n) for i in range(n+1)]
        for i, (a,b) in enumerate(zip(seams, seams[1:])):
            kind = int(mask[i])
            band = (len(edges)-1-y)//5
            for u in range(b-a):
                phase = round(5*u/max(1,b-a-1))
                angle = (len(edges)-1-y)%5
                value = int(('354433','565544','565544','565544','454433')[angle][phase])
                if phase==1 and (i+band)%4==0: value += 1
                if angle==1 and phase in (1,2): value += 1
                value += kind==0 and phase < 3 and angle > 0
                value -= i*3 >= 2*n or y < 3
                value += i*3 < n and phase > 2 and phase < 5
                surface[cx+a+u, top+y] = colors[key[max(2,value)]]
        row(cx-radius,top+y,''.join(key[t] for t in (0,7,5,3)))
        row(cx+radius-3,top+y,''.join(key[t] for t in (2,5,4,0)))
    y = top + len(edges)
    rail(cx-radius+1,y,2*radius-1,'15210')
    for i, (a,b) in enumerate(zip(seams, seams[1:])):
        low = i*2 >= n
        lip = ('7832','6742','6743')[int(mask[i])]
        s = ('3542\n'+lip+'\n5642\n1221').translate(str.maketrans('12345678',key[:8] if low else key[1:9]))
        mark(cx+(a+b)//2-2,y-3,s)
    initial = edges[0]
    width = initial*2+1
    for j, accents in enumerate(('0000000','8889886','6667654','4445433','2111111')):
        row(cx-initial,top-3+j,(accents*(width//7+1))[:width])
    for x, end in ((cx-initial,False),(cx+initial,True)):
        mark(x-3,top-5,'''..1111.
.178651
1899751
1876451
.55331.
..111..''', ('98','87') if end else None,end)
    for x, end in ((cx-radius,False),(cx+radius,True)):
        mark(x-3,y-(5 if key==JADE else 6),'''..111..
.17651.
1787651
1598751
1455431
.13331.
..111..''', ('987','876') if end else None, end)

def post(x,y,h,side=False):
    stripe(x,y,h,['165321','165431','165431','155431','165331','164331','154321'] if not side else
                 ['154321','154321','154321','144321','144321','154321','154321','154331'])
    mark(x-1,y,'''12333321
.176541.
.133331.''')
    mark(x-1,y+h-5,'''..67....
.176541.
1QOPONL1
1NMMMLK1
10000001''')

def sill(x,y,w):
    rail(x,y,w,'25311')
    a = 0
    for n in (12,15,11,14,11,17,13,15):
        if a >= w: break
        for j, band in enumerate(('1QQPPQQQQQQPPPPPPP','1ONNOONNNNMMMMMMMM','1MMMLLLMMMLLLLLLLL','000000000000000000')):
            row(x+a,y+4+j,band[:min(n,w-a)])
        a += n

HONEY = 'abcdefghij'
JADE = 'uvwxyz!?@#'
VERMILION = 'klmnopqrst'

def steps(x,y,n,open_=False):
    # The lit and dark treads have the same silhouette and joints.
    for j in range(3):
        w = n+2*j
        a = x-w//2
        for r, ink in enumerate(('Q','P','N')):
            if open_: ink = ('986','9FO','RQO')[j][r]
            s = ['1'] + [ink]*(w-2) + ['1']
            for k in (w//2-5+j%2*2,w//2+6+j%2*2):
                s[k] = ('7' if open_ else 'O') if r<2 else 'M'
            s[-3:-1] = ['PNM'[r]]*2
            s[1] = 'RQN'[r]
            row(a,y+j*3+r,s)
    row(a+1,y+9,'1'*(w-2))

def cask(x,y,dark=False):
    mark(x,y,'''...11111111...
..1756566541..
.186454343451.
.175434234441.
.147776654421.
.1YXXWVWVUTT1.
.1VVWVVUUUTT1.
16535445343321
17436445343221
17436444343221
17435445343321
16435434343321
15435434343221
.143543434321.
.1XWWVVUUUTT1.
.1VVVUVUTTTS1.
..1443332211..
...00000000...''',('87654','76543') if dark else None)

def crate(x,y,flip=False):
    mark(x,y,'''..11111111111111
.176655556654431
1676666666665431
1555555555554311
1632222222126411
1634343331265311
1535343312653311
1535343126532311
1535341265332311
1535312654332311
1534126534332311
1531265344332311
1636554544545311
1344444444443211
1111111111111111''',('765','654') if flip else None,flip)

def freight():
    layer('warehouse-shadow',6)
    shadow([(y,378,472,'ω') for y in range(149,162)])
    shadow([(162,373,475,'Ω'),(163,373,476,'Ω'),(164,374,476,'ω'),
            (165,375,474,'ψ'),(166,377,471,'ψ'),(167,378,466,'χ'),
            (168,385,453,'χ'),(169,385,453,'ψ'),(170,386,451,'ψ'),
            (171,388,403,'ω'),(172,389,402,'χ'),(171,413,453,'ω'),
            (172,414,452,'ψ'),(173,417,450,'χ')])

    layer('warehouse-bay',7)
    rail(376,125,38,'1'*38)
    rail(381,133,30,'532222'+('6'*10)+'23134')
    for x in (382,388,394,400):
        mark(x,135,'''314444
218666
218777
218777
218878
218888
218888
212222
218776
218887
219888
219988
216666
211111
156655''')
    post(376,133,29)
    sill(378,155,28)
    roof(401,118,[18,19,19,20,21,21,22,23,24,25,26,26],8,HONEY,'02001112')

    layer('warehouse-hall',7)
    rail(401,126,70,'1'*38)
    for x in range(402,468,6):
        stripe(x,134,27,['154433','153433','154433','144433','144333','144333'])
    for x in (402,465): post(x,131,33,x>430)
    sill(401,157,70)
    # Cage transom, straps and the pair of sliding doors, drawn apart.
    rail(412,133,40,'35221111')
    rail(415,136,34,'1'*27)
    for x in (415,444):
        post(x,135,29,x>420)
    rail(421,137,23,'0000000000000'+'A'*8+'KLML')
    mark(421,138,'''23321.............12332
35431.............13443
35331.............13433
32321.............12323
33321.............12333
33221.............12233
33221.............12233
37221.............12263
33221.............12233
33321.............12333
33221.............12233
33221.............12233
33221.............12233
33321.............12333
33221.............12233
33221.............12233
33321.............12333
32321.............12323
35331.............13433
23321.............12332''')
    # Square wrought nails and the upper cornice.
    rail(411,131,42,'146321')
    for x in (413,418,445,450):mark(x,133,'76\n53')

    layer('warehouse-gold-roof',8)
    roof(435,105,[23,23,24,24,24,25,25,26,26,27,27,28,28,29,29,30,31,31,32,33,34,35,36,37,38],13,HONEY,'0210012101122')

    layer('warehouse-stair',9)
    steps(432,163,32)
    mark(404,133,'''..1.........1..
..X.........W..
..1.........1..
..1.........1..
.1111111111111.
185656666565541
172222222222241
162118888811241
162189977781241
162185555571241
16218GG8GG71241
162174696471241
162175575571241
162115555511241
152222222222241
.1444444444431.
..11111111111..''')
    layer('warehouse-freight',9)
    crate(392,149,True)
    crate(402,152)
    cask(372,147,True)
    cask(386,154)
    # Brass hasp and leather domed chest.
    mark(382,145,'''...11111111111...
..1856655666541..
.18V555455554V41.
.17V544444434V31.
.15U333333333U31.
.1XYXXXXXWWVVVU1.
.1TUUTTUTTTUTTT1.
.15U333874333U31.
.16V544754443V31.
.15U443444433U31.
.14U322222222U21.
.1UVUUTUUTUTUUT1.
..1111111111111..''')

def bloom(x,y,variant):
    leaf = ('εεγ.δ.γδγ.εεδ','γδγεεγ.δγ.γεδ','γεδγγδε.εγγδε')[variant]
    mark(x,y,'''..β.β.....γ..
.αγβδ..α.βδε.
εδγγγβγδγγδγα
δγβγβδγγεγγβα
βγγββαγβαβγβ.
.αββαααβααα..''')
    row(x,y+3,leaf)
    mark(x+1,y+1,'''.κ..
κνμ.
.λκ.''',('κνμλ','ϖ9υσ') if variant==2 else None)
    mark(x+7,y-1,'''..ικ.
.λνμκ
ικμλκ
.κκ..''',('λνμκ','68ξ5') if variant==1 else None)

def windowbox(x,y,variant):
    rail(x,y+4,26,'157521')
    mark(x+2,y+6,'8G..................G6\n54..................54')
    bloom(x,y,variant)
    bloom(x+13,y-1,(variant+2)%3)

def window(x,y,w,h,lit=False):
    # Projected frame is identical in the lit and day view.
    rail(x,y,w,'1'+'2'*(h-2)+'1')
    p = 'ϖρστυφ' if lit else 'CDFGHI'
    for i in range(2,w-2):
        for j in range(2,h-2):
            if j == 6 or i%6 == 0: continue
            v = 1 + (j>=3) + (j>=7) + (j>=9) + (i%6==2)
            if j == 7: v -= 1
            surface[x+i,y+j] = colors[p[v]]
    row(x+1,y+1,'4'*(w-2))
    row(x+1,y+h-2,('7' if lit else '5')*(w-2))
    for k in range(x+6,x+w-2,6):
        stripe(k,y+3,h-6,['3'])

def annex():
    layer('inn-red-annex',7)
    rail(540,166,31,'1'*57)
    for x in range(541,570,6):
        stripe(x,168,53,['154433','154333','154433','154433','154433','144433','144333'])
    rail(551,186,20,'1464321')
    post(565,172,50,True)
    sill(546,217,26)
    roof(557,162,[6,7,8,9,9,10,11,12,13,14,15,15,16],5,VERMILION,'01122')

def guesthouse():
    layer('inn-shadow',6)
    shadow([(y,485,574,'ω') for y in range(186,223)])
    shadow([(223,482,575,'Ω'),(224,482,576,'ω'),(225,484,575,'ψ'),
            (226,486,572,'χ'),(227,494,560,'χ'),(228,501,540,'ψ'),
            (229,502,539,'ψ'),(230,504,537,'χ')])
    annex()
    layer('inn-timber',7)
    rail(481,157,78,'1'*67)
    for x in (482,486,519,550,553):
        post(x,162,62,x>520)
    for x in (488,525): rail(x,166,27,'D'*51)
    post(514,164,22)
    for x in (488,524): window(x,165,27,16)
    rail(483,183,71,'1544321')
    for x in (488,511,534):
        rail(x,198,17,'2'*20)
    window(487,196,20,19)
    window(533,196,18,19)
    for x in (483,502,532,550): post(x,193,30,x>525)
    sill(480,216,79)
    layer('inn-jade-roof',8)
    roof(518,137,[21,21,22,22,23,23,24,24,25,25,26,26,27,27,28,28,29,30,30,31,32,33,35,37,39],13,JADE,'0112020112011')
    layer('inn-upper-flowers',8)
    windowbox(488,175,0)
    windowbox(525,175,1)
    layer('inn-awning',9)
    roof(519,187,[33,33,34,34,35,35,36,37,38,39,40],14,VERMILION,'10120211002112')
    layer('inn-threshold',9)
    steps(520,220,27)

def escutcheon(lit=False):
    # Two fresh leaves, stem folded over a red apothecary's bottle.
    mark(506,140,'''........111111111........
......1189988876511......
.....187766666665551.....
....18754444444444451....
...1874322222222223451...
..187433333333333333451..
..174333333333333333451..
.18543333333333333333451.
.17433333333333333333451.
1854333333333333333333451
1743333333333333333333451
1743333333333333333333451
1743333333333333333333451
1643333333333333333333451
1643333333333333333333451
1654333333333333333333451
.15433333333333333333451.
.16443333333333333333451.
..154333333333333333451..
..165433333333333334551..
...1544333333333333451...
....15443333333334451....
.....155544444445551.....
......1155555555511......
........111111111........''',('3456789','45678υφ') if lit else None)
    mark(510,146,'''.............αααα
...........ααεζεα
..........αδεζεγα
.........αδεζεδγα
ααααα....αεζεδγα.
αζζεεαα.αεζεδγα..
αδεζζεδααεγγαα...
.αγεεζζγδεαα.....
..ααδδεγδα.......
....αααδα........
.....1777751.....
......16541......
.....1νλκκθ1.....
....1νξλλκκθ1....
....1μλλκκκθ1....
.....1ικκκθ1.....
......11111......''',('γδεζνμλκ','δεζηξσρϖ') if lit else None)

def door(lit=False):
    if lit:
        mark(508,201,'''1111111111111111111111111
1ρϖϖϖϖϖϖϖϖϖϖϖϖϖϖϖϖϖϖϖϖϖϖ1
1σσσσσσσσσσσσσσσσσσσσσσσ1
1ρρσρσ6τυτυυυυυυυυ6σσρϖϖ1
1ρρσρ6τυυυυυυυυυυυυ6σρρϖ1
1ρρρ6τυυυυυυυυυυυυυυ6ρρϖ1
1σρ6τυυ7υυφφφφφφφυ7υυ6ρϖ1
1ρ6τυυ7δ7υφφφφφφυ7δ7υυ6ϖ1
1ρ6υυ7δαδ7φφφφφυ7δαδ7υ6ϖ1
1ρ68υυ8δ8υφφφφφφυ8δ8υ86ϖ1
1ρ6ττυ8δ8υφφφφφφυ8δ8υτ6ϖ1
16887ρρρρτυυυυυυτρρρρ7881
1σ67υφφφφφφφφφφφφφφφυ86ϖ1
1τ76ττυτυυτυτυτυτυτυτ67ρ1
1σ76τττττττττττττττττ67ρ1
1ρ56σσστττττττττττσσσ65ϖ1
1ρ56σσστττττττττττσσσ65ϖ1
1ρ468888888888888888864ϖ1
155QRRRRRRRRRRRRRRRRRQ551''')
        mark(508,201,'''1oqssrqqpo.......opqqro1.
1noppqo................1.
1nopqo.............oopo1.
1nopq...............oqn1.
1nop.................on1.
1no...................n1.
1n....................n1.
1m....................m1.''')
    else:
        stripe(508,201,19,['1'+'243343343321'*2,'1'+'254343344321'*2,'1'+'254344344321'*2])
        mark(508,201,'''1111111111111111111111111
1556665655551555656665551
1355555455531355554555531
1333333333331333333333331
1VWTTTTTTTTT1TTTTTTTTTWV1
1UT.........1.........TU1
1...........1...........1
1...........1...........1
1.........1.1.1.........1
1........1811181........1
1........1511151........1
1.........1.1.1.........1
1...........1...........1
1...........1...........1
1UT.........1.........TU1
1VWTTTTTTTTT1TTTTTTTTTWV1
1355555455531355554555531
1333333333331333333333331
1NMMMLLLLMMM1NMMMLLLLMMM1''')

def fixture(lit):
    mark(548,198,'''....1....
....4....
...141...
..17651..
.1444431.
.1333331.
1moopoom1
1nomppon1
1nopppon1
1nomppon1
1moopoom1
.1333331.
..16541..
....4....
...mpm...
...mon...''',('mnop','ϖρτυ') if lit else None)

def extras():
    layer('inn-leafy-seal',9)
    escutcheon()
    layer('inn-counter',9)
    door()
    fixture(False)
    layer('inn-flower-boxes',9)
    windowbox(532,211,0)
    bloom(486,208,1)
    cask(492,206)
    bloom(480,158,0)
    bloom(546,158,1)
    mark(486,212,'''1C555441
.144431.
.165431.
.154321.
..1331..
..1111..''')

def composite(include_state):
    result = Image.new('RGBA',SIZE)
    for index,im in sorted(layers.values(),key=lambda r:r[0]):
        if index < 18 or include_state:
            result.alpha_composite(im)
    return result

def business():
    base = composite(False)
    layer('18_state_inn_open',18)
    escutcheon(True)
    door(True)
    steps(520,220,27,True)
    window(487,196,20,19,True)
    window(533,196,18,19,True)
    # Lamps ignite behind the same glass; all wood, flowerboxes and eaves
    # in front of a pane mask the differential. The public lights are separate.
    for x, y, w, h in ((487,196,20,19),(533,196,18,19)):
        existing = layers['inn-timber'][1]
        for i in range(x,x+w):
            for j in range(y,y+h):
                if j < 203 or existing.getpixel((i,j)) != base.getpixel((i,j)):
                    surface[i,j]=(0,0,0,0)
    fixture(True)
    # One-sided reflected light on the entrance jambs.
    for i,v in [(505,'56677777666555544'),(506,'55565666555544433'),
                (507,'44455555544433322'),(533,'66555665554444433'),(534,'55544445444333322')]:
        for y,c in enumerate(v,202):
            if i < 510 or y<212: surface[i,y]=colors[c]
    for y in range(132,230):
        for x in range(480,560):
            if surface[x,y]==base.getpixel((x,y)):
                surface[x,y]=(0,0,0,0)

planes = {6:'06_ground_shadow',7:'07_buildings_back',8:'08_buildings_main',9:'09_buildings_front',18:'18_state_inn_open'}
def build():
    layers.clear()
    freight()
    guesthouse()
    extras()
    business()
    return layers

if __name__=='__main__':
    build()
    placement=[]
    for name,(index,im) in sorted(layers.items(),key=lambda q:q[1][0]):
        x,y,r,b=im.getbbox()
        filename=name+'.png'
        im.crop((x-1,y-1,r+1,b+1)).save(ROOT/filename)
        placement.append(dict(file=filename,layer=planes[index],x=x-1,y=y-1))
    for state,path in [(False,'proof-4x.png'),(True,'open-4x.png')]:
        composite(state).crop((369,96,581,235)).resize((848,556),Image.Resampling.NEAREST).save(ROOT/path)
    (ROOT/'placement.json').write_text(json.dumps(placement,indent=2)+'\n',encoding='utf8')
