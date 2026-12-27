"""Pack a small cut of the project's original H11/S2/E3 frames for the two-bell encounter."""
from pathlib import Path
from PIL import Image, ImageOps

package = Path(__file__).resolve().parent
art = package.parents[2] / 'art'
dest = package / 'Resources/P4/duel'
dest.mkdir(exist_ok=True, parents=True)
nearest = Image.Resampling.NEAREST

def image(path):
    return Image.open(path).convert('RGBA')

tower = image(art / 'production-v1/S2/preview/available.png').resize((900, 506), nearest).crop((0, 152, 900, 469))
tower = Image.blend(tower, Image.new('RGBA', tower.size, '#191b36'), .40)
tower.save(dest / 'tower.png')

sprites = Image.new('RGBA', (128*8, 96*4))
for row, (motion, ticks) in enumerate([
    ('H4', '000 050 110 160 220 270 330 380'),
    ('H7', '000 128 190 215 235 285 373 448'),
    ('H9', '000 115 185 256 317 353 420 502')
]):
    for col, tick in enumerate(ticks.split()):
        hero = image(art / 'swordsman/2026-12-25/H11/parts' / motion / tick / 'Full.png')
        sprites.paste(hero.resize((128, 96), nearest), (col*128, row*96))

for col in range(8):
    path = 'p2_idle/loop_%02d.png' % col if col < 6 else 'p2_wall_stun/stagger_%02d.png' % (col-6)
    boss = image(art / 'production-v1/E3/frames' / path).crop((32, 70, 224, 214)).resize((128,96), nearest)
    shell = ImageOps.colorize(ImageOps.grayscale(boss), '#121022', '#fff1ca', '#8460ae' if col < 6 else '#bb7346').convert('RGBA')
    shell.putalpha(boss.getchannel('A'))
    sprites.paste(shell, (col*128, 288))
sprites.save(dest / 'actors.png')

preview = tower.copy()
for x, y, row, col, flip, scale in [(450,265,3,0,False,2), (170,229,0,0,False,1), (730,301,0,4,True,1)]:
    cut = sprites.crop((128*col,96*row,128*col+128,96*row+96))
    if flip:
        cut = ImageOps.mirror(cut)
    preview.alpha_composite(cut.resize((128*scale,96*scale),nearest), (x-64*scale,y-52-90*scale))
preview.save(package/'preview.png')
