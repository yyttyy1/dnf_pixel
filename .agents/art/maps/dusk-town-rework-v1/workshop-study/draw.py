"""Redcoal workshop. Original colour-indexed pixel lettering, 160 by 128.
Period or space = skip. The strips are placed left-to-right, top-to-bottom.
Run with Pillow. Nothing is loaded from a sprite set or an external image.
"""
from pathlib import Path
from PIL import Image, ImageColor

out = Path(__file__).resolve().parent
paper = Image.new('RGB', (160,128),'#8fb849')
px = paper.load()
ink = {}
def ramp(keys, cols):
    assert len(keys)==len(cols.split()), keys
    ink.update(zip(keys,[ImageColor.getrgb('#'+s) for s in cols.split()]))
ramp('0123456789','2b202b 49303a 69403c 855043 ad6841 ce8850 eab060 ffcd74 ffe19e fff3c3') # wood, brass
ramp('abdefghij','422538 682937 913338 b74332 da5136 ed6b3b fc8b4f ffaf69 ffc786') # fired clay
ramp('ABCDEFGHI','40333f 624650 86605b a07664 b9906d dbad7a ecc68f f9dfaa fff0c5') # clay, plaster
ramp('JKLMNOPQR','282539 3b3347 504251 715966 917672 af9280 d0b192 ebcfa2 fbe6b4') # kiln stone
ramp('STUVWXYZ','232134 32344d 495066 647384 86a3a5 b5cac0 e0e1bd fff2cc') # metal/ash
ramp('klmnopqrstuv','19383a 225244 367044 478447 66a040 8fb849 bad458 dee879 f1f18a 267467 419c7b 75c794') # vegetation, window
ramp('wxyz!@$%&*+','852631 b83221 e94322 ff6a16 ff951c ffbc27 ffdf4f fff27e fffcc1 fee6ac ffd871') # fire
ramp('#;:=-~^/?|','f07572 a33b55 ce535a f4a2a0 c05938 8b5785 b08bc2 f3c7cd 72608a a1b6c8') # flowers
ramp('αβγδεζηθικλμνξοπρστυφχψω','92755f af8a66 c2976f d6aa76 d8b684 e9c993 f3d79d ffe5b3 fff1bf 6f665c 938271 b3997e c5ab8b e6c698 668f43 739f43 567941 446441 393e40 4b5241 6b7745 909845 a7c750 b9d65c')

def stamp(x,y,s,swap='',flip=False):
    trans = str.maketrans(*swap) if swap else {}
    for j,row in enumerate(s.strip('\n').split('\n'),y):
        if 0<=j<128:
            if flip: row=row[::-1]
            for i,c in enumerate(row.translate(trans),x):
                if 0<=i<160 and c not in ' .': px[i,j]=ink[c]

def shade(x,y,shape,table):
    trans = {ink[a]:ink[b] for a,b in zip(*table)}
    for dy,(a,b) in enumerate(shape,y):
        for dx in range(max(0,a+x),min(160,b+x)):
            if 0<=dy<128: px[dx,dy]=trans.get(px[dx,dy],px[dx,dy])

paths=['''
..βγδδδδγββ..
.βθθηηηηηθεα.
βηηζζζζζηζζεα
βζζζεεζζζζεδα
.γδεεζζζεδγα.
..αββββββα...''','''
...βδδδδγγγγβββ..
.γγηθηηηθηθθηηηγ.
γηηηηζζζζζζηηζζεβ
γηηζζζζζζζζζζζεδβ
βζζζζζζζεζζξεεδβ.
.αδεεεεδδδδδδβα..
..ααβββαααααα....''','''
.βγδδδβ..
βθηηηθεβ.
γεζζζζζδα
βδεεεεδα.
.αββββα..''','''
.....ββδδεεεεδδδγβ..
..βδηθθηηηηηηηηηηηβ.
.γηηηηζζηζζζζζζζζζεα
γηζζζζζζζζζζζζζζζεδα
γζζζζεεζζζζζζζεεεδα.
.βδεεεεεεεδδεεεδγα..
..βααββαααααααα.....''']

