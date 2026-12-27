"""Review only: compare all six faces, both cuffs and mirrored grips at native and 4x."""
from PIL import Image, ImageDraw, ImageFont, ImageOps
from build import OUT, read, load
from verify import compose


def render(frame, sleeve, weapon, flip=False):
    pair = frame['sleeves'][sleeve]
    files = [frame['body'], pair['back'], frame['weapons'][weapon]['image'], pair['front'], frame['hands']]
    return compose([load(OUT / path) for path in files], flip)


def compare():
    data = read(OUT / 'index.json')
    frames = data['frames']
    names = {w['id']: w['name'] for w in data['weapons']}
    panel = Image.new('RGB', (1280, 832), '#141c2c')
    d = ImageDraw.Draw(panel)

    def text(x, y, words, size=18, color='#bac9df', anchor='lm'):
        face = 'msyhbd.ttc' if size >= 21 else 'msyh.ttc'
        d.text((x, y), words, font=ImageFont.truetype(face, size), fill=color, anchor=anchor)

    def tile(im, x, y, box, zoom=1):
        crop = im.crop(box)
        scaled = crop.resize((crop.width * zoom, crop.height * zoom), Image.Resampling.NEAREST)
        panel.paste(scaled, (x - scaled.width // 2, y), scaled)

    text(40, 46, '剑士  /  站街与转身', 30, '#fff3e1')
    text(1238, 46, '肩部呼吸与眨眼      1.68 秒一轮', 20, '#8be6d9', 'rm')
    for n, f in enumerate(frames):
        cx = 140 + 200 * n
        text(cx, 101, f"{f['ms']} ms", 19, '#ffda75', 'mm')
        image = render(f, 'base', 'tempered_blade')
        d.rectangle((cx - 97, 126, cx + 97, 356), fill='#485973')
        d.line((cx - 97, 245, cx + 97, 245), fill='#7186a1')
        tile(image, cx, 126, (88, 61, 168, 190))
        tile(image, cx, 257, (116, 101, 152, 125), 4)
        text(cx, 384, f"停留 {f['durationMs']} ms", 16, anchor='mm')
    text(42, 440, '同一帧换装', 23, '#fff3e1')
    text(210, 441, '左图  原装短衫朝右      右图  镶金宽袖朝左      下图  右手与握柄 4×', 18)
    for n, weapon in enumerate(['none'] + [k for k in names if k != 'none']):
        cx = 160 + 240 * n
        left = render(frames[2], 'base', weapon)
        right = render(frames[2], 'sleeve', weapon, True)
        d.rectangle((cx - 117, 480, cx + 117, 748), fill='#485973')
        d.line((cx - 117, 599, cx + 117, 599), fill='#7186a1')
        tile(left, cx - 52, 480, (88, 61, 168, 190))
        tile(right, cx + 52, 480, (88, 61, 168, 190))
        tile(ImageOps.mirror(right), cx, 618, (88, 131, 144, 163), 4)
        text(cx, 784, names[weapon], 19, '#ffda75', 'mm')
    panel.save(OUT / 'compare.png')


if __name__ == '__main__':
    compare()
