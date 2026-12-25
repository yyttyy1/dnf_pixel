"""Inspect existing PNGs and v03 calibration; write H1 reference sheets only."""
from pathlib import Path
import csv
import hashlib
import json
from PIL import Image, ImageChops, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[4]
SRC = ROOT / 'Assets/Art/Characters/Swordsman'
IDENTITY = OUT.parent / 'basic-v1/identity'
CAL = OUT.parent / 'horizontal-draw-v2/model/v03/calibration.json'
inputs = {}


def track(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    inputs[path.relative_to(ROOT).as_posix()] = digest
    return digest


def load(path):
    track(path)
    return Image.open(path).convert('RGBA')


def frames(folder, name, count):
    return [load(SRC / folder / f'{name}_{i}.png') for i in range(count)]


hero = frames('IdleV2', 'hero_idle', 6)
shoulder = frames('ShoulderIdleV1', 'hero_shoulder', 4)
old = frames('Idle', 'swordsman_idle', 4)
V, S, L = hero[0], shoulder[0], old[0]
track(CAL)
cal = json.loads(CAL.read_text(encoding='utf-8'))
assert cal['sha256'] == track(SRC / 'IdleV2/hero_idle_0.png')
projection = {k: [round(x-64, 5), round(y-64, 5)]
              for k, (x, y) in cal['idle']['views']['game'].items()}
face, expr, head = [load(IDENTITY / (stem + '.png'))
                    for stem in ('face-base', 'expression', 'head')]
assert Image.alpha_composite(face, expr).tobytes() == head.tobytes()
assert V.size == S.size == (128, 128) and L.size == (64, 64)
assert V.tobytes() == S.tobytes()


def compare(a, b):
    delta = ImageChops.difference(a, b)
    bbox = delta.getbbox(alpha_only=False)
    n = sum(bool(r | g | b | alpha) for r, g, b, alpha in delta.get_flattened_data())
    return {'pixels': n, 'bbox_exclusive': bbox}


prov = SRC / 'IdleV2/provenance.json'
track(prov)
mapping = json.loads(prov.read_text(encoding='utf-8'))['basePoseIndices']
deltas = [dict(IdleV2=i, ShoulderIdleV1=j, **compare(hero[i], shoulder[j]))
          for i, j in enumerate(mapping)]
assert [d['pixels'] for d in deltas] == [0, 0, 0, 108, 112, 0]


def band_bottom(im, left, right):
    return im.crop((left, 0, right, im.height)).getbbox()[3]


def measure(im):
    # Separate x probes avoid interpreting the blade as the far boot.
    bands = [(50, 60), (76, 83), (70, 74)] if im.width == 128 else [(25, 33), (35, 43), (59, 62)]
    return dict(canvas=im.size, bbox_exclusive=im.getbbox(),
                bottom_exclusive=[band_bottom(im, *b) for b in bands])


stats = {k: [measure(i) for i in frameset]
         for k, frameset in [('IdleV2', hero), ('ShoulderIdleV1', shoulder), ('Idle', old)]}
assert measure(V)['bottom_exclusive'] == [116, 115, 120]
assert measure(L)['bottom_exclusive'] == [59, 59, 59]

# Dark → light. These are original pixel locations, not a quantized image.
# H/E follow the existing identity palette. Other ramps are candidate samples.
ramps = [
    ('H1', '头部', '白发', [(55,40), (56,40), (44,36), (62,40), (54,10)]),
    ('H2', '头部', '脸底', [(58,45), (66,40), (57,48), (70,40), (68,37)]),
    ('E1', '表情', '眼睛', [(63,46), (64,47), (62,49), (64,52), (61,49)]),
    ('E2', '表情', '嘴 / 鼻', [(70,57), (74,53)]),
    ('U1', '上身', '短衣', [(76,77), (56,74), (60,70), (58,76), (62,71)]),
    ('U2', '上身', '内衫', [(74,78), (72,75), (73,78), (68,76), (67,76)]),
    ('U3', '上身', '手臂', [(55,72), (56,69), (47,85), (56,66), (54,71)]),
    ('U4', '上身', '护腕', [(45,78), (80,75), (47,78), (49,78), (47,80)]),
    ('L1', '下身', '腰带', [(56,83), (76,83), (73,83), (65,83), (71,83)]),
    ('L2', '下身', '短裤', [(56,90), (69,93), (61,92), (71,90), (61,96)]),
    ('L3', '下身', '短靴', [(51,105), (76,114), (72,106), (55,110), (54,113)]),
    ('W1', '武器', '剑柄', [(38,82), (40,83), (48,89), (40,81)]),
    ('W2', '武器', '护手', [(47,91), (51,91), (49,92), (51,90), (53,88)]),
    ('W3', '武器', '剑身', [(59,97), (52,94), (58,96), (55,94), (68,111)]),
]


def sample(code, pt):
    pixel = V.getpixel(pt)
    assert pixel[3] == 255, (code, pt)
    if code[0] in 'HE':
        layer = face if code[0] == 'H' else expr
        assert layer.getpixel((pt[0]-35, pt[1]-8)) == pixel, (code, pt)
    return '#%02X%02X%02X' % pixel[:3]


BG, TILE, LIGHT, SUB, MINT, GOLD = '#101B2C','#1A2A40','#F4F1E8','#ACC0D8','#7FE8CE','#FFCD85'


def label(draw, x, y, text, size=17, color=LIGHT, bold=False):
    name = 'msyhbd.ttc' if bold else 'msyh.ttc'
    draw.text((x,y), text, fill=color, font=ImageFont.truetype('C:/Windows/Fonts/'+name, size))


def swatches():
    sheet = Image.new('RGB', (1016, 960), BG)
    d = ImageDraw.Draw(sheet)
    label(d,32,21,'五件用色标尺',31,LIGHT,True)
    label(d,784,29,'H1    /    IdleV2 · 0',20,MINT,True)
    label(d,32,75,'左暗右亮     /     原像素取色，保留 RGB 原值。眼睛末格为眼白，腰带末格为带扣，嘴和鼻分别取样。',17,SUB)
    rows = []
    for i,(code,part,region,pts) in enumerate(ramps):
        y = 125 + i*56
        if i in (0,2,4,8,11):
            d.line((32,y-6,984,y-6), '#42536B')
            label(d,32,y+9,part,18,MINT,True)
        label(d,106,y+10,code,17,SUB)
        label(d,146,y+9,region,17)
        for j,pt in enumerate(pts,1):
            x = 240 + (j-1)*150
            color = sample(code, pt)
            rows.append([f'{code}.{j}',part,region,*pt,color])
            d.rectangle((x,y,x+143,y+43),color)
            r,g,b,_ = V.getpixel(pt)
            text = '#101723' if (r*299+g*587+b*114)>132000 else '#FFFFFF'
            label(d,x+30,y+10,color,17,text,True)
    label(d,32,919,f'共 {len(rows)} 个样点   ·   坐标见 palette.csv。用于 H7 首帧校色，未对母图执行减色。',16,SUB)
    sheet.save(OUT/'palette.png')
    with (OUT/'palette.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.writer(f)
        w.writerow(['sample_id','part','region','source_x','source_y','hex_srgb'])
        w.writerows(rows)


def overlays():
    # Same pixel scale. Separate the pivot alignment from sole registration.
    common = Image.new('RGBA',(128,160))
    common.paste(V,(0,0))
    legacy = Image.new('RGBA',common.size)
    legacy.paste(L,(32,96))
    pivot = Image.blend(common,legacy,.5)
    # Image.blend on straight RGBA darkens single-source edges; restore their RGB.
    for x in range(pivot.width):
        for y in range(pivot.height):
            a,b = common.getpixel((x,y)),legacy.getpixel((x,y))
            if a[3] != b[3]:
                pivot.putpixel((x,y), (a if a[3] else b)[:3]+(128,))
    pivot.save(OUT/'pivot-1x.png')
    feet=Image.new('RGBA',V.size)
    feet.paste(L,(32,57))
    # Compare extents: shared, current-only, old-only. No new frame art.
    mask = Image.new('RGBA', V.size)
    for im in (V,feet):
        assert set(im.getchannel('A').get_flattened_data()) == {0,255}
    colors = {(True,True):(243,241,233,255), (True,False):(127,232,206,255),
              (False,True):(255,205,133,255), (False,False):(0,0,0,0)}
    mask.putdata([colors[bool(a[3]),bool(b[3])] for a,b in
                  zip(V.get_flattened_data(),feet.get_flattened_data())])
    mask.save(OUT/'soles-1x.png')
    compare_strip = Image.new('RGBA',(4*128,128))
    for i,im in enumerate((Image.blend(V,S,.5),feet,mask,Image.blend(hero[4],shoulder[2],.5))):
        compare_strip.paste(im,(128*i,0))
    compare_strip.save(OUT/'overlays-1x.png')
    return mask


def review(mask):
    plate=Image.new('RGB',(1200,726),BG)
    d=ImageDraw.Draw(plate)
    label(d,32,20,'三版待机  /  身份与落点',30,LIGHT,True)
    label(d,32,71,'同一像素比例，检查图统一最近邻 ×4。右侧只平移旧稿对齐近靴。',18,SUB)
    label(d,931,35,'H1     /     32 PPU',21,MINT,True)
    def place(im, x, y, scale=4):
        enlarged=im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
        plate.paste(enlarged,(x,y),enlarged)
    for n,(caption,sub) in enumerate([
            ('01    IdleV2 · 0','实线：可见下界   /   圈：估计点'),
            ('02    ShoulderIdleV1 · 0','与左图首帧相同   /   RGBA 差值 0'),
            ('03    Idle · 0','原始 64 × 64   /   仅供差异比对'),
            ('04    鞋底对齐','绿：现稿   金：旧稿   白：重合')]):
        x=30+288*n
        d.rectangle((x,110,x+275,684),TILE)
        label(d,x+12,122,caption,19,LIGHT,True)
        label(d,x+12,156,sub,15,SUB)
    for x,im,box in [(30,V,(30,4,98,124)),(318,S,(30,4,98,124)),
                     (606,L,(0,0,64,64)),(894,mask,(30,4,98,124))]:
        if im==L:
            place(im,x+10,414)
        else:
            place(im.crop(box),x+2,202)
    for x in (30,318,606,894):
        d.line((x+9,650,x+266,650),MINT,1)
    for x1,x2,y in [(50,59,116),(76,83,115),(70,74,120)]:
        d.line((32+(x1-30)*4,186+y*4,32+(x2-30)*4,186+y*4),GOLD,2)
    for x,y in [projection[k] for k in ('shoulder.R','shoulder.L','hip.R','hip.L','Grip_Main')]:
        px,py=32+(x-30)*4,186+y*4
        d.ellipse((px-6,py-6,px+6,py+6),outline=GOLD,width=2)
    label(d,623,209,'相同眼位比较   /   ×6',16,MINT)
    for i,(title,im) in enumerate([('肩扛 2',shoulder[2]),('新版 3',hero[3]),('新版 4',hero[4])]):
        label(d,618,257+i*60,title,15,SUB)
        place(im.crop((56,46,85,55)),691,244+i*60,6)
    plate.save(OUT/'review.png')


def main():
    swatches()
    mask = overlays()
    review(mask)
    report = dict(source_sha256=inputs, bottom_order=['screen_left_boot','screen_right_boot','sword'],
                  frames=stats, shoulder_comparison=deltas,
                  head_layer_difference=compare(Image.alpha_composite(face,expr),head),
                  head_vs_source_crop=compare(head,V.crop((35,8,92,63))),
                  model_estimate_idle_in_128=projection)
    (OUT/'measurements.json').write_text(json.dumps(report, indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