def yard():
    # Worn approach. Separate paving courses, spaces left for earth and chips.
    for j,(l,r) in enumerate([(33,128)]*7+[(26,134),(21,138),(15,146),(17,151),(13,154),(13,151),(10,149),(6,150),(4,156),(3,161),(0,160),(0,160),(2,160),(2,158),(4,152),(5,150),(4,150),(6,151),(7,149),(9,151),(8,147),(11,146),(13,144),(13,141),(12,139),(16,138),(18,134)],94):
        stamp(l,j,'χπχγδγ'+'δ'*(r-l-12)+'γδγβχπ')
    for x,y,ids in [(22,91,'310201133'),(6,97,'1310331030'),(-2,103,'103010312131'),(3,108,'02123031102'),(-6,114,'30310213102'),(1,120,'10313102101'),(10,126,'201331211')]:
        for i,n in enumerate(ids):
            s=paths[int(n)]
            xx=x-1 if i%2 else x
            yy=y+(1,0,0,1,-1,0,1,0,-1)[i%9]
            stamp(xx,yy,s,[('θζε','ηεε'),'','',('ηζ','ηη'),'',''][i%6],(x+i)%3==1)
            x+=len(s.strip().splitlines()[0])
    # Shadows on grass and worn flagstones from overhang, forge, tools and steps.
    table=('opαβγδεζηθι','ρπισκλλμννξ')
    shade(0,25,[(42,139)]*6+[(29,141)]*4+[(22,144)]*9+[(21,147)]*6+[(22,150)]*11+[(25,155)]*14+[(23,153)]*17+[(27,151),(28,149),(30,152),(33,153),(46,151),(55,151),(57,148),(63,144),(75,139),(89,133),(95,129),(100,122)],table)
    shade(0,95,[(28,143),(32,146),(42,149),(61,149),(60,147),(59,146),(62,140),(61,138),(62,121),(65,119),(67,116),(65,109),(66,108),(71,107),(74,104)],table)

leaves='''
...........mm...mml......
.......mm.mppmlmpool.....
......mqqnoqrooqsrop.....
....mmnrqqroopprqqopmm...
...mrqpqrponnqprpomppol..
..mqqpprpomoppqqpqppqool.
.mnppononoppqopooppoonnml
.mpopqooppqpopnononmoonom
mpqpqqpqoonoommoppppqonml
moppononmonnmmnopqopooolk
moopnnmomnnopnooonnomnnml
.nonnmmmpooponmmmlmmnnml.
.mmllnnooonmnmmlllnmmllk.
..kklmmmmnmmmllmmllklkk..
....kkllmlklkkklkkk......'''

def hedge():
    for j,(x,y) in enumerate([(-10,-6),(11,-10),(30,-4),(54,-9),(73,-7),(88,-10),(110,-8),(129,-4),(151,-10),(-4,6),(17,2),(39,5),(59,2),(79,1),(106,3),(122,3),(140,4),(-7,16),(10,12),(29,13),(51,10),(85,13),(108,12),(135,15),(154,10),(-9,27),(7,23),(131,22),(149,23),(-16,38),(2,33),(135,32),(151,35)]):
        stamp(x,y,leaves,[('qrspo','pqqon'),'',('pqrs','opqq'),('mnops','lmnop'),''][j%5],j%2)
    for x,y in [(5,53),(0,70),(145,71),(149,56),(6,81),(136,83),(4,89)]:
        stamp(x,y,'''...q.........
.q.q..qr.p...
.pqpopppp..pq
..opoponnooo.
...oonnmmoo..
....nnommn...''')

def facade():
    # Several widths of hand-set stonework in alternating courses.
    for y,seq in [(47,'121302133110'),(53,'01123310311'),(59,'30121332211'),(65,'01330212302'),(71,'13012321133'),(77,'21113312021'),(83,'12311211110'),(89,'232103131111')]:
        x=19
        for i,z in enumerate(seq):
            if x>131: break
            s=paths[int(z)]
            if y<=59: t='BCCDDEEFF'
            elif y>79: t='BCDEEFFGG'
            elif x>=120: t='CDDEEFFFF'
            else: t='DEFGGHHII'
            stamp(x,y,'\n'.join(r[:135-x] for r in s.splitlines()),('αβγδεζηθι',t),i%2)
            x+=len(s.strip().splitlines()[0])-1
    # Gaps behind shallow stones are lime wash. Top and bottom courses in shade.
    for j in range(48,96):
        for i in range(19,135):
            if px[i,j] not in [ink[c] for c in 'ABCDEFGHI']:
                px[i,j]=ink['D' if j<=59 or j>82 else 'G']
    for y in [90,92,93,94,95,96]:
        stamp(18,y,('A1'+['CHHGGGFFED','GFFFEEFDDC','DDCCDDCBBA','CCBBAAAABC','BBBABAAAAB','1111A11111'][[90,92,93,94,95,96].index(y)]*11+'CBAAA1'))
    beam='''
.01111110.
0155533210
0156423310
.15542321.
..2543320.
..2543320.
..2653320.
..2654320.
..2654320.
..2654320.
..2554320.
..2544320.
..2533320.
..2543320.
..2543320.
..2554320.
..2654320.
..2654320.
..2654320.
..2554320.
..2544320.
..2543320.
..2543320.
..2543320.
..2534320.
..2554320.
..2554320.
..2654320.
..2654320.
..2654320.
..2554320.
..2554320.
..2544320.
.023333210
.179886410
.055554210
.012221110
.1QPPNML0.
.1PNNNLL0.
01RRQQPML0
0QPPPNMLL0
0PNNMMLLK0
0111111110'''
    for x in [15,55,95,129]: stamp(x,54,beam)
    stamp(101,57,'''111111111111111111111111111111
122333333333333333322111222221
455654222222333332222222345541
254321111111111111111111235421
35431....................24421
4431......................2442
431........................242
31..........................22''')

