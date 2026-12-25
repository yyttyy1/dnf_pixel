"""Lingtang Ring Street. Native pixel charts and named material ramps; no art input."""
from pathlib import Path
import json
from PIL import Image

HERE = Path(__file__).resolve().parent
LAYERS = {6:'06_ground_shadow', 7:'07_buildings_back', 8:'08_buildings_main',
          9:'09_buildings_front', 13:'13_lamps_and_lights'}
P = {}
def ramp(keys, colours):
    for key, c in zip(keys, colours.split(), strict=True):
        P[key] = (*bytes.fromhex(c),255)

# Copper, timber, sandstone, granite, glazed blue, vermilion, verdigris.
ramp('0123456789','241926 3b2232 532c30 6b3831 955037 b76b3f dd894c ffaf5c ffd782 fff0b4')
ramp('ABCDEFGHI','302139 503241 774749 986351 ba8360 d69e70 e6b783 f6d09b ffe5b2')
ramp('JKLMNOPQR','282036 412c42 594254 755966 997270 b38a77 d2ae8c f2cf9f ffe8b7')
ramp('STUVWXYZ','242039 393350 4d4861 66657a 8792a0 a5b6bb cbd8cd f7e7ba')
ramp('abcdefghij','1c1831 262344 2e345a 384777 445e90 557eb0 6f9ecd 90c2da a6d9de e0f5e3')
ramp('klmnopqrst','4e2030 7b2831 9f2b27 c73324 e74524 fa6427 ff851e ffae23 ffd83d fff07e')
ramp('uvwxyz','183b3c 295648 417644 7ba146 bbd252 e9f488')
P.update({k:(50,24,47,v) for k,v in zip('αβγδ',[54,81,108,143])})

def layer(name, z):
    global sheet
    sheet = Image.new('RGBA',(640,360))
    parts[name] = (z, sheet)

def ink(x, y, chart, shades='', flip=False):
    """Each glyph corresponds to one unfiltered art pixel. Dots reveal lower paint."""
    tr = str.maketrans(*shades.split()) if shades else {}
    for j,line in enumerate(chart.strip('\n').splitlines(), y):
        for i,k in enumerate((line[::-1] if flip else line).translate(tr), x):
            if k not in '. ':
                sheet.putpixel((i,j), P[k])

def contact(x, y, rows):
    # Occlusion is deepest under the feet; offset reaches to the southeast.
    for j,(left,width,k) in enumerate(rows,y):
        ink(x+left,j,'αβ'+k*width+'β'+('α'*(3 if j%3 else 4)))

