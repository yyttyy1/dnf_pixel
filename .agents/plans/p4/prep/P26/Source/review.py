"""Review images are offline views of actual P28 traces, not a second game loop."""
import csv
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from shell import HERE, pose

OUT = HERE/'Review'
GOLD, MINT, PAPER, INK = '#ffcf79', '#93f3e9', '#fff3d8', '#171831'
BG = '#262340'


@lru_cache(maxsize=16)
def font(size, bold):
    return ImageFont.truetype(str(Path('C:/Windows/Fonts')/('msyhbd.ttc' if bold else 'msyh.ttc')), size)


def label(dst, x, y, text, size, color=PAPER, weight=False, anchor='lt'):
    ImageDraw.Draw(dst).text((x,y), text, fill=color, font=font(size, weight), anchor=anchor)


def cells():
    sheet = Image.open(HERE/'Art/elite3.png')
    assert sheet.size == (1024, 768) and sheet.mode == 'RGBA'
    assert len(sheet.getcolors()) <= 48 and {c[-1] for _,c in sheet.getcolors()} == {0,255}
    frames = []
    for n in range(48):
        x, y = n % 8 * 128, n // 8 * 128
        cell = sheet.crop((x,y,x+128,y+128))
        l,t,r,b = cell.getbbox()
        assert l > 0 and t > 0 and r < 128 and b == 117, f'bleed or sole drift {n}'
        assert cell.tobytes() == pose(n//8,n%8).tobytes(), f'art drift {n}'
        frames.append(cell)
    assert len({f.tobytes() for f in frames}) == 48
    print(f'P26 atlas: 48 distinct, matching sole, clear borders, {len(sheet.getcolors())-1} opaque colors')
    return frames


def stills(frames, guide):
    # The middle row is a full alpha silhouette; no coloured cue is needed to see the clasp.
    sheet = Image.new('RGB', (6*128, 256), PAPER)
    for i, n in enumerate((0, 13, 18, 31, 36, 41)):
        f = frames[n]
        sheet.paste(INK, (128*i, 0, 128*(i+1), 128))
        sheet.paste(f, (128*i, 0), f.getchannel('A'))
        sheet.paste(INK, (128*i, 128, 128*(i+1), 256), f.getchannel('A'))
    sheet.save(OUT/'silhouettes.png')
    codex = Image.new('RGB', (1040, 606), INK)
    draw = ImageDraw.Draw(codex)
    draw.rectangle((22,22,1017,583), fill=BG, outline='#564568', width=2)
    draw.rectangle((40,39,1000,341), fill='#1d203c')
    f = frames[18].resize((256,256), Image.Resampling.NEAREST)
    codex.paste(f,(70,59),f.getchannel('A'))
    label(codex, 378, 66, '裂谷    /    迟归渡口                                              精英图鉴   03', 18, GOLD, True)
    label(codex, 373, 104, '引潮贝', 49, PAPER, True)
    label(codex, 377, 176, '“夜航灯亮了，水底却还有一盏。”', 20, MINT)
    text = ''
    y = 220
    for sentence in guide.rstrip('。').split('。'):
        if draw.textlength(text+sentence+'。', font=font(19,False)) > 558:
            label(codex, 378,y,text,19)
            y += 32
            text = ''
        text += sentence+'。'
    label(codex, 378,y,text,19)
    for i,(n,title,action) in enumerate([(8,'抬壳','上下离开水带'), (16,'珠亮','破势或截令命中'),
                                           (31,'合壳','走出锁定浪区'), (41,'截断','返还实扣蓝量，追击')]):
        x = 160+i*240
        codex.paste(frames[n], (x-64,352), frames[n].getchannel('A'))
        label(codex,x,489,title,22,GOLD,True,'mt')
        label(codex,x,526,action,17,PAPER,False,'mt')
        if i: draw.line((x-120,387,x-120,540),fill='#544465',width=2)
    codex.save(OUT/'codex.png')


def strip(record, frames, field, title):
    left, top = 116, 326
    scene = field.crop((left,top,left+616,top+240)).convert('RGBA')
    def xy(x, y):
        return int(float(record[x])) - left, int(float(record[y])) - top
    fx, fy = xy('enemyX','enemyY')
    px, py = xy('playerX','playerY')
    if record['kind']:
        mx,my = xy('x','y')
        w,h = int(float(record['hw'])), int(float(record['hd']))
        bounds = mx-w,my-h,mx+w,my+h
        alert = record['kind']=='danger'
        paint = Image.new('RGBA', scene.size)
        p = ImageDraw.Draw(paint)
        p.rectangle(bounds, fill='#b51e3c8c' if alert else '#125c869c', outline=INK, width=3)
        p.rectangle(bounds, outline='#ffb365' if alert else MINT, width=2)
        if alert:
            for x in range(mx-w+4,mx+w-12,18):
                for dy in (-h,h):
                    p.line((x,my+dy,x+7,my+dy-(7 if dy>0 else -7)), fill=PAPER,width=3)
        else:
            for x in range(mx-w+6,mx+w-16,24):
                p.line((x,my+h-9,x+6,my+h-13,x+12,my+h-9,x+18,my+h-13),fill=MINT,width=2)
        scene.alpha_composite(paint)
    p = ImageDraw.Draw(scene)
    p.ellipse((fx-39,fy-5,fx+40,fy+4), fill='#494568')
    scene.alpha_composite(frames[int(record['pose'])],(fx-64,fy-116))
    p.polygon([(px,py),(px-14,py-16),(px+14,py-16)],fill=GOLD,outline=INK,width=2)
    p.rectangle((px-19,py-48,px+19,py-16),fill=INK,outline=GOLD,width=2)
    label(scene,px,py-42,'你',17,GOLD,True,'mt')
    p.rectangle((0,0,615,45),fill=INK)
    label(scene,12,14,title,16,GOLD,True)
    label(scene,150,14,record['cue'],16)
    label(scene,603,14,'HP '+record['hp']+'   MP '+record['mp'],14,MINT,True,'rt')
    return scene.convert('RGB')


def review(case, field):
    frames = cells()
    stills(frames, (case/'guide.txt').read_text(encoding='utf-8-sig'))
    def trace(name):
        with (case/name).open(encoding='utf-8-sig') as src:
            return list(csv.DictReader(src))
    wave, intercept = trace('wave.csv'), trace('intercept.csv')
    assert {int(r['pose']) for r in wave+intercept} == set(range(48))
    assert wave[336]['hp']=='58' and intercept[207]['mp']=='75'
    # Preserve state changes, including every short wave cel. GIF delays in centiseconds.
    moments, images = [], []
    for i, (a,b) in enumerate(zip(wave,intercept,strict=True)):
        if i and all(all(run[i][k] == run[i-1][k] for k in ('pose','cue','hp','mp')) for run in (wave,intercept)):
            continue
        view = Image.new('RGB',(616,480))
        view.paste(strip(a,frames,field,'剑士   /   未截断'), (0,0))
        view.paste(strip(b,frames,field,'召唤师   /   截令'), (0,240))
        moments.append(round(i*100/120))
        images.append(view)
        if int(a['pose'])==30:
            view.save(OUT/'timing.png')
    moments.append(360)
    delays = [10*(b-a) for a,b in zip(moments,moments[1:])]
    images[0].save(OUT/'tide.gif',save_all=True,append_images=images[1:],disposal=2,duration=delays,loop=0)
    print('P26 traces: 864 ticks, 48 poses, comparison GIF',len(images),'holds,',sum(delays),'ms')