def roof():
    # Eave shadow, tails, flared tips. Rows bend slightly down towards the centre.
    eave='''
113432211111
455433332233
332222211122
111101111111
..011210....
..135321....
...1221.....
...0110.....'''
    for x in range(12,144,12):
        stamp(x,52-(2 if x in [12,144] else 0),eave)
    tile=['''
.eegffeb.
ehggffedb
fggffeedb
fgfffeddb
ehggfeedb
dfhhggedb
bdfffeeeb
.bddddbb.''','''
.eghgfeb.
fgfffeebb
fggffeedb
fgfffeedb
egfffeddb
dghhggedb
befffeedb
.bddddbb.''','''
.efgfedb.
fggffeedb
fgfffeddb
fgfffeddb
ehgffeedb
egghffedb
deffffedb
.bdeddbb.''']
    # Left and right slopes and a course of starter tiles. Alternate broken lips.
    stamp(123,20,'\n'.join(['dddddbbb']*9))
    for j,(l,r,order) in enumerate([(11,144,'2010121021020110'),(15,139,'120120020110122'),(20,137,'11201022101100'),(22,135,'01220210202120'),(25,131,'0210001202120'),(28,127,'011210220121'),(32,125,'210021010221')]):
        y=47-5*j
        for k,x in enumerate(range(l,r-3,8)):
            fall= -2 if x==l or x>=r-8 else (-1 if x<l+13 or x>r-16 else 0)
            t=tile[int(order[k%len(order)])]
            if x>=r-18: tone=('defghi','bdeefg')
            elif x>r-30: tone=('efgh','eeff')
            elif j%3==2 or k%4==1: tone=('gh','hi')
            else: tone=''
            stamp(x,y+fall,t,tone)
    verge='''
......................11.
.....................1761
.....................1641
....................16531
...................165430
...................154321
..................165321.
..................164321.
.................186431..
................1756421..
................164321...
...............165431....
..............1654321....
..............154321.....
.............165431......
............1864321......
............1754321......
...........1654321.......
..........1654321........
..........155431.........
.........1654321.........
........1654321..........
........154321...........
.......186431............
......1754321............
.....1654321.............
.....154321..............
....1654321..............
...1754321...............
.11754321................
17765431.................
1565431..................
134321...................
.1111....................'''
    stamp(8,18,verge)
    stamp(127,18,verge,('45678','34567'),True)
    # Glazed ridge caps; a brass lotus hook breaks the right skyline.
    for x in range(31,128,10):
        stamp(x,13,'''.bbbbbbbbbb
biiiihhhhge
fjihgggggfe
ghgfffffeed
fffeeeeeddb
eddddbbbbb0
bbbbbaaaaa0''')
    stamp(121,9,'''........011..
.......18641.
......017631.
.....0113531.
...11hh13421.
.11ihigf2331.
1ihgffde1221.
1ggfeeeed210.
1fgeddbbb10..
1bddbaaa01...
.1111111.....''')

def joinery():
    stamp(104,61,'''...11111111111111111111...
..1587777766666777655431..
..1544433222222233344321..
..1520111111111111111321..
.016208+++60237776076321..
.1622098++60568886077321..
.17420877+60566886066321..
.165208++760567776065321..
.15420222220222222022321..
.16420333330333333033321..
.16520988770578886076321..
.15420988870578887077321..
.15420888770567887077321..
.16320987770577886076321..
.15320111111111111111321..
01677667787667787876554310
15344455555544444555444321
.123333332222233333322221.
..0111111111111111111110..''')

