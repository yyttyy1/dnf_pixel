"""Run from the project with python -B build.py [--check]; no game process needed."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps
from poses import ART, PETS, ROOT, BASE

FOLDER = Path('Resources/P4/familiar_motion')
ORIGINAL = BASE / 'Resources/P4/familiar'
HZ = 120
DURATIONS = {'follow':[6]*8, 'rally':[6]*7+[8], 'recover':[4]*8}
LEGACY = {'idle':[15]*8, 'attack':[8,7,8,7]*2}
TRAVEL = {'ember':4, 'mist':4, 'stone':3}
LABELS = {'ember':'炉火狐', 'mist':'雾铃鸮', 'stone':'矿甲犰'}
CUES = {
    'ember': {
        'follow': '前爪探地 前承重 后爪越身 前蹬 后爪着地 后承重 前爪越身 后蹬',
        'rally': '竖耳 抬掌 回拢 坐低 收尾 前探 归掌 安定',
        'recover': '接扑 低头 眯眼 吐气 抬掌 回弹 抬耳 收铃'},
    'mist': {
        'follow': '探头 提腕 扇开 下划 翼尖下压 收翼 掠升 平展',
        'rally': '侧听 转腕 提远翼 收近翼 侧倾 降身 扳平 归悬',
        'recover': '接射 合翼 闭眼 缓降 张眼 提腕 升身 归悬'},
    'stone': {
        'follow': '前爪着地 负重 退后爪 提后爪 后爪前送 后爪着地 提前爪 前爪探地',
        'rally': '侧听 提爪 仰盔 后坐 落甲 抬身 伸头 收尾',
        'recover': '接顶 沉肩 缩颈 卸力 回爪 回正 抬盔 收尾'}
}


def cell(im, row, col):
    return im.crop((col*64, row*64, col*64+64, row*64+64))


def read_base(pet):
    with Image.open(ORIGINAL / (pet+'.png')) as im:
        assert im.mode == 'RGBA' and im.size == (512,128)
        for row in range(2):
            for f in range(8):
                assert cell(im,row,f).tobytes() == ART[pet](f,row).tobytes(), (pet,row,f)
        return im.copy()


def sequence(pet, old):
    atlas = Image.new('RGBA', (512,192))
    def key(frame):
        tight = frame.crop(frame.getbbox())
        return tight.size,tight.tobytes()
    seen = {key(cell(old,r,i)) for r in range(2) for i in range(8)}
    palette = {color for _,color in old.getcolors()}
    strips = {name:[cell(old,r,i) for i in range(8)] for r,name in enumerate(LEGACY)}
    for r,clip in enumerate(DURATIONS):
        seq = strips[clip] = []
        for f in range(8):
            im = PETS[pet](clip,f)
            name = pet,clip,f
            l,t,u,v = im.getbbox()
            assert 0<l<u<64 and 0<t<v<64, name
            assert (v<57 if pet=='mist' else v==57), name
            assert {color for _,color in im.getcolors()} <= palette, name
            assert set(im.getchannel('A').tobytes()) == {0,255}, name
            assert key(im) not in seen, name
            seen.add(key(im))
            atlas.paste(im,(f*64,r*64))
            seq.append(im)
        assert len(CUES[pet][clip].split()) == len(seq)
    return atlas,strips


def check_stride(pet, seq):
    # Track both extremities of every planted near paw on row 56, including 7→0.
    starts = {'ember':(0,4), 'stone':(0,5)}
    if pet == 'mist': return
    travel = TRAVEL[pet]
    width = 9 if pet == 'ember' else 12
    hold = 4 if pet == 'ember' else 5
    for first in starts[pet]:
        for i in range(hold):
            y56 = seq[(first+i)%8].getchannel('A').crop((0,56,64,57)).tobytes()
            if i == 0:
                anchor = y56.rfind(b'\xff'*width) if first == 0 else y56.find(b'\xff'*width)
                assert anchor >= 0
            x = anchor - i*travel
            assert y56[x:x+width] == b'\xff'*width and y56[x-1]==y56[x+width]==0, (pet,first,i)


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def clock():
    ticks = 0
    for clip in ['idle']+['follow']*4+['rally','attack','recover']:
        for f,duration in enumerate({**LEGACY,**DURATIONS}[clip]):
            # Quantize cumulative endpoints; GIF centiseconds never accumulate drift.
            end = ticks + duration
            ms = 10 * (round(end*100/HZ) - round(ticks*100/HZ))
            yield clip,f,ms
            ticks = end


def preview(strips, clip, f):
    # Moving ground provides a foot-slip reference without translating a fixed socket.
    stage = Image.new('RGB',(224,228),'#15192d')
    d = ImageDraw.Draw(stage)
    d.fontmode = '1'
    labels = ['idle','follow','rally','attack','recover']
    for i,label in enumerate(labels):
        d.text((24+i*44,0),label.upper(),anchor='ma',
               fill='#ffcd68' if label==clip else '#8491b4',font_size=9)
    for i in range(8):
        d.rectangle((4+27*i,13,29+27*i,14),'#ffe5a0' if i==f else '#394360')
    for i,pet in enumerate(PETS):
        tile = Image.new('RGB',(110,68),['#45445e','#313957','#3a435d'][i])
        p = ImageDraw.Draw(tile)
        p.rectangle((0,58,109,67),'#2a324b')
        p.line((0,58,109,58),'#5f647d')
        step = TRAVEL[pet]*f if clip=='follow' else 0
        stride = TRAVEL[pet]*8
        for u in range(0,110+stride,stride):
            p.line((u-step,60,u+7-step,60),'#646781')
            p.line((u+9-step,64,u+13-step,64),'#414764')
        p.ellipse((37,55,72,60),'#1b223c')
        p.polygon([(95,33),(99,36),(95,39)],'#7a82a1')
        # Reuse the original attack art; the sample keeps its draw anchor fixed.
        actor = strips[pet][clip][f]
        tile.paste(actor,(23,2),actor)
        stage.paste(tile,(1,18+i*70))
        stage.paste(ImageOps.mirror(tile),(113,18+i*70))
    return stage


def proofs(strips, check):
    timeline = list(clock())
    frames = [preview(strips,c,f) for c,f,_ in timeline]
    delays = [ms for _,_,ms in timeline]
    out = ROOT/'preview.gif'
    # Keep one shared palette; no dithering or inter-frame colour remapping.
    colors = sorted({rgb for im in frames for _,rgb in im.getcolors(65536)})
    assert len(colors) <= 256
    if not check:
        lut = dict(zip(colors,range(len(colors))))
        seq = []
        for frame in frames:
            im = Image.frombytes('P',frame.size,bytes(map(lut.get, frame.get_flattened_data())))
            im.putpalette([channel for rgb in colors for channel in rgb])
            seq.append(im.resize((896,912),0))
        seq[0].save(out,save_all=True,append_images=seq[1:],duration=delays,
                    loop=0, optimize=False,disposal=1)
    with Image.open(out) as gif:
        assert gif.n_frames == len(frames) and gif.info['loop']==0
        for i,frame in enumerate(frames):
            gif.seek(i)
            assert gif.info['duration']==delays[i]
            assert gif.convert('RGB').tobytes()==frame.resize((896,912),0).tobytes(), i
    print('preview:',len(frames),'frames,',sum(delays),'ms; lossless GIF')


def main(check):
    if not check:
        (ROOT/FOLDER).mkdir(exist_ok=True,parents=True)
    meta = {'hz':HZ, 'size':[512,192], 'cell':[64,64], 'pivotTopLeft':[32,56],
            'facing':'right', 'mirrorXEdge':32, 'rowsTopDown':[], 'textures':[],
            'sourceSha256':sha(BASE/'paint.py')}
    for r,(clip,holds) in enumerate(DURATIONS.items()):
        meta['rowsTopDown'].append({'name':clip,'row':r,'loop':clip=='follow',
            'durationTicks':sum(holds),'holdTicks':holds,
            'startTicks':[sum(holds[:i]) for i in range(len(holds))]})
    board = Image.new('RGB',(512,576))
    strips = {}
    for i,pet in enumerate(PETS):
        atlas,strips[pet] = sequence(pet,read_base(pet))
        check_stride(pet,strips[pet]['follow'])
        file = ROOT/FOLDER/(pet+'.png')
        if not check: atlas.save(file)
        with Image.open(file) as im:
            assert im.mode=='RGBA' and im.size==atlas.size and im.tobytes()==atlas.tobytes()
        meta['textures'].append({'id':pet, 'label':LABELS[pet], 'path':'P4/familiar_motion/'+pet,
            'referenceStridePx':TRAVEL[pet]*8, 'referenceSha256':sha(ORIGINAL/file.name),
            'atlasSha256':sha(file),'poses':{k:v.split() for k,v in CUES[pet].items()}})
        for r in range(3):
            strip = Image.new('RGB',(512,64),['#313957','#45445e','#3a435d'][r])
            board.paste(strip,(0,i*192+r*64))
        board.paste(atlas,(0,i*192),atlas)
        print(pet, '24 unique frames, source + palette + anchor checked')
    table = ROOT/'timing.json'
    proof = ROOT/'frames.png'
    if not check:
        table.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
        board.save(proof)
    assert meta==json.loads(table.read_text(encoding='utf-8'))
    with Image.open(proof) as im:
        assert im.size==board.size and im.tobytes()==board.tobytes()
    proofs(strips,check)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true',help='verify existing files read-only')
    main(cli.parse_args().check)
