"""West court - native pixel inks. No raster input, no scaling before export."""
from pathlib import Path
import json
from PIL import Image

OUT = Path(__file__).resolve().parent
P = {}
def ramp(keys, swatch):
    assert len(keys) == len(swatch.split())
    P.update(zip(keys, (tuple(bytes.fromhex(v)) + (255,) for v in swatch.split())))

# Walnut and gilt brass, aged stone, plaster and paper, low-fired clay.
ramp('0123456789', '241926 3b2232 532c30 6b3831 955037 b76b3f dd894c ffaf5c ffd782 fff0b4')
ramp('ABCDEFGHI','302139 503241 774749 986351 ba8360 d69e70 e6b783 f6d09b ffe5b2')
ramp('JKLMNOPQR','282036 412c42 594254 755966 997270 b38a77 d2ae8c f2cf9f ffe8b7')
ramp('abcdefghij','361c32 542332 732b2d 92352c b43e27 cd5028 e36731 f8843e ffa758 ffd477')
# Jade silk, foliage and blossoms, hot wax, steel.
ramp('klmnopq','163445 1b4955 176166 298081 4bab9e 84ded0 c3f3ca')
ramp('rstuvwxy','192e39 1e463e 246039 498038 7aa53a aac43f d7dc58 e9f488')
ramp('z!@#$%^&','592538 8f2440 be2945 e63a4d fc6950 ff9981 fbc4a5 fff8cd')
ramp('STUVWXYZ','242039 393350 4d4861 66657a 8792a0 a5b6bb cbd8cd f7e7ba')
ramp('αβγδεζη','39273d 754474 ae4478 e96b82 ff9f96 ffce9d ffeab6')
P.update({'~':(60,30,54,58),'=':(48,23,43,88),'+':(48,23,43,130),':':(45,23,40,158)})

layers = {}
def layer(name,depth):
    global sheet, ink
    sheet = Image.new('RGBA',(640,360))
    ink = sheet.load()
    layers[name] = depth,sheet

def draw(x,y,s,remap=None):
    if remap: s=s.translate(str.maketrans(*remap))
    for v,row in enumerate(s.strip('\n').splitlines(),y):
        for u,c in enumerate(row,x):
            if c not in '. ': ink[u,v]=P[c]

def across(x,y,w,rows):
    for j,c in enumerate(rows,y):
        if c!='.':
            for i in range(x,x+w): ink[i,j]=P[c]

def down(x,y,row,h):
    for j in range(y,y+h): draw(x,j,row)

def shadow():
    layer('dojo-shadow',6)
    across(63,119,121,'~======+++++===~~')
    across(71,125,99,'::::::++==~')
    across(101,129,40,':::::::+=~')
    draw(140,133,'+++==~\n+==~~\n=~~')
    draw(60,128,'+++==\n=++++\n~====\n.~~~~')
    across(178,103,10,'~~~~~===========+++++++====~')
    across(188,108,3,'~~~~~~~~~=====~=~~')
    layer('board-shadow',6)
    across(196,142,75,'~~========++++++++++++++++====~')
    across(214,165,43,'::::++==~')
    across(214,172,12,':::+=~')
    across(246,172,12,':::+=~')