def gable():
    # Deep front dormer with anvil crest. Right half is turned away from the sun.
    shade(78,22,[(0,7),(0,10),(0,14),(0,16),(0,17),(0,18),(0,19),(0,20),(0,21),(0,22),(0,23),(0,24),(0,25),(0,26),(0,27),(0,28),(0,29),(0,30),(0,31),(0,32),(0,33),(0,34),(0,35),(0,36),(0,37),(0,38),(0,39),(0,40),(0,41),(0,42),(0,43),(0,44),(0,45)],('abdefghi','aabbdeef'))
    shade(79,24,[(0,i) for i in range(8,39)],('abdefghi','aaabdeef'))
    half='''
..............................01
.............................018
............................0188
...........................01765
..........................017642
.........................0176421
........................01764211
.......................017642122
......................0176421234
.....................01764212354
....................017642123554
...................0176421235454
..................01764212345454
.................017642123554454
................0176421235454454
...............01764212353554454
..............017642123525554454
.............0176421235525444454
............01764212354525454454
...........017642123545525454454
..........0176421235545525454454
.........01764212345545525454454
........017642123545545525454454
.......0176421235544545525454454
......01764212345545545525454454
.....017642123545545445525454454
....0176421235545455455524454354
...01764212355545455455524454354
..017642123344454555455524454354
.0176421111111111111111111111111
01876425566655666665666655666666
01764134444454555555444444445555
.1642123333333333333333333333333
.1431011111111111111111111111111
..11.011100111111111111111111111
.......11011233222CCCCCBBBBBAAAA
........11123221CDDDDDDDCCCCBBBB
..........1321CDEEEEEDDDCCCCBBBB
..........121CDEEEEEEDDDDCCCCBBB'''
    stamp(48,24,half)
    stamp(80,24,half,('76543','54332'),True)
    stamp(73,23,'''.....0000.....
....017710....
...01798710...
...16877861...
...16544561...
....153351....
.....1111.....''')
    stamp(66,34,'''...........011110...........
..........01677610..........
.........0164334610.........
........0163KLLK3610........
.......0163LUVVUL3610.......
......0163LVVWWVVL3610......
.....0163LVVWXXWVVL3610.....
....0163LUUVVWWVVUUL3610....
...0163LUUVVVVVVVVUUL3610...
..0163LUUTTTTTTTTTTUUL3610..
.0163LUTTS999999998STUL3610.
0163LS9999888888877SSTUL3610
153LUT5677777776561STTTUL351
153LUTTSS344576431STTTTUL351
164LUTTTTSSS46531SSTTTTUL461
.154LUTTTTS568652STTTTUL451.
..154LUTTS78888774STTUL451..
...154LLSSSSSSSSSSSSLL451...
....14555566666666555541....
....01111111111111111110....''')

def entrance():
    # Blue-green door. Worn bronze bands, a small amber fanlight and ring handles.
    half='''
...........01111
.........0156755
.......015766554
......1576544332
.....15664211110
....157521065550
...15752108787+0
...1652108608880
..15741087760880
..16521087776080
.156410478887600
.154310177777770
.165210000000000
.165210566655554
.165210322233322
.165210ktutlttlk
.165210ltutltulk
.165210utttluulk
.154210766666655
.154210533233333
.154210lttulttlk
.154210tttulmmll
.154210tuttl0111
.154310tuutl1685
.154310tuttl0513
.154210ltttl0512
.154210ltutl1344
.165210tuutlltll
.165210utmttulll
.165210766765555
.165210433333333
.154310lttulttlk
.154310ktttlmtlk
.154310lllllklkk
.143210kkkkkkkkk
.111110000000000'''
    stamp(64,59,half)
    stamp(80,59,half,('765tu','654lt'),True)
    for x,y in [(66,77),(88,77),(66,88),(88,88)]:
        stamp(x,y,'''012210
1WVUV1
1UTTU1
.1111.''')

