"""Render the unlabelled probes at true source size and a labelled review panel."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
from build import U1, COLORS, CHECKS, ITEMS
from check import keys, frames, empty, pictures

sys.path.insert(0, str(U1/'source'))
from kit import nine


def slot(key, framed=True):
    out = Image.new('RGB', (32,32), COLORS['well'])
    if framed and key in ITEMS:
        rail = pictures['frame_' + ITEMS[key]['Rarity']]
        out.paste(rail, (0,0), rail)
    icon = pictures[key]
    off = (32 - icon.width)//2
    out.paste(icon, (off,off), icon)
    return out


def scale(im, factor):
    return im.resize((im.width*factor, im.height*factor), Image.Resampling.NEAREST)


def rows(coll, framed):
    sheet = Image.new('RGB',(40*4+8,40*len(coll)+8), COLORS['panel'])
    for row, group in enumerate(coll):
        for col, k in enumerate(group):
            sheet.paste(slot(k, framed), (8+40*col,8+40*row))
    return sheet


grid = [keys[:4], keys[4:8], keys[8:11], keys[11:15], empty, frames]
raw = rows(grid,False)
raw.save(CHECKS/'native.png')
ImageOps.grayscale(raw).save(CHECKS/'gray.png')
framed = rows(grid,True)
framed.save(CHECKS/'slots.png')
scale(framed,4).save(CHECKS/'slots-4x.png')
duo = Image.new('RGB',(raw.width*2,raw.height))
duo.paste(raw)
duo.paste(ImageOps.grayscale(raw), (raw.width,0))
scale(duo,3).save(CHECKS/'compare-3x.png')

# Inspect the 2x design scale with real long names, external lock, and U1 focus.
panel = Image.new('RGB', (1008, 656), COLORS['panel'])
draw = ImageDraw.Draw(panel)
title = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',22)
body = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
small = ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
focus = nine('focus',(72,72))
lock = scale(Image.open(U1/'png/lock.png'),2)
draw.text((24,18), '铃庭工坊   /   物品与空槽', font=title,fill=COLORS['brass'])
labels = dict(zip(empty+frames, ('武器空位','上衣空位','鞋空位','饰品空位','普通 · 单扣','稀有 · 双扣','史诗 · 冠扣')))
for i,group in enumerate(grid):
    for j,key in enumerate(group):
        x,y = 24 + j*244, 68 + i*88
        name = ITEMS[key]['Name'] if key in ITEMS else labels[key]
        panel.paste(scale(slot(key),2), (x,y))
        if key == 'watchman_blade':
            assert not focus.crop((12,12,60,60)).getbbox()
            panel.paste(focus,(x-4,y-4),focus)
        if key == 'empty_accessory':
            panel.paste(lock,(x+180,y+4),lock)
        assert body.getlength(name) <= 150 and small.getlength(key) <= 150
        draw.text((x+78,y+5),name,font=body,fill=COLORS['text'])
        draw.text((x+78,y+36),key,font=small,fill=COLORS['muted'])
draw.text((24,604), '焦点：巡林人短刃     /     锁定示例：饰品空位     /     图标 48 × 48，框 64 × 64',font=body,fill=COLORS['aqua'])
panel.save(CHECKS/'index.png')