def hall():
    layer('dojo-hall',8)
    # Stucco sits behind the two bays of lattice and the central pair of sliders.
    across(69,72,99,'000111111111122223CCDEEEEEEEEEEEEEEEEEEEEEEDDCB11212211')
    across(68,121,101,'1FDCB2ONGMLJ')
    across(69,129,99,'J')
    for x in [77,92,113,135,153]:draw(x,127,'MOP\nLLM\nKLL')
    for x in [72,141]:
        down(x,90,'142311111111111111111131',31)
        down(x+3,93,'144434443444344431',16)
        for k in range(4):
            start=x+4+4*k
            across(start,93,3,'CDCDEFGGGHHHHGF')
            across(start,101,3,'2')
        across(x+2,108,20,'164223331')
        draw(x+4,94,'555.555.555.555')
        draw(x+4,103,'877.778.877.778')
        down(x+2,114,'14343243434323434321',7)
        across(x+3,119,18,'451')
    for x in [68,94,136,162]:
        down(x,81,'1534321',40)
        down(x+1,103,'6443',13)
        draw(x,116,'1755521\n1433321\n1222221\n1766441\n1433221\n1111111\n1PQPNL1\n1ONNML1\n1MMMMK1\n1KLLLK1\n1111111')
    # Recessed dark door with copper shoes, flush threshold and raised rails.
    down(100,91,'1533110000000000000000000000000013321',36)
    down(103,98,'1413221221221111111122122122311',27)
    down(105,103,'541321121111111111112212351',22)
    down(108,106,'221111111101111111111',19)
    down(110,108,'212.1211021.21121',17)
    draw(111,120,'...2........2\n.3.2..2..2..2...\n.2.2..2..2..2..3\n.2.2..2..2..2..2\n2222222122222222')
    draw(116,117,'41114\n61115\n41114')
    for x in [105,129]:draw(x,113,'251\n281\n251\n231')
    across(101,125,35,'1451')

def stairs():
    layer('dojo-steps',9)
    for x,y,w in [(102,126,33),(100,129,37),(98,132,41)]:
        across(x,y,w,'1QPNK')
        draw(x,y,'1\n1R\n1Q\n1O\n1L')
        draw(x+w-3,y,'.11\nPO1\nON1\nML1\nLK1')
        draw(x+7,y+1,'RR..R...RQRR')
        off=(y-126)//3
        for joint in (113-off,124+off): draw(joint,y+1,'OQ\nNP\nMN')
    across(98,137,41,'J')
    across(99,136,39,'L')
    draw(100,134,'RRQQQ......................OOO')
    draw(132,133,'NPO')
    draw(105,131,'PQO')

def finial(x,y,small):
    draw(x-3 if small else x-4,y-3 if small else y-4, '''
..111..
.17861.
1798541
1786431
.16531.
..111..
''' if small else '''
...111...
..17651..
.1898741.
179875431
168754331
155443321
.1433221.
..11111..
...121...''')

def tiles(cx,peak,widths,bays,small=False):
    # Width profiles are keyed by y, with eaves lifting at both outer corners.
    # Each tile is shaded along its slope, interrupted at the lap joints.
    n=len(widths)
    warmth = [1,0,0,1,1,0,1,0,0,1,0,0,1,1,0,0,0,0,1,0,1,0,1]
    cols='abcdefghij'
    def rise(dx,w):
        a=abs(dx)
        if small:return (a*6>=w*5)+(a+1>=w)
        return (a*3>w*2)+(a*6>w*5)+(a*10>=w*9)+(a*20>=w*19)+(a>=w-1)
    for j,w in enumerate(widths):
        for dx in range(-w,w+1):
            y=peak+j-rise(dx,w)
            u=(dx+w)*bays/(2*w)
            k=int(u)
            q=u-k
            profile= [-2,0,1,1,2,2,2,1,0,0] if dx<=0 else [-2,0,2,2,1,1,1,0,0,-1]
            light=4 + (dx<-w*0.33) - (dx>w*0.56) + profile[int(q*10)]
            light+=warmth[k%len(warmth)]-1
            v=j + (1 if k%4 in (0,1) else 0)
            if j<2: light-=2-j
            if v in ([4,9] if small else [5,11,18,25]): light-=1
            if v in ([5,10] if small else [6,12,19,26]) and .21<q<.64: light+=1
            if abs(dx)==w: light=0
            elif abs(dx)==w-1:light=7 if dx<0 else 3
            elif abs(dx)==w-2:light=6 if dx<0 else 5
            elif abs(dx)==w-3:light=2
            c=P[cols[max(1,min(8,light))]] if light else P['1']
            x=cx+dx
            # Fill stepped wedge when a newly widened edge meets the last course.
            if j:
                before=peak+j-1-rise(dx,widths[j-1])
                for yy in range(before+1,y): ink[x,yy]=c
            ink[x,y]=c
    # Dark soffit under the ridges, rounded alternating tile noses.
    w=widths[-1]
    for dx in range(-w,w+1):
        y=peak+n-rise(dx,w)
        q=int(((dx+w)*bays/(2*w)%1)*6)
        s=['cc121','ee221','gh422','ig421','gf321','dc211'][q]
        if dx>w*.42: s=s.translate(str.maketrans('ighfe','hfgdd'))
        across(cx+dx,y,1,s+'1')
    for s in [-1,1]:
        finial(cx+s*w,peak+n-rise(w,w)+1,True)
    # A brushed gilt stripe just under the caps of the ridge beam.
    w=widths[0]
    for dx in range(-w-1,w+2):
        y=peak-(1 if small else 3)-rise(dx,w)//2
        across(cx+dx,y,1,('1752' if small else '187552b') if dx%6 else ('1652' if small else '176442c'))
    for s in [-1,1]: finial(cx+s*(w+1),peak-(2 if small else 3),small)

