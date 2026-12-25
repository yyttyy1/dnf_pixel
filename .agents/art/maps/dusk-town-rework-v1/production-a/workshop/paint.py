"""Lingtang Ring Street: the smithy, native RGBA. No image input for art.
The unmodified town base, when available, is used only for a placement proof.
"""
from pathlib import Path
from PIL import Image, ImageColor
import json

ROOT = Path(__file__).resolve().parent
X,Y = 272,34
P = {}
def colors(keys, swatches):
    assert len(keys)==len(swatches.split()),keys
    P.update(zip(keys, (ImageColor.getrgb('#'+v)+(255,) for v in swatches.split())))
colors('0123456789','241926 3b2232 532c30 6b3831 955037 b76b3f dd894c ffaf5c ffd782 fff0b4')
colors('ABCDEFGHI','302139 503241 774749 986351 ba8360 d69e70 e6b783 f6d09b ffe5b2')
colors('JKLMNOPQR','282036 412C42 594254 755966 997270 b38a77 d2ae8c f2cf9f ffe8b7')
colors('STUVWXYZ','242039 393350 4d4861 66657a 8792a0 a5b6bb cbd8cd f7e7ba')
colors('abcdefghij','1c1831 262344 2e345a 384777 445e90 557eb0 6f9ecd 90c2da a6d9de e0f5e3')
colors('klmnopqrst','4e2030 7b2831 9f2b27 c73324 e74524 fa6427 ff851e ffae23 ffd83d fff07e')
colors('uvwxyz','183b3c 295648 417644 7ba146 bbd252 e9f488')
P.update({'α':(59,27,47,62),'β':(59,27,47,96),'γ':(48,23,43,131),'δ':(45,23,40,158),'ε':(251,124,31,65),'ζ':(255,158,32,100),'η':(255,194,80,136)})

layers={}
def layer(name,kind):
    global canvas
    canvas=Image.new('RGBA',(100,106))
    layers[name]=(canvas,kind)

def ink(x,y,data,remap=None,flip=False):
    """Rows of pixels. Dots leave the previous ink visible."""
    tr=str.maketrans(*remap) if remap else {}
    for j,s in enumerate(data.strip('\n').splitlines(),y):
        assert 0<=j<106, (y,j)
        for i,c in enumerate((s[::-1] if flip else s).translate(tr),x):
            if c not in '. ':
                assert 0<=i<100,(x,i)
                canvas.putpixel((i,j),P[c])

