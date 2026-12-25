"""Build the portable viewer and lossless station crops from the adjacent map package."""
from pathlib import Path
from base64 import b64encode
import hashlib
import io
import json
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont, ImageColor, ImageChops

HERE = Path(__file__).resolve().parent
SRC = HERE / 'src'
MAP = HERE.parent / 'districts-v02'
OUT = HERE / '.check' if '--draft' in sys.argv else HERE
OUT.mkdir(exist_ok=True)
W, H = 640, 360
INK, GOLD, LIGHT, MUTED = '#16242c', '#ffce80', '#fff0d5', '#bdd0c5'
FONTS = Path('C:/Windows/Fonts')


def text(name):
    return (SRC / name).read_text('utf-8')


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ('msyhbd.ttc' if bold else 'msyh.ttc')), size)


# Relative to the actual foot. Pixel rectangles keep marker edges and crop data distinct.
MARKER = [
    [-10,-3,21,7,INK], [-7,-5,15,11,INK], [-8,-2,17,5,LIGHT], [-6,-4,13,9,LIGHT],
    [-6,-1,13,3,INK], [-4,-2,9,5,INK], [-1,-1,3,3,'#51ffe1'],
    [-8,-19,17,5,INK], [-6,-14,13,2,INK], [-4,-12,9,2,INK], [-2,-10,5,2,INK],
    [-6,-17,13,2,'#51ffe1'], [-4,-15,9,2,'#51ffe1'], [-2,-13,5,2,'#51ffe1'], [0,-11,1,2,LIGHT]
]


def write_page(world_bytes, town):
    def safe_json(value):
        return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    html = (text('view.html').replace('__LENS__',text('lens.js')).replace('__UI__',text('ui.js'))
            .replace('__MARKER__',safe_json(MARKER)).replace('__TOWN__',safe_json(town))
            .replace('__PNG__',b64encode(world_bytes).decode('ascii')))
    assert b64encode(world_bytes).decode('ascii') in html
    (OUT / 'index.html').write_text(html, encoding='utf-8')


def crop(world, f):
    x, y = f['left'], f['top']
    return world.crop((x, y, x + W, y + H))


def write_views(world, data):
    views = OUT / 'views'
    views.mkdir(exist_ok=True)
    pad, header, caption = 16, 66, 40
    cols = 3
    rows = (len(data['sites']) + cols - 1) // cols
    width = cols*(W + pad) + pad
    sheet = Image.new('RGB',(width,header + rows*(H + caption + pad)),INK)
    draw = ImageDraw.Draw(sheet)
    draw.text((pad,27),'暮铃镇  /  铃庭环街',font=font(27,True),anchor='lm',fill=LIGHT)
    draw.text((width-pad,28),f'全镇 {world.width} × {world.height}    /    每格 640 × 360 原寸    /    环线 {round(data["length"])} 像素',font=font(18),anchor='rm',fill=MUTED)
    for i, site in enumerate(data['sites']):
        x = pad + (i % cols)*(W + pad)
        y = header + (i // cols)*(H + caption + pad)
        frame = crop(world,site)
        filename = f'{i+1:02}-{site["id"]}.png'
        assert Path(filename).name == filename
        frame.save(views / filename)
        site['view'] = f'views/{filename}'
        draw.line((x,y,x+W-1,y),fill='#486163')
        draw.text((x,y+19),f'{i+1:02}   {site["label"]}',font=font(19,True),anchor='lm',fill=GOLD)
        draw.text((x+W,y+19),f'脚点  {site["x"]}, {site["y"]}     路程  {round(site["travel"])} px',font=font(15),anchor='rm',fill=MUTED)
        sheet.paste(frame,(x,y+caption))
    sheet.save(OUT / 'stations.png')
    with Image.open(OUT / 'stations.png') as saved:
        for i, site in enumerate(data['sites']):
            x = pad + (i % cols)*(W + pad)
            y = header + (i // cols)*(H + caption + pad) + caption
            with Image.open(OUT / site['view']) as still:
                assert still.size == (W, H)
                assert ImageChops.difference(still, crop(world, site)).getbbox() is None
                assert ImageChops.difference(still, saved.crop((x,y,x+W,y+H))).getbbox() is None


def write_tour(world, frames, interval):
    # One palette for the entire journey keeps still textures from changing hue.
    palette = world.quantize(colors=248, dither=Image.Dither.NONE)
    accents = [INK, GOLD, LIGHT, MUTED, '#51ffe1', '#41555c', '#56746c', '#f9e0a3']
    colors = palette.getpalette()[:744] + [v for c in accents for v in ImageColor.getrgb(c)]
    palette.putpalette(colors)
    palette_world = world.quantize(palette=palette, dither=Image.Dither.NONE)
    label_font = font(14,True)
    labels = {}
    sequence = []
    for f in frames:
        frame = crop(palette_world,f)
        draw = ImageDraw.Draw(frame)
        for dx,dy,w,h,color in MARKER:
            x, y = f['px'] + dx, f['py'] + dy
            draw.rectangle((x,y,x+w-1,y+h-1),fill=248+accents.index(color))
        title = ('前往 ' if f['moving'] else '到达 ') + f['label']
        if title not in labels:
            bar = Image.new('RGB',(116,28),INK)
            ImageDraw.Draw(bar).text((58,13),title,font=label_font,fill=LIGHT if f['moving'] else GOLD,anchor='mm')
            labels[title] = bar.quantize(palette=palette,dither=Image.Dither.NONE)
        frame.paste(labels[title],(10,10))
        draw.rectangle((10,38,125,40),fill=253)
        draw.rectangle((10,38,10+round(115*f['progress']),40),fill=249)
        sequence.append(frame)
    path = OUT / 'tour.gif'
    sequence[0].save(path,save_all=True,append_images=sequence[1:],duration=interval,loop=0,
                     disposal=1,optimize=False,palette=bytes(colors))
    duration = 0
    with Image.open(path) as result:
        assert result.size == (W,H)
        count = result.n_frames
        for i in range(count):
            result.seek(i)
            expected = sequence[duration//interval].convert('RGB')
            assert ImageChops.difference(result.convert('RGB'),expected).getbbox() is None
            duration += result.info['duration']
        assert duration == len(sequence)*interval
    return {'frames':count,'samples':len(sequence),'ms':duration,'intervalMs':interval,'bytes':path.stat().st_size}


def build():
    payload = (MAP / 'sites.json').read_bytes()
    source = (MAP / 'world.png').read_bytes()
    town = json.loads(payload)
    with Image.open(io.BytesIO(source)) as image:
        assert image.size == (town['width'], town['height'])
        assert image.convert('RGBA').getchannel('A').getextrema() == (255,255)
        world = image.convert('RGB')
    script = text('lens.js') + '\n' + text('tour.js')
    data = json.loads(subprocess.check_output(['node','-e',script], input=payload))
    write_page(source,town)
    write_views(world,data)
    frames = data.pop('frames')
    if '--page-only' not in sys.argv:
        data['gif'] = write_tour(world,frames,data.pop('interval'))
    data['sha256'] = {name:hashlib.sha256(raw).hexdigest() for name,raw in [('world.png',source), ('sites.json',payload)]}
    (OUT/'checks.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{len(data["sites"])} stations, {data["count"]} ticks, {len(frames)} GIF samples, {data["length"]:.2f}px')


if __name__ == '__main__':
    build()
