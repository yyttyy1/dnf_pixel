"""A / Ring Street — master pixel charts for five independent Tiled layers."""
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SIZE = (640, 360)
STREET = [(82,112), (177,117), (200,154), (458,144), (478,206), (606,124)]
GATE = [(271,295), (365,295)]
INK = {}


def ramp(keys, hexes):
    for k, rgb in zip(keys, hexes.split(), strict=True):
        INK[k] = (*bytes.fromhex(rgb),255)


ramp('0123456789', '241926 3b2232 532c30 6b3831 955037 b76b3f dd894c ffaf5c ffd782 fff0b4')
ramp('abcdefghij', '1c1831 262344 2e345a 384777 445e90 557eb0 6f9ecd 90c2da a6d9de e0f5e3')
ramp('klmnopqrs', '4e2030 7b2831 9f2b27 c73324 e74524 fa6427 ff851e ffae23 ffd83d')
ramp('ABCDEFGH', 'ad3726 e35822 ff811e ffaa1a ffd343 ffec76 fff6a4 fffed6')
ramp('UVWXYZ', '593539 915137 b27e43 d69e59 e5bc7d f6d09b')
INK.update({c:(37,17,38,a) for c,a in zip('~:;', (77,124,165))})


def paint(pic, x, y, pattern, *, remap=None):
    """One non-dot cell is one opaque art pixel or a named shade."""
    if remap:
        pattern = pattern.translate(str.maketrans(*remap))
    for j,row in enumerate(pattern.split(), y):
        for i,k in enumerate(row, x):
            if k != '.':
                pic.putpixel((i,j),INK[k])


def clock(ringing):
    pic = Image.new('RGBA', SIZE)
    if not ringing:
        # Bell, doubled lip, interior, pendant. Dark brass under the belfry.
        paint(pic,576,68,'''
        ......161......
        .....18541.....
        ....1576541....
        ...179875431...
        ...165444321...
        ..15887654321..
        ..16Y86554321..
        ..16876544321..
        .1578766544321.
        .1544443333221.
        178998877665431
        154332111223431
        .1100016100011.
        ......175......
        .......1.......
        ''')
        # The minute hand fell past six; the hour rests near ten.
        paint(pic,577,100,'''
        .c........
        .adc......
        ..aac.....
        ....aa....
        .....ca...
        .....ca...
        .....ca...
        .....ca...
        ....ada...
        .....a....
        .....a....
        ''')
    else:
        # Swing to the right: the lip rises on the right, the clapper lags.
        paint(pic,580,68,'''
        ..181...........
        ..166661........
        ..18997651......
        .1788655571.....
        .18756887651....
        .1558987656311..
        .17999865543661.
        ..1898765436751.
        ..178765446511..
        ...1875467511...
        ...175478411....
        ...145881751....
        ..179951.11.....
        ...1651.........
        ....11..........
        ''')
        paint(pic,569,71,'''
        ..D..C...
        .E..F....
        .G.D.....
        .F.G.....
        .E.F.....
        .D..D....
        ..D..C...
        ''')
        paint(pic,591,68,'''
        ..D....
        C..FD..
        .E..G..
        ..F..E.
        ...D.D.
        .....C.
        ''')
        paint(pic,578,97,'''
        ..........c
        .........ca
        cd......cd.
        adc....ca..
        .aac..ca...
        ...caca....
        ....aca....
        ''')
    paint(pic,581,101,'''
    ..1..
    .191.
    18841
    .141.
    ..1..
    ''')
    return pic


def spill(pic, x, y, reach, strength):
    """Short-range amber light on masonry. Sample a pair of wick emitters.

    Restrict upward light under the eave, and reserve rail/hood highlights
    for the material charts. No blur, outline glow or borrowed base colour.
    """
    for v in range(-reach, reach+1):
        for u in range(-reach, reach+1):
            def flux(d):
                d2 = (u+d)**2 + (v * (1.34 if v<0 else 1.0))**2
                return max(0,1 - d2/(reach*reach))**2
            energy = (flux(1.5) + flux(-1.5)) * 0.5
            if v < -3:
                energy *= 0.24 if abs(u)<6 else 0.56
            elif v > 3:
                energy *= 0.45 if abs(u)<2 else 0.85
            a = round(energy * strength / 8) * 8
            if a:
                pic.putpixel((x+u,y+v),(255,157 if a<56 else 182,41,a))


