"""H7 B, single hand-plotted side view. Coordinates refer to the native canvas."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw

out = Path(__file__).resolve().parents[1]
base = out.parent
sys.path.insert(0, str(base / 'source'))
from art import canvas, compose, colors, stamp, vest, weapon


def paint(dst, c, path, edge=None):
    pts = [tuple(map(int, p.split(','))) for p in path.split()]
    ImageDraw.Draw(dst).polygon(pts, fill=colors[c], outline=colors.get(edge))


# Leave the profile rounded, with a soft cheek instead of a projected nose.
face = canvas()
paint(face, 's', '112,80 152,72 163,81 166,90 166,105 167,107 167,110 165,114 162,117 158,119 153,121 136,121 128,118 119,112 112,104', 'k')
paint(face, 'p', '122,94 158,80 163,87 165,95 165,105 166,107 166,110 164,114 159,117 152,119 137,119 128,115 122,109')
paint(face, 'u', '132,99 151,88 158,88 163,92 164,104 165,107 165,111 161,115 154,118 139,118 132,115')
paint(face, 't', '129,92 157,77 164,92 161,94 155,90 151,95 143,99 139,100 139,111 136,115 129,109')
stamp(face, 145, 110, '''
.ttttpp
ttttttt
.ppppp
''')

# Crown silhouette and broad tiers of hair. Drawn from the exterior inward.
hair = canvas()
paint(hair, 'G', '''
97,83 99,79 102,75 106,71 102,69 99,66 98,64 106,62 116,61
112,56 105,52 105,51 111,50 118,50 128,52 135,55 140,51 142,50 143,50 145,53 148,58
154,61 159,65 165,63 167,62 167,67 165,72 169,77 171,82 174,85 174,87 171,87
173,94 173,102 172,105 170,104 166,98 161,94 156,87
151,92 146,95 139,98 139,104 137,111 135,113 132,110 127,103 123,104
118,111 113,114 114,109 109,111 104,112 105,107 108,103 101,105 96,105 100,100 103,94
97,96 94,95 98,90 100,85 101,83''', 'Q')
paint(hair,'D','''99,82 108,71 100,65 118,62 109,52 126,54 141,57 143,52 147,59
161,68 166,64 164,72 170,85 172,93 172,102 167,96 159,86 154,86 145,94 137,97 137,105 135,110
130,104 120,104 116,109 117,105 107,110 110,105 115,100 100,103 106,94 109,91 98,94 105,83''')
paint(hair,'S','''99,82 108,71 100,65 118,62 109,52 126,54 141,57 143,52 147,59
161,68 166,64 164,72 173,86 170,85 172,93 172,99 167,93 157,83 149,89 136,95 132,99 125,98
115,102 120,97 107,99 116,92 104,92 113,84''')
paint(hair,'W','''108,51 118,51 127,53 135,56 142,51 144,54 147,59 153,62 159,67 166,64 163,72 168,78 171,84 165,81
170,90 171,96 164,89 158,80 153,79 141,87 128,92 119,93 126,88 116,90 105,90 113,87 124,79 115,82 101,82
104,76 111,70 103,65 111,63 122,63 117,57''')
# Ear sits behind the side lock. Only the far end of the fringe curls forward.
stamp(hair, 117, 96, '''
....kkkkkk
..kkpppuuuk
.kpuuuuuuupk
.kuuuppppptk
kpuutssrrptk
kputrrsttptk
kpptrtpppptk
kppstpptttsk
.stpppppppsk
.kstppppptsk
..ksttttssk
...kmssrrk
.....kkkk
''')
paint(hair, 'G', '127,88 148,79 156,73 155,84 149,92 139,98 138,106 135,112 130,107 128,103')
paint(hair, 'S', '126,88 148,79 156,73 154,84 147,91 136,97 136,107 133,105 130,99')
paint(hair, 'W', '126,87 149,71 156,73 151,83 144,89 134,94 133,100 132,93')
paint(hair, 'D', '156,75 159,82 164,89 159,85 156,83 155,85')
paint(hair, 'S', '110,70 125,70 116,72 112,72')
stamp(hair,102,95,'Q')
stamp(hair,114,58,'Q')
stamp(hair,172,92,'Q')
stamp(hair, 121, 87, '''
..QQQQQ
.Q4555QQ
Q1455555Q
Q1234554Q
.QQ12342Q
...QQ11Q
.....QQ
''')
head = compose(face, hair)
expr = canvas()
stamp(expr, 150, 95, '''
iii
.iiii
...iiii
.....iiii

...ijjjj
..ijjjjjj
..ijjjWWj
..ijjjWWj
..ijjjjjj
..ijjjjjj
..ijjjjjj
..ijjjddj
...jdddd
....jjj
''')
stamp(expr, 158, 114, 'rrr')

# Soften the knees and toe caps; far knee and boot sit a value step below the near.
near, far = canvas(), canvas()
stamp(near, 112, 154, '''
.......kkkkkkkkk
.....kkttttttttsk
....ksspppppppptsk
...ksspppppppppptsk
...kstppppppuuuuptk
..ksstpppppuuuuuptk
..ksstpppppuuuuuptk
.kssstppppppppppptk
.kssstttpppppppptsk
.kssssstttttttttsk
.krsssssssssssssk
.krrrsssssssssrk
..kkkkkkkkkkkkk
''')
stamp(near, 110, 162, '''
.....Qlhhh
....QllllllhhhhgQ
....QhlllllllllhQ
....QhhhhhhhhhggQ
....QggggggggggQ
...HIIUUUTTTTUUH
...HIIUUTTTTTUUH
...HIIUUTTTTUUH
..HIIUUTTTTTUUH
..HIIUUTTTTUUUH
..HIIUUUUUUTTTUHHH
.HIIIUUUUUTTTTTTTTHH
.HIIIUUUUTTTTTTRRRTTH
.HIIIUUUUTTTTTTRRRTTH
.HIIIIUUUUUUUTTTTTTUH
.HHIIIIIIIIIIIIIIIIH
...HHHHIIIIIIIIIIIH
.......HHHHHHHHHHH
''')
stamp(far, 137, 153, '''
......kkkkkkkk
.....krrrsssssk
....krrsssttttsk
...krrsstttttttsk
...krrssttttttptsk
..krrrsstttpppptsk
..krrrsstttpppptsk
..krrrssttttttttsk
..krrrsssttttttsk
..krrrsssssstssk
..krrrrssssssrk
..krrrrrrrrrrk
...kkkkkkkkkk
''')
stamp(far, 136, 161, '''
....Qghh
....QhhhhhhgggQ
....QghhhhhhhgQ
....QggggggggfQ
....QffffffffQ
...HIIUUUUUUUH
...HIIUUUTTTUH
...HIIUUUTTTUH
..HIIIUUTTTUH
..HIIIUUTTTUH
..HIIIUUUUUUHHH
.HIIIIUUUUUUUUUHHH
.HIIIIUUUUUUUTTTTTH
.HIIIIUUUUUUTTTTRRTH
.HIIIIUUUUUUTTTTTTTH
.HIIIIIIIIIIIIIIIIH
..HIIIIIIIIIIIIIIH
...HHHHHHHHHHHHHH
''')
pants = canvas()
stamp(pants, 114, 140, '''
.......ZZZZZZZZZZZZZZZZZ
......Z7YYYYYYYYYYYYYXXZZZ
......Z7CCCCCCCCCCCCYXX034Z
......Z7CCCCCCCCCCCCYXX045Z
......Z7YYYYYYYYYYYYYXX034Z
.....ZZ77777777777777XX011Z
.....ZXXZZZZZZZZZZZZZZZ00ZZZZZ
....ZXYYCCCCCCCCCCYYYYXXXYYXXZ
....ZYYCCCBBBBBBCCYYYYXXXYYYYXZ
...ZYYCCCBBBBBBBCCYYYYXXXYYYYYXZ
...ZYCCCBBBBBBBCCYYYYXXXXYYCCYYXZ
..ZYYCCBBBBBBBCCYYYXXZZXXYCCCCYYXZ
..ZYCCBBBBBBBBCCYYXXZ.ZXXYCCCCCYYXZ
.ZBBCCBBBBBBBCCYYXXZ..ZXXYCCCCCBYYXZ
.ZVVVBBBBBBBBCCYXXZ...ZXYCCCBBBBBBYZ
ZCVVVVVVBBBBBCYYXZ....ZXCCBBBBBBCYXZ
ZYYCCVVVVVVVBBYXZ......ZBBBBCCCYYXZ
.ZZXYYYBBBBVVBYZ.......ZBCCCYYYXXZ
...ZZXXYYYYBBXZ.........ZYYYYXXZZ
......ZZXXXYYZ...........ZXXXZZ
........ZZZZZ.............ZZZ
''')
belt = canvas()
belt.paste(pants.crop((118,140,146,147)), (118,140))
lower = compose(far, near, pants)

# Keep the vest identity, let the elbow turn in front of it. Armor sits on wrist.
rear, front, handL, handR = canvas(), canvas(), canvas(), canvas()
paint(rear, 'r', '139,119 146,119 158,128 160,131 160,136 157,139 147,140 141,135', 'k')
paint(rear, 't', '142,120 146,120 156,128 159,132 159,135 156,137 150,137 145,131')
stamp(rear, 142, 131, '''
...QQQQQ
..Q24443Q
.Q244443Q
.Q234443Q
.Q233332Q
.Q122221Q
.Q111111Q
..QQQQQQ
''')
stamp(front, 121, 119, '''
.....kkkkkkk
....kpppppptk
...kppuuuuuptk
..kppuuuuuuuptk
.ktpuuuuuuuuptk
.ktpuuuuuuuuptkkk
ktppppppppttpppppkkk
ktpppppppstpppppppppk
ktppppppstppuuuuuuuupk
ktppppppstpuuuuuuuuupk
kstpppppstpppppppppptk
.kstppppsttpppppppptsk
..krsttttssttttttttsk
...krrsssssssssssssrrk
....kkkrrrrrrrrrrrkk
.......kkkkkkkkkkk
''')
stamp(front, 135, 125, '''
....QQQQQ
...Q55542QQQ
...Q55542154Q
..Q455542154Q
..Q455542154Q
.Q344443124Q
.Q333333123Q
.Q222222123Q
..Q1111112Q
...QQQQQ11Q
.......QQQ
''')
stamp(handL, 140, 130, '''
...kk
..kptk
.kpuuk
.kpuuk
.kpppk
.ktppk
.kssk
.ktptk
.kstsk
..krk
''')
stamp(handR, 145, 129, '''
..kkk
.kpppk
kpuuuuk
kpuuuuk
.kppppk
..kpppk
..ktppk
..ksstk
..ktptk
..kstsk
...kkk
''')
palm = compose(handL, handR)
upper = compose(rear, vest, front, palm)
result = compose(lower, upper, belt, head, expr, weapon, palm)
if __name__ == '__main__':
    bg = Image.new('RGB',result.size,'#33445C')
    bg.paste(result,mask=result)
    bg.crop((88,43,199,186)).resize((555,715),0).save(out/'study.png')
