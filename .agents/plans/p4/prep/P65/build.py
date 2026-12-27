"""Bake file:// resources from the pinned J26 candidate. No game installation required."""
import base64
import hashlib
import io
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
J26 = HERE.parents[3] / 'tmp/p4-j26'
TEMP = HERE.parents[3] / 'tmp/p4-prep-p65'
P35 = HERE.parent / 'P35'
RES = 'Assets/Campaign/Runtime/Features/residents/'
LOCK = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
PINS = {
    'P35/studio.js': '39d6f2f0f6c347873a77896de084b81a576c86309cb042110979a5dbe33ca540',
    'P35/stage.png': 'b9f21b64b46a4385df2f9c4c263c38a7d4efbc34af858921db323f59757461d0',
    'P35/browser.mjs': '1f8ed0847b07cf3a349d3be66a7658df2e34ccba765bb7f18ffa2ec6eafa876c',
    'P51/protocol.md': '5dd9d493a12b4ccbf90a9c4f103f7b224e8837d23649d3341be569e1a9d8bb71',
    'P51/verify_packs.py': '0d7bebeeba2972746c2311aab7848c7142a485928499e202573a40a9080bd74f',
    'P51/Runtime/Features/residents/ResidentModStore.cs': '67499b19d68ee0336d353da52c946dd57bbb6701fe0f35c21bfb479edaed9493',
}

# Original dyes. Ramps run from the inky fold to the lit edge. Each column is
# an independent source pigment; there is no HSV filter over skin or scenery.
DESIGNS = [
    ('granny', '03B', '桂婆婆', 'ginkgo-tea', '银杏茶', [
        ('头巾', '421936 862038 bb2b3c eb443d ff7750', '172839 174044 19605c 239579 6fd198'),
        ('长衫', '3e315d 635286 9576ae c9a1cf', '502d43 913f42 c56545 ffad63')]),
    ('smith', '01A', '严砧', 'cobalt-forge', '淬蓝', [
        ('头带', '421936 862038 bb2b3c eb443d ff7750', '201f42 243667 25509c 327cda 72d9fa'),
        ('锤面', '53607e 8194aa b8d2d8 f1ffff', '693748 b25a39 f39b4b ffe6a2')]),
    ('bard', '02B', '栖笛', 'lyric-plum', '梅子调', [
        ('发色', '171e40 252f59 384d7e 4a72a1 79abc8', '271735 432041 74355a a55078 ea8f99'),
        ('羽饰', '81244d b5385d eb5b78 ff98a0', '1a5053 14857b 35c9a0 b1f9c4')]),
    ('mage', '04A', '璃灯', 'tide-glass', '潮汐琉璃', [
        ('尖帽', '271944 452260 66318f 8e4ac0 c27de5 f4b7ff', '121e3f 16315c 12507f 167fa8 54c9da c0ffdc'),
        ('袍袖', '3e315d 635286 9576ae c9a1cf', '1d3157 245781 4e90aa 91e6d5')]),
    ('mayor', '05B', '庄伯', 'wisteria-letter', '藤花来信', [
        ('披肩', '421936 862038 bb2b3c eb443d', '281e49 52357d 8854b2 ba8ae9'),
        ('衣摆', '192b3a 18454a 17615a 258979 53c096', '312641 5f3541 99513c c58048 f3be61')]),
    ('guard', '06B', '青棠', 'rowan-guard', '绯果巡夜', [
        ('衣带', '192b3a 18454a 17615a 258979 53c096', '341935 662238 a82f42 df483d ff9459'),
        ('发色', '292946 393d5b 545876 737d93', '302245 56395c 865571 b88183')]),
]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, digest):
    raw = path.read_bytes()
    if sha(raw) != digest:
        raise ValueError(f'Input changed: {path}')
    return raw


def inputs():
    listing = read(J26 / 'candidate.sha256', LOCK).decode('utf8').splitlines()
    candidate = {s[66:]: s[:64] for s in listing}
    pins = {key: read(HERE.parent / key, digest) for key, digest in PINS.items()}
    sources = [RES + 'ResidentStreet.cs', RES + 'ResidentStories.cs'] + [
        f'Assets/Resources/P4/idle/{skin}.png' for _, skin, *_ in DESIGNS]
    raw = {key: read(J26 / 'Project' / key, candidate[key]) for key in sources}
    sheets = {}
    for actor, skin, name, *_ in DESIGNS:
        data = raw[f'Assets/Resources/P4/idle/{skin}.png']
        assert f'"{actor}" => "{skin}"'.encode() in raw[RES + 'ResidentStreet.cs']
        assert f'("{actor}", "{name}"'.encode() in raw[RES + 'ResidentStories.cs']
        assert f'| {actor} | {skin} | {sha(data)} |'.encode() in pins['P51/protocol.md']
        sheets[skin] = data
    return pins, raw, sheets


