"""Editable, hand-plotted marker atlas; all three share a 24 x 24 foot anchor."""
from pathlib import Path
from PIL import Image

sign = '''
..........####
..........#yg#
..........#og#
...######.#og#
...#yggg####g#########
..#yyyyyyyygggggggggg#
.#ggoooowwoooooooogg#
#goooggwwoooogggooob#
#oygggwwwwwwwwggooggo#
.#ggggwwwwwwwwgoooogb#
..#bgggwwooooooooobb#
...#bbbbwwoobbbbbbbb#
...##################
..........#bb#
..........#og#
.........#rrr#
.......#RrrRr#
......#rr#ogb#
.........#ogb#
........##ogb##
......#ggboobbb##
...ss#bbb#######ss
.....ssssssssssssss
'''

lamp = '''
...........##
..........#yg#
...........##
.........##gg##
.......##gyoooB##
.....##gyooobbbbb##
....#yygggggooooobb#
....#bbbbbbbbbbbbbb#
......#g#ddDDDD#b#
......#g#ldD#DD#b#
......#g#dD##DD#b#
......#g#ddD###Db#
......#o#ddD#DD#b#
......#o#DD#DDD#b#
.....#gggggooooobb#
.....##bbbbbbbbbb##
........#oobbb#
.........#ogb#
.........#ogb#
.......##ggbb##
......#yygggoob##
.....#bbbbbbbbbbb#ss
.....sssssssssssssss
'''

stone = '''
........#######
.......#wwwwwww##
......#wwwppppppv#
.....#wwppppppppv#
.....#wpppRRppppv#
.....#wppRrrRpppv#
.....#wpRrppRRppv#
.....#wppRrrRppvv#
.....#wpppRRpppvv#
.....#wppppppppvv#
.....#wpppvppppvv#
....#wwpppppppvvv#
....#wpvppppppvvv#
....#pppppppvvvvv#
....#ppppppvvvvvv#
....#ppppvvvvvvDD#
...##vvv###vvDDDD##
..#wwp##wwp##DD#ppv#
.#ppvvv#pppvv#D#pvvv#
.#vvvv#vvvvvvv#DvDDD#
..##################ss
...ssssssssssssssssssss
'''

palette = dict(y='ffd37e',g='d99048',o='a6592e',b='643438',B='74383c',w='fff8d9',
               p='e5e0cc',v='afaeb0',R='ff9958',r='bc3831',l='87aab1',d='5d7480',D='42425b')
palette['#'] = '33283b'
atlas = Image.new('RGBA',(72,24))
for i, item in enumerate((sign,lamp,stone)):
    rows = item.strip().splitlines()
    for y, row in enumerate(rows, 23-len(rows)):
        assert len(row) <= 24
        for x, c in enumerate(row):
            if c == '.':
                continue
            rgba = (60,30,32,82) if c == 's' else (*bytes.fromhex(palette[c]),255)
            atlas.putpixel((24*i+x,y),rgba)
output = Path(__file__).resolve().parents[1] / 'Resources/P4/j01/markers.png'
atlas.resize((144,48),Image.Resampling.NEAREST).save(output)
