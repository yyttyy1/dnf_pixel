"""Replay via P28 and compose an offline codex/contact proof from the reported tick snapshots."""
import argparse
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

PACK = Path(__file__).resolve().parent
AGENTS = PACK.parents[3]
P28 = PACK.parent / 'P28/run.py'
J23 = AGENTS / 'tmp/p4-j23/Project'
PROOF = PACK / 'Evidence'
ART = PACK / 'Art'
PALETTE = {'safe': '#97ffdf', 'danger': '#ff8d78', 'target': '#ffe094'}


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def require(ok, where):
    if not ok:
        raise ValueError(where)


def frame(atlas, pose):
    x, y = 128 * (pose % 8), 128 * (pose // 8)
    return atlas.crop((x, y, x+128, y+128))


def check_atlas():
    atlas = Image.open(ART / 'elite4.png')
    require(atlas.mode == 'RGBA' and atlas.size == (1024, 768), '8 x 6 RGBA atlas')
    require(run_path(str(ART / 'forge.py'))['make']().tobytes() == atlas.tobytes(), 'source pixel drift')
    seen = set()
    for i in range(48):
        f = frame(atlas, i)
        alpha = f.getchannel('A')
        require({v for _, v in alpha.getcolors()} == {0, 255}, 'real alpha')
        l, t, r, b = alpha.getbbox()
        require(l > 0 and r < 128 and t > 0 and b == 116, 'frame boundary ' + str(i))
        require(alpha.getpixel((54,115)) and alpha.getpixel((78,115)), 'planted feet')
        seen.add(f.tobytes())
    require(len(seen) == 48, 'repeated frames')
    return atlas


def field_mark(bg, spec):
    kind, *dims = spec.split(',')
    x, y, w, h = map(float, dims)
    x0, y0, x1, y1 = map(round,(x-w,y-h,x+w,y+h))
    x, y = round(x),round(y)
    overlay = Image.new('RGBA',bg.size)
    d = ImageDraw.Draw(overlay)
    c = PALETTE[kind]
    if kind == 'danger':
        d.rectangle((x0,y0,x1,y1),'#bb324654',outline=c,width=2)
        for u in range(x0+6,x1-6,16):
            for v in (y0+4,y1-12):
                d.line((u,v+6,u+5,v),c,3)
    if kind == 'target':
        d.rectangle((x0,y0,x1,y1),'#f5942754',outline=c,width=2)
        for a in (x0,x1):
            d.polygon([(a-5,y),(a,y-6),(a+5,y),(a,y+6)],c)
    if kind == 'safe':
        d.rectangle((x0,y0,x1,y1),'#157273aa',outline=c,width=3)
        for u,sign in ((x0,1),(x1,-1)):
            for v in (y0+16,y1-16):
                d.line([(u+9*sign,v-7),(u+17*sign,v),(u+9*sign,v+7)],c,4)
    bg.alpha_composite(overlay)


def board(case, atlas, sources):
    listed = {p:h for h,p in (s.split('  ',1) for s in (J23.parent / 'candidate.sha256').read_text().splitlines())}

    def image(name):
        path = J23 / name
        require(digest(path) == listed[name], 'J23 artwork drift: ' + name)
        sources.add(path)
        return Image.open(path).convert('RGBA')

    field = image('Assets/Resources/P4/court/field.png')
    hero = image('Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png')
    witch = image('Assets/Resources/P4/J38/idle.png').crop((0,0,256,192))
    page = Image.new('RGB',(1248,1156),'#161928')
    draw = ImageDraw.Draw(page)

    def text(x,y,caption,size=18,color='#fff4d6',bold=False):
        font = ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc',size)
        draw.text((x,y),caption,font=font,fill=color,anchor='lt')

    text(34,32,'暮铃镇   /   异闻图鉴                                        深庭   ·   无名星位',19,'#ffe094',True)
    text(34,76,'校时官',44,bold=True)
    text(34,144,'星井补全星图后，双针又开始为旅人记时。',23,'#c1dfdb')
    text(34,194,'第一回瞄准刚记下的脚印。此后，它只复写上一回的脚印。',20)
    text(34,230,'落针前一拍，缺口亮起。走出红带可躲开，站入缺口可让双针停摆。',20)
    for i,(pose,label) in enumerate(((6,'记印'),(22,'提针'),(24,'落针'),(43,'停摆'))):
        px = 696+i*132
        page.paste(frame(atlas,pose),(px,64),frame(atlas,pose))
        text(px+44,210,label,18,'#97ffdf' if i==3 else '#ffe094',True)

    def panel(px,py,shot,witch_frame):
        tick, x,y,_,ex,ey,_,facing,pose,_,cue,marks = shot
        x,y,ex,ey = (round(float(z)) for z in (x,y,ex,ey))
        bg = field.copy()
        for spec in marks.split(';'):
            if spec: field_mark(bg,spec)
        foe = frame(atlas,int(pose))
        if int(facing) > 0: foe = ImageOps.mirror(foe)
        player, ground = (witch,180) if witch_frame else (hero,120)
        bg.alpha_composite(foe,(ex-64,ey-116))
        bg.alpha_composite(player,(x-player.width//2,y-ground))
        draw.rectangle((px,py,px+592,py+256),'#29304b')
        label = '召唤师' if witch_frame else '剑士'
        text(px+15,py+12,f'{label}   {tick}',16,'#ffe094',True)
        text(px+146,py+11,cue,17,'#f6f0eb',True)
        y0 = max(362,max(y,ey)-192)
        page.paste(bg.crop((38,y0,630,y0+215)),(px,py+42))

    for col,(job,ticks) in enumerate((('sword',(145,217,295)),('summon',(504,505,577)))):
        shots = {int(row.split('\t')[0]):row.split('\t') for row in (case/(job+'.tsv')).read_text('utf8').splitlines()}
        for row,tick in enumerate(ticks):
            panel(24+col*608,285+row*269,shots[tick],col==1)
    text(28,1105,'左：站入缺口，停摆后追击。                  右：新印在右下，旧印留在左侧。                 120 Hz  ·  战斗快照离线合成',18,'#c1dfdb')
    page.save(case / 'guide.png')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--record',action='store_true',help='refresh this package’s evidence')
    opts = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf8')
    case = run_path(str(P28))['run']('P27')
    sources = {P28, J23.parent/'candidate.sha256', ART/'forge.py', ART/'elite4.png', PACK/'verify.py'}
    board(case,check_atlas(),sources)
    source_map = {p:h for h,p in (line.split('  ',1) for line in (case/'inputs.sha256').read_text('utf8').splitlines())}
    for p in sorted(sources):
        key = p.relative_to(AGENTS).as_posix()
        source_map.setdefault(key,digest(p))
    (case/'sources.sha256').write_bytes(''.join(f'{source_map[k]}  {k}\n' for k in sorted(source_map)).encode())
    results = (case/'run.log').read_bytes().replace(b'\r',b'')
    (case/'results.txt').write_bytes(results)
    names = ['sword.tsv','summon.tsv','sword-input.csv','summon-input.csv','guide.png','results.txt']
    (case/'outputs.sha256').write_bytes(''.join(f'{digest(case/name)}  {name}\n' for name in names).encode())
    if opts.record:
        PROOF.mkdir(exist_ok=True)
        for name in ['sources.sha256','outputs.sha256',*names]:
            (PROOF/name).write_bytes((case/name).read_bytes())
    else:
        for entry in (PROOF/'outputs.sha256').read_text().splitlines():
            expected,name = entry.split('  ',1)
            require(digest(PROOF/name)==expected, 'archived evidence drift: '+name)
            # Font rendering may differ by Windows image. Compare the exact commands and states.
            if name != 'guide.png':
                require(digest(case/name)==expected, 'replay differs: '+name)
        if digest(case/'sources.sha256') != digest(PROOF/'sources.sha256'):
            print('Dependencies changed; current input hashes in',case/'sources.sha256')
    print('PASS: 48 distinct 128x128 transparent frames, planted feet at 116; offline plate:',case/'guide.png')


if __name__ == '__main__':
    main()
