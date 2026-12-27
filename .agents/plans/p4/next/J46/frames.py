"""Index original grip tracks without executing art builders or touching their outputs."""
import argparse
import ast
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[3]
P4 = HERE.parents[1]
B1 = AGENTS / 'art/swordsman/2026-12-25'
C3 = AGENTS / 'art/production-v1/summoner-v01/C3-idle-v01'
DEFAULT = AGENTS / 'tmp/p4-j16/Project'


def read(path):
    return json.loads(path.read_bytes())


def assignments(path):
    return {n.targets[0].id: n.value for n in ast.walk(ast.parse(path.read_bytes()))
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}


def tracks():
    # J14 contains two references to neutral: the whole tuple and *neutral[1:].
    obj = assignments(P4 / 'next/J14/art.py')
    neutral = ast.literal_eval(obj['neutral'])
    data = obj['tracks']
    for values in data.values:
        for i, node in enumerate(values.elts):
            if isinstance(node, ast.Name) and node.id == 'neutral':
                values.elts[i] = obj['neutral']
            elif isinstance(node, ast.Tuple) and isinstance(node.elts[-1], ast.Starred):
                assert ast.unparse(node.elts[-1]) == '*neutral[1:]'
                node.elts[-1:] = [ast.Constant(v) for v in neutral[1:]]
    return ast.literal_eval(data)


def collect(project):
    art = project / 'Assets/Resources/P4'
    move = read(B1 / 'outfit-motion-v01/manifest.json')['frames']
    h = {(f['group'], f['ms']): f for f in read(B1 / 'H11/checks.json')['frames']}
    basic = read(art / 'hero/poses.json')['frames']
    motion = read(art / 'j14/motions.json')['clips']
    result = []

    def add(key, points, foot=(128, 180), canvas=(256, 192), **meta):
        row = dict(key=key, canvas=list(canvas), foot=list(foot), **meta)
        assert len(points) == 5 and points[0] is not None
        for name, xy in zip(('gripMain','gripOff','guard','tip','pommel'), points):
            row[name] = xy
            if xy is not None:
                assert len(xy)==2 and all(math.isfinite(i) for i in xy), (key,name,xy)
                if name.startswith('grip'):
                    assert 0<=xy[0]<canvas[0] and 0<=xy[1]<canvas[1], (key,name,xy)
        result.append(row)

    def town(frame):
        a = frame['anchors']
        return [a.get(k) for k in ('Grip_Main','Grip_Off','Guard','Tip','Pommel')]

    def sword(group, ms):
        src = h[group, ms]
        return (src['grips'] + [None])[:2] + [src[k] for k in ('guard','tip','pommel')]

    for name, frame in sorted(move.items()):
        add('swordsman/town/'+name,town(frame),(128,179.5),slot=frame['slot'])
    assert Counter(k[0] for k in move) == dict(i=6,w=24,r=14,a=120,p=96,s=4,b=32)
    groups = dict(jump=5,hurt=6,X=7,A=8,S=9,D=10)
    assert Counter(f['clip'] for f in basic) == dict(idle=6,walk=24,run=14,jump=35,hurt=10,X=35,A=25,S=29,D=17)
    for f in basic:
        name, ms = f['clip'],f['ms']
        meta = {}
        if name in groups:
            group = groups[name]
            points = sword(group,ms)
            assert h[group,ms]['hold_ms'] > 0
            if h[group,ms]['source_notes']:
                meta['inspectOcclusion'] = True
        else:
            frame, = [v for k,v in move.items() if k[0] == name[0] and v['start_ms']==ms]
            points = town(frame)
            if name == 'idle':
                # Source pixels map to pixel centers of the enlarged, then cropped B1 canvas.
                points = [None if a is None else [math.floor((a[0]+.5)*308/256)-26,
                                                   math.floor((a[1]+.5)*230/192)-36] for a in points]
                meta['resampled'] = True
        add(f'swordsman/hero/{name}/{ms:g}',points,**meta)
    cuts = ast.literal_eval(assignments(P4/'mobility/art.py')['actions'])
    assert [len(times) for _,times in cuts] == [8,8,8]
    for n,(group,times) in enumerate(cuts,1):
        for i,ms in enumerate(times):
            add(f'swordsman/cut/{n}/{i}',sword(group,ms),source=f'H{group}/{ms:g}')

    samples = tracks()
    used = set()
    elapsed = Counter()
    for m in motion:
        name = m['skill'].removeprefix('swordsman_')
        for i,ms in enumerate(m['ms']):
            ix = m['start'] + i
            assert ix not in used
            used.add(ix)
            absolute,_,_,x,y,tx,ty,bx,by,_ = samples[name][elapsed[name,'count']]
            assert absolute == elapsed[name] + ms
            elapsed[name,'count'] += 1
            length = math.hypot(tx-x,ty-y)
            def at(dist):
                return [round(100+x+dist*(tx-x)/length),round(178-y-dist*(ty-y)/length)]
            add(f"swordsman/j14/{m['skill']}/{m['segment']}/{ms}",
                [at(0),None,at(8),[100+tx,178-ty],at(-10)],(100,178),(336,186),
                gesture=[100+bx,178-by],slot=ix,actionMs=absolute)
        elapsed[name] += m['duration']
    assert used == set(range(63)) and len(motion)==12
    assert len(result)==578
    x = next(r for r in result if r['key']=='swordsman/hero/X/249')
    assert x['gripMain']==[160,130] and x['gripOff']==[152,130]
    idle = read(C3/'frames/timing.json')
    assert len(idle['frames'])==60 and idle['ms']==100
    j38 = read(HERE.parent/'J38/atlas.json')
    assert j38['origin']=='top-left' and j38['ground']==idle['ground']
    for page in ('idle','motion','bridge'):
        slots = set()
        for clip in j38[page]:
            for i,f in enumerate(j38['clips'][clip]):
                assert f['slot'] not in slots and f['ms']==100
                slots.add(f['slot'])
                if page=='idle':
                    assert f['grip']==idle['frames'][i]['grip']
                add(f'summoner/town/{clip}/{i:02}',[f['grip'],None,None,f['weaponTip'],None],
                    j38['ground'],gesture=f['gesture'],bow=f['weaponBow'],angle=f['weaponAngleDeg'],
                    turn=f['weaponTurnDeg'],page=page,slot=f['slot'])
        assert slots==set(range(len(slots))) and len(slots)==dict(idle=60,motion=32,bridge=64)[page]
    assert len({r['key'] for r in result})==len(result)
    return result