def dyes(groups):
    return [dict(label=label, source=src.split(), target=dst.split()) for label, src, dst in groups]


def color(code):
    return (*bytes.fromhex(code), 255)


def design(raw, actor, groups):
    sheet = Image.open(io.BytesIO(raw)).convert('RGBA')
    assert sheet.size == (1536, 64) and set(sheet.getchannel('A').tobytes()) == {0, 255}
    table = {color(a): color(b) for group in groups for a, b in zip(group['source'], group['target'], strict=True)}
    assert table.keys() <= set(sheet.get_flattened_data())
    art = Image.new('RGBA', sheet.size)
    art.putdata([table.get(pixel, pixel) for pixel in sheet.get_flattened_data()])
    marks = []
    if actor == 'granny':
        # The knot of the scarf moves by one pixel in both axes. Anchor every
        # stitch to the fabric and leave the two existing stars either side.
        inks = {'Y': 'ffdf67', 'W': 'fff9b9', 'O': 'ed943a'}
        fan = ['YW.YY', 'YYWYY', '.OYO.', '..O..', '...O.']
        for frame in range(24):
            x, y = next((i, j) for j in range(24) for i in range(frame*64, frame*64+64)
                        if sheet.getpixel((i, j)) == color('421936'))
            for dy, row in enumerate(fan):
                for dx, symbol in enumerate(row):
                    if symbol not in inks:
                        continue
                    pt = x - 1 + dx, y + 3 + dy
                    assert sheet.getpixel(pt) in table
                    art.putpixel(pt, color(inks[symbol]))
                    marks.append([pt[1]*1536 + pt[0], inks[symbol]])
    assert art.getchannel('A').tobytes() == sheet.getchannel('A').tobytes()
    return art, marks


def bake(out):
    pins, raw, sheets = inputs()
    out.mkdir(parents=True, exist_ok=True)
    atlas = Image.new('RGBA', (1536, len(DESIGNS)*64))
    records = []
    for row, (actor, skin, person, ident, name, recipe) in enumerate(DESIGNS):
        data = sheets[skin]
        groups = dyes(recipe)
        art, marks = design(data, actor, groups)
        atlas.paste(art, (0, row*64))
        records.append(dict(resident=actor, skin=skin, person=person, id=ident, name=name,
                            basis=sha(data), groups=groups, stitches=marks, row=row,
                            png=base64.b64encode(data).decode('ascii')))
    atlas.save(out / 'collection.png')
    (out / 'stage.png').write_bytes(pins['P35/stage.png'])
    studio = pins['P35/studio.js'].decode('utf8')
    helpers = [studio[studio.index('function canvas'):studio.index('async function prepare')],
               studio[studio.index('function zip'):studio.index('function archive')]]
    (out / 'assets.js').write_text("'use strict';\n// Generated by build.py. Canvas, image and ZIP helpers from P35.\n" +
        ''.join(helpers) + 'const residents=' + json.dumps(records, ensure_ascii=False, separators=(',', ':')) + ';\n',
        encoding='utf8', newline='\n')
    index = dict(count=24, w=64, h=64, foot=[32, 58], stepMs=120, action='idle',
                 rows=[{k: row[k] for k in ('row', 'resident', 'person', 'skin', 'id', 'name', 'basis')} for row in records])
    (out / 'collection.json').write_text(json.dumps(index, ensure_ascii=False, indent=2)+'\n', encoding='utf8', newline='\n')
    manifest = {'candidate.sha256': LOCK, **{key: sha(data) for key, data in raw.items()}, **PINS}
    (out / 'inputs.sha256').write_text(''.join(f'{digest}  {key}\n' for key, digest in manifest.items()), encoding='utf8', newline='\n')

    # Ship one directly usable folder; the other five can be exported from the page.
    sample = out / 'Mods/Residents/ginkgo-tea'
    sample.mkdir(parents=True, exist_ok=True)
    frames = [f'f{i:02}.png' for i in range(24)]
    first = records[0]
    spec = dict(schema=1, id=first['id'], name=first['name'], resident=first['resident'],
                skin=first['skin'], action='idle', basis=first['basis'], frames=frames)
    (sample/'resident.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2)+'\n', encoding='utf8', newline='\n')
    for frame, filename in enumerate(frames):
        atlas.crop((frame*64, 0, frame*64+64, 64)).save(sample/filename)


if __name__ == '__main__':
    bake(HERE)