def roof_back():
    layer('blue-eaves','07_buildings_back')
    # Orange rear lean-to roof and the spare timber wall below.
    ink(1,50,'''...............11.......
..............17611.....
.............1766531....
............17545431....
............15655421....
...........176566531....
...........175564531....
..........1765755421....
.........17656465421....
.........17565765421....
........175665565421....
.......1765646565421....
......17655755665421....
.....176565454555421....
....1765646556544421....
..117657656565665421....
.1754545545454444421....
17568678676776567641....
15464454545455454431....
.1333323323233323321....
..11111111111111111.....
....012322222223331.....
....016421121112231.....
....015431222222231.....
....015431333322231.....
....015431444433331.....
....015431333322231.....
....015431543333331.....
....015431433332231.....
....015431222222231.....
....015431444433331.....
....015431433322231.....
....015431222222231.....
....015431543333331.....
....015431433322231.....
....015431222222231.....
....015431432233331.....
....011111111111111.....
....1QPPPPNNNMMMLL1.....
....1MMMLLLLLLKKKK1.....
....1LLKKKKKKKKKKJ1.....
.....0000000000000......''')

    # Rows of half-round fluted slate. Lip colours vary on the sunlight side.
    ribs=['''
fegedcc
fefedcc
fefedcc
efgfdcc
deefedc
ccbdccb''','''
fefedcc
fefddcc
fefddcc
egfeddc
deffedc
cbddccb''','''
efgedcc
ffgedcc
efgfdcc
efgfdcc
deffdcc
ccbdccb''']
    for row,(l,r,style) in enumerate([(13,94,'10120122011'),(16,92,'21012021111'),(18,90,'10121112011'),(20,88,'10021211211'),(22,86,'1211001200'),(24,84,'0211022110')]):
        for i,x in enumerate(range(l,r,7)):
            unit=ribs[int(style[i%len(style)])]
            if x+7>r: unit='\n'.join(s[:r-x] for s in unit.splitlines())
            ink(x,50-row*5,unit,('defg','cdee') if x>50 else [('fg','gh'),None,('efg','eef'),None][i%4])
    for j,(a,b) in enumerate(((11,94),(11,94),(11,94),(12,93),(13,92),(14,91))):
        ink(a,56+j,['1','5','4','2','1','0'][j]*(b-a))
    for i,x in enumerate((14,22,31,40,49,57,65,73,81,89)):
        ink(x,54,'''bdefc
ahgfa
agfda
acdca
.bbb.
.466.
.133.
..11.''')
    for x in range(26,77,8):
        ink(x,23,'''11111111
hghhhhgf
gfggfffe
eeeffedc
bccccccb
abbbbbaa''')
    hip='''
................111.
...............18871
...............17541
..............16631.
..............1hfca.
.............1hgeca.
.............1gfdca.
............1hgfdca.
............1gfedca.
...........1gfedca..
...........1hfgdca..
..........1hffedca..
..........1hffeca...
.........1gfedca....
.........1gfedca....
........1hgedca.....
........1gfedca.....
.......1gfedca......
.......1gfedca......
......1hgedca.......
......1gfedca.......
.....1hgedca........
.....1gfedca........
....1gfedca.........
....1gfedca.........
...1gfedca..........
..1hgedca...........
.1hgfedca...........
.1gfedca............
1gfedca.............
1fedca..............
1edca...............
.111................'''
    ink(10,22,hip)
    ink(78,22,hip,('hgfed','gfedc'),True)
    ink(8,51,'''..11111..
.1578751.
157898651
156887541
.14565421
..133221.
...111...''')
    ink(90,51,'''..11111..
.1578751.
157898651
156887541
.14565421
..133221.
...111...''')
    ink(23,21,'''..1111..
.167761.
16898651
16776541
13554421
.133321.
..1111..''')

def wall():
    layer('hall','08_buildings_main')
    # Recessed double doors set into the oak porch.
    half='''
11111111111111111111
14444555554443333211
13332111111111111111
16421555544544443332
16421543111111111111
16421543100000000000
16421543112211222221
16421543124422444431
16421543125322444431
16421543124322343321
16421543124322343321
17421543124322343321
16421543125322443321
16421543124422443321
16421543123322333321
16421543112211111111
16421543165655455554
16421543143234333433
16421543112111111111
16421543123322330110
16421543124322331761
16421543125322331541
16421543124322330110
16421543124322333321
16421543124322333321
16421543124322343321
17421543124322343321
16421543124422343321
16421543123322333321
16421543112211111111
16421543165555554443
16421543144333333332
16421543111111111111
16421543100000000000
11111111111111111111'''
    ink(21,60,half)
    ink(41,60,half,('543','432'),True)
    for x in (13,54):
        ink(x,59,'''11111111111
12222212231
16665542231
14444332231
12333322331
1GEEDC1CD41
1GFFEC1DE41
1HGFEC1DE41
1HGFECCDE41
1HGFECCDE41
1FEDDC1DE41
1FEDDC1DD41
1GFEDC1DE41
1HGFEC1DE41
1HGFEC1DE41
1HGFEC1DE41
1HGFECCDE41
1HGFECCDE41
1FEDDC1DE41
1FEDDC1DD41
1GFEDC1DE41
1HGFEC1DE41
1HGFEC1DE41
1HGFEC1DE41
1HGFECCDE41
1HGFECCDE41
1GFEEDCDE41
1GFFEDCDE41
14444332221
16666555431
13444433321
11111111111
1GFEEDCDDC1
1FEDDDCCCC1
1DDCCCCBBB1
1CCBBBBBBB1
1PPNNNNMMM1
1NMMMLLLLL1
1LLLKKKKKK1
11111111111''')
    for x in (20,55):
        ink(x,63,'''1441110
1764321
1664311
1654311
1654211
1654211
1654211
1654211
1654211
1654211
1654211
1654211
1654211
1644211
1644211
1644211
1644211
1644211
1654211
1654211
1654211
1654211
1654211
1654211
1654211
1654211
1654211
1654211
1664311
1887641
1433331
1222221
1111111''')

    # Small, amber dormer cut into the slate.
    half='''
...............11
..............176
.............1765
............17653
...........176531
..........1754312
.........17543123
........175431233
.......1754312334
......17543123343
.....175431122231
....1754310111111
...17543101766665
..175431201543333
.1754313201311111
17543133201510887
14431343201510898
13112343201510888
11.12343201510887
...12343201510111
...12343201510877
...12343201510888
...12343201510776
...12343201510776
...12343201510111
...11111111111111
...17666666655555
...14444333333333
....1111111111111'''
    ink(24,32,half)
    ink(41,32,half,('654','543'),True)
    ink(40,46,'''11
43
43
43
43
43
43
43
43
43
43''')

