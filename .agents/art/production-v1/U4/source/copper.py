"""Original U4 decorative pixel charts. One cell = one source pixel, mirrored about the ink seam."""
from pathlib import Path
from PIL import Image, ImageOps
from kit import cells, pixel

HERE = Path(__file__).resolve().parents[1]

# Copper mountain gate: eaves, under-slung beam, dark open passage.
EAVES = '''
............
...........O
..........Oh
.........Oac
........Oacb
.......OhbON
......OabONU
..O..OabONUR
.OaOOabONURN
.OhcabONURNN
.Obaaahhhhhc
..Obbbcccbba
...OOOObbOOb
....OacObbbb
....OcbbOOOa
....OcbO..Ob
....OcbO...O
....OcbO....
....OcbO....
...OaaaOO...
...ObbbcO...
..ONURRUUOOO
..OOOOOOOOOO
............'''

# Twin copper hooks with a jade inset. Docked on the prompt's left/right rim.
HOOK = '''
..........
..OO......
.OhaO.....
.OacbO....
..OcbO....
..OabO....
..OacbO...
...OacbOO.
..ObOaaccO
.OahbOOOO.
OahqcbO...
OaqNcbO...
.OacbOOOO.
..ObOaaccO
...OacbOO.
..OacbO...
..OcbO....
..OcbO....
.OacbO....
.OcbO.....
..OO......
..........'''

# Knotted thread end, paired across the modal divider.
KNOT = '''
....O............
...OaO...........
..OahcOO...O.....
.OacObbcOOOaOOO..
OahOhqOaaaaacccOO
.OcOqNOccccbbbbOO
..ObObOOOOObOOO..
...OcO.....O.....
....O............'''


def pieces():
    roof = cells(EAVES)
    gate = Image.new('RGBA',(24,24))
    gate.paste(roof, (0,0))
    gate.paste(ImageOps.mirror(roof),(12,0))
    # Off-centre light from upper left.
    for y in range(13,19):
        gate.putpixel((19,y),pixel('b'))
    for x in range(10,14):
        gate.putpixel((x,14),pixel('a'))
        gate.putpixel((x,15),pixel('b'))
    # Rails are 1px repeat strips, not nine-slices: top and bottom differ.
    top = cells(' '.join('w'*29+'NUcbO'))
    bottom = cells(' '.join('ObcN'+'w'*19))
    art = {'roof':gate, 'hook':cells(HOOK), 'knot':cells(KNOT), 'top':top,'bottom':bottom}
    for key, image in art.items():
        if image.width>1:
            assert image.getextrema()[3]==(0,255)
        image.save(HERE/'png'/f'{key}.png')
    return art