def furnace():
    # A second band of shade across the tiles, behind the flare of the kiln.
    shade(40,13,[(0,9)]*6+[(0,11)]*8+[(0,10)]*6+[(0,12)]*6+[(0,15)]*5+[(0,19)]*4+[(0,23)]*6,('abdefghi','aabdeeff'))
    stamp(21,8,'''....1111111111111111111111....
..11IIIHHHHGHHHHHGGFFEEEDD11..
.1IIGGDDDDDDDDDDDDDDDDDDEEDC1.
1HGEDD1JJJ0000000JJJJ11BCDEDC1
1GDC11JKLLLLLLLLLKKKKJJ1ACCDC1
1IIGHGGGGGFFGGGGGGGFFGFFFFECC1
1GGFFFFEEEDFFFFEDDDEDDDDCBBBA1
1GFEEDDDDDCDDDDDDDDCBBBBBAAAA1
.1CBCCCCCBBCCCCCBBBAAAAAAAA11.
..11111111111111111111111111..
...1BBCCCCCCCCBCCCCCBBAAAA1...
...1EFEEEEEEDCDDDEEDDBBBBA1...
...1FEEEDDDDDCDDDDDDCBBBAA1...
...1DDDDDDDDCBCCCCBCCBAAAA1...
...1CCCCCCBCCCCCCCCBBAAAAA1...
...1HGGGFECFEEEEDDDCCBBBBA1...
...1GFEEEECFEEEDDDDDCBBBBA1...
...1EEDDDDCEDDDDDCCCBBAAAA1...
...1DDDDCCBCCCCCBBCCBBAAAA1...
..01111111111111111111111110..
..17899988887777766665554431..
..16594355555554375443333221..
..14344333333332243222211111..
...111111111111111111111111...
...1CCBBBBAAAAAABBBBAAAAAA1...
...1EEEDDDDDDDDCDEEEEBBBBA1...
...1EEDDDDDDDDDCDEEEEBBBAA1...
...1DDDDDDCCCCCCDDDDCBAAAA1...
..1EEDDDDCEDDDDDCCCCBBAAAAA1..
..1GFEEDDCFEEFFEDDDCBBBBAAA1..
..1FEEEEDCEEEDDDDDDCBBBBAAA1..
.1EDDDCCCBCCCCCCCBCBBBBAAAAA1.
.1FEEEDDDDDCCCCCDCCBBBBBAAAA1.
1GFFEEDDDDCCDEEEDCCBBBBAAAAAA1
1FFEEEEDDDCCDEEEDDDBBBBAAAAAA1
1EEDDCCCCBBCCCCCCBBBBBAAAAAAA1''')
    stamp(14,44,'''......1GFFEEECDDDEEEDDCCCCCBBBAAAAABA1......
.....1GGFEEEECDEEEDDDCDDDDCCBBBAAAABA11.....
.....1EEDDDDDCDDDDDDCCDDDDCBBBBAAAAABA1.....
....1EEDDDCCCBCCCCCCCBBBBBBBBAAAAAAABA1.....
....1GGFFDDDDDDDCDEEEEDCCBBBBAAAAABBAAA1....
...1GGFEEEEDDDDDCDEEEEDCCBBBBAAAAABBAAA1....
...1EDDDDDDDCCCCBCCCCCCBBBBBBAAAAAAAAAAA1...
..1CCCCCBBBBBAAAAAAAAAAAAAAAAAAAAAAAAAAA1...
.01111111111111111111111111111111111111110..
.17999888888888778888777776666666555444431..
.17665435555555555555555445555444444333321..
.16487544333333333333476333333333335322221..
.14344322222222222222343222222222223211111..
..111111111111111111111111111111111111111...
..1CCCCCCCDDCCCCCBCCCBBCCBBBBBAABBBAAAAA1...
.1HGFFEEEEDDDCDDDEEDDDDCCCBBBBBCCCBBBAAAA1..
.1GFEEEEEDDDDCDEDCCBBAAABBCCBBBCCCBBBAAAA1..
.1FEEEEDDCCBBBAAA1111111111AABBBBBBBAAAAA1..
1GFFEECDDBBAA112345666666543211ABBCCAAAAAA1.
1GFFEECDBA11346788887777777665411ABCCAAAAA1.
1FFEEDCA113678764211111111234665411BBBAAAA1.
1DCCCCA13677632111000000001112366541ABAAAA1.
1EDCCA1576521100000000000000001146541AAAAA1.
1GFDC157641100000000000000000000136541BBBA1.
1GFD15664100000000000000000000000136541BBA1.
1FDC15651000000000000000000000000014641AAA1.
1DC1465100000000000000000000000000016541AA1.
1ED1564100000000000000000000000000015641BA1.
1FE1664100000000000000000000000000014641BB1.
1FE1664100000000000000000000000000014641BA1.
1ED1564100000000000000000000000000014641BA1.
1DC1234100000000000000000000000000014431AA1.''')

    stamp(14,76,'''1EE1566100000000000000000000000000015641BA1
1FE1566100000000000000000000000000015641BA1
1FE1566100000000000000000000000000015641BA1
1ED1566100000000000000000000000000015641BA1
1DC1566100000000000000000000000000015641BA1
1ED1567111111111111111111111111111116741BA1
1FE1578833333333333333333333333333387751CA1
1FE1578944444444444444444444444444498751CA1
1ED1568999999999999999999999999999987651BA1
1DC1434566666666666666666666666666665431BA1
1111111111111111111111111111111111111111111
1QPPPPPPQPPQPQQQQQQQQQQQPQQQQPPPPPNNNMMLLL1
1ONNNNNMNNOOPPPPPPPPOPPPNNNNNMNNNNMMLLLLKK1
1MMLLLLLKLLMNMMMMMMLLLLMLLMLLKKKKKKKKKKKJJ1
1LLLLKKKKKKKKKKKKKKKKKKKKKKKKKKKJJJJJJJJJJ1
1LLMMLLKKKLLLKKKKKJJJJJJJKLLLKKKKKKKKKKKJJ1
1LNNNNNMNNNNNNMNNNNNNNNNNMNNNNNNMLLLLLLKKJ1
1MNNNNNMNNNNNNMNNNNNNNNNNMNNNNNNMLLLLLLKKJ1
1LMMMMMMLMLLLLLLLLLLKKKKKKKKKKKKKKKKKKKJJJ1
1KLLKKKKKKKKKKKKKKKJJJJJJJJJJJJJJJJJJJJJJJ1
.00000000000000000000000000000000000000000.''')
    stamp(21,66,'''.............w.............
.............w.............
.............x....z........
............x.....!........
.........w.xx.....x........
.........w.xy........x.....
........w..yzx.......x.....
....y...x..y!y...x...wx....
....x...yx.!@zx.xy.....x...
...w..xyyxy!@!yxy!x....xw..
..wx..y!yyz!$$zy!zyx..wxw..
.wxyxy!zz!!@$%$!!@zyxxxyxw.
.wyzy!@$!@$$%%$!$@!yyxyzyxw
wxy!z!$@!$$%&&%@@$@$!z!zyxw
wz!@$@$@!$%&&&&%$@$@!!$!zyw
yz!@$$$@$%%&&&&&%$@$@$@@!zy
yz$%%%$$%%&&&&&&&%%$%%%$@zy
z!$$%%$$%&&&&&&&&&%$$%%$$!y
z!@$$%%&%&&&&&&&&&%&%%$@!zy''')
    stamp(16,82,'''..13!@$$$%$%$%$%%%$%$%%%$%$%$%$%$@!31..
.117@$yjbyx!zgzee!zzzzxxyyxbxzzfx!$711.
1799$!2wdx$d1z!xyywyz!dxwz!y24xz!@$9971
17687654yyy11yywd21yyyx2xxyy11444333321
114443211111111111111111111111111111111''')

    stamp(26,-4,'''................ZZZZYYYYYYYYXXW.....
................ZYYYYYYYYYYXXWWW....
..............ZZZYYYYYYYYXXXXWW.....
.............ZYYYYYYXXXXXXXWW.......
............ZZYYZZYYYXXXWW..........
.........ZZZZZZYYYYYYXWW............
........ZZZZYYYYYXXWWWW.............
.......ZZZYYYYYXXXXWW...............
......ZZZYYYXXXXXXW.................
......ZYYYYXXXXW....................
.....ZZYYYYXXXW.....................
.....ZYYYXXXXW......................
....ZZYYXXXXWW......................
....ZYYYXXXWWW......................
....YYXXXXWWWW......................
.....XXXXWWWW.......................
.....XXWWW..........................''')
    stamp(29,0,'''......ZZZYYYYYXXWW...YYYYXXW.....
....ZZZZZYYYYYYXXW..ZYYYYXWW...YY
....ZZZZYYYYYYYXXW...YYXXWW....XX
....ZZYYYYYYYXXXW.....WWW........
....ZZYYYYYYYXXW.................
.....YYYYXXWW....................
..ZZZZYYYXW...YY.................
.ZZZYYYYXXW..YYXX................
.ZYYYYXXXWW...WW.................
..YYYYXXWW.......................
...XXXWW.........................''')
    # Cast-iron voussoirs and raised copper key, individual reflected glints.
    stamp(30,59,'''....0110....
...178861...
...166651...
...156641...
....1541....
....1111....''')
    stamp(18,63,'''......2........
......12.......
.......1.......
...............
.11............
...22..........
...............
...8...........
..8............
..7............
..7............
..8............
..86...........
..87...........
..87...........
..87...........
..88...........''')
    stamp(42,63,'''...1........
..12........
..1.........
............
.......11...
......2.....
............
.......6....
.......76...
.......76...
.......76...
.......76...
.......86...
.......87...
.......87...
.......87...''')
    stamp(39,39,'''..BB....
..B...AB
..A.AAB.
..BB....
..A.....
.AA.....
........
....AB..''')