def stack():
    # Amber clinker and iron jambs. Battered corners widen near the kiln mouth.
    ink(60,8,'''....1111111111111111111111111....
...1RRRRQQQQQQQQQQQPQPPPPNMMM1...
..1RPPEEEDDDDDDDDDDDDDDDCDNMMK1..
..1QPDCLKKJJJJJJJJJJJJKKLCLMMK1..
..1RPPPPPPNNNNNNNNNNNMMMMMLLLK1..
..1NMMNMMMMLMNMMMMMLMMLLLLLKKK1..
..1MLLLLLLLKLLLLLLLKLLLLLKKKKJ1..
..1KKKKKKKKJKKKKKKKJKKKKKJJJJJ1..
...111111111111111111111111111...
.....1MLLLLLKLLLLLLLLLKLLKKK1....
.....1PNNNNNLNNNNNNNNMLMLLLK1....
.....1NNNNNMLNNMMNMMMMLMLLKK1....
.....1NMMNMMLMMMMLLMMMLLLKKK1....
.....1LLLLLLKLLLLLLLLLKLLKKK1....
.....1QPPPPPPPPPMNNNNNLMMLLK1....
.....1PNNNNNNNNMLNNNNNLMMLLK1....
.....1NNMMNNNMMMLMMNNMLMLLKK1....
.....1MLLLLLLLLLKLLLMLKLLKKK1....
.....1QPQPPPLPPPPPNNNNLMMLLK1....
.....1PNPNNMLNNNNNNNNNLMMLLK1....
.....1NNNMNMLMNNNNMMMMMLLLKK1....
.....1MMMMMMLMLLMMMLLLKLLKKK1....
....01111111111111111111111110...
....1WXXYYYYXXXXWWWWWVVVVVVUT1...
....1WW9WVVVVVVVVVVVVUUXUUUTT1...
....1VU6UUUUUUUUUUTTTTTVTTTTS1...
....1UTTTTTTTTTTTTTTTTTTTTTTS1...
....01111111111111111111111110...
.....1LLLLLLKLLLLLLLMLLLLKKK1....
....1QPPPPPPMPPPPPPPPPMMLLLKK1...
....1PNNNNNNMNNNNNNNNNLMLLLKK1...
....1NNNNNNMLMMNNNMMMMLMLLKKK1...
...1NMMLLLLLKLLLLLLLLLKLLLKKKK1..
...1QPPPPPLPPPPPPPLPNNNMMLLLKK1..
...1PNNNNNLNNNNNNNLNNNNMMLLLKK1..
..1PNNNNMMLNMNNNMMLNNMMLMMLKKKK1.
..1MMLLLLLKLLLLLLLKLLLLKLLLKKKK1.
..1QPPPPPPLPPPPPPPPPLNNNMMMMLKK1.
.1QPPPNNNNLNNNNNNNNNLNNNMMMMLLKK1
.1PNNNMNMMLNMMMMMMMMLMNMMMMLLLKK1
.1MMMLLLLLKLLLLLLLLLKLLLLLKKKKKK1
1QPPPPPPPLPPPPPPPPPPLNNNNMMLLLKK1
1PNNNNNNNLNNNNNMNNNNLNNNMMMLLLKK1
1NMNMMMMLLMMNMMMMMMLLMNMMMLLLKKK1
1MLLLLLLLKLLLLLLLLLLKLLLLLLKKKKK1''')

    ink(57,53,'''..1111111111111111111111111111111111..
.1HHHHHHGGGGGGGGGGGFFFFEEEDDDCCCCBBB1.
1HGFFEEEEEDDDDDDDDDDDDDDDCCCCBBBBBBAA1
1GFEEEEDDDDDCCCCCCCCCCBBBBBBBBAAAAAAA1
1DDDDCCCCCCCBBBBBBBBBBAAAAAAAAAAAAAAA1
.111111111111111111111111111111111111.
..1CBBBBBBBBBBBBBAAAAAAAAABBBBBBAAA1..
..1GFFFFEEDCDDFEEEEEFFCCEFEDDDCBBAA1..
..1GFFFEEEDCDDEDDDDDDECCDDDDCCCBBAA1..
..1EEDDCCCCBBBBBBAAAABBBBBBCCCBAAAA1..
..1CBBCBBAAAHHHHGGFFFFFEECAAAAABBAA1..
..1FEDCAAHGGGFFEEFFEEEDDCCDBAABBAAA1..
..1EDBAHGFFEECDDDDCCDDDCCDCDCCABBAA1..
..1EBAHGFECDDABCBAAABBAACCCCDCCBAAA1..
..1BAHGFECDABAA10000011BABCCCDBBAAA1..
..1AHGFECDAB110000000000011ABCCCBAA1..
..1AGFECDAB10000000000000001ABCDBAA1..
..1AFECDA100000000000000000001ACBAA1..
..1AEEDB10000000000000000000001CBAA1..
..1BDDC1000000000000000000000001CAA1..
..1CCCC1000000000000000000000001CAA1..
..1EEDC1000000000000000000000001CAA1..
..1FEDC1000000000000000000000001CAA1..
..1FEDC1000000000000000000000001CAA1..
..1EEDC1000000000000000000000001CAA1..
..1DDCC1000000000000000000000001CAA1..
..1CCCC1000000000000000000000001CAA1..
..1EEDC1000000000000000000000001CAA1..
..1FEDC1000000000000000000000001CAA1..
..1FEDC1000000000000000000000001CAA1..
..1FEECA11111111111111111111111AABA1..
..1DEEDC2222222222222222222222CBBAA1..
..1CCCCCBBBBBBBBBBBBBBBBBBBBBBBAAAA1..
.011111111111111111111111111111111110.
.1RQPPPPPPPPPPPPPPPPPPPPPPPPNNNNNMLK1.
.1QPPPNNNNNNNNNNNNNNNNNNNNNNNNMMMLLK1.
.1NMMMMLLLLLLLLKLMMMMMMMMMLLLLKKKKKK1.
.1LLLKKKKKKKKKKJJKKKKKKKKKKKKKJJJJJJ1.
.1KKKJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJ1.
..1NNNNNNNNMNNNNNNNNNNMLNNNNNNLLLKK1..
..1MNMMMNNNMNNMNNNNMMMMLNMMMMLLLLKK1..
..1MMLLLLMLKLLLLMMLLLLLKLLLLLKKKKKJ1..
..1LLKKKKKKJKKKKKKKKKKKJKKKKKJJJJJJ1..
...11111111111111111111111111111111...''')

