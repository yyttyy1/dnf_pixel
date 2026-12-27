"""Full-colour, nearest-neighbour comparisons using the real J26 base and 06B strip."""
import json
import os
from PIL import Image, ImageDraw, ImageFont

from build import stage
from motion import COUNT, OUT, TICK, TMP

REVIEW = OUT / 'review'
FONT = os.environ.get('P62_FONT', 'C:/Windows/Fonts/msyhbd.ttc')
NEAREST = Image.Resampling.NEAREST


def text(im, pos, label, size, color='#f4deac', anchor='lm'):
    ImageDraw.Draw(im).text(pos, label, font=ImageFont.truetype(FONT, size), fill=color, anchor=anchor)


def cells(path):
    im = Image.open(path).convert('RGBA')
    return [im.crop((64 * i, 0, 64 * (i + 1), 64)) for i in range(COUNT)]


def street(ground, actor):
    # Cropped from J26 pixels, with the same 2x HUD rects as ResidentStreet.Draw.
    x, y = 156, 186
    scene = ground.crop((756 - 78, 676 - 93, 756 + 78, 676 + 19)).resize((312, 224), NEAREST)
    shade = Image.new('RGBA', scene.size)
    for w, h, dy in [(40, 8, -5), (52, 4, -3)]:
        ImageDraw.Draw(shade).rectangle((x - w // 2, y + dy, x + w // 2 - 1, y + dy + h - 1), (55, 35, 37, 82))
    scene.alpha_composite(shade)
    scene.alpha_composite(actor.resize((128, 128), NEAREST), (x - 64, y - 116))
    ImageDraw.Draw(scene).rectangle((x - 51, y - 150, x + 50, y - 119), fill='#34252a', outline='#dab27a')
    text(scene, (x, y - 135), '青棠', 20, anchor='mm')
    return scene


def page(a, b, info):
    page = Image.new('RGBA', (1216, 648), '#201d2d')
    text(page, (22, 35), '青棠    /    南门礼卫', 27)
    text(page, (1194, 35), '常服与节装 同一拍   ·   24 格 × 120 ms', 17, '#c6c0cc', 'rm')
    for j, (f, cue) in enumerate([(0, '守门'), (5, '抬盾'), (9, '眨眼'), (13, '举剑'), (19, '收势'), (23, '归位')]):
        x = 17 + 198 * j
        text(page, (x + 96, 83), f'{f:02}   {cue}', 16, '#d7bfad', 'mm')
        for k, person in enumerate((a[f], b[f])):
            y = 103 + k * 203
            field = Image.new('RGBA', (192, 192), '#e5d5b4' if k == 0 else '#c6c6bd')
            field.alpha_composite(person.resize((192, 192), NEAREST))
            line = ImageDraw.Draw(field)
            line.line((8, 174, 183, 174), fill='#96836b')
            line.line((96, 174, 96, 181), fill='#786047')
            text(field, (182, 182), '06B' if k else '06A', 12, '#594651', 'rm')
            page.paste(field, (x, y))
        # Show the actual gauntlet/wrist and shield socket, with no overlay on the main art.
        for k, (slot, region) in enumerate([('shoulder', (9, 28, 31, 50)), ('grip', (36, 32, 58, 54))]):
            cut = a[f].crop(region).resize((88, 88), NEAREST)
            base = Image.new('RGBA', (88, 88), '#ccba9b')
            base.alpha_composite(cut)
            u, v = info['frames'][f]['sockets'][slot]
            u, v = (round(u) - region[0]) * 4, (round(v) - region[1]) * 4
            ImageDraw.Draw(base).rectangle((u - 2, v - 2, u + 5, v + 5), outline='#39fff9')
            page.paste(base, (x + k * 104, 510))
    text(page, (608, 622), '上排 06A 节装    /    中排 06B 常服    /    下排 06A 盾肩、握剑接点    ·    基线为鞋底下缘', 16, '#c6c0cc', 'mm')
    page.convert('RGB').save(REVIEW / 'poses.png')


def animate(name, frames):
    frames[0].save(REVIEW / name, save_all=True, append_images=frames[1:], duration=TICK, loop=0)


def main():
    stage()
    a, b = cells(OUT / 'atlas/06A.png'), cells(TMP / '06B.png')
    info = json.loads((OUT / 'timing/06A.json').read_text('utf8'))
    page(a, b, info)
    ground = Image.open(TMP / 'town_base.bytes').convert('RGBA')
    # Two full cycles; 06A appears at phase 03, then 06B returns without a clock reset.
    animate('switch.png', [street(ground, (a if 12 <= i < 36 else b)[(i + 15) % COUNT]) for i in range(COUNT * 2)])
    duo = []
    for i in range(COUNT):
        frame = Image.new('RGBA', (138, 70), '#262434')
        for j, actor in enumerate((b[i], a[i])):
            field = Image.new('RGBA', (66, 66), '#d0c9b6' if j == 0 else '#ebdabd')
            field.alpha_composite(actor, (1, 1))
            frame.paste(field, (2 + 68 * j, 2))
        duo.append(frame.resize((552, 280), NEAREST))
    animate('costumes.png', duo)


if __name__ == '__main__':
    main()