def wings():
    layer('dojo-wings',7)
    for x in (59,158):
        down(x,94,'1422334233323332333233323332321',35)
        down(x+4,104,'2134321243214321',15)
        across(x,123,23 if x==59 else 28,'145221OML1')
        down(x,99,'154321',25)
        down(x+13,99,'154321',25)
    tiles(74,85,[12,12,13,13,14,15,15,16,17,18],7,True)
    tiles(167,85,[11,12,12,13,14,15,15,16,17,18],7,True)
    # Narrow slatted rail; street lamps fall in front of the two timber wings.
    for x in (59,159):
        across(x,120,23,'165431')
        draw(x,119,'1421\n1651\n1431\n1311\n1311\n1211\n1211')

def roof():
    layer('dojo-ridge',9)
    across(61,78,115,'111111')
    across(63,80,111,'22221')
    # The long building has a heavy but swept roof line. The two edges grow
    # more rapidly close to the bottom and terminate in bronze caps.
    widths=[34,34,35,35,36,36,37,37,38,38,39,40,40,41,42,43,44,
            45,46,47,48,49,50,51,52,53,54,55,56,57,58,59]
    tiles(118,47,widths,21)
    across(64,83,109,'1642321')
    for x in (67,77,86,96,134,145,155,164):
        draw(x,84,'1655431\n.15531.\n.14321.\n..131..\n..121..\n..111..')
    across(65,83,107,'1553')
    draw(68,84,'66665555....6666................5555')

def portico():
    layer('dojo-crest',9)
    # A peaked entry roof runs out over the stairs. Its carved timber fascia
    # steps back twice before the roundel; the point of a silver sword rises
    # above a curved brass guard in front of lacquer red.
    for d,h in enumerate([0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,
                         17,18,18,19,20,20,21,21,22,22,23,23,23,23,23]):
        for sign in [-1,1]:
            x=118+sign*d
            y=58+h
            across(x,y,1,'F'*(92-y)+'D1')
            across(x,y,1,('18754216521' if sign<0 else '16543215421')+'DE')
    for x in [92,99,105,130,136,143]:
        down(x,88 if x in [92,143] else 86,'531',5)
    across(86,91,65,'175421')
    draw(92,92,'887777...778777......777...777........')
    for x in (86,150): finial(x,85,True)
    finial(118,60,True)
    draw(107,71,'''
........1111111........
......11788887511......
....117886555555411....
...17876433333334541...
..17863bcccYcccbb3541..
..1863bccdRZYddcbb341..
.1763bcddfRZYedcbbb341.
.1853ccdeeRZYedccbb341.
1753bcddeeRZYedcbbbb331
1763bcddeeRZYedccbbb341
1863bcdee9RZYedccbbb341
1853bcddeeRZYedccbbb331
1753bc78ddRZYdcc87bb331
1653bcc878ZZY8877bb3321
.1543bcdd788876bbb3321.
.1543bbbdc676ccbbb3321.
..1543bbbc574cbbb3321..
..14543bbb676bbb33221..
...145543b787b333321...
....114544333333211....
......11223333211......
........1111111........''')
    # Four split curtains below the sword, lighter pleats to the left.
    across(98,95,41,'154221')
    for x in [100,109,119,128]:
        draw(x,97,'''
1kllkllk1
1mnnmnml1
1nomnmnl1
1onmmnml1
1onmmnml1
1nnmmnml1
1mnmlmml1
1GFFFEE41
.1111111.''')