def forge_light():
    layer('kiln','09_buildings_front')
    ink(61,96,'''....εεεεεεεεεεεεεεεεεεεεεε....
..εεεεεζζζζζζζζζζζζζζζζζζζεεε..
.....εεεεεεεεεζζζζζζζζζεεεεε...''')
    ink(62,66,'''...........εεεε.............
........εεεεεεεεεε..........
......εεεζζζζζζζζζζεε.......
.....εεζζζkkεεkεεζζζζζε.....
....εεζζkkkεεkkkεεεεζζζε....
...εεζζkkkεεεlkkkεkkεζζζε...
..εεζζkkkεεεlmlkkkεkkεζζζε..
..εζηkkkεεεklpmkklkkkεεζζε..
.εζηkkkomkkknqnkkmokkkεζζε..
.εζηkkknlkkmnrnlkmpnkkkεζε..
.εζηkklmonkoptqnmloqnlkkζε..
.εζηkknqpnnqrstpnnpqnklkζε..
.εζηknnrrpqrsttrpqrrornkζε..
.εζηkpnqsrrst9tsrrsrpqqnζε..
.ζηηnpqrtstrt99tsssstrqoζε..
.ζηηpqrsttss9999tssstrqpζε..
.ζηηprssttss99999tsstsrqηζ..
.ζηηqsstttt9999999tstsrqηζ..
.ζηηrstt99999999999ttttqηζ..
.ζηηqsrrsttsttttttstssrpηζ..
.ζζηpqqpolooqpoonooqpnmpηζ..
.εηηηηηηηηηηηηηηηηηηηηηηζζ..
.εεεζζζζζζζηηηηηηζζζζζζζεε..
....εεεεζζζζζζζζζζζζεεεε....
.........εεεεεεεεεε.........''')
    ink(73,70,'''..o....r...
..q....o...
..k........
.......k...''')
    ink(64,79,'''...o.................q...
..no.................p...
..op.................o...''')

