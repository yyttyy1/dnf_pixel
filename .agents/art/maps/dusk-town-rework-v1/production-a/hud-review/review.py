"""Read the archived frame set only. Run with Python 3 and Pillow on Windows."""
import csv
import hashlib
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
SOURCE = OUT.parent / 'hud-visible'
CAP = SOURCE / 'captures'
sizes = ['640x360', '1280x720']
gate = {'gate53': 308, 'gate52': 222, 'gate36': 222, 'gate34': None}
report = json.loads((CAP/'report.json').read_text('utf8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def audit(size, scale):
    folder = CAP / size
    record = report['resolutions'][size]
    names = record['images']
    require(len(names) == 29 and set(names) == {f.name for f in folder.glob('*.png')}, size)
    for name, expected in {**names, 'pass.txt': record['checksSha256'], 'text.tsv': record['textSha256']}.items():
        require(sha(folder/name) == expected, size + '/' + name)
    checks = (folder/'pass.txt').read_text('utf-8-sig').splitlines()
    require(len(checks) == record['checks'] and all(s.startswith('PASS ') for s in checks), 'checks')
    labels = defaultdict(list)
    han = set()
    with (folder/'text.tsv').open(encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            for k in ('x','y','w','h','usedW','usedH'):
                r[k] = int(r[k])
            require(not r['missing'] and r['usedH'] <= r['h'] and r['usedW'] <= r['w'] and
                    0 <= r['x'] <= 640*scale-r['w'] and 0 <= r['y'] <= 360*scale-r['h'], r)
            labels[r['shot']].append(r)
            han.update(c for c in r['text'] if '\u4e00' <= c <= '\u9fff')
    require({n+'.png' for n in labels} == set(names), 'labels')
    require(sum(map(len, labels.values())) == record['rows'], 'row count')
    require(sum(r['text'] == '右Shift' for r in labels['long-key']) == 2, 'remapped key')
    gaps = defaultdict(list)
    for scene, rows in labels.items():
        with Image.open(folder / (scene+'.png')) as im:
            im.load()
            require(im.size == (640*scale, 360*scale) and 'PASS repaint '+scene in checks, scene)
        for a,b in combinations(rows, 2):
            if not all(max(a[k],b[k]) < min(a[k]+a[t],b[k]+b[t]) for k,t in [('x','w'), ('y','h')]):
                continue
            # Resolve the alignments in Town.cs.src for every intersecting pair.
            if a['text'].startswith('经验 '):
                gaps['header'].append(b['x']-a['x']-a['usedW'])
            elif scene=='workshop' or scene.startswith('inn-'):
                gaps[scene.split('-')[0]].append(b['x']+b['w']-b['usedW']-a['x']-a['usedW'])
            elif scene.startswith('routes-'):
                gaps['routes'].append(b['y']+(b['h']-b['usedH'])/2-a['y']-(a['h']+a['usedH'])/2)
            else:
                raise ValueError((scene, a, b))
    require(min(min(v) for v in gaps.values()) > 0, 'text collision')
    result = {'images':len(names), 'checks':len(checks), 'labels':record['rows'], 'distinctHan':len(han),
              'intersections':{k:{'pairs':len(v), 'minAlignedGapPx':min(v)} for k,v in gaps.items()}, 'gate':{}}
    for scene, y in gate.items():
        top = None if y is None else scale*y
        found = [r['y'] for r in labels[scene] if r['text']=='查看当前可进入的地区与路线']
        require(found == ([] if top is None else [top]), scene)
        # The same central strip of the road is empty on the no-clue frame.
        box = tuple(c*scale for c in (285, 220 if y==308 else 245, 351, 308 if y==308 else 337))
        with Image.open(folder/(scene+'.png')) as frame, Image.open(folder/'no-clue.png') as bg:
            diff = ImageChops.difference(frame.crop(box).convert('RGB'), bg.crop(box).convert('RGB')).getbbox()
        require(diff and diff[0]>0 and diff[2]<box[2]-box[0] and diff[1]>0 and diff[3]<box[3]-box[1], scene)
        start,end = diff[1]+box[1],diff[3]+box[1]
        clear = None if y is None else (top-end if y==308 else start-top-23*scale)
        require(clear is None or clear>0, 'gate collision')
        result['gate'][scene] = dict(promptTop=top, changedRows=[start,end-1], clearancePx=clear)
    return result


def sheet(results):
    # Labels live outside the crops. Both columns show exactly the same field of view.
    board = Image.new('RGB',(1184,1334),'#121829')
    d = ImageDraw.Draw(board)
    def text(x,y,s,pt=19,color='#e9edf4'):
        d.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',pt),fill=color)
    text(24,16,'铃庭环街 A   /   南门交互提示',30,'#ffda99')
    text(780,29,'Unity 帧末截图裁切   ·   同一视野',18,'#9daec6')
    text(24,73,'640 × 360   ·   最近邻放大 2 倍',20,'#87e2d2')
    text(600,73,'1280 × 720   ·   原尺寸',20,'#87e2d2')
    for row, (scene, note) in enumerate(zip(gate,['脚下','抬升','保持','离开范围'])):
        for scale, size in enumerate(sizes, 1):
            x,y = (24 if scale==1 else 600), 115+row*295
            r = results[size]['gate'][scene]
            detail = '提示已隐藏' if r['promptTop'] is None else f"框顶 {r['promptTop']} px     净距 {r['clearancePx']} px"
            text(x,y,f'世界 Y = {scene[4:]}     {note}      {detail}')
            with Image.open(CAP/size/(scene+'.png')) as im:
                crop = im.crop(tuple(v*scale for v in (180,214,460,337)))
                board.paste(crop.resize((560,246),Image.Resampling.NEAREST),(x,y+33))
    text(24,1296,'净距取门道中部角色可见像素与提示框之间的空行。四个位置为独立采样，未测试连续来回跨线。',17,'#9daec6')
    board.save(OUT/'gate.png')


if __name__ == '__main__':
    require(report['run']=='1798187291732337700', 'unexpected capture run')
    require(sha(SOURCE/'Town.cs.src')==report['source'] and sha(SOURCE/'VisibleTrial.cs.in')==report['probe']
            and sha(CAP/'M3-U4.patch')==report['patch'], 'candidate changed')
    manifest = OUT.parent/'assembly/runtime-manifest.json'
    require(sha(manifest)==report['mapManifest'], 'map revision')
    for f in json.loads(manifest.read_text('utf8'))['files']:
        require(sha(manifest.parent/'exports'/f['name'])==f['fileSha256'], f['name'])
    parts = json.loads((CAP/'parts.json').read_text('utf8'))
    for f,h in parts.items():
        require(sha(OUT.parents[5]/f)==h, f)
    results = {size:audit(size,scale) for scale,size in enumerate(sizes,1)}
    sheet(results)
    output = {'run':report['run'], 'reportSha256':sha(CAP/'report.json'), 'components':len(parts), **results}
    (OUT/'results.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf8')
    print('Reviewed',report['run'], '->', OUT)