def tower_base():
    layer('tower-shadow',6)
    contact(557,141,[(6,43,'β'),(2,50,'β'),(1,51,'γ'),(1,51,'γ'),(0,52,'γ'),(0,52,'δ'),
                     (0,51,'δ'),(0,50,'γ'),(2,47,'γ'),(3,45,'β'),(6,38,'β'),(11,28,'δ'),
                     (12,26,'γ'),(14,22,'β'),(17,18,'α')])
    layer('tower-belfry',7)
    # Bevelled interior: leave the centre open for the mutually exclusive bells.
    for row,rail in enumerate(['JJJJJJ','TUTSJJ','LMLTSJ','VMLKTS','VULKTS','UULKST',
                               'ULKJST','LLKJST','LLKJST','MLKJST','ULKJST','ULKJST',
                               'MLKJSK','VLKJTT','ULKJTK','MLKJTK','ULKJUK','MLKJTU',
                               'VUKJTT','VUKJTK','MLLJTK','LKJJTJ','KKJJJJ']):
        k = 'S' if row<9 else 'T' if row<18 else 'U'
        ink(562,64+row,rail+k*31+rail[::-1])
    ink(579,65,'''JJJJJJJJJ
176666541
.1345431.
..17861..
...141...''')
    # Receding structural cheeks; the clock and door come forward of these.
    for y in range(86,148):
        lip = (y-86)%5
        line = ['SUWWWVUUUT','SWYXXWVUVT','SWXXWVUUVT','SWWWXWUVVT','SVVVVVUTUT'][lip]
        course = line+'U'*23+line[::-1]
        if y == 147:  # Bottom corners hidden in the stepped outer foundation.
            course = '..'+course[2:-2]+'..'
        ink(562,y,course,'YWV XUV' if y<93 else '')
        if lip<4:
            for u in ([5,34] if (y-86)//5%2 else [8,37]):
                ink(562+u,y,'VY' if u<20 else 'TV')

def pillars():
    layer('tower-arcade',8)
    for x,shade in [(560,''),(597,'ZYXW YXWV')]:
        ink(x,65,'''TUUUUUUUUT
TVVVVVVVUT
JMLLLLLLKS
.JUVVVVUS.
.1GFE5431.
.1F655431.
.SUTTTTTS.
.SYXXWVUS.
.SZYXWVUS.
.SZYXWVUS.
.SYXXWVUS.
.SYXXWVUS.
.SZYXWVUS.
.SYXXWVUS.
.SYWWVVUS.
SUTTTTTTTS
SYZYYXXWVS
SVVVVVUUUS
JSTTTTTTSJ''',shade)
        ink(x,91,'''STTVVVVUUS
SUXWWWVUUS
SWYXXWVUTS
SVWWVVUUUS
STTTUTTTTS
SWXWVVUUTS
SXYXXWVUUS
SWXXXWVUTS
SWXXWVVUTS
SVVVVVUTTS
SWVWWVVUTS
SWXXWWVUTS
SWYYXWVUTS
SWXXWWVUTS
SVVWVVUUTS
SWXXWVUUUS
SZYXXWVUUS
SYXXXWVUUS
SXXWWVVUTS
SVVVVUUTTS
SWXXWVVUTS
SYXWWWVUUS
SZXWWVVUTS
SYXXXWVUTS
SWWVVVVUUS
SUUUUUTTTS
SYXWWVVUUS
SYXXWWVUTS
SZXWWVVUTS
SYXXXWVUUS
SWXWWWVVUS
SVVVVVVUUS
SYXXWWVVUS
SZXWWVVUUS
SYXWWVUUTS
SWXXWVVUTS
SVVVVUUUTS
SYXWWWVUTS
SZYXXWVUUS
SYYXXXVUUS
SWXXWWVUUS
SWWWVVVUUS
SVVVVVUUTS
SWYXXWVUUS
SZYXXWVUUS
SWXXWWVUUS
SVVVVVVUUS
STUUUUTTTS''',shade)
        ink(x-2,137,'''..STTTTTTTTS..
.SXXYYXXWWVUS.
SYYZZYXYXWWWVS
SWWWWWWVXVVVUS
STVVVVVUUVUUTS
SWXXWWUUXWVUUS
SWXXWWVUXWVUUS
SVVVVVUVVVUUTS
STTTTUUTTUUTTS
SWXXXXWWWWVVUS
SVVVVVVVUUUUTS
SUUUUTUTTTTTTS
.SSSSSSSSSSSS.''',shade)
    ink(557,83,'''..SSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSS..
.SYYYZZYYXXYYXXWWWWVWXXYYXXWVWXXXXXXVWXXWVWXXXXWWVVS.
SZZZZZYYYXWYYXXXXXXWXXXXXYYWXXXXWXXXWVXVWWWWWVWWWWVWVS
SXYYXXWWVVWWWWWWVVVWVVVVVVVVVWWVVVVVUVVWVVVVVUVVVVUUS
STUUUUTTTUTTTTTTTTTTUTTTTTTTTTTTTTTTTTTTTTTTTTUUUTTTS
.1445665555555444455555555544444455544444444444444321.
..1334444333333333344444333333333333333333333333321..
...JSTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTSJ...''')

def spire():
    layer('tower-spire',8)
    # Broadening courses bend out at the copper corner shoes. Left and right
    # halves share the copper peak and meet at a single, raised eave rib.
    roof = '''.............................aaa
............................ahgf
...........................ahihf
..........................ahgfgf
.........................ahgfdef
........................ahgdefhf
.......................ahgecddec
......................ahgfcfeegf
.....................ahggdeffedf
...................aahggcdefdeef
..................ahifeccefcedgf
................aahgffceddeddddc
..............aahgffecdggecgeegf
...........aaahigfedcefffdffedgf
..11...aaaahhgggffcdfgffedefeegf
.178111higffecddeccdeddeccdededc
.19566ghgeccdfgfeceggffedghgfehg
1766789gffdeggffdeghgffegghgfehg
1567777hhhhiiiiiiiiiiijjiihhiiii
.1345667766666666666666666666666
..11345eeeddddddeeeedddddddddeee
....121bcbccbccbccbccbccbccbccbc
.....113456655445566555445665555
.......1112344443333344433334433
..........1111111111111111111111'''
    ink(552,41,roof)
    ink(583,41,roof,'jihgfed9876 hgfeedc8765',True)
    ink(581,42,'''ahige
.hgfe
.ihfe
.hgfd
.iged
.efed
.hgfe
.ihfe
.hgfe
.eged
.hfec
.ihfe
.hgfd
.hgfe
.fgfd
.gedc
.ihfe
.ihfe''')
    # Fleuret finial and the small east-blown pennant fit entirely below HUD.
    ink(579,34,'''...11.11111.......
..1811onmmm1111...
..1617pqopommll11.
..1418pootqponn11.
..141nnoonml111...
..1711111111......
..1881............
.179861...........
.169751...........
..1541............
.117711...........
17988751..........
.144441...........
..1111............''')
    for x in (561,567,573,579,585,591,597,603):
        ink(x,61,'ebebb\nahgda\nafeca\n.aaa.', 'hgfe efed' if x>583 else '')

def door():
    layer('tower-arch',8)
    # Radiating voussoirs, recessed lattice doors, bronze staples.
    half = '''.........SSSSSS
.......SSWXXWVV
.....SSYXWVVUXY
....SYZXWVWUXXX
...SYZYXXUTTUTT
..SYXXWVTUSSSSS
..SXWWVTSSJ1111
.SYVVUTSJ134543
.SYXWTJ02466543
SWXXUS024534532
SWXWT0144212432
SWWVUJ143111432
STTTTS154131532
SYXWTS154171532
SWXVTS155131532
SWXVTS154121532
SWVVTS134111432
SUXVUS114444441
SYYWTS156655553
SYXXTS144333321
SWVVUS133213321
STUUTS155413531
SXYXUS154413431
SWXXUS155413531
SWVVUS154413431
SVVUTS144312321
STTTTS133212321
SVVVUS111111111'''
    ink(569,117,half)
    ink(583,117,half,'ZYXW6543 YXWV5432',True)
    ink(582,124,'101\n201\n201\n201\n201\n301\n301\n201\n201\n201\n201\n101\n301\n201\n301\n201\n201\n201\n201\n101')
    ink(579,137,'''111...111
1861.1751
1341.1341
.11...11.''')
    layer('tower-steps',9)
    ink(567,144,'''...SSSSSSSSSSSSSSSSSSSSSSSSSSS...
..SZZZZYYYYXYXXVYYYYXYXXXWWWWVS..
..SWXXWWWWWVVVVUVVVVUVVUUUUUUTS..
..STUUUTUUUUUTTTTTTTTTTTTTTTTTS..
.SYYYZZZYYYYYXYXWYXYYYYXXVWWWWVS.
.SWWWWVXVWWWWWWWVWVVVVVVUUUUUUTS.
.STUUUUUUTTTTTTTTTTTTTTTTTTTTTTS.
SXXYYYZZZZYYXYYYYVYYYYXXWWVWWWWVS
SWXWWWWWVWWWWWVVVUVVVVVVUVVVVUUUS
SUUUUUUUUTTUTUUUUTUUUTUTTTTTTTTTS
.SSSSSSSSSSSSSSSSSSSSSSSSSSSSSSS.''')

def dial():
    layer('tower-dial',9)
    # Four hand stepped profiles. Front of the metal casting reflects the
    # stone court beneath the ring. A state can paint the hands on bare enamel.
    arc = '''..............11111
...........11188879
.........1189966667
........17886543335
.......178654311111
......1885411ccddcd
.....18841aceffggaa
....17841acfddcca89
...17841afdcaa67666
..17851aec1875DDDDD
..18641fc175DFFGGGG
.18841ed165EGGGHHHH
.18631fc86EGGHHHHHH
.1963cga75FGHHHHHHH
18641fc76FGHHHHHHHH
18631fc65FGHHHHHHHH
18531ca6DGGHHHHHHHH
18531c86DGGHHHHHHHH
19741b98DGGHHHHHHHH'''
    lower = '\n'.join(arc.splitlines()[::-1])
    ink(565,85,arc)
    ink(583,85,arc,'9876gfe 8765fed',True)
    ink(565,103,lower,'9876gfe 8765fed')
    ink(583,103,lower,'9876gfe 7654edc',True)
    # Balance highlights on the four cardinal pins; individual hour markers
    # follow the enamel curve. The hands are deliberately not painted here.
    for x,y in [(583,87),(567,103),(599,103),(583,119)]:
        ink(x-2,y-2,'.111.\n17861\n18961\n15641\n.111.')
    for x,y,g in [(582,94,'CFC\nCFC'),(582,111,'CFC\nCFC'),(574,102,'CC\nFF\nCC'),(591,102,'CC\nFF\nCC'),
                  (578,95,'D.\n.D'),(575,98,'D.\n.D'),(587,95,'.D\nD.'),(590,98,'.D\nD.'),
                  (578,110,'.D\nD.'),(575,107,'.D\nD.'),(587,110,'D.\n.D'),(590,107,'D.\n.D')]:
        ink(x,y,g)

GATE_CAP = '''..............11111aaaaa
.............178861hhihh
.............16541ggffgf
............ahigfddddded
..........aahgefgceggfef
........aahgffeffcdfffef
..11.aahhgffecdeeccdedde
.1781igfffdecgfffdghggfg
1766789ihgfdefggedghggfh
156778hhihhiijhhhiihhihi
.13566666666776666666666
..1134cgecegfgcggfcegffc
....11afdaafdaafdaafdaaf
......144556545654445444
.......11133333333333333
..........11111111111111'''

GATE_PIER = '''..STTTTTTTTTTTTTTT
..SWWWVUVVVVVVVVVV
..SWXXWVUVVVVVVVVV
..SUUUUTUTTTTTTTTT
..SWXXWVUTVWVTTTTT
..SYXYWVUUVXWUTUUU
..SXXWWVUUVXWUTUUV
..SWVWVVUTVWWUTUUV
..STUUTTUTUUVUTUUV
..SWWWWVUTVVVUTUUV
..SWXXWVUTVXWUTUUV
..SYXYWVUTVWWUTUUV
..SWXXVVUTVVVUTUUU
..STUUTTUTTTTTTTTT
..SXXWVUVVVUUVVUVU
.SYXYYYYXYXYXXXWXX
.SVVWWVVVVVWWWVVVV
.STUTTTTTTTTTTTTTT
.SWWWWXUVXWWVVVVUV
.SXXYWXVUWWVWWWWVV
.SWWVWWUUVWWVVVVUV
STTTTTTTTTTTTTTTTT
SYXYYXYZXWXXXXXXWW
SWWVWWVVWWUUVVVVUV
SUUUUUTUTTTTTTTTTT
.SSSSSSSSSSSSSSSSS'''

def gate_wing(west):
    name = 'west' if west else 'east'
    x = 262 if west else 374
    outer = -1 if west else 1
    layer(f'{name}-shadow',6)
    contact(x-20,301,[(3,32,'β'),(2,33,'γ'),(1,33,'γ'),(0,35,'δ'),(0,35,'δ'),(0,34,'δ'),(1,33,'γ')])
    layer(f'{name}-pier',7)
    ink(x-17,282,GATE_PIER)
    ink(x,282,GATE_PIER,'ZYXW YXWV',True)
    ink(x-5,286,'''..1111111..
.165555541.
.152111241.
.141bbb131.
.141cec131.
.141ghf131.
.141ege131.
.141cec131.
.141bbb131.
.131aaa121.
..1311121..
...13521...
....111....''')
    ink(x-6,300,'''..TUUUUUUUT..
.TUVVWVWVVUT.
.TVWYXYXWVUT.
.TUUWVUVVUUT.''', 'YVW XUV' if west else '')
    if west:
        ink(x+8,299,'VU.XVVU\nUU.UUUT')
    else:
        ink(x-13,301,'X.VWWXU\nW.VXWU')
    layer(f'{name}-eaves',8)
    ink(x-23,272,GATE_CAP, 'ih hg' if not west else '')
    ink(x,272,GATE_CAP,'jihgfed9876 hgfeedc8765',True)
    ink(x-3,280,'''..111..
.18761.
1766651
1689851
1567641
.15431.
..121..
...1...''')
    if west:
        ink(x-13,277,'gfdfd\nffcdf\nccdec\ngggfe')
    else:
        ink(x-10,276,'dfgecfd\ndffedfe\nbcdecce\nffdeggf')
    layer(f'{name}-pennant',9)
    # Short flagstaff fixed directly onto the outer face of each pylon.
    ink(x-19 if west else x+5,285,'''..11111111111..
.1786556556651.
.1343223223321.
..16kpoooonmk..
..15kommnonlk..
..14kom87nmlk..
..14kn8777mlk..
..14kn8op7nlk..
..14kno77omlk..
..14knm7nmlkk..
..15knmnnmlk...
..14kmo77mlk...
..14kml67lk....
..13kl.4lk.....
..14k..12......
..13...........
.1451..........
.1321..........''','876po 765on' if not west else '',not west)
    if not west:
        ink(x+8,295,'llmnoo\n.kl66n\n..l67m\n..l4lk\n...klk')
    layer(f'{name}-unlit',13)
    ink(x-9*outer-5,286,'''....131....
....161....
...aaba....
..acghdc...
.adghhfeca.
acdefeedcca
.133444331.
.1CDEEDCB1.
.1CEEFDCC1.
.1CEEFDCC1.
.1CDEEDCB1.
.1BCDDCCB1.
..1233321..
...14531...
....161....
....131....''', 'FDC EDC' if not west else '')

def wall():
    layer('wall-shadow',6)
    contact(529,258,[(4,53,'γ'),(3,56,'γ'),(2,58,'δ'),(1,59,'δ'),(1,58,'γ'),(1,54,'β'),(5,49,'β'),(15,35,'α')])
    layer('wall-recess',7)
    ink(532,240,'''......SSSSSSSSSSSSSSSSSS....................................
...SSSUUUUUUUUUUUUUUUUUUSS.....................SSSSSSS......
..SUTUUUUUUUUUUUUUUUUUUTTSSS.............SSSSSSUTUUUUTS.....
.SUTTTTTTTTTTTUUUUUUUUUTTTTSS..........SSUUUUTTTTTTTTTSSS...
.STTTTTTTTTTTTTTTTTTTTTTTTTTSSSSS..SSSSTTTTTTTTTTTTTTTTTS...
.SUTTUTTTTTTTTTTTTTTTTTTTTTTTJJJJSSJTTTTTTTTTTTTTTTTTTTTS...
SUTTTTTTTTTTTTTTTTTTTTTTTTTTJJKKJJJTTTTTTTTTTTTTTTTTTTTTSS..
STTUTTTTTTTTTTTTTTTTTTTTTTTJJJLKKJJTTTTTTTTTTTTTTTTTTTTTTS..
STUTTTTTTTTTTTTTTTTTTTTTJJJJJLKJJTTTTTTTTTTTTTTTTTTTTTTTTS..
STTTTTTTTTTTTTTTTTTTTJJJJJLLKKJJTTTTTTTTTTTTTTTTTTTTTTTTSS..''')
    for y in range(250,262):
        ink(532,y,'S'*58)
    layer('wall-blocks',8)
    full = '''..TTTTTTTTTTTTT.
.TVXXXXYXXWWWVUT
SXYYYYYYYXXXWWVU
SWXXWWWWWWWVVVUT
SVWWWVVVWWVUVVUT
TUVVVVVUUUVUUTTS
.TTTTTTTTTTTSSS.'''
    low = '''.STTTTTTTTTT.
SWWXXWXXWVVUT
SWXXXWWWVVVUT
SVWWWWVVVVUTS
TUUUVVUUUTTTS
.TTTTTTTTSSS.'''
    half = '''.TTTTTTTT.
SWWWWVVVUS
SWXXWWVVUS
SVWWVVVUUT
.TUUUTUTTS
..SSSSSSS.'''
    ink(533,256,full,'YXWV XWVU')
    ink(548,256,low)
    ink(560,256,full,'YXWV XWVU')
    ink(575,256,full,'YXWV WWVU')
    ink(531,251,half)
    ink(540,251,low,'WV VW')
    ink(552,251,full)
    ink(567,251,half,'XW WV')
    ink(576,250,full)
    ink(533,245,full)
    ink(548,245,low)
    ink(562,246,full)
    ink(577,245,low,'WV VV')
    ink(532,239,'''.......SSSSSSSSSSSSSSSSSS....
......SXXXYYYXXXXXWYXXXXWS...
....SSYZZZZYYXYYYYXYYYYYXVTS.
...SYZYZZYYXYYXYYYXYYYYXWWVTS
..SXYYYYXXVWWWXWXXVXXXWWVUVTS
..SWWWWWWVVVVVVVVVUVVVVVVUUTS
..STTTTTTTTTTTTTTTTTTTTTTTTS.
...STUUTUTTTTTTTTTTTTTTTTTS..''')
    ink(566,240,'''...........SSSSSSSSS.......
..........SXXYYYYXYWS......
.....SSSSSXYYZYYXXXXWS.....
....SWXXXVXXYYYYXXYYYXSS...
..SSXYYYYUWWXXWVVWWWWWXVTS.
.SXYWXXXWTTTTUTTTTUUUVVUTS.
SYXYYXXWVUVUUTTTTTTTTTTTTS.
SVVWWVVUUTTTT..........SS..
.TTTTTTTTT.................''')
    layer('wall-fissure',9)
    # Collapsed coping and a diagonal split with a sunlit broken edge.
    ink(554,241,'''...XVTS..............
....XWTS.............
...WVVUSS............
...TTWWVTSJSS....ST..
....UXYXSJJSKJSSTX...
....UVWSJJJLLJSWWV...
.....VTJJJLJJSYXU....
....VTJJLJJJSYZWW....
..VVTJJJJJSYXXWV.....
..TSJJJLJJSYXWV......
.TSJJJKKLJJSXWU......
..VUXYVSJKJJSXWV.....
....VUVSJKJJJSYXWVU..
.....UTSJLKJJJJSXWV..
.....UVSJJLKJJSXYV...
.....VSJJSJJJSXYZ....
....VSJSWVSJJSYX.....
...USTXYVSJJSXWW.....
...VTUSJSJJSXYWV.....
......UJSJSXYWW......
.......SJSXWVU.......
......SJSTUU.........
......ST.............''')
    for x,y in [(548,243),(555,248),(568,248)]:
        ink(x-1,y-1,'141\n175\n131')
    ink(529,245,'''......uvvwwvu..
....uwxyyyxywu.
...uxywwxwwvu..
..uxwvvuuvwvu..
.uwxvvu...uxwu.
.uvwv.u....uvw.
..uwxu......u..
...uvwu........
...uuvxu.......
...vwuu........
..uwvu.........
..uuvwu........
..uwxxvu.......
.uvvwwuu.......
..uuuu.........''')
    ink(582,248,'''.......uvwu..
.....uuxyywu.
......uwxwu..
.......uuvwu.
........uu...
......uwxuwu.
.......uvuvu.
........uvvu.
......uuwu...
.....uxyxuuu.
....uxwxvwxwu
....uuvuvwvu.
......uuuvu..''')
    ink(559,259,'''.........SSS......
...SSS..SWXXSS....
..SYXXSSWXYYWVS...
.SWWWVTUWWWWVVS...
.SVVUTTSTTTUTTS...
..SSSS...SSSSS....''')
    ink(540,259,'''....SSSSS......
...SXXXXWS.....
..SYYYYXXVSSS..
..SWXXWWVSWWVS.
..SVVVVUTTTTTS.
...SSSSS..SS...''')

def draw():
    global parts
    parts = {}
    tower_base(); pillars(); spire(); door(); dial()
    for west in (True,False):
        gate_wing(west)
    wall()
    return sorted(parts.items(), key=lambda p:p[1][0])

def export():
    data = []
    for name,(z,picture) in draw():
        box = picture.getbbox()
        file = f'{name}.png'
        picture.crop(box).save(HERE/file)
        data.append(dict(file=file,layer=LAYERS[z],x=box[0],y=box[1]))
    (HERE/'placement.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    export()
