"""Lingtang Ring Street: native pixel source for the western copper-rope bridge.
The artwork has no bitmap inputs. All ink coordinates are in Tiled space.
"""
from pathlib import Path
import json
from PIL import Image

HERE = Path(__file__).resolve().parent
SIZE = 640, 360
P = {}


def colors(keys, codes):
    P.update(zip(keys, [tuple(bytes.fromhex(c)) + (255,) for c in codes.split()], strict=True))


colors('0123456789', '321d32 492635 623039 814031 a85232 c96b38 de8649 f3a85c f9c680 ffe29c')
colors('ABCDEFGHIJ', '392032 532436 753532 963e28 b95629 dc722c f49235 fdb74a ffda76 fff0b3')
colors('kmnopqr', '232137 34304b 514863 786678 92898b b4b2aa cdd8c9')
colors('uvwxy', '511e32 831f33 b72b30 e34727 ff8633')
P.update({'s': (45, 26, 53, 57), 't': (45, 26, 53, 95), 'h': (39, 24, 51, 145),
          'a': (26, 43, 62, 100), 'b': (23, 43, 62, 142)})


def ink(im, x, y, rows, palette='0123456789'):
    trans = str.maketrans('0123456789', palette)
    for j, row in enumerate(rows.split(), y):
        for i, code in enumerate(row.translate(trans), x):
            if code != '.':
                im.putpixel((i, j), P[code])


# Each board is read from its upper chamfer to the damp underside. The long
# grooves fork around a knot, disappearing where the centre has worn smooth.
# Individual rows: left threshold, sawn, long knot, split, sapwood, heartwood.
BOARDS = '''
0111110 011110 0111110 1111110 0111110 111110
1787671 187761 1777671 1778761 1786771 177761
1676552 165551 1666552 1656552 1676552 166552
1565452 165652 1655552 1656552 1665452 165552
1555451 165652 1555552 1655551 1655552 165552
1556551 166552 1554452 1555552 1655552 156552
1656552 165552 1545652 1555452 1655552 166542
1656552 155552 1546652 1655452 1656552 165542
1645552 155452 1545542 1655452 1556551 165552
1545552 155452 1654442 1655552 1556551 165552
1545551 165552 1655542 1645552 1555552 165552
1546551 165552 1655552 1645552 1655542 155552
1556552 165552 1556552 1645652 1655452 155652
1655552 165552 1556552 1655652 1654652 155642
1655552 155552 1556552 1655651 1654652 165542
1655452 155552 1555552 1655651 1665452 165452
1645452 155452 1654552 1554552 1665552 165552
1545442 154452 1654452 1554452 1565452 154552
1434441 144441 1444441 1443441 1454441 144441
1332321 132231 1323231 1332321 1332331 132331
1221210 121210 1222120 1212220 1222120 122210
0000000 000000 0000000 0000000 0000000 000000
'''
BOARDS = list(zip(*(r.split() for r in BOARDS.strip().splitlines()), strict=True))


def boards(im, x, layout):
    for idx, ramp in layout:
        rows = BOARDS[idx]
        # One-pixel seams with warm reflected light along the turned edge.
        rows = list(rows)
        for i in range(2,18):
            rows[i] = rows[i][:-1] + ('3' if rows[i][-1]=='1' else '4')
        ink(im, x, 239, ' '.join(rows), ramp)
        x += len(rows[0])
    return x


OLD = '0123456789'
HONEY = '0123566789'
FRESH = '0123567789'