def steps():
    stamp(55,93,'''......1PPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPM1......
.....1QQQQPPPPPPPPPQPPPPPPPPPPPPPPPPPPPPPNM1.....
....1QRRRRRQQQQQQQQRRRRRRRRQQQQQQQQQQQQQQPPM1....
....1QPPPPPPPPPPPMMOPPPPPPPPPPPPMNOPPPPNNNML1....
....1NMMMLLLLMMLLLLMMMMMMMMMMLLLLMLLLLLLKKKK1....
...1QQQQPQQQQQQQPPPPPPPPPPPPPPQPPPPPPPQQQQQLL1...
..1QRRRRRQQQQRRRRRRQRRRRRRRRRRRRRRRQQQQQQQQPML1..
..1QPPPPPPPPPNNPPPPPPPPPPPPPPPPPPPPNMPPPPPNMMM1..
..1NMMMMMMMMMLLMMMLMLLLMMMLLLLLLLLMLLLLMLLLLLK1..
.1QPPPPPPPPPPPPPPPPPPPPPPPPPNPPPPPPPPPPPNNNNNNK1.
1QRRQQQQQQQRRRRRRRRRQRRRRRRRRRRRRQQQQQQRRRQQQQPL1
1QPPPPPPPPPPPPPMPPPPPPPPPPPPPPPPMMPPPPPPPPPPNNML1
1NNNNNNNNNNNNMMLNNNNNNNNNNNNNNMMLLNNNNNNNMMMMMLL1
1MMMLMLLLLLLLLKLLMLLLLLLLLKLLLLLKLLLMLLLLLLLLKKK1
.11AAAAAAAAAAAAAAAAAAAAAAAAA11111111111111111111.''')
    for x in [55,95]:
        stamp(x,93,'''...1PPPL1
...1RQQPL1
..1QPPNNL1
..1QPPNML1
.1QPPNMML1
.1QPNMMLL1
1RQQPMML1.
1QPPNMLL1.
1PNNMLL1..
1NMMMLL1..
1MMLLL1...
.11111....''',flip=x>55)
    # Heat spill: amber joints on the front ledge, dapple and fade at foot level.
    stamp(17,87,'''..C55555556666667777777766665555DC..
....DDEEEEFFFFGGGGGGGGGFFFEEDDCC....
........CDDDDDC..DDEDDDDC...........
...........CCC....CCD...............
.................C..................
........DDEEEEDDC..DEEEDDDC.........''')
    shade(21,97,[(3,24),(2,25),(1,28),(0,25),(6,23),(10,20)],('κλμνξεζηθ','βγδFHFGHI'))