def gate_lights():
    pic = Image.new('RGBA', SIZE)
    for side,(x,y) in enumerate(GATE):
        spill(pic,x,y,14,123)
        # Reflections under blue eaves. Five amber panes between dark rails.
        paint(pic,x-4,y-4,'''
        ..56.65..
        .3788873.
        2BDEFECA2
        3CEGHFEB2
        3CFHHGEB3
        2BEFGFDC2
        2ACDEDCA2
        .2567652.
        ..45754..
        ...383...
        ....5....
        ''',remap=('GF','FG') if side else None)
    return pic


def street_lights():
    pic = Image.new('RGBA', SIZE)
    for i,(x,y) in enumerate(STREET):
        # The inn's projecting jamb (x=487) cuts off the fifth lamp.
        spill(pic,x,y,(12,13,12,12,8,12)[i], (128,126,140,132,134,137)[i])
        # Warm ridges alternate with vermilion ribs. Keep the corners of
        # the silhouette under the roof. Wick lean varies by one art pixel.
        paint(pic,x-5,y-5,'''
        ..543..45..
        ...34443...
        ..ABCBCBA..
        .ACDEDECB2.
        .BDFFEFDC3.
        .BDFHGFEC3.
        .BDEFFEDC2.
        .ABDEDDCB2.
        ..ABCCBAA..
        ...34443...
        ...89865...
        ....543....
        ....87.....
        ''')
        paint(pic,x-1,y-1,('FEE HGF FGF','FEF FGH EGF','HEF HGF FFE',
                           'EFG GHF FGF','GEF HGF GFH','FHG GFH EFE')[i])
    return pic


def rescued():
    """Environmental cue only. Replacement NPC belongs to the later N1 pass."""
    pic = Image.new('RGBA', SIZE)
    spill(pic,548,253,11,115)
    # Carry lamp hooked on the first pin, with a cast shadow down and right.
    paint(pic,543,243,'''
    ....191....
    ....161~...
    ...16.41~..
    ...16.41~..
    ..1787651~.
    .17ghfed51~
    17888776651
    .14CFECA1:~
    .1BDFHEB1:~
    15CEGHEC41~
    14CFHHEB31~
    .1BFHGEB1:~
    .13CFFB31:~
    .16877651:~
    ..145531:~.
    ...1q41:~..
    ....ko1:~..
    ....lm:~...
    ''')
    # Restored signal line tied across the cleft. Tie off at the other two
    # existing pins, leave dark masonry visible inside the twin loops.
    paint(pic,554,247,'''
    .11...........1.
    18q1.........181
    .kpo1.......1on1
    ..kmppkkkkkpo1:~
    ...knoqnnqom1:~.
    ...kpk1781pk1:~.
    ...1nn1651nnk:~.
    ....kk1kl1kk:~..
    ......ko.kl:~...
    .....knl.kok:~..
    .....kpl..kmk:~.
    .....k6k..k4:~..
    .....1k:~..k:~..
    ''')
    return pic


def render():
    return {
        '16_state_clock_stopped': ('town_clock_stopped.png', clock(False)),
        '17_state_clock_ringing': ('town_clock_ringing.png', clock(True)),
        '19_state_lamps_gate_on': ('town_lamp_gate_on.png', gate_lights()),
        '20_state_lamps_all_on': ('town_lamps_all_on.png', street_lights()),
        '21_state_lamplighter_rescued': ('town_lamplighter_rescued.png', rescued())
    }


def write():
    records = []
    for layer,(name,img) in render().items():
        img.save(HERE/name)
        records.append(dict(layer=layer, file=name, x=0, y=0))
    (HERE/'placement.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    write()