def trim():
    layer('threshold','09_buildings_front')
    ink(22,94,'''.....11111111111111111111111111111.....
....1QPPPPPPPPPNPPPPPPPPPNPPPPPPPN1....
...1QRRRRRRRRRRPRRRRRRRRQPRRRQQQPPN1...
...1NMMMMMMMMMMLMMMMMMMMLKMMMMMLLLL1...
..1QPPPPPPPNNNNMPPPPPPPPPMNNNNNNNNNL1..
.1QRRRRQQQQQQQQPRRRRRRRRQPRRRQQQPPPNL1.
.1NNMMMNMMMNMMMLNNNNNMMMLKMNMMMMLLLLL1.
1QPPPPPPPPPPPPPMMPPPPPPPPMMPPPPPNNNNLL1
1QRRQQQQQQQQQQQPRRRRRRRRQPRRRQQQPPPNNL1
1NNNNNNNNNNMNNNMNNNNNNNNNMNNNMMMMLLLLK1
.1111111111111111111111111111111111111.''')
    # Mallet over the anvil horn. A narrow lit handle against the dark fascia.
    ink(45,63,'''.................01.....
................1761....
...............17651....
....00........18641.....
...0YX00.....18641......
...0ZWWV00..18641.......
..0YWXXWWV001861........
..0YWWWWWWXV001.........
.0XWWVVWWWWWWV00........
.0WXWVVVVVWWWWWV00......
0XWVVVUVVVVVWWWWWV0.....
0WVVVVUUVVVVVVWWVU0.....
.00VUUUUUUVVVVVVV0......
...00TUUUUUUVVVVU0......
.....00UVTTUUUUV0.......
......0186100TTT0.......
......18641..000........
.....18641..............
....18641...............
....1641................''')

    ink(45,80,'''.......00000000000000000.
......0ZYYYYYYYYXXXXWWVV0
0000000ZYYYYYYYYXXXXWWVV0
0ZYYYXXXWWWWWWWVVVVVVVVU0
.0XWVUUUTTTTTTUTTTTTTTTT0
..0WWVUUUVVUUUUUUTTT0000.
...0VVUUUTUVUUUUTTT0.....
....000000WVUUUTTTT0.....
........0XWVUUTTTTUU0....
......00YWVUUTTTTTTUV00..
.....0YWWUUUUUUUUUUUUUV0.
....017TTTTTTTTTTTTTTT40.
....16454344343233223220.
....15454344343233223220.
....15454345343234223220.
....15454345343234223220.
....14343233232222222210.
....1VVVVVVVVUUUUTTTTTS0.
....1UUTTTTTTTTTTTTTTSS0.
....15454344343233223220.
....14343333332222222110.
....01111111111111111110.
......0000000000000000...''')
    ink(85,80,'''....0111110....
..01555555410..
.1576567656431.
.1544434544421.
177654444445431
178766665554431
143333322222221
1XWWVVVVVUUUTT1
1VVVVUUUUTTTTS1
165354443433221
165354443433221
165354443433221
165354443433221
165354443433221
164354443433221
154344443433221
1WWVVVVVVUUUTT1
1VVVVUUUUTTTTS1
.1443333333221.
..11111111111..''')