def platforms(im):
    assert boards(im, 27, [(0,OLD), (2,HONEY), (3,OLD), (4,OLD)]) == 55
    assert boards(im, 93, [(1,OLD), (4,OLD), (5,HONEY), (1,OLD)]) == 118
    # Shadow side of the western cap, iron shoe of the eastern sill.
    ink(im, 26, 240, '0 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 0')
    ink(im, 116, 239, '''1k 7k 6k 6k 5k 4k 4k 5k 5k 5k 6k 6k 5k 5k 4k 4k 5k 5k 3k 2k 1k''')
    ink(im, 101, 246, '...4 ..44 .45. .45. .55.')
    ink(im, 106, 251, '..46 ..44 ...4')
    ink(im, 38, 253, '5. 45 45 45')
    for x,y,marks in ((28,241,'87 7. 7.'),(35,242,'77 7. 7. 6.'),(42,245,'7 7 6'),
                      (49,242,'7. 76 7. 7. 6.'),(94,242,'77 7. 7.'),(100,244,'7 7 7'),
                      (107,241,'86 76 7. 7. 7.'),(113,246,'7 7 7 6')):
        ink(im,x,y,marks)
    # Flush nail pairs are offset where planks have split.
    for x,y in ((36,241),(43,242),(102,241),(108,241),(36,254),(45,253),(103,254),(109,254)):
        ink(im, x, y, 'qo m2')


def splinters(im):
    # Pale end grain where the beams have sheared; nothing intrudes into
    # x60–87 on the broken span. All temporary parts fit under the new wood.
    ink(im, 55, 237, '''
        110.. 6DCA. 3EHF1 117D0 1621. 1540. 142.. 131.. 13...
        17210 16571 15420 141.. 17... 1681. 15470 1521. 141..
        131.. 1441. 14380 11761 1221. 00...
    ''')
    ink(im, 88, 237, '''
        ..011 .ADE5 0FGC2 .CA11 ..184 ..165 ...85 ...64 ...72
        ....2 ...74 .1865 ..164 ...75 ..154 .1875 19565 14645
        .0234 ..174 ..145 .1373 ..122 ...00
    ''')


def back(im):
    # Deep curve of the intact mooring line, with a raised hawser behind.
    ink(im, 30, 231, '''
        AA..................AA
        EHAAB............AABHD
        BDEHGAAB......AABHFEBA
        ..ABDEFGHFGHGGFEDBAA..
        .....AABCDCDCCBAA.....
        .......AAAAAAA........
    ''')
    ink(im, 27, 237, '''
        0111111111111111111111111111
        1587676655677656577766567672
    ''')
    ink(im, 93, 237, '''
        1111111111111111111111110
        5776667776556576765667671
    ''')
    ink(im, 26, 228, '''
        ..11111.. .1877761. 176545641 165676531 145444421
        267543321 264544321 164534321 AFGHGFFDA ADEFFEDCA 145443221 134432211
    ''')
    ink(im, 47, 227, '''
        ...1111.. .1187871. 176645761 165776521 145544421 166543321
        kqrqppook kponnnmmk 164554321 AHFHGFFDA AEGDFEDCA 144432221 132322111
    ''')
    ink(im, 45, 231, '''
        ...uuv.. ..uxyxvu ..vwxvuu .vxvwwu. uxwuvxu. vwu.vwu. uu..uu..
    ''')
    ink(im, 27, 229, '.9888. 88..6. 7.....')
    ink(im, 49, 228, '9988 8..7')
    ink(im, 35, 233, 'IH. ..H.GH')


def front(im):
    ink(im, 26, 257, '''
        .111111.. 18777861. 165455431 156765421 144433321 kqpnnnmmk
        konmmmmm kmmmkkk..
    ''')
    ink(im, 47, 257, '''
        ..11111.. .1788871. 175556651 165775431 144443321 AHFFGEDCA
        ACDEEDCBA .1322221. ..11111..
    ''')
    # Diagonal keeper under the worn outer plank.
    ink(im, 36, 261, 'kppnok..kkmnnk. .kmmk..kmmmk.. ...kkkkkkk....')
    ink(im, 28, 258, '9987 7..5')
    ink(im, 49, 258, '9988 8..6')
    # East-side saddles are set into the timber, without upright poles.
    ink(im, 93, 235, '''
        .kkkkk.. krqppokk pAIHGGAo nFFACFDm kCDEDCCk
    ''')
    ink(im, 93, 257, '''
        kkppponk pAHHHGAo pGGCCHFm nEFABHDm mDFGECB kBACCBkk
    ''')
    ink(im, 111, 236, '.kkkkk. krpqpok pGFGEDm kmmmnmk')
    ink(im, 111, 257, 'kqpppok pFGFEEm nDCDDDm mmnonmk .kkkkk.')