def check_j47(rows, ids):
    from PIL import Image
    folder = HERE.parent/'J47'
    data = read(folder/'index.json')
    lookup = {f['key']:f for f in rows}
    required = {'swordsman/town/i00','swordsman/hero/X/249'}
    expected = {k for k in lookup if k.startswith('swordsman/hero/X/')} | required
    stop = 'swordsman/hero/X/520'
    assert expected | {stop} == {f['key'] for f in data['frames']} and len(data['frames'])==37
    elapsed=0
    for f in data['frames']:
        if f['key']!='swordsman/town/i00':
            assert elapsed == f['ms'] and f['weaponBehind']==(elapsed<=205)
            assert f['hitstopMs']==(70 if elapsed==249 else 0)
            elapsed += f['holdMs']
        ref = lookup['swordsman/hero/X/490' if f['key']==stop else f['key']]
        for k in ('gripMain','gripOff'):
            assert f[k]==ref[k], (f['key'],k,f[k],ref[k])
        assert set(f['sleeves'])=={'base','sleeve'} and set(f['weapons'])==ids|{'none'}
        def load(rel):
            with Image.open(folder/rel) as im:
                assert im.mode=='RGBA' and im.size==(256,192)
                return im.copy()
        for sleeve in f['sleeves'].values():
            images = set()
            for name,weapon in f['weapons'].items():
                img = load(weapon['image'])
                assert (img.getbbox() is None)==(name=='none')
                body,back = load(f['body']),load(sleeve['back'])
                layers = (img,body,back) if f['weaponBehind'] else (body,back,img)
                composite=Image.new('RGBA',(256,192))
                for layer in (*layers,load(sleeve['front']),load(f['hands'])):
                    composite.alpha_composite(layer)
                assert composite.getbbox()
                images.add(hashlib.sha256(composite.tobytes()).hexdigest())
            if f['key'] in required:
                assert len(images)==5, f['key']
    assert elapsed==520
    print('J47: 37 records (incl. 520 ms endpoint), 2 sleeves x (4 swords + empty), recomposed.')


def check_j48(rows, ids):
    from PIL import Image
    folder = HERE.parent/'J48'
    lookup = {r['key']:r for r in rows if r['key'].startswith('summoner/')}
    frames = read(folder/'index.json')['frames'] + read(folder/'bridge.json')['frames']
    assert len(frames)==len({f['id'] for f in frames})==216
    assert set(lookup)=={f['key'] for f in frames}
    def load(rel):
        with Image.open(folder/rel) as im:
            assert im.mode=='RGBA' and im.size==(256,192)
            return im.copy()
    for f in frames:
        r=lookup[f['key']]
        assert f['durationMs']==100 and all(f[k]==r[k] for k in ('gripMain','gripOff','gesture','turn')), f['key']
        assert set(f['weapons'])==ids|{'none'}
        assert f['weapons']['worn_staff']['tip']==r['bow'], f['key']
        body,hands = load(f['body']),load(f['hands'])
        images=set()
        for name,weapon in f['weapons'].items():
            img=load(weapon['image'])
            assert (img.getbbox() is None)==(name=='none')
            composite=Image.alpha_composite(Image.alpha_composite(body,img),hands)
            images.add(hashlib.sha256(composite.tobytes()).hexdigest())
        assert len(images)==5, f['key']
    print('J48: 216 entries (156 pose keys), 4 short staves + empty, recomposed.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--candidate',type=Path,default=DEFAULT)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--j47',action='store_true')
    parser.add_argument('--j48',action='store_true')
    args=parser.parse_args()
    with (HERE/'visuals.csv').open(encoding='utf8') as f:
        ids=list(csv.DictReader(f))
    assert len(ids)==len({i['visualId'] for i in ids})==8
    swords={i['itemId'] for i in ids if i['classId']=='swordsman'}
    with (args.candidate/'Config/Campaign/Items.csv').open(encoding='utf-8-sig') as f:
        assert swords=={r['id'] for r in csv.DictReader(f) if r['slot']=='weapon'}
    rows=collect(args.candidate)
    target=HERE/'anchors.jsonl'
    text=''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows)
    if args.write:
        target.write_text(text,encoding='utf8',newline='\n')
    assert target.read_text(encoding='utf8')==text, 'anchor index drift'
    print('J46 source poses:',dict(Counter(row['key'].rsplit('/')[1] for row in rows if row['key'].startswith('swordsman/'))),
          'C3:',dict(Counter(r['page'] for r in rows if 'page' in r)),
          'inspect occlusion:',sum(bool(r.get('inspectOcclusion')) for r in rows))
    if args.j47:
        check_j47(rows,swords)
    if args.j48:
        check_j48(rows,{i['itemId'] for i in ids if i['classId']=='summoner'})
