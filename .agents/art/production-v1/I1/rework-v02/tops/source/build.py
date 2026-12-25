"""From the repository root: python -B .agents/art/production-v1/I1/rework-v02/tops/source/build.py"""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
from PIL import Image, ImageColor, ImageChops, ImageFont, ImageDraw
from pixels import ART, U1, H7

BASE = Path(__file__).resolve().parent.parent
V1 = BASE.parents[1]
ROOT = V1.parents[3]
UI = V1.parent/'U1/ui.json'
HERO = V1.parents[1]/'swordsman/2026-12-25/H7/v02/palette.csv'
ITEM = ROOT/'Config/Item.csv'
CHECKS = BASE/'checks'
PALETTE = json.loads(UI.read_text('utf-8'))['palette']
NEAR = Image.Resampling.NEAREST


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def make_png():
    hero = {i['key']: i['hex_srgb'] for i in rows(HERO)}
    colors = {k: PALETTE[name] for k, name in U1.items()}
    colors.update({k: hero[name] for k, name in H7.items()})
    for key, code in ART.items():
        sprite = Image.new('RGBA', (24, 24))
        lines = code.strip().splitlines()
        assert len(lines) == 22
        for y, line in enumerate(lines, 1):
            assert list(map(len, line.split())) == [5, 6, 6, 5]
            for x, token in enumerate(''.join(line.split()), 1):
                if token != '.':
                    sprite.putpixel((x, y), ImageColor.getrgb(colors[token]) + (255,))
        sprite.save(BASE/'png'/f'{key}.png')


def editable():
    ase = Path(os.environ['LOCALAPPDATA'])/'Programs/Aseprite-1.3.18.2/aseprite.exe'
    proc = subprocess.run([ase, '-b', '--script-param', f'root={BASE}', '--script', BASE/'source/edit.lua'],
                          check=True, creationflags=subprocess.CREATE_NO_WINDOW, capture_output=True)
    assert b'2 names and all RGBA bytes verified' in proc.stdout, proc
    return proc.stdout.decode().strip()


def verify(items):
    report = {'sources': {str(p.relative_to(ROOT).as_posix()):sha(p) for p in [ITEM, HERO, UI, BASE/'source/pixels.py']},
              'editable': editable(), 'tops': {}}
    index = []
    tiles = []
    v1 = {i['Id']:i['SHA256'] for i in rows(V1/'manifest.csv')}
    for item in items:
        key = item['Id']
        rel = f'png/{key}.png'
        fr = 'frame_'+item['Rarity']
        path = V1/'png'/f'{fr}.png'
        assert sha(path) == v1[fr] and sha(V1/rel) == v1[key]
        border = Image.open(path)
        assert border.size == (32,32) and not border.crop((4,4,28,28)).getbbox()
        pair = []
        for folder in (V1, BASE):
            icon = Image.open(folder/rel)
            assert icon.mode == 'RGBA' and icon.size == (24,24)
            alpha = icon.getchannel('A')
            assert set(alpha.get_flattened_data()) == {0,255}
            box = alpha.getbbox()
            assert box[0] >= 1 and box[1] >= 1 and box[2] <= 23 and box[3] <= 23
            assert box[0]+box[2] == box[1]+box[3] == 24
            plain = Image.new('RGBA', border.size, PALETTE['well'])
            plain.alpha_composite(icon, (4,4))
            slot = Image.alpha_composite(plain,border)
            pair.append((plain.convert('RGB'), slot.convert('RGB'), alpha))
        pixels = alpha.histogram()[255]
        index.append([item[k] for k in ('Id','Name','Kind','Slot','Rarity')]+[rel,24,' '.join(map(str,box)),pixels,sha(BASE/rel)])
        report['tops'][key] = dict(v01=v1[key],frame=v1[fr],v02=sha(BASE/rel),bbox=box,pixels=pixels,
                                   mask_change_vs_v01=ImageChops.difference(pair[0][2],alpha).histogram()[255])
        tiles.append(pair)
    diff = ImageChops.difference(tiles[0][1][0].convert('L'),tiles[1][1][0].convert('L'))
    report['v02_unframed_gray_delta_ge_32'] = sum(diff.histogram()[32:])
    report['v02_mask_delta'] = ImageChops.difference(tiles[0][1][2],tiles[1][1][2]).histogram()[255]
    with (BASE/'manifest.csv').open('w',encoding='utf-8', newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('Id Name Kind Slot Rarity File Size Bounds Pixels SHA256'.split())
        writer.writerows(index)
    (CHECKS/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    return tiles


def compare(items, tiles):
    board = Image.new('RGB', (940,600), '#151B2E')
    ink = ImageDraw.Draw(board)
    def text(x,y,s,pt=17,tone='muted',bold=False,anchor='lm',mono=False):
        font = 'consola.ttf' if mono else ('msyhbd.ttc' if bold else 'msyh.ttc')
        ink.text((x,y),s,PALETTE[tone],ImageFont.truetype('C:/Windows/Fonts/'+font,pt),anchor)

    def paste(tile,x,y,z):
        board.paste(tile.resize((32*z,32*z),NEAR),(x-16*z,y-16*z))

    text(28,40,'上衣改稿',27,'text',True)
    text(155,42,'v02',19,'copper',mono=True)
    for x,label,tone in [(330,'旧稿   ×6','muted'),(560,'新稿   ×6','aqua'),(800,'去框灰度   ×3','muted')]:
        text(x,42,label,18,tone,True,'mm')
    for row,(item,pair) in enumerate(zip(items,tiles)):
        cy = 194+252*row
        ink.rounded_rectangle((18,cy-119,921,cy+118),radius=9,fill='#232C45')
        text(40,cy-76,item['Name'],23,'text',True)
        text(40,cy-43,item['Id'],17,'rim',mono=True)
        text(40,cy,'1×',15,'muted')
        text(40,cy+65,'2×',15,'muted')
        for i,(p,s,_) in enumerate(pair):
            paste(s,103+80*i,cy,1)
            paste(s,103+80*i,cy+65,2)
            paste(s,330+230*i,cy,6)
            paste(p.convert('L'),745+110*i,cy-4,3)
            text(745+110*i,cy+65,'新稿' if i else '旧稿',16,'aqua' if i else 'muted',False,'mm')
    text(32,582,'各行从左至右：旧稿、新稿。  1× 为源尺寸，2× 为界面尺寸。',15,'rim')
    text(905,582,'原品质框   /   候选',15,'copper',anchor='rm')
    board.save(CHECKS/'compare.png')
    for title,mode in [('native','RGB'),('gray','L')]:
        native = Image.new('RGB',(160,80), '#232C45')
        for y,pair in enumerate(tiles):
            for x,(p,s,_) in enumerate(pair):
                native.paste(s,(40*x+4,40*y+4))
                native.paste(p,(40*x+84,40*y+4))
        native.convert(mode).save(CHECKS/f'{title}.png')


if __name__ == '__main__':
    items = [r for r in rows(ITEM) if r['Slot']=='top']
    assert [(r['Id'],r['Rarity']) for r in items] == [('scout_jacket','common'),('ashguard_mail','rare')]
    make_png()
    compare(items,verify(items))
