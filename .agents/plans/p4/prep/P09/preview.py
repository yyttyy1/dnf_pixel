"""Native cel sheets and a 4× grip review; no display plates enter the layer directories."""
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageOps
from source import HERE, SIZE, load, read, stack

DATA = read(HERE/'index.json')
SKIN = read(HERE/'palette.json')
FRAMES = {f['id']: f for f in DATA['frames']}
EQUIP = [w['id'] for w in DATA['weapons']]
KEYS = ['idle-880', 'walk-350', 'run-180', 'jump-280', 'hurt-110', 'A-128.5', 'S-343', 'D-80']
TITLE = ['WORN', 'WATCHMAN', 'TEMPERED', 'GATEBREAKER', 'EMPTY']
LOOK = ['original', 'porcelain', 'peach', 'honey', 'bronze', 'chestnut']
BG, BG2, TITLE_BG = '#2e3e56', '#28384f', '#152336'
WARM, PALE, ACCENT = '#ffd095', '#d1e4f5', '#73ded1'


@lru_cache(maxsize=48)
def png(rel):
    return load(HERE/rel)


def tint(path, tone):
    im = png(path)
    if tone == 'original':
        return im
    out = im.copy()
    colors = SKIN['maps']['swordsman'][tone]
    spans = SKIN['masks']['swordsman']['P09/'+path]
    pixels = out.load()
    for pos, length in zip(spans[::2], spans[1::2]):
        for i in range(pos, pos+length):
            y, x = divmod(i, SIZE[0])
            key = '#'+bytes(pixels[x, y][:3]).hex()
            pixels[x, y] = tuple(bytes.fromhex(colors[key][1:]))+(255,)
    return out


def render(f, equip, sleeve='base', tone='original', left=False, light=True):
    sword, cuff = f['weapons'][equip], f['sleeves'][sleeve]
    layers = [tint(f['body'], tone), tint(cuff['back'], tone), png(sword['image']),
              tint(cuff['front'], tone), tint(f['hands'], tone)]
    if light:
        layers = [png(sword['fx']['back']), *layers, png(sword['fx']['front'])]
    return stack(*(ImageOps.mirror(im) for im in layers)) if left else stack(*layers)


def title(image, xy, text, color=PALE, size=14):
    ImageDraw.Draw(image).text(xy, text, color, font=ImageFont.load_default(size=size))


def review():
    board = Image.new('RGB', (1280, 56+8*160), TITLE_BG)
    title(board, (16, 8), 'P09   /   B1     +     LOADOUTS     /     NATIVE 1 : 1', WARM, 16)
    title(board, (538, 9), 'R    DEFAULT   /   L    WIDE SLEEVE      +      ORIGINAL  >  PORCELAIN  >  PEACH  >  HONEY  >  BRONZE  >  CHESTNUT', PALE, 12)
    for j, label in enumerate(TITLE):
        title(board, (256*j+100, 34), label, ACCENT)
    for i, key in enumerate(KEYS):
        f = FRAMES[key]
        for j, weapon in enumerate(EQUIP):
            left = bool((i+j) % 2)
            x, y = j*256, 56+i*160
            tile = Image.new('RGB', (256, 160), BG2 if left else BG)
            title(tile, (10, 8), key.replace('-', '  /  ')+' ms', WARM, 12)
            ImageDraw.Draw(tile).line((25,149,230,149), fill='#51697f')
            im = render(f, weapon, 'sleeve' if left else 'base', LOOK[(i+j)%6], left)
            tile.paste(im, (0, -31), im)
            board.paste(tile, (x,y))
    board.save(HERE/'preview.png')

    sheet = Image.new('RGB', (5*260, 40+6*184), TITLE_BG)
    title(sheet, (16,9), 'P09   /   GRIP    4x     +     LIGHT OFF     /     FOREGROUND FINGERS   +   CUFF   +   CROSSGUARD', WARM, 15)
    for i, key in enumerate(('idle-1280', 'run-30', 'jump-560', 'A-48', 'S-256', 'D-80')):
        f = FRAMES[key]
        x, y = f['gripMain']
        for j, weapon in enumerate(EQUIP):
            tile = Image.new('RGB', (260,184), [BG,BG2][(i+j)%2])
            im = render(f, weapon, ['base','sleeve'][i%2], light=False)
            crop = im.crop((x-32, y-19, x+32, y+20)).resize((256,156), Image.Resampling.NEAREST)
            tile.paste(crop, (2,24), crop)
            title(tile, (10,5), key+'   /   '+TITLE[j], ACCENT, 12)
            sheet.paste(tile, (j*260, 40+i*184))
    sheet.save(HERE/'grip.png')

    for j, pose in enumerate(('idle-1350', 'A-128.5', 'S-343')):
        if j == 0:
            tones = Image.new('RGB', (6*232, 3*160+36), TITLE_BG)
        for i, key in enumerate(LOOK):
            tile = Image.new('RGB', (232,160), BG if j != 1 else BG2)
            im = render(FRAMES[pose], EQUIP[j], 'sleeve' if j == 1 else 'base', key)
            tile.paste(im, (-7, -30), im)
            tones.paste(tile, (i*232, 36+j*160))
            title(tones, (i*232+80, 10), key.upper(), WARM)
    tones.save(HERE/'skin.png')

    phases = Image.new('RGB', (1280, 40+160*5), TITLE_BG)
    title(phases, (16, 9), 'P09   /   STEEL AND LIGHT     +     SHORTENING    /    RELEASE    /    WARD OFF AT 310 ms', WARM, 15)
    for j, (weapon, shots) in enumerate([
        ('gatebreaker_edge', ['A-48','A-86','A-110','A-128.5','A-216']),
        ('watchman_blade', ['S-235','S-280','S-317','S-343','S-420']),
        ('tempered_blade', ['S-235','S-280','S-317','S-343','S-420']),
        ('worn_sword', ['D-0','D-80','D-150','D-270','D-310']),
        ('none', ['D-0','D-80','D-150','D-270','D-310'])]):
        for i, key in enumerate(shots):
            tile = Image.new('RGB', (256,160), BG if j % 2 == 0 else BG2)
            im = render(FRAMES[key], weapon, 'sleeve' if j == 1 else 'base')
            tile.paste(im, (0,-30), im)
            title(tile, (9, 9), key+' ms', ACCENT, 12)
            phases.paste(tile, (i*256, 40+j*160))
    phases.save(HERE/'phases.png')


if __name__ == '__main__':
    review()