def silk():
    layer('dojo-banners',9)
    for x in [59,164]:
        draw(x,93,'''
..11.....11....
.1751...1751...
11751111175111.
187777776666541
144555543333331
.1333333333321.
..1pnomnnmok1..
..1ommnmmnnk1..
..1nlnolmmnk1..
..1mlm9llmnk1..
..1mlm9Flnnk1..
..1nl9RFElok1..
..1o8FlqF8nk1..
..1o8FlqF8mk1..
..1nmn9FGmnk1..
..1mlm9Flmok1..
..1mlm8llmnk1..
..1mlnolmmnk1..
..1nmnmmmnok1..
..1omnnlmmnk1..
..1pommnmmnk1..
..1GFGFFFFEk1..
..1mnlmlmmnk1..
..1nnk11lmnk1..
..1nk1..11lk1..
..111.....111..
''', ('ponm','onmm') if x>100 else None)
    for x in (89,137):
        draw(x,92,'''
....21....
..113311..
.17766531.
1553344321
1578887651
1679897651
1679987651
1578876651
1456665541
.13233221.
.14554431.
..113311..
....61....
...1711...
...1631...
....11....''', ('98765','88765') if x>100 else None)
    for x in [69,159]:
        draw(x,85,'''
...121...
..13331..
.1745321.
157876431
178987641
176786431
144565321
.1323321.
..14421..
...311...
...61....
...41....
...21....''')

def flowerboxes():
    for x in (75,142):
        draw(x,108,'''
.......rr.........
..rs..rws...zz..r.
.rvrz#ztsr.z^$zsvr
rvx!#%#zrsz$8#@rr.
.rvt!@!tvrr!#!tvrr
..rsrsurvyusswxwsr
.rvwyusrtvwrtvusr.
1rtswtrrsssrtrrss1
175665555555546441
144443444434434331
115433232343323211
.1453322322433321.
..11111111111111..''',('!@#$%^','βγδεζη') if x==75 else None)

def garden():
    layer('board-parterre',7)
    # Low stone kerb. The carved ends turn back towards the stair-side plot.
    across(195,133,74,'s'*27+'1PNMMLKLK1')
    for x in (193,268):
        down(x,135,'sut',26)
        draw(x-1,157,'rrss\nrstr\nrstr\nrser\nrPOr\nrONr\nrMLr\nrLK1\n.1LK\n..1K')
    for x in (197,206,218,239,248,259,266):
        draw(x,161,'QNPP...\nPNON..\nMMLM..\nLLKLL.\nKKLLL.')
    leaves=['''
.......sr..sr...
....sruwsrtvrs..
..rsvwuvusuvus..
r.rvwxwuwttss.r.
strvxwuvuutsrvur
svwvwvuusttuvuwr
.utvuuttttvwxts.
rsttutrsvsuvursr
.srssrvvvvsstrsr
..rrsrstuttsrrr.
....rrrsrsrrr...''','''
....sr....sr..
.r.rvwtrsruvr.
rursvvvssvwvw.
svutsuvvrxvusr
ruwwtssuvvstur
srvvstrsuruvxs
rstruusrtwvuwr
.rstuvtttvutsr
..rssusrsttss.
...rrsrrsrsr..''','''
...s....rrsr.
.svur..svwvs.
rstxvsrvxwus.
.suvvusvvusr.
rstvwtwutr.sr
ruwusuvvutrvr
rsvvuttsutws.
rtsssturttur.
.rsvttrrrsr..
..rrrsrrr....''']
    buds=['''
..zz.zz.
.z$%z^$z
z%$#$##z
z#$98$@z
.z@##@z.
..z!!z..''','''
..zz....
.z^#zzz.
z$##%%#z
z#9$##@z
.@#!@@z.
..z!!z..''','''
...zz..
zz#%$z.
z^#$$@z
z#@8##z
.z#!!z.
..zz...''','''
..zz..
.z%$z.
z$9#@z
.z@!z.
..zz..''']
    orders=[
        (195,127,0),(204,125,1),(213,126,2),(220,124,0),(231,126,1),(241,125,2),(250,126,0),(258,128,2),
        (192,135,2),(200,133,1),(209,136,0),(218,133,1),(232,134,2),(246,135,2),(254,135,1),(258,137,2),
        (192,143,0),(200,141,1),(210,144,2),(248,142,1),(255,143,0),
        (193,152,1),(200,150,0),(209,152,2),(248,150,2),(256,152,1)]
    for i,(x,y,n) in enumerate(orders):
        draw(x,y,leaves[n],('xwv','wvu') if i in (1,6,10,11,14,17,19,23,24) else None)
        bloom=buds[(i+n)%4]
        pos=(x+[4,3,2][n],y-1-(i%3))
        remap=('z!@#$%^','αβγδεζη') if i in (1,8,9,12,13,15,19,21,23) else None
        draw(*pos,bloom,remap)
        if i in (0,6,7,15,20,24):draw(x+1,y+3,buds[3],('z!@#$%^','bcdffhi'))

