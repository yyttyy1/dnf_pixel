"""From this folder: python -B build.py (Pillow). No writes upstream."""
import hashlib
import json
import random
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(PACK / 'props'))
from paint import g, puff, ramp, stamp, WOOD
import street

SIZE = W, H = (768, 432)
layers = [Image.new('RGBA', SIZE) for _ in range(17)]
sources, placement = {}, []
randoms = random.Random(41807)


def source(file):
    p = PACK / file
    sources[file] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p


atlas = json.loads(source('terrain/atlas.json').read_bytes())['motifs']
terrain = Image.open(source('terrain/tiles/terrain.png')).convert('RGBA')
tiles = {key: terrain.crop((8*t['col'], 8*t['row'], 8*(t['col']+t['cols']), 8*(t['row']+t['rows'])))
         for key, t in atlas.items()}


def draw(z, label, x, y, target=None):
    (target if target is not None else layers[z]).alpha_composite(tiles[label], (x, y))


# Soil runs on a 16 px chart. Leave a notch of garden between the two eastern courtyards.
STREET = [
    [], [], [],
    [(8,11),(22,25)], [(7,12),(21,26),(42,44)],
    [(6,13),(21,27),(30,35),(41,45)],
    [(6,14),(20,27),(30,36),(41,45)],
    [(5,14),(20,27),(29,37),(40,46)],
    [(5,13),(16,19),(20,28),(29,37),(39,46)],
    [(6,13),(15,28),(29,37),(39,46)],
    [(8,13),(15,37),(39,46)],
    [(9,13),(15,46)],
    [(9,37),(39,45)],
    [(9,36),(39,44)],
    [(9,36),(38,45)],
    [(9,37),(38,45)],
    [(7,45)], [(6,46)], [(7,46)],
    [(13,29),(32,46)],
    [(17,28),(36,46)], [(19,27),(39,45)],
    [(20,27)], [(21,27)], [(22,26)], [(22,26)], [(22,26)]
]


