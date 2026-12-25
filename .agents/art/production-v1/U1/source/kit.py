"""U1.1 • pixel source and nine-slice utility. Python + Pillow only."""
import json
from pathlib import Path
from PIL import Image, ImageColor

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[3]
SPEC = json.loads((BASE/'ui.json').read_text('utf-8'))
P = SPEC['palette']
PARTS = SPEC['components']
NEAR = Image.Resampling.NEAREST
INKS = dict(zip('OiPwBNURtmshbcaFrHDAqG',
    'outline ink panel well blue face raised rim text muted disabled highlight bronze copper brass focus alertBase hp danger mp aqua success'.split()))


def pixel(key):
    if key == '.': return (0,0,0,0)
    return ImageColor.getrgb(P[INKS[key]])+(255,)


def cells(rows):
    lines = rows.split()
    width = len(lines[0])
    assert all(len(line)==width for line in lines), [(len(row),row) for row in lines]
    out = Image.new('RGBA', (width,len(lines)))
    out.putdata([pixel(c) for row in lines for c in row])
    return out


# One top-left quadrant, including center column and row. Rotate the *shape*
# at assembly; shade bottom/right bevels separately. 'v' is the button face.
SKINS = {
    'panel': '''
    ....OOOOOOOOO
    ...Ohhaaaaacc
    ..Ohaacbbbbbb
    .OhaabbOOOOOO
    OhhaObOONUUUU
    OaaObObOPPPPP
    OacbObOOPPPPP
    OabOOOPOOPPPP
    OabONPPOcOPPP
    OabOUPPPOOPPP
    OabOUPPPPPPPP
    OcbOUPPPPPPPP
    OcbOUPPPPPPPP''',
    'well': '''
    ..OONN
    .OOOii
    OOiwww
    OOwwww
    Niwwww
    Niwwww''',
    'tooltip': '''
    ...OOOOOO
    ..Ohaaccc
    .OhaObbbb
    OhaOPPPPP
    OaOPPPPPP
    OabPPPPPP
    OcbPPPPPP
    OcbPPPPPP
    OcbPPPPPP''',
    'button': '''
    ...OOOOOO
    ..Oxxlluu
    .Oxulkkkk
    Oxuukvvvv
    Ollkvvvvv
    Olkvvvvvv
    Olkvvvvvv
    Oukvvvvvv
    Oukvvvvvv''',
    'focus': '''
    ..OFO.
    .OFFO.
    OFF...
    FF....
    OO....
    ......''',
    'keycap': '''
    ..OOOO
    .Ohttt
    Ohhttt
    Ottttt
    Ottttt
    Ottttt''',
    'scroll-track': '''
    .OO
    Oiw
    Oww
    Oww''',
    'scroll-thumb': '''
    .OOO
    Ohaa
    Oacc
    Oacc
    Oacc
    Oacc'''
}

# Corner, strap, outer edge, bevel, face. Explicit palette substitutions on
# the shadow edge preserve pressure and cut angles even with color removed.
BUTTONS = {
    'normal':   ('acRUN','cbUBN'),
    'hover':    ('hqqRU','qRNBU'),
    'focus':    ('hFFUN','aFFBN'),
    'pressed':  ('cbcOB','caaNB'),
    'disabled': ('URNPP','UNPiP'),
    'danger':   ('tDHbr','Hbibr')
}


def surface(name):
    w,h,b = PARTS[name]
    rows = SKINS[name.split('-')[0] if name.startswith('button-') else name].split()
    assert len(rows)==h//2+1 and all(len(r)==w//2+1 for r in rows), name
    out = Image.new('RGBA',(w,h))
    for y in range(h):
        for x in range(w):
            j,k = min(x,w-x-1),min(y,h-y-1)
            shade = y>=h//2 and k<=j or x>=w//2 and j<k
            c = rows[k][j]
            if name.startswith('button-'):
                c = dict(zip('xlukv',BUTTONS[name[7:]][shade])).get(c,c)
            elif shade:
                subst = {
                    'well': {'N':'U','O':'N'},
                    'focus': {}, 'keycap': {'h':'a', 't':'c' if k<=1 else 'a' if k==2 else 't'},
                    'scroll-thumb': {'h':'a', 'a':'b'},
                    'panel': {'h':'a','a':'c','c':'b','U':'i','N':'i'},
                    'tooltip':{'h':'a','a':'c','c':'b'}
                }.get(name,{})
                c = subst.get(c,c)
            out.putpixel((x,y),pixel(c))
    return out


