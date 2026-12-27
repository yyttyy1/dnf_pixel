"""Original colour ramps and hand-pixelled embroidery for the two example packs."""
import json
from PIL import Image
from atlas import atlas, SKINS

# Each row links equivalent cloth tones used by the idle and action artists.
MAPLE = [
    ('072377 011D70', '4B1B36'), ('093598 03227D', '852039'),
    ('1547B2 0838A1', 'AF2837'), ('2F55B1 3152A7', 'D93D35'),
    ('396DDE 375FB5', 'FA653A'), ('3E79E5 135BD9', 'FF9839'),
    ('5A9CFF 56A3FF', 'FFDC79'), ('0B1A61', '35182E'),
]
LILAC = [
    ('121E37','281838'), ('193453','402258'), ('1B5068','5D317A'),
    ('147685','9252AE'), ('12A299','C789E1'), ('42D9B0','FFD990'),
]

# Original gold maple, 13 × 8 px. One row is one pixel on the cropped tunic.
LEAF = [
    '......*......',
    '...+.*#*.+...',
    '.+.**###**.+.',
    '.**##*#*###*.',
    '..+*******+..',
    '...+****++...',
    '.....+*+.....',
    '......+......',
]
THREAD = {'+':'D35C2F', '*':'FFAC3F', '#':'FFEB9A'}


def patch(book, n, back):
    src = book.cell(n)
    mask = book.mask(n)
    result = Image.new('RGBA', src.size)
    def stitch(x, y, color):
        if mask.getpixel((x,y)):
            result.putpixel((x,y), (*bytes.fromhex(color),255))
    if back:
        for row, line in enumerate(LEAF):
            for col, symbol in enumerate(line):
                if symbol != '.':
                    stitch(23+col, (63 if n in (248,269) else 62)+row, THREAD[symbol])
    else:
        # The angled painting has almost one blue per pixel. Hand-limit the
        # trouser region, then restore its existing folds in the new ramp.
        for y in range(73 if n in (5,114) else 74,90):
            for x in range(18,47):
                r,g,b,_ = src.getpixel((x,y))
                if b < 87: continue
                level = sum(b + g//2 >= t for t in (126,162,195,222,250,285))
                stitch(x, y, MAPLE[level][1])
        for x,y in [(24,78),(25,77),(26,76),(25,78),(26,77),(27,76),
                    (27,78),(28,77),(29,76),(28,78),(29,77),(30,76)]:
            stitch(x,y,'FFCE65')
    assert result.getbbox()
    return result


def make(base, key, name, actor, colors):
    out = base/key
    out.mkdir(exist_ok=True, parents=True)
    entries = [{'from':src, 'to':to} for row,to in colors for src in row.split()]
    patches = []
    if actor == 'swordsman':
        book = atlas(actor,'idle')
        for view in ['angled','back']:
            for n in dict.fromkeys(f['body'][0] for f in book.frames[view]):
                file = f'{view}-{n}.png'
                patch(book,n,view=='back').save(out/file)
                patches.append(dict(atlas='idle',cell=n,file=file,basis=book.basis))
    spec = dict(schema=1,id=key,name=name,actor=actor,colors=entries,patches=patches)
    (out/'skin.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(key,len(entries),'colors,',len(patches),'patches',patches[0]['basis'] if patches else '')


if __name__ == '__main__':
    make(SKINS,'ember-maple','赤枫行','swordsman',MAPLE)
    make(SKINS,'lilac-orbit','星藤裙','summoner',LILAC)
