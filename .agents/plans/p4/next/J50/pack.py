"""Use J56's five-view books in place. Only pack the extra, playable motion cells."""
import csv
import json
from PIL import Image
from stage import HERE, NEXT, RT, WORK, BASE, module, require

j56 = module(NEXT/'J56/apply.py')
j56.WORK = WORK
read = j56.read
MOTION = 'Assets/Resources/P4/j50'
FX = HERE.parents[3]/'art/production-v1/F1/v02'


def bindings():
    with (NEXT/'J46/visuals.csv').open(encoding='utf8') as source:
        return list(csv.DictReader(source))


def extra(actor, tiles, weapons):
    if actor=='summoner':
        for kind, file, n in [('motion','index',32),('bridge','bridge',64)]:
            rows = [f for f in read(NEXT/f'J48/{file}.json')['frames'] if f['clip']!='idle']
            require(len(rows)==n,kind)
            # J23 selects Page + Slot; retain its native ordering (including turn target side).
            yield dict(id=kind, frames=[tiles.frame('J48',f,weapons,False) for f in rows])
        return
    timeline = read(FX/'timing.json')['actions']['X']
    expected = [f['ms'] for f in read(BASE/'Assets/Resources/P4/hero/poses.json')['frames'] if f['clip']=='X']
    source = [f for f in read(NEXT/'J47/index.json')['frames'] if '/X/' in f['key']]
    sheet = {k:Image.open(FX/v).convert('RGBA') for k,v in timeline['layers'].items()}
    light = [f for f in timeline['poses'] if f['hold']>0]
    require([f['ms'] for f in light]==expected==[f['ms'] for f in source[:-1]] and
            len(expected)==35 and expected[17]==249 and source[-1]['ms']==520,'X timeline changed')
    frames = []
    for f,v in zip(source,light):
        row = tiles.frame('J47',f,weapons,False)
        x,y,w,h = v['rect']
        require((w,h)==(256,192) and v['measured']['Grip_Main']==f['gripMain'],f['key'])
        for label,key in [('rearFx','back'),('frontFx','front')]:
            row[label] = tiles.tile(sheet[key].crop((x,y,x+w,y+h)))
        frames.append(row)
    yield dict(id='X',duration=520,frames=frames)


def pack(project):
    template = j56.J49['read_base'](j56.J49['pinned'](),'Assets/Resources/P4/hero/base.png.meta')
    palette = read(NEXT/'J55/palette.json')
    for actor in ['swordsman','summoner']:
        folder = project/MOTION/actor
        folder.mkdir(parents=True)
        weapons = [r['visualId'] for r in bindings() if r['classId']==actor]+['none']
        require(weapons==read(project/j56.ART/actor/'index.json')['weapons'],actor)
        tiles = j56.Tiles(actor,palette)
        clips = list(extra(actor,tiles,weapons))
        pages,cells = tiles.write(folder,template)
        for p in folder.glob('*.png.meta'):
            data = p.read_bytes()
            guid = j56.sha(('J50/'+p.relative_to(project).as_posix()).encode())[:32].encode()
            p.write_bytes(data.replace(data.split(b'guid: ')[1][:32],guid,1))
        doc = dict(actor=actor,tones=j56.TONES,weapons=weapons,pages=pages,cells=cells,clips=clips)
        (folder/'index.json').write_bytes(json.dumps(doc,separators=(',',':')).encode())
        print('J50',actor,len(pages),'pages',len(cells),'cells',sum(len(c['frames']) for c in clips),'frames',flush=True)
    for path in [project/MOTION,*(project/MOTION).rglob('*')]:
        if path.suffix!='.meta': j56.metadata(path,project)
