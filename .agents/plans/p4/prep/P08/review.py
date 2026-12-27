"""Static and moving paper proofs, composed exclusively from published layers."""
from functools import cache
from PIL import Image, ImageDraw, ImageFont, ImageOps

from source import OUT, SWORDS, load, read, stack

INDEX = read(OUT / 'index.json')
FRAMES = {f['id']: f for f in INDEX['frames']}
PALETTE = read(OUT / 'palette.json')
TINTS = [x['id'] for x in PALETTE['tones']]
BG = '#172133'
PANEL = '#344863'
WARM = '#ffc47d'
BRIGHT = '#eef6ff'
FONT = 'C:/Windows/Fonts/msyh.ttc'
N = Image.Resampling.NEAREST


@cache
def font(size):
    return ImageFont.truetype(FONT, size)


def label(page, xy, text, size=16, fill=BRIGHT):
    ImageDraw.Draw(page).text(xy, text, fill=fill, font=font(size))


def dyed(im, path, tone):
    runs = PALETTE['masks']['swordsman']['P08/' + path]
    table = PALETTE['maps']['swordsman'][tone]
    ink = im.load()
    for start, count in zip(runs[::2], runs[1::2]):
        for i in range(start, start+count):
            x, y = i % 256, i // 256
            src = '#' + bytes(ink[x, y][:3]).hex()
            ink[x, y] = (*bytes.fromhex(table[src][1:]), 255)
    return im


def frame(code, look, sword, tone='original', left=False):
    f = FRAMES[code]
    s = f['sleeves'][look]
    weapon = f['weapons'][sword]['image']
    layers = []
    for path in (f['body'], s['back'], weapon, s['front'], f['hands']):
        im = load(OUT / path)
        if tone != 'original' and path != weapon:
            dyed(im, path, tone)
        layers.append(im)
    actor = stack(*layers)
    return ImageOps.mirror(actor) if left else actor


def tile(page, im, xy, crop, scale=1):
    im = im.crop(crop)
    if scale != 1:
        im = im.resize((round(im.width*scale), round(im.height*scale)), N)
    x, y = xy
    pen = ImageDraw.Draw(page)
    pen.rectangle((x, y, x+im.width-1, y+im.height-1), PANEL)
    ground = y + round((180-crop[1])*scale)
    if y <= ground < y + im.height:
        pen.line((x, ground, x+im.width-1, ground), '#5d728d')
    page.paste(im, xy, im)


def contact_sheet():
    page = Image.new('RGB', (1152, 1144), BG)
    label(page, (20, 14), '暮铃镇  /  剑士移步', 27)
    label(page, (807, 25), 'P08   ·   原格 1×    /    每列只换武器', 17, WARM)
    for j, item in enumerate(INDEX['weapons']):
        label(page, (167 + j*197, 68), item['name'], 17)
    for i, code in enumerate(['s1', 'w06', 'a09_3', 'r00', 'b07_2', 'p11_4']):
        f = FRAMES[code]
        y = 102 + i*154
        label(page, (20, y+33), f['name'].split()[0], 21, WARM)
        label(page, (20, y+64), code, 16)
        label(page, (20, y+92), '宽袖' if i%2 else '短衫', 15)
        for j, sword in enumerate(SWORDS + ['none']):
            tile(page, frame(code, ['base', 'sleeve'][i%2], sword), (146+j*197, y), (24, 40, 216, 188))
    label(page, (20, 1054), '镇内 7/16', 18, WARM)
    for j, sword in enumerate(SWORDS + ['none']):
        for left in [False, True]:
            crop = (32, 16, 240, 192) if not left else (16, 16, 224, 192)
            tile(page, frame('w02', 'sleeve', sword, left=left), (146+j*197+95*int(left), 1039), crop, 7/16)
    page.save(OUT / 'compare.png')


def near():
    page = Image.new('RGB', (1296, 1118), BG)
    label(page, (20, 16), '握柄与袖口  /  4×', 25)
    label(page, (887, 23), '掌心遮柄   ·   空手补底   ·   皮肤选区', 18, WARM)
    for i, code in enumerate(['w11', 'a00_3', 'r04']):
        f = FRAMES[code]
        x, y = f['gripMain']
        for j, sword in enumerate(SWORDS + ['none']):
            tile(page, frame(code, ['base', 'sleeve'][j%2], sword),
                 (16+j*254, 74+i*213), (x-30, y-22, x+32, y+30), 4)
    for j, tone in enumerate(TINTS):
        tile(page, frame('p00_4', 'base', 'none', tone), (16+j*211, 733), (97, 68, 165, 184), 3)
        label(page, (26+j*211, 1084), PALETTE['tones'][j]['name'], 16, WARM)
    page.save(OUT / 'details.png')


def moving():
    # Source-rate loop; change loadout on a moving step, never reset the pose.
    pages, delays = [], []
    for i in range(24):
        page = Image.new('RGB', (784, 340), BG)
        code = f'w{i:02}'
        label(page, (14, 6), '镇内移步     /     同步换剑', 19)
        label(page, (603, 9), INDEX['weapons'][i//5]['name'], 17, WARM)
        for left in [False, True]:
            actor = frame(code, 'sleeve' if left else 'base', (SWORDS+['none'])[i//5],
                          'bronze' if left else 'original', left)
            tile(page, actor, (6 + int(left)*389, 44), (32, 44, 224, 188), 2)
        pages.append(page)
        delays.append(FRAMES[code]['durationMs'])
    pages[0].save(OUT / 'walk.apng', format='PNG', save_all=True, append_images=pages[1:],
                  duration=delays, loop=0)


if __name__ == '__main__':
    contact_sheet()
    near()
    moving()
