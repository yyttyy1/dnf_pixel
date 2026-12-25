"""U2.1 • editable pixels. python -B; never regenerate upstream art."""
from pathlib import Path
import sys, io, json, hashlib, math, csv
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageChops
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parents[1]
P = OUT.parent
ROOT = P.parents[2]
sys.path.insert(0,str(P/'U1/source'))
from kit import P as C, cells, nine, NEAR, SPEC, pixel
assert SPEC['version']=='U1.1'
PNG = OUT/'png'
PROOF = OUT/'checks'
SHOTS = OUT/'preview'
for folder in (PNG,PROOF,SHOTS): folder.mkdir(exist_ok=True)
inputs = {}
def read(path):
    data=path.read_bytes()
    if OUT not in path.parents:
        inputs[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return data
@lru_cache(None)
def art(path): return Image.open(io.BytesIO(read(path))).convert('RGBA')
def rows(path): return list(csv.DictReader(read(path).decode('utf-8-sig').splitlines()))
def obj(path): return json.loads(read(path).decode('utf-8-sig'))
hero=art(ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png')
def export(key,im):
    assert set(im.getchannel('A').tobytes()) <= {0,255}
    im.save(PNG/(key+'.png'))
    return im

# Coupled copper shoulder and hammer-set lower rivet, 4 px rim. Centre remains empty.
def bezel(n):
    corner=['....OOOO', '...Ohaaa', '..Ohacab', '.OhabbOO', 'OhabO...', 'Oacb....', 'OaaO....', 'OabO....']
    m=Image.new('RGBA',(n,n))
    for y in range(n):
        for x in range(n):
            if 4<=x<n-4 and 4<=y<n-4: continue
            u=min(x,n-1-x,7); v=min(y,n-1-y,7)
            c=corner[v][u]
            if c=='.': continue
            if y>=n-4 or (x>=n-4 and y>4): c={'h':'a','a':'c','c':'b','b':'O'}.get(c,c)
            m.putpixel((x,y),pixel(c))
    return m

heart='''
................
...OOO....OOO...
..OhaaO..OaaaO..
.OhDDDaOOaDDDaO.
.ODhhDHHHHHDDHO.
.ODhDHHHHHHHHrO.
.ODDHHHHHHHHHrO.
.OHHHHHHHHHHrrO.
..OHHHHHHHHrrO..
...OHHHHHHrrO...
....OHHHHrrO....
.....OHHrrO.....
......OHrO......
.......OO.......
................
................'''

def build():
    # IdleV2 original head. Keep only the portrait; no painted card or text.
    face=hero.crop((34,7,93,66)).resize((38,38),NEAR)
    small=Image.new('RGBA',(40,40)); small.paste(face,(1,1))
    export('portrait',small)
    for k,n in [('slot',32),('portrait-rim',48)]:export(k,bezel(n))
    export('heart',cells(heart))
    export('heart-lost',cells(heart.translate(str.maketrans('haHrD','RUwBN'))))
    export('phase-notch',cells('''
    ...O...
    ..OaO..
    .OahaO.
    .OabaO.
    ..OaO..
    ...O...
    ...O...
    ...O...
    ...O...
    ..OaO..
    ...O...'''))
    export('vital-lock',cells('''
    ........O.......
    .......OaO......
    ......OahaO.....
    .....OaHHaHO....
    ....OaHhhHHaO...
    ...OaHHhhHHHaO..
    ..OaHHHaaHHHHaO.
    .OaHHHHaaHHHHHaO
    ..OcHHHaaHHHHcO.
    ...OcHHHHHHHcO..
    ....OcHaaHHcO...
    .....OcHHHcO....
    ......OcccO.....
    .......OcO......
    ........O.......
    ................'''))
    # Stretch the middle column of the track only. Fills keep a 1-pixel top light.
    export('track',cells('''
    ..OOOOOOO..
    .ORUUUUUUO.
    ORwwwwwwwUO
    OUwwwwwwwUO
    OUwwwwwwwUO
    OUwwwwwwwUO
    OUwwwwwwwUO
    ORwwwwwwwUO
    .OURRRRRRO.
    ..OOOOOOO..'''))
    for k,r in {'hp':'DHHHHr','mp':'qAAAAU','boss':'aHHHHr','critical':'tDHDHr'}.items():
        export(k+'-band',cells('\n'.join(c*3 for c in r)))

if __name__=='__main__':build()