def ground():
    assert len(STREET) == H // 16
    route = {(x, y) for y, groups in enumerate(STREET) for a, b in groups for x in range(a, b)}
    for j in range(27):
        for i in range(48):
            road = (i, j) in route
            x, y = 16*i, 16*j
            draw(0, ('soil' if road else 'grass') + str(randoms.randrange(8)), x, y)
            if road:
                fringe = sum(1 << bit for bit, site in enumerate([(i,j-1),(i+1,j),(i,j+1),(i-1,j)])
                             if site not in route and site[1] < 27)
                if fringe:
                    draw(1, f'fringe{fringe}', x, y)
            elif randoms.randrange(8) < 3:
                draw(1, 'blades'+str(randoms.randrange(6)), x, y)
    # Worn lime dust lies along the travelled strips; duller sand in the sheltered courts.
    base = layers[0].load()
    for i,j in route:
        for x in range(i*16,i*16+16):
            for y in range(j*16,j*16+16):
                if base[x,y] != (241,215,155,255):
                    continue
                drift = (x//5 + 3*(y//3) + (x//9)*(y//6))%9 - 4
                street_y = 273 - min(44, max(0,(x-110)//9)) + (0,3,1,0,-3,-4,-1,1)[x//19%8]
                d = min(abs(y-street_y), abs(x-382) if y>street_y else 170) + drift
                if d < 11: base[x,y] = (248,220,159,255)
                elif d > 49: base[x,y] = (236,207,149,255)
    # Paint staggered streets, admitting full stones at their centres, never slicing blocks.
    for row, shift in enumerate((0,-8,8,0,-8,-16,0,8,-8,0,-16,0,8,-16,8,0,-8,0)):
        recent = []
        for c in range(2,24):
            x, y = c*32 + shift, 24*row
            k = randoms.choice([n for n in range(12) if n not in recent[-3:]])
            recent.append(k)
            if (x+16)//16 < 48 and ((x+16)//16,(y+12)//16) in route:
                draw(2, f'paving{k}', x, y)
    layers[3].alpha_composite(street.plaza_border(), (200,196))
    draw(3, 'bellflower', 224, 208)
    for k,x,y in [(1,120,136),(2,248,176),(0,360,144),(1,512,160),(0,624,280),(2,672,152)]:
        draw(4, f'step{k}', x, y)
        draw(6, f'ledge-shadow{k}', x+8, y+8)
    for x,y,n in [(96,160,4),(208,184,2),(440,144,3),(576,176,3),
                  (136,304,4),(251,320,3),(459,307,3),(568,318,3),(648,351,4)]:
        for i in range(n):
            draw(4, 'edging'+str((x//8+i*3+y//8)%4), x+i*16, y)
    bay = 224
    channel = Image.new('RGBA', SIZE)
    for j in range(18):
        draw(5, f'current{(j*3+j//2)%4}', 40, 24*j, channel)
    banks = ['120301230031201203102302312','312012300301230101203123031']
    for j,(l,r) in enumerate(zip(*banks)):
        draw(5, f'bank{l}', 16, j*16, channel)
        draw(5, f'bank{int(r)+4}', 56, j*16, channel)
    channel.paste((0,0,0,0), (16,bay,136,bay+112))
    layers[5].alpha_composite(channel)
    draw(5,'broken-bay',16,bay)
    rush = street.reeds()
    for x,y in [(18,38),(59,56),(15,126),(58,190),(18,346),(60,372),(15,393)]:
        layers[10].alpha_composite(rush if x<30 else rush.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(x,y))


SHIFT = {'dojo':(24,8), 'board':(40,8), 'workshop':(56,8), 'warehouse':(104,-8),
         'tower':(112,8), 'inn':(128,56), 'bridge':(16,32), 'west':(48,64),
         'east':(72,64),'wall':(120,80)}


def part(z, file, x, y, anchor, crop=None):
    img = Image.open(source(file))
    assert img.mode == 'RGBA' and 0 in img.getchannel('A').getextrema(), file
    if crop:
        img = img.crop(crop)
    l,t,r,b = img.getbbox()
    assert 0 <= x+l < x+r <= W and 0 <= y+t < y+b <= H, file
    placement.append(dict(z=z,file=file,x=x,y=y,group=anchor,crop=crop))
    layers[z].alpha_composite(img,(x,y))


def buildings():
    for name in ('buildings','workshop','shops','landmarks','bridge'):
        for entry in json.loads(source(name+'/placement.json').read_bytes()):
            z = int(entry['layer'][:2])
            if z >= 15:
                continue
            k = entry['file'].split('-')[0]
            dx,dy = SHIFT[k]
            part(z, name+'/'+entry['file'], entry['x']+dx, entry['y']+dy, k)
    part(16, 'states/town_clock_stopped.png', *SHIFT['tower'], 'tower')


def outdoors():
    def item(z, label, x, y, k='garden'):
        part(z, f'props/parts/{label}.png', x, y, k)
    for k,x,y in [('dojo',75,100),('dojo',170,105),('board',193,142),
                  ('warehouse',451,132),('inn',471,194),('tower',599,112),
                  ('grove',280,93),('bridgehead',145,229)]:
        dx,dy = SHIFT.get(k,(0,0))
        item(6,'lamp-shadow',x+dx-1,y+dy+30,k)
        item(13,'bell-lamp',x+dx,y+dy,k)
    for x,y in [(16,237),(239,102),(603,139)]:
        item(6,'seat-shadow',x,y+12,'bench')
        item(11,'river-seat',x,y,'bench')
    item(10,'split-oak-rail',16,303)
    item(6,'seat-shadow',16,321)
    for label,x,y in [('dojo-garden',221,34),('forge-garden',452,27),
                      ('west-bank-bloom',84,189),('southwest-bloom',93,328),
                      ('southeast-bloom',494,330)]:
        item(12,label,x,y)
    for x,y,k in [(492,270,'cart'),(540,295,1),(216,99,2),(582,137,0),(715,256,1),(257,317,0)]:
        if k == 'cart':
            pic = street.cart()
            item(6,'seat-shadow',x+2,y+36,'cart')
            item(6,'seat-shadow',x+21,y+36,'cart')
            item(6,'lamp-shadow',x+15,y+41,'cart')
        else:
            pic = street.tub(k)
            item(6,'lamp-shadow',x,y+17,'flower-tub')
        name = 'cart.png' if k == 'cart' else f'tub-{k}.png'
        pic.save(HERE / name)
        part(11,HERE.name+'/'+name,x,y,'florist')


def woods():
    source('props/grove.py')
    source('props/paint.py')
    foliage = [ramp(line) for line in g.FOREST]
    def tree(x,y,z=12):
        pic = layers[z]
        idx = randoms.randrange(3)
        colors = foliage[randoms.randrange(3)]
        stamp(pic,x+11,y+21,g.BARK,WOOD)
        for i,j,k,flip,sun in g.TREES[idx]:
            puff(pic,x+i,y+j,k,flip,sun,colors)

    for y in [-24,-12]:
        for x in range(70,W,25):
            tree(x+randoms.randint(-3,3), y+randoms.randint(-4,4))
    for x in range(78,W,16):
        puff(layers[12],x,randoms.randint(11,19),randoms.randrange(4),x%3,0,randoms.choice(foliage))
    for y in [*range(-9,219,21), *range(335,H,19)]:
        tree(randoms.randint(-23,-12), y)
    for y in range(-11,H,23):
        tree(randoms.randint(738,753),y,14)
    for x in [*range(71,314,23), *range(439,W,23)]:
        tree(x+randoms.randint(-4,4),randoms.randint(395,411),14)
        tree(x+randoms.randint(4,11),randoms.randint(415,420),14)
    for x,y in [(294,53),(437,44),(606,41),(627,62),(601,74),
                (96,161),(85,321),(219,359),(245,340),(478,352),(448,379),(698,365)]:
        tree(x,y)
    for x,y,count in [(230,78,4),(476,73,6),(587,100,3),(630,102,2),
                      (82,182,2),(206,364,2),(646,354,4),(718,206,2),
                      (90,308,3),(95,382,4),(411,390,3)]:
        for i in range(count):
            puff(layers[12],x+i*15,y+randoms.randrange(-3,4),randoms.randrange(3),
                 i%2,randoms.choice([-1,0,0]),randoms.choice(foliage))
    for z in (12,14):
        shade = Image.new('RGBA',SIZE,(38,37,44,0))
        shade.putalpha(layers[z].getchannel('A').point(lambda a: 56 if a else 0))
        layers[6].alpha_composite(shade,(1,2))


def save():
    canvas = Image.new('RGBA', SIZE)
    for item in layers:
        canvas.alpha_composite(item)
    assert canvas.getchannel('A').getextrema() == (255,255)
    for name,mag in [('town.png',1),('town-2x.png',2)]:
        img = canvas.resize((W*mag,H*mag), Image.Resampling.NEAREST)
        img.save(HERE / name)
        assert Image.open(HERE / name).tobytes() == img.tobytes()
    data = dict(size=SIZE, grid=8, shifts=SHIFT, sourceSha256=sources,
                images={f:hashlib.sha256((HERE/f).read_bytes()).hexdigest() for f in ('town.png','town-2x.png')},
                placement=sorted(placement, key=lambda v:v['z']))
    (HERE/'placement.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    review = Image.new('RGB',(1024,780))
    for x,y,box in [(0,0,(182,185,438,310)),(0,500,(21,238,149,308)),(512,500,(459,258,587,328))]:
        piece = canvas.crop(box)
        review.paste(piece.resize((4*piece.width,4*piece.height), Image.Resampling.NEAREST),(x,y))
    review.save(HERE / 'inspection.png')


if __name__ == '__main__':
    ground()
    buildings()
    outdoors()
    woods()
    save()
