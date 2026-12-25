"""Build original item icons and a single non-runtime pose. Run with python -B."""
from pathlib import Path
import csv, json
from PIL import Image, ImageChops as C, ImageColor, ImageDraw
from drafts import ART, KEY

OUT = Path(__file__).resolve().parents[1]
ROOT = next(p for p in OUT.parents if (p / 'AGENTS.md').exists())
OLD = OUT.parents[1]
U1 = OLD.parent / 'U1/ui.json'
PALETTE = json.loads(U1.read_text('utf8'))['palette']
SWATCH = {k: ImageColor.getrgb(PALETTE[v]) + (255,) for k,v in KEY.items()}
DAY = ROOT / '.agents/art/swordsman/2026-12-25/outfit-motion-v01'
INDEX = json.loads((DAY / 'manifest.json').read_text('utf8'))
POSE = INDEX['frames']['i00']
ANCHORS = POSE['anchors']
SOURCE = ROOT / POSE['source']
TABLE = ROOT / 'Config/Item.csv'
with TABLE.open(encoding='utf-8-sig', newline='') as f:
    ROWS = {r['Id']:r for r in csv.DictReader(f) if r['Slot']=='weapon'}
SIZE = (256,192)
OFF = (96,128)
def point(p):return tuple(a+b for a,b in zip(OFF,p))
def cell(p):
    x = POSE['slot'] % 8 * 256
    y = POSE['slot'] // 8 * 192
    with Image.open(DAY / p) as im:
        return im.crop((x,y,x+256,y+192))

def paint(im, block, offset=OFF):
    y0, rows = block
    for y, row in enumerate(rows.strip().splitlines(), start=y0+offset[1]):
        x0, line = row.split()
        for x, token in enumerate(line,start=int(x0)+offset[0]):
            assert 0 <= x < im.width and 0 <= y < im.height, (x,y)
            if token != '.':im.putpixel((x,y), SWATCH[token])

def new():return Image.new('RGBA', SIZE)

def actor():
    # The only inferred paint is hidden by the approved sword. Never retouch exposed skin or garments.
    front = Image.new('L', SIZE)
    ImageDraw.Draw(front).rectangle((*point((8,10)), *point((20,26))),255)
    front = C.multiply(front,cell('masks/UpperBody.png'))
    old = cell('masks/Weapon.png')
    skin = new()
    for part in INDEX['combinations']['base'][:-1]:
        skin.paste(cell(f'parts/{part}.png'), mask=cell(f'masks/{part}.png'))
    patch = new()
    # Fill the previously occluded sliver of blue hem, bare knee and greaves by hand.
    for y, start, end, sample in [
            (23,23,23,24),(24,23,23,24),(25,23,23,24),(26,23,23,24),
            (27,23,23,24),(28,23,23,25),(29,23,24,26),(30,23,26,27),
            (31,23,26,27),(32,23,26,27),(33,22,27,29),(34,22,29,41),
            (35,22,29,41),(36,22,29,42),(37,23,29,43),(38,24,29,23),
            (39,24,29,23),(40,26,28,25),(41,26,28,24),(42,26,28,24),
            (43,27,28,25),(44,38,38,39),(45,38,38,39),(46,38,38,39),
            (47,38,38,39),(48,38,38,39),(49,38,38,39),(50,39,41,45)]:
        c=skin.getpixel(point((sample,y)))
        assert c[3] == 255
        for x in range(start,end+1):
            q = point((x,y))
            if old.getpixel(q):patch.putpixel(q,c)
    for y,x in enumerate([23,23,23,23,23,23,22,22,22,22,22,21,21,21,21,21],start=22):
        q = point((x,y))
        if old.getpixel(q):patch.putpixel(q,SWATCH['k'])
    for y,x in enumerate([30,30,30,30,29,29,29,29],start=36):
        q = point((x,y))
        if old.getpixel(q):patch.putpixel(q,SWATCH['o'])
    return skin, patch, front

def build():
    assert list(ROWS)==list(ART)
    for sub in ('png','parts','masks','held','checks'):(OUT/sub).mkdir(exist_ok=True)
    skin,patch,front = actor()
    patch.save(OUT/'parts/reveal.png')
    body = Image.alpha_composite(skin,patch)
    for key,(icon,grip,blade,guard,tip,end) in ART.items():
        ui = Image.new('RGBA',(24,24))
        paint(ui,icon,(0,0))
        ui.save(OUT/f'png/{key}.png')
        weapon = new()
        for block in (grip,blade,guard):paint(weapon,block)
        mask = C.subtract(weapon.getchannel('A'),front)
        held = body.copy()
        held.paste(weapon,mask=mask)
        weapon.save(OUT/f'parts/{key}.png')
        mask.save(OUT/f'masks/{key}.png')
        held.save(OUT/f'held/{key}.png')

if __name__=='__main__':build()