def repaired(im):
    # Copper cord is let into both long edges of the renewed planking.
    assert boards(im, 55, [(1,FRESH),(3,HONEY),(5,FRESH),(2,FRESH),(1,HONEY),(5,FRESH)]) == 93
    ink(im, 55, 237, '''
        BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB
        FGHFEFGHFFGHFFGHHFGHFFGHFFGHFFGHEFFGHF
        DDCEDDDEDCEDDDEDDDEDCEDDDCEDDDEDDCEDDB
    ''')
    ink(im, 55, 258, '''
        FGHEFFDGHFFDGHFFDGHFFDGHFEFGHEFFGHFFDE
        DDEDDDEDCDDDEDCDDDEDCDDEDDDEDDDEDDDCDB
    ''')
    for x,y in ((58,241),(64,242),(70,241),(77,241),(84,242),(89,241),
                (57,254),(64,253),(70,254),(76,254),(84,254),(90,253)):
        ink(im, x, y, 'qo m2')
    # Short iron flats cover scarf joints on both ends.
    for x in (55, 89):
        ink(im, x, 237, 'kmkk pHGm nEDm mkp.')
        ink(im, x, 257, 'kpon pGFm nDEm mkkk')
    ink(im, 72, 257, 'kppppok nFFFDFm mCCEDCm kmmmnmk')
    ink(im, 67, 247, '...5. ..5.. ..5.. .5...')
    ink(im, 84, 244, '.56 55. 56.')
    ink(im, 56, 244, '7 8 8 7')
    ink(im, 62, 240, '988 8.. 8.. 7..')
    ink(im, 69, 243, '8. 8. 87 7.')
    ink(im, 75, 242, '8 8 8 7 7')
    ink(im, 82, 246, '8 8 7')
    ink(im, 88, 242, '8 8 8 7 7')
    ink(im, 55, 261, '''
        bbbaaaabbbbbabbbbbbbbbbbbbbaaaaaabbbbb
        aaaaabbbbaaaaabbbbbaaaaabbbbaaaaaaaaba
        ....aaa.....aaaaa..a...aaa..........aa
    ''')


def shadows(im):
    ink(im, 27, 261, '''
        ..ttttthhhbbbaabbbbbbbbbbbbbbaaaa
        .stttthhhbbbaabbbbaaaaaabbbbaaa..
        .sthhhhhhaaa...aaaa..aaaaabbb....
        .sthhhhhta.............abbbaa....
        ..stttts..............abbbbbaa...
        .......................aaaaa.....
    ''')
    ink(im, 88, 261, '''
        .ttthhhhhhhhhhhhhhhhhhhhhhhhhttss
        ...sthhhhttthtttttthhhhtttttsss..
        ....sttthttss......ssttthtts.....
        .....ssstss..........ssssss......
    ''')
    ink(im, 118, 238, '''
        s. ss ts tts tts tts tts ts ts ss ss ss ts tss tts tts tts tts ts ts ts tss ss
    ''')


def parts():
    for name, layer, draw in [
        ('bridge-shadow','06_ground_shadow',shadows),
        ('bridge-bollards','07_buildings_back',back),
        ('bridge-decks','08_buildings_main',platforms),
        ('bridge-break','08_buildings_main',splinters),
        ('bridge-fittings','09_buildings_front',front),
        ('town_bridge_open','15_state_bridge_open',repaired),
    ]:
        im = Image.new('RGBA', SIZE)
        draw(im)
        yield name + '.png', layer, im


def save():
    rows = []
    for filename, layer, im in parts():
        crop = im.getbbox() if not layer.startswith('15_') else (0, 0, *SIZE)
        im.crop(crop).save(HERE / filename)
        rows.append({'file':filename, 'layer':layer, 'x':crop[0], 'y':crop[1]})
    (HERE / 'placement.json').write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    save()