def tools():
    stamp(131,62,'''...11111..............
..1WVVVT1.....11......
..1XVUVT1....1781.....
..1XWUVT1....1641.1...
..1VUTUT1....1541.W1..
..1VUTUT1....1541.V1..
...1WTU1...0015410W1..
...1WTU1..1WWXVVVVU1..
....1U1...1VVVUUTTU1..
....131...1UTTTTTTT1..
....141....00143110...
...15431.....1431.....
...17341.....1431.....
...15331.....1431.....
111154311111114311111.
188666666665555554431.
164434524233324322221.
121111111111111111111.
.1WVVUVVVVUVVUVUTTT1..
.1VUUUUUUUUUUUUUTTT1..
.1335434544342332221..
.1545434544342332221..
.1545434544342332221..
.1535433544342332221..
.1WWVUVVVVUVVUVUTTT1..
.1VUUUUUUUUUUUUUTTT1..
.1443433544342332221..
.1333322333322332121..
..11111111111111111...''')
    log='''
...1111111111...
.1178656555441..
167876454433321.
17455743222221..
1733473222111...
1577652111......
.143211.........
..111...........'''
    for x,y in [(137,86),(130,88),(142,91),(134,93),(125,94)]:
        stamp(x,y,log,('67','56') if y%2 else '')
    # Drop-forged table anvil with split feet. Cold blue metallic edge over an oak stump.
    stamp(102,84,'''........0000000000000000000
.......0ZYYYYYYYYYYYYYYXXV0
.....000YYYYYYYYYYYXXXXWWU0
00000ZZZWWWWWWWWWWWWWWVVVU0
0YXWWWWXVVVVVVVVVVVVVVUUTT0
.0WVVVVUTTUUUUUUUUUUTTT0000
..0VVUUUTTUTTTTTTTTT000....
...0TTTTTSTUTTTTTTT0.......
....0000000VUTTTTTU0.......
.........0XWVUUTTTUU0......
........0XWVUUUTTTUUV0.....
......01XXWVUUTTTTTTUVV0...
.....0YWWWUUUUUUUUUUUUVV0..
....157TTTTTTTTTTTTTTTTT51.
....1654333322222222222241.
....1543454434332332232221.
....1543454434332332232221.
....1XWWVVVVUUVVVUUUUUTTT1.
....1VUUUUUTTTUUTTTTTTTTS1.
....1643544534332342232221.
....1553544534332342232221.
....1433433333332232232210.
.....01112222111111111110..
.......0000000000000000....''')