def lamps():
    layer('lanterns','09_buildings_front')
    ink(15,59,'''...11111...
..1687761..
..1443331..
.1nopppom1.
1nrssrqoom1
1nrtssrpon1
1nrsrrqpon1
1nrqqpponn1
.1nooonmm1.
..1555541..
..1443331..
...11711...
....171....
....161....
....141....
.....1.....''')
    ink(4,67,'''......11111......
......18761......
......15431......
.....1HGFEA1.....
...11HHGFEDA11...
..1hghhhggffed1..
.1hghhhgggfeedc1.
1hhggggfffeeedcc1
.1dddcbbbbbbbaa1.
..1111111111111..
...1onnonommm1...
...1pnopoqonm1...
...1pnopoqonm1...
...1pnopoqonm1...
...1onopoponm1...
...1onopoponm1...
...1onmpmoonm1...
...1nnmonmonm1...
....1nmonmom1....
....1nmonmom1....
.....1mnnmm1.....
.....1766541.....
.....1433321.....
.......131.......
.......141.......
......15431......
......16531......
.....1766541.....
....1QPPPNML1....
...1QPPNNNMML1...
...1NMMMLLLLK1...
...1LLKKKKKKJ1...
....111111111....''')
    ink(5,94,'''...wx...xw.......
.wxxyxwxyyxv.....
uwxxwvwxxwwv..ww.
uvwwwvwwwvvuuwwxv
.uvvvuvvvuuuvwvvu
..uuuuuuuuuuuuuu.''')

def shadow():
    layer('shadow','06_ground_shadow')
    # Discrete opacity bands under the foundations, steps, anvil and barrel.
    for j,(l,r) in enumerate([(24,91),(19,94),(13,97),(11,99),(10,100),(9,100),(8,100),(8,100),(9,100),(10,100),(15,100),(22,99),(23,94),(24,75),(25,69),(27,63)]):
        row='αβγ'+'δ'*(r-l-8)+'γγββα'
        if j>=10: row=row.translate(str.maketrans('δγβ','γβα'))
        if j>=13: row=row.translate(str.maketrans('γβ','βα'))
        ink(l,90+j,row)
    for j,(l,r) in enumerate([(58,94),(58,95),(58,96),(58,97),(58,98),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99),(58,99)]):
        ink(l,64+j,'β'*(r-l-1)+'α')

def build():
    roof_back()
    wall()
    stack()
    forge_light()
    trim()
    lamps()
    shadow()

def emit():
    placements=[]
    combined=Image.new('RGBA',(100,106))
    for name,(src,kind) in sorted(layers.items(),key=lambda item:item[1][1]):
        combined.alpha_composite(src)
        box=src.getbbox()
        file='workshop-'+name+'.png'
        src.crop(box).save(ROOT/file)
        placements.append(dict(file=file,layer=kind,x=X+box[0],y=Y+box[1]))
    (ROOT/'placement.json').write_text(json.dumps(placements,indent=2)+'\n',encoding='utf-8')
    combined.resize((400,424),Image.Resampling.NEAREST).save(ROOT/'proof-4x.png')

if __name__=='__main__':
    build()
    emit()
