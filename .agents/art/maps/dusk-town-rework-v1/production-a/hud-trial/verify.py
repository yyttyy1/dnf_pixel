"""Read the production A assembly; apply and compile the HUD patch in a disposable copy."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ASM = HERE.parent / 'assembly'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ASM))
import review
from assemble import MAP, require, sc, sha

ROOT = sc.REPO
HUD = Path('Assets/Scripts/Adventure/M3TownHud.cs')
PATCH = HERE / 'M3TownHud.patch'
MANAGED = ROOT / 'Builds/DuskTown/DnfPixelM3_Data/Managed'
VERSION = (ROOT / 'ProjectSettings/ProjectVersion.txt').read_text().splitlines()[0].split()[-1]
DATA = Path(os.getenv('HUD_UNITY_DATA', f'D:/Unity/{VERSION}/Editor/Data'))
LOW = (193, 308, 447, 331)
HIGH = (193, 222, 447, 245)


def run(cwd, *argv, **env):
    subprocess.run(argv, cwd=cwd, check=True, env={**os.environ, **env}, timeout=30,
                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def compile_and_measure():
    run(ROOT, 'git', 'apply', '--check', PATCH)
    with TemporaryDirectory(dir=HERE) as temp:
        work = Path(temp)
        (work / HUD).parent.mkdir(parents=True)
        shutil.copyfile(ROOT / HUD, work / HUD)
        run(work, 'git', 'apply', '--no-index', PATCH, GIT_CEILING_DIRECTORIES=str(HERE))
        candidate = (work / HUD).read_text(encoding='utf-8-sig')
        branch = candidate[candidate.index('if (!HasModal &&'):candidate.index('\n        }\n\n        private void DrawModal')]
        probe = (HERE / 'Probe.cs.in').read_text(encoding='utf-8').replace('// INSERT_BRANCH', branch)
        (work / 'Probe.cs').write_text(probe, encoding='utf-8')
        refs = ['mscorlib', 'System', 'System.Core', 'netstandard', 'Assembly-CSharp', 'UnityEngine',
                'UnityEngine.CoreModule', 'UnityEngine.IMGUIModule', 'UnityEngine.TextRenderingModule']
        run(work, DATA / 'NetCoreRuntime/dotnet.exe', DATA / 'DotNetSdkRoslyn/csc.dll',
            '-nologo', '-noconfig', '-nostdlib+', '-target:exe', '-out:Probe.exe',
            *[f'-r:{MANAGED / name}.dll' for name in refs], HUD, 'Probe.cs')
        run(work, DATA / 'MonoBleedingEdge/bin/mono.exe', 'Probe.exe', MONO_PATH=str(MANAGED))
        return (work / 'slots.bin').read_bytes()


def nearest(anchors, x, y):
    name, distance = None, 1600
    for key, (cx, cy) in anchors.items():
        d = (cx - x)**2 + (cy - y)**2
        if d < distance:
            name, distance = key, d
    return name


def overlaps(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def sweep(anchors, walk, stations, slots, sprite):
    counts = {k: {'nearest': stations[k], 'promptPositions': 0, 'raised': 0} for k in anchors}
    old_foot = old_art = 0
    first = 360
    mask = sprite.getchannel('A')
    points = walk.load()
    for y in range(34, 327):
        for x in range(28, 613):
            if not points[x, y]:
                continue
            key = nearest(anchors, x, y)
            if key is None:
                continue
            counts[key]['promptPositions'] += 1
            raised = slots[y*640+x] == 2
            counts[key]['raised'] += int(raised)
            foot = LOW[0] <= x < LOW[2] and LOW[1] <= y < LOW[3]
            require(raised == foot and (not raised or key == 'gate'), (key, x, y))
            old_foot += int(foot)
            if foot and mask.crop((0, LOW[1] - (y-56), 56, 56)).getbbox():
                old_art += 1
                first = min(first, y)
            box = HIGH if raised else LOW
            # Full source rectangle in both directions, including transparent padding.
            hero = x-28.16, y-56.32, x+28.16, y
            require(not overlaps(box, hero) and not (box[0] <= x < box[2] and box[1] <= y < box[3]),
                    f'prompt collision: {(key, x, y)}')
    require((old_foot, old_art, first) == (874, 557, 313), 'Assembly baseline mismatch')
    for key, (x, y) in stations.items():
        require(points[x, y] and nearest(anchors, x, y) == key and slots[640*y+x] == 1, key)
    samples = {}
    for x, y, expected in [(320,250,1), (318,286,1), (318,307,1), (318,308,2), (286,308,2),
                           (350,308,2), (286,310,0), (350,310,0), (320,324,2), (318,325,2),
                           (318,326,0), (562,313,1), (562,314,0)]:
        key = nearest(anchors, x, y)
        slot = slots[640*y+x] if key else 0
        require(points[x, y] and slot == expected, (x, y, key, slot, expected))
        samples[f'{x},{y}'] = [key, ['hidden', 'original', 'raised'][slot]]
    require(not points[285,308] and not points[351,308], 'Pillar edges changed')
    return dict(reachable=review.count(walk), anchors=counts, samples=samples,
                promptPositions=sum(v['promptPositions'] for v in counts.values()),
                oldFootHits=old_foot, oldIdleHits=old_art, firstIdleHitY=first,
                newFootHits=0, newFullFrameHits=0, raised=sum(v['raised'] for v in counts.values()))


def audit(slots):
    recorded = json.loads((ASM / 'review.json').read_bytes())
    provenance = json.loads((ASM / 'provenance.json').read_bytes())
    require(recorded['provenanceSha256'] == sha(ASM / 'provenance.json') and provenance['inputsComplete'],
            'Require final assembly review')
    for path, digest in provenance['artifacts'].items():
        require(sha(ASM / path) == digest, path)
    tree = ET.parse(ASM / 'tiled' / MAP).getroot()
    spawn, anchors, hud, routes = review.controls(tree)
    sprite, visual = review.hero_check(spawn, anchors, routes, hud)
    require(visual['idleSha256'] == recorded['sprite']['idleSha256'] and
            hud['interaction_prompt_safe'] == LOW, 'Baseline changed')
    for box in (LOW, HIGH):
        require(not any(overlaps(box, hud[k]) for k in ('hud_top','hud_bottom')), 'HUD overlaps')
    tiles = [t for ts in tree.findall('tileset') for t in review.atlas(ASM / 'tiled' / ts.get('source'))]
    layers = {layer.get('name'): review.count(review.render(review.read_csv(layer), tiles)
              .getchannel('A').crop(HIGH)) for i, layer in enumerate(tree.findall('layer')) if i >= 7}
    require(not any(layers.values()), 'Raised slot covers artwork')
    states = {name: sweep(anchors, *routes[fixed], slots, sprite) for fixed, name in
              [(False, 'broken'), (True, 'bridge')]}
    return sprite, dict(projectUnity=VERSION, source=sha(ROOT / HUD), patch=sha(PATCH),
                        assemblyReview=sha(ASM / 'review.json'), sourceIdle=visual['idleSha256'],
                        slots=[LOW,HIGH], raisedSlotPixels=layers, fixedHudHits=0, states=states)


def font(size=18, bold=False):
    return ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc', size)


def text_check():
    keys = (ROOT / 'Assets/Scripts/Input/InputKey.cs').read_text(encoding='utf-8-sig')
    keys = set(re.findall(r'case InputKey\.\w+: return "([^"\n]+)";', keys)) | {'F12','Z','W'}
    prompts = {r['Id']: r['Prompt'] for r in sc.read_table('WorldInteractable') if r['Area']=='dusk_town'}
    alt = ['查看已修通地标与路线', '查看本局已封锁的另一处修复选择']
    face = font()
    longest = max((face.getlength(t), t) for msg in [*prompts.values(), *alt] for k in keys
                  for t in [f' [{k}] {msg}'])
    require(longest[0] <= 476, 'Check text wrap')
    return prompts['gate'], dict(width=longest[0], text=longest[1], labelWidth=476, estimate='Pillow msyh 18px')


def scene(state, sprite, x, y, message, key, box, note):
    image = Image.open(ASM / 'variants' / (state + '.png')).convert('RGBA')
    image.alpha_composite(sprite,(x-28,y-56))
    image = image.resize((1280,720), Image.Resampling.NEAREST)
    hud = Image.new('RGBA', image.size)
    ink = (22, 21, 32, 242)
    hud.paste(ink,(0,0,1280,68))
    hud.paste(ink,(0,674,1280,720))
    hud.paste((39,37,53,247),tuple(n*2 for n in box))
    image.alpha_composite(hud)
    d = ImageDraw.Draw(image)
    ivory = '#faefd6'
    d.text((28,13),'暮铃镇 · 山城入口',font=font(32,True),fill='#ffd988')
    d.text((340,18),'剑士 Lv.1  经验 0/60   无材料',font=font(),fill=ivory)
    for left, name in [(1024,'F5 保存'), (1144,'按键设置')]:
        d.rectangle((left,14,left+111,51),fill='#423d53')
        d.text((left+56,33),name,font=font(17),fill=ivory,anchor='mm')
    d.text((402,box[1]*2+8),f' [{key}] {message}',font=font(),fill=ivory)
    d.text((24,684),f'[←↑↓→] 行走与纵深换位   [{key}] 靠近后交互   [Esc] 返回/关闭',font=font(14),fill='#e0d6c2')
    d.text((1256,696),f'离线模拟 · {note}   /   ({x}, {y})',font=font(16),fill='#e0d6c2',anchor='rm')
    return image.convert('RGB')


def compare(slots, sprite, message):
    board = Image.new('RGB',(1280,800),'#172235')
    d = ImageDraw.Draw(board)
    cards = [ ('initial',320,324,'Z','原位置 · 门内遮脚',True),
              ('initial',320,324,'Z','候选 · 门内避让',False),
              ('bridge',318,286,'右Shift','候选 · 锚点仍在原位',False),
              ('bridge',318,308,'右Shift','候选 · 首个避让位置',False) ]
    for i, (state,x,y,key,note,old) in enumerate(cards):
        box = LOW if old or slots[y*640+x] == 1 else HIGH
        view = scene(state,sprite,x,y,message,key,box,note)
        left,top = (i%2)*640,(i//2)*400
        d.text((left+14,top+20),f'{note}   ({x}, {y})',font=font(18,True),anchor='lm',
               fill='#f7ce97' if old else '#94ead3')
        d.text((left+626,top+20),('断桥' if i<2 else '修桥')+'  /  640×360  离线模拟',
               font=font(15),fill='#c5d3e3',anchor='rm')
        board.paste(view.resize((640,360), Image.Resampling.BOX),(left,top+40))
        if i < 2:
            view.save(HERE / ('gate-before.png' if old else 'gate-after.png'))
    board.save(HERE / 'comparison.png')


if __name__ == '__main__':
    slots = compile_and_measure()
    sprite, results = audit(slots)
    message, results['longText'] = text_check()
    compare(slots,sprite,message)
    (HERE / 'results.json').write_text(json.dumps(results, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    for name, row in results['states'].items():
        print(name, row['reachable'], row['promptPositions'], row['raised'])