def notice():
    layer('board-timber',8)
    for x in (213,246): down(x,144,'16453421',25)
    across(210,144,45,'112312343333433243333432')
    for i in (209,252):
        down(i,145,'15321',21)
        draw(i,151,'16321\n15321\n18451\n16341')
    across(211,146,43,'13451')
    for i in (212,245):
        draw(i,168,'''
.15434321.
.16443221.
.13432221.
1176554411
1PQPPONNL1
1NONNMMLL1
1MLLLLKLL1
.11111111.''')
    across(209,163,47,'165431')
    draw(213,164,'77766......67..67.666......6...55')
    for i in (213,248):
        draw(i,165,'43..1\n13131\n12121\n.111.')
    layer('board-roof',9)
    tiles(232,137,[16,16,17,18,19,20,21,22,23],9,True)

def posters():
    layer('board-notices',9)
    draw(215,151,'''
11133....3
1PPGNFEE11
1QG4GFGG31
1QHGGGFG31
1HDDDEGF31
1HGGFGGF31
1GDEDEGF31
1GFFGFGF31
1FEDDFFF31
1FFFEED331
.11111111.''')
    draw(239,150,'''
...1111111.
1DFGFDDFG11
1FFG6GFFG21
1GGHGIHHG11
1HDEEEEIG11
1HGHHHHGI11
1HEEDFEGG11
1HGGGGHFG11
1IGDEEFGG11
1HGGGFEDD11
1PPFFEDD111
.11111111..''')
    draw(225,149,'''
...111111111..
1EQQQR7RRRPQ1.
1P&II7FIIIIIQ1
1QIHIIIIIIIHQ1
1QIHDDDDDDIIQ1
1QIIIIIIIIIIQ1
1QIDEDHEDHDHQ1
1QIIIIIIIIIIQ1
1QHDEEEDIIIIQ1
1QHHHHHHH!!HQ1
1QHHHHG!$#@!P1
1QPIQFFG!@!GF1
1EDCFEEE#E!E31
.11111111111..''')

def compose():
    shadow()
    wings()
    garden()
    hall()
    stairs()
    roof()
    portico()
    silk()
    flowerboxes()
    notice()
    posters()
    return sorted(layers.items(),key=lambda row:row[1][0])

def save():
    names={6:'06_ground_shadow',7:'07_buildings_back',8:'08_buildings_main',9:'09_buildings_front'}
    placement=[]
    exam=Image.new('RGBA',(640,360))
    for name,(depth,im) in compose():
        exam.alpha_composite(im)
        bbox=im.getbbox()
        file=name+'.png'
        im.crop(bbox).save(OUT/file)
        placement.append(dict(file=file,layer=names[depth],x=bbox[0],y=bbox[1]))
    (OUT/'placement.json').write_text(json.dumps(placement,indent=2)+'\n',encoding='utf8')
    crop=exam.crop((48,34,272,182))
    crop.save(OUT/'proof.png')
    crop.resize((crop.width*4,crop.height*4),Image.Resampling.NEAREST).save(OUT/'proof-4x.png')

if __name__ == '__main__':save()