MARKS = {
    'cursor': '''
    OO..............
    OaOO............
    .OhtOO..........
    .OhttcOO........
    ..OhtttcOO......
    ..OhtttttcOO....
    ...OhttttttcOO..
    ...OhttttcOOOO..
    ....OhttcO......
    ....OhtcOqO.....
    .....OtcOqAO....
    .....OcO.OqAO...
    ......O...OqAO..
    ...........OaO..
    ............O...
    ................''',
    'lock': '''
    ....OOOO....
    ...OmmmmO...
    ..OmROORmO..
    ..OmO..OmO..
    .OOmOOOOmOO.
    .OmmmsssssO.
    .OsssOOsssO.
    .OsssOOsssO.
    .OsssOOsssO.
    .ORRRRRRRRO.
    ..OOOOOOOO..
    ............''',
    'caret': '''
    ........
    ...OO...
    ..OhaO..
    ..OacO..
    .OaaacO.
    .OaacbO.
    OaaccabO
    OOOOOOOO''',
    # Ornamental clasp, separate from I2 navigational/status icons.
    'bell-clasp': '''
    ..........OOOO..........
    .........OhaacO.........
    .........OaOOcO.........
    ......OOOOcOOcOOOO......
    ....OOqAAOaaaaOAAqOO....
    ...OqOOOhaFFFFacOOOqO...
    ..OqO.OhaaaaaaaccO.OqO..
    .OqO.OhatFFFFaaabcO.OqO.
    .OAO.OhaFFaaaaacbcO.OAO.
    OAOOOhhaFFaaaaacbbcOOOAO
    OO..OhaFFaaaaaacbbcO..OO
    ....OhaFFaaaaaacbbcO....
    ....OhaFaaaOOaacbbcO....
    ...OhhFaaaOqhOaacbbcO...
    ...OhaaaaOqAAqOaccbcO...
    ..OhFFFFaaOqAOaacccbcO..
    .OhaaaaaaaaOOaaacccbbcO.
    .OabbbbbbbbbbbbbbbbbbbO.
    .OccOOOOOOOOOOOOOOOOOcO.
    ..OOrbbbcOaaaaOcbbbrOO..
    ....OOOOOOaFccOOOOOO....
    ..........OccO..........
    ...........OO...........
    ........................'''
}


def nine(name, size, scale=2, source=None):
    """Read a named PNG; size is in final screen pixels. Corners remain intact."""
    im = source if source is not None else Image.open(BASE/'png'/f'{name}.png').convert('RGBA')
    w,h,b = PARTS[name]
    W,H = size
    edge = round(b*scale)
    assert b and im.size==(w,h) and min(W,H)>2*edge, (name,size)
    out = Image.new('RGBA',size)
    sx, sy = [0,b,w-b,w],[0,b,h-b,h]
    tx, ty = [0,edge,W-edge,W],[0,edge,H-edge,H]
    for i in range(3):
        for j in range(3):
            piece=im.crop((sx[i],sy[j],sx[i+1],sy[j+1]))
            out.paste(piece.resize((tx[i+1]-tx[i],ty[j+1]-ty[j]),NEAR),(tx[i],ty[j]))
    return out


def build():
    out = BASE/'png'
    out.mkdir(exist_ok=True)
    for name in [*PARTS, 'bell-clasp']:
        im = cells(MARKS[name]) if name in MARKS else surface(name)
        assert im.size==tuple(PARTS.get(name,[24,24])[:2]),(name,im.size)
        assert im.getextrema()[3]==(0,255),name
        im.save(out/f'{name}.png')
    # Existing M2 / M3 lists use U+25B6. Keep this marker independent of font coverage.
    cells(MARKS['caret']).transpose(Image.Transpose.ROTATE_270).save(out/'selected.png')


if __name__=='__main__':
    build()
