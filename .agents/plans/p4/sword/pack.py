"""Pack the project's approved movement and original H11/E1/S1 artwork for the practice room."""
from pathlib import Path
from PIL import Image

here = Path(__file__).resolve().parent
art = here.parents[2] / 'art'
out = here / 'Resources/P4/sword'
out.mkdir(exist_ok=True, parents=True)
actors = art / 'swordsman/2026-12-25'
env = art / 'production-v1'

knight = Image.new('RGBA', (2048, 1536))
sheet = Image.open(actors / 'outfit-motion-v01/both.png')
for index, src in enumerate([38, 39, 40, 41, 42, 43, 38, 39] + [24, 26, 28, 30, 31, 33, 35, 37]):
    x, y = (src % 8) * 256, (src // 8) * 192
    knight.paste(sheet.crop((x, y, x+256, y+192)), (index % 8 * 256, index // 8 * 192))

# Strike key at index 7 in each 16-pose set (horizontal, pursuit, heavy).
attacks = [
    ('H7', '000 080 145 176 200 215 235 249 260 285 315 350 373 420 472 520'),
    ('H8', '000 032 062 078 090 110 120 128.5 149 175 188 216 256 280 340 380'),
    ('H9', '000 065 115 160 215 256 307 343 353 383 420 447 477 502 550 575'),
]
for n, (pose, frames) in enumerate(attacks):
    for i, ms in enumerate(frames.split()):
        im = Image.open(actors / 'H11/parts' / pose / ms / 'Full.png')
        assert im.size == (256, 192) and im.getbbox()
        knight.paste(im, (i % 8 * 256, (2 + 2 * n + i // 8) * 192))
knight.save(out / 'knight.png')
dummy = Image.new('RGBA', (640, 256))
for i in range(10):
    name = f'idle_{i:02d}' if i < 6 else f'hit_{i-6:02d}'
    im = Image.open(env / 'E1/frames' / (name + '.png'))
    assert im.size == (128, 128) and im.getbbox()
    dummy.paste(im, (128 * (i % 5), 128 * (i // 5)))
dummy.save(out / 'dummy.png')
stage = Image.open(env / 'S1/preview/battle_mountain.png').resize((597, 336), Image.Resampling.NEAREST)
stage = stage.crop((0, 48, 597, 315))
stage.save(out / 'mountain.png')
preview = stage.convert('RGBA')
preview.alpha_composite(knight.crop((1792, 384, 2048, 576)).resize((192,144),Image.Resampling.NEAREST),(183,78))
preview.alpha_composite(dummy.crop((128,128,256,256)).resize((96,96),Image.Resampling.NEAREST),(325,126))
fx = Image.open(here.parent / 'slash/Resources/P4/slash/skills.png').convert('RGBA')
assert fx.size == (768, 1280)
preview.alpha_composite(fx.crop((128,0,256,128)).resize((146,134),Image.Resampling.NEAREST),(299,104))
preview.save(here / 'stage-preview.png')
