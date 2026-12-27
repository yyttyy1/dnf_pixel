"""锦鲤游街 • editable pixel masters and glazes."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
PAINT = dict(K='392339', B='6A2C36', R='B83A36', r='E85B37', o='FF933C',
             G='D68B3B', g='FFD068', W='FFFFCE', y='FFE59B', T='103852',
             t='146067', j='15918A', m='45C1AC', w='A7F5CA', h='925033',
             s='845943', c='AD7B52', i='DCB87A', u='FEE8AC')
PAINT = {key: '#' + rgb for key, rgb in PAINT.items()}

# Head turned into the current, one foreshortened fin, a split silk tail.
KOI = '''
...........BBB.......RR...
.........BRroB......RorR..
.......BBRoryBBBB..RoyrB..
.....BBggyyyyrrooBRoyrB...
...BBgyWWWrrogyygrroRB....
..ByWWWWroroggByygorB.....
.ByWWWyyooggyygrrggB......
.ByKWWyrggyWgRrrroorB.....
BoyyWyyrrgRoorrBBRrorB....
BRrryygggyyygRB..BRrorB...
.BBgyyyyygRRB.....BRrorB..
...BBggRorgoB......BRrrB..
.....BBBRooRB.......BBRB..
........BRrB..........B...
.........BB...............'''

WAVE = '''
.......www.......
.....wwmmjw......
....wmjjww.w.....
...wmjtjt........
..wmjtjtj..ww....
.wmjtjttjmwwmw...
wmjtjjmwmwmmjjt..
mtjjmwmjjjjjtjjjt
tjjjtjjjttttttttt'''

PEARL = '''
...BB...
..BggB..
.BgWWgB.
BgWyyogB
BooyyrgB
.BorrRB.
..BRRB..
...BB...'''

def stamp(im, glyph, x, y, flip=False, swap=None):
    d = ImageDraw.Draw(im)
    for v, line in enumerate(glyph.strip().splitlines()):
        for u, ch in enumerate(line[::-1] if flip else line):
            if ch != '.':
                code = (swap or {}).get(ch, ch)
                d.point((x+u, y+v), PAINT[code])

def roof(im):
    # A tide curling up the eaves. The original ridge and outline remain visible.
    d = ImageDraw.Draw(im)
    for i in range(2):
        x = 6 if i == 0 else 53
        d.line((x, 5, x, 13), PAINT['B'], 2)
        d.line((x, 6, x, 11), PAINT['g'])
        stamp(im, PEARL, x-3, 9)
    for x, y, mirrored in [(0, 18, True), (41, 18, False), (12, 17, False), (27, 18, True)]:
        stamp(im, WAVE, x, y, mirrored)
    stamp(im, KOI, 18, 6, True)
    for x,y in [(13,16),(14,11),(44,11),(47,15)]:
        d.rectangle((x,y,x+1,y+1), PAINT['W'])

def sign(im):
    # Scalloped shop curtain, brass-pegged plank, raised fish and tassels.
    d = ImageDraw.Draw(im)
    for j in range(6):
        x = 7+j*8
        for i, shade in enumerate(('T','t','j','m','m','j','j','t')):
            d.line((x+i,4,x+i-5,13), PAINT[shade])
        d.line((x-5,14,x+2,14),PAINT['T'])
        d.line((x-4,15,x+1,15),PAINT['t'])
        d.line((x-4,12,x+2,12),PAINT['g'])
    for x in (8, 47):
        d.line((x,4,x,25), PAINT['K'],3)
        d.line((x,4,x,24), PAINT['g'])
        d.line((x,21,x,26), PAINT['R'],3)
        d.line((x,21,x,25), PAINT['o'])
        stamp(im,PEARL,x-3,12)
    for extra,code in enumerate(('K','G','y','h','B')):
        d.rounded_rectangle((11+extra,1+extra,44-extra,20-extra),4-extra,PAINT[code])
    d.line((15,12,40,12),PAINT['h'])
    stamp(im,KOI,15,3)
    d.line((30,17,36,17),PAINT['g'])

def paving(im):
    # A dry stone inlay, deliberately low contrast. No glow, arrow or active ring.
    d = ImageDraw.Draw(im)
    for x,y in ((2,19),(12,3),(47,13),(27,23)):
        for i, row in enumerate(('..uuu.......','uciiiic.uuu.','..cc..uiiiiu','.......cccc.')):
            stamp(im,row,x,y+i)
    stamp(im,KOI,15,7,False,dict(B='c',R='s',r='c',o='i',g='i',y='u',W='u',K='s'))
    for x,y in ((8,14),(43,8),(52,21),(47,25)):
        d.line((x-2,y,x+2,y), PAINT['c'])
        d.line((x-1,y-1,x+1,y-1),PAINT['u'])

def festival(im):
    # Two tied streamers, a fish windsock and two shorter drops along the eaves.
    d = ImageDraw.Draw(im)
    knots = [(14,2),(19,6),(25,8),(38,8),(46,6),(54,2)]
    for offset,key in ((1,'K'),(0,'g')):
        d.line([(x,y+offset) for x,y in knots],PAINT[key])
    for x,y in ((9,14),(17,9),(48,8),(56,14)):
        d.line((x,y-1,x,24),PAINT['B'],2)
        d.line((x,y,x,22),PAINT['g'])
        stamp(im,PEARL,x-3,y+1)
        d.line((x-1,y+10,x-2,y+13),PAINT['r'])
        d.line((x+1,y+9,x+1,y+12),PAINT['g'])
    stamp(im,KOI,20,8,True)
    for i,code in enumerate(('B','g','R')):
        d.line((24,23+i,39,23+i), PAINT[code])
    for x in (27,31,35):
        d.line((x,26,x,29 if x==31 else 27),PAINT['R'],3)
        d.line((x,26,x,29 if x==31 else 27),PAINT['o'])

def draw(basis):
    folder = HERE/'Mods/Towns/jade-koi'
    folder.mkdir(parents=True,exist_ok=True)
    spec = dict(schema=1, id=folder.name, name='锦鲤游街', basis=basis, patches=[])
    for paint in (roof,sign,paving,festival):
        layer = Image.new('RGBA',(64,32))
        paint(layer)
        name = paint.__name__ + '.png'
        layer.save(folder/name)
        spec['patches'].append(dict(slot=paint.__name__,file=name))
    (folder/'town.json').write_bytes((json.dumps(spec, ensure_ascii=False, indent=2)+'\n').encode())
    return folder

if __name__=='__main__':
    draw('43f87b3bf2aa0fac42c989a080f3bade201b83428aa62fe739c08b6f1c9a477b')