fern='''
..............m.......
.....lm......mpm......
.....mqo....mpolm..mm.
..mm..orpm..mpnl..oqm.
..mqp.nqpn.monl.mqqom.
..mqrponpn.monloqpnl..
...noqqoooonmloopnln..
....nnopponlmnoonlnmom
mmmn..nnponlnonnl.mqpm
mqrrponmnonlmnnlmoqonl
.npooqqoonlnmlmoqpnll.
..lnnnoonmnmlmopnnll..
...lllmnnmmmnonnlllk..
...kllkllmlmmmlkkk....
......kklllkllk.......'''
cone='''
...^..
..^/?.
..~/^.
.^/^~.
..^^~.
.^/^^~
.~//^~
.^/^~~
.~^~?.
..ml..
..ml..
..ml..
..ml..'''
sun='''
...-$%$-...
.-%!%%@$%-.
.%&$@@$@$@-
-$@62335$!-
-%$32222@@-
-!@42223$!-
.!@$555@!!.
.-$%@$!@!-.
...-@!!-...
....ml.....
....ml.nqpm
ppn.mlmpnl.
.nonmllml..
..nmlml....
....ml.....'''
rose='''
..;#:...
.=/=##;.
./#@6#:.
:#:6##:;
.##=#::.
..;::;..
...ml...'''
def garden():
    stamp(105,7,'''........nlmmn....
......mnmnonnm...
.....mnppoommnm..
..mmlnopppmmnll..
.npponnnonmlm....
mpqrqpponmmnl....
orppoponlnml.....
oponnonmll.......
nommlmlm.........
..llm............''')
    stamp(110,15,'''..nono.....
.mpono...mn
..nmmn..mno
....mn..onm
....mo..mm.
....nm.....
....m......''')
    stamp(5,18,'''...mn...m...
...orqompo..
..opprqopon.
.nrqpnonno..
..poonom....
....om......''')
    stamp(10,26,rose,('=#;:','IHFG'))
    stamp(3,23,rose)
    stamp(12,6,rose,('=#;:','IHFG'))
    stamp(148,12,rose,('=#;:','IHFG'))
    stamp(139,9,rose,('=#;:','9+6+'))
    # Broken hops, climbing into the right-hand gutter.
    stamp(138,43,'''..............mmqpmm.
.............mpqrqonm
.........mmm.mpqqnmnm
........mpqqpmmonmll.
.....m..noqppomnnmlm.
....mom.mopoonmllm...
....mpomonmmnllmlm...
..mp..nponmlmmmllm...
.mqpmmnmlmnlm.mlnm...
.moommnlmlnlm.ml.m...
..nnml..mmlm..omm....
...ml..moml...pm.....
...pl..mpml..mpm.....
...pm..mpl...onl.....
...nl..nm...mnl......
...m...lm....ml......
.......on............
.......mm............''')
    # Ground shadows and shallow flowerbed edge.
    table=('opαβγδεζηθι','ρσσσκλλμννξ')
    shade(0,94,[(0,19),(0,24),(0,24),(0,27),(0,27),(0,23),(0,26),(0,32),(0,34),(0,35),(0,34),(0,31),(0,29),(0,24),(0,19),(0,13)],table)
    shade(0,100,[(118,159),(116,160),(112,160),(111,160),(109,160),(108,160),(111,160),(118,156),(126,154)],table)
    shade(0,92,[(13,57)]*5+[(15,58),(18,57),(23,54)],table)
    stamp(-4,99,'''..κκλλλκκ..κκκκκκκ.κκκκκκκκ...
.λξηηηζζμκμξηηηξνμκνξηξηξνμκ..
.μξηξννμμκνξννμμλλκμννννμμλκ..
.λνμλλλλκκμμμμλλκκκλμμλλλλκκ..
.κλλλκκκκκκκλλκκκκκκκκκκκκκ...''')
    for x,y in [(-11,50),(-7,62),(-3,78),(147,59),(149,82)]:
        stamp(x,y,leaves,('qrspo','ppqon'),x%2)
    stamp(5,86,fern)
    stamp(-9,86,fern,flip=True)
    stamp(-1,74,sun)
    stamp(7,79,sun)
    stamp(16,90,rose)
    stamp(2,91,rose,('=#;:','IIFG'))
    stamp(11,94,rose,('=#;:','HIFF'))
    stamp(140,90,fern,flip=True)
    stamp(150,86,cone)
    stamp(154,82,cone)
    stamp(143,95,rose,('=#;:','IIFG'))
    stamp(148,98,rose)
    stamp(154,97,rose,('=#;:','HIFF'))
    # Near corners, uncropped central footway.
    stamp(-10,111,leaves)
    stamp(-2,117,fern)
    stamp(5,114,cone)
    stamp(0,117,cone)
    stamp(143,112,leaves)
    stamp(134,119,fern,flip=True)
    stamp(143,117,rose)
    stamp(150,110,rose,('=#;:','IIFG'))
    stamp(151,120,rose)

def render():
    yard()
    hedge()
    facade()
    roof()
    joinery()
    gable()
    entrance()
    furnace()
    steps()
    tools()
    garden()

if __name__=='__main__':
    render()
    for k in [1,2,4]:
        file = out/('workshop'+('' if k==1 else '-%dx'%k)+'.png')
        paper.resize((160*k,128*k),Image.Resampling.NEAREST).save(file)
