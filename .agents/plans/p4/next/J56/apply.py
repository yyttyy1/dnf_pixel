"""Assemble J56 into a disposable campaign copy, never the live project or saves."""
import argparse
import hashlib
import json
from pathlib import Path
from runpy import run_path
import shutil
import tempfile

from PIL import Image

HERE = Path(__file__).resolve().parent
NEXT = HERE.parent
TEMP = HERE.parents[3] / 'tmp'
WORK = TEMP / 'p4-j56'
BASE = TEMP / 'p4-j16/Project'
RT = Path('Assets/Campaign/Runtime')
CODE = RT / 'Features/wardrobe'
ART = Path('Assets/Resources/P4/j56')
J49 = run_path(str(NEXT / 'J49/pack.py'))
TONES = ['original', 'porcelain', 'peach', 'honey', 'bronze', 'chestnut']
VIEWS = ['angled', 'right', 'back', 'left', 'front']
sha = J49['sha']
require = J49['require']


def read(path):
    return json.loads(path.read_bytes())


def rgb(value):
    return tuple(bytes.fromhex(value[1:]))


class Tiles(J49['Atlas']):
    """Crop after painting a single independent layer. Reuse exact copies across clips and tones."""
    def __init__(self, actor, palette):
        super().__init__(NEXT)
        self.actor = actor
        self.masks = palette['masks'][actor]
        self.maps = [{rgb(k):rgb(v) for k,v in palette['maps'][actor][tone].items()} for tone in TONES]

    def tile(self, image):
        box = image.getchannel('A').getbbox()
        if not box:
            return -1
        tile = image.crop(box)
        key = box, sha(tile.tobytes())
        if key not in self.ids:
            self.tiles.append((box, tile))
            self.ids[key] = len(self.tiles)
        return self.ids[key]

    def layer(self, folder, name, weapon=False):
        rel = folder + '/' + name
        if rel in self.files:
            return self.files[rel]
        path = (NEXT / rel).resolve(strict=True)
        require(path.is_relative_to(NEXT / folder), rel)
        with Image.open(path) as f:
            require(f.size == (256,192) and 'A' in f.getbands(), rel)
            original = f.convert('RGBA')
        if weapon:
            result = self.tile(original)
        else:
            runs = self.masks[rel]
            require(len(runs)%2 == 0, rel)
            result = [self.tile(original)]
            for mapping in self.maps[1:]:
                image = original.copy()
                pixels = image.load()
                for start, length in zip(runs[::2], runs[1::2]):
                    require(0 <= start < start+length <= 256*192, rel)
                    for i in range(start, start+length):
                        pos = i%256, i//256
                        c = pixels[pos]
                        if c[3] == 255: pixels[pos] = mapping.get(c[:3],c[:3]) + (c[3],)
                result.append(self.tile(image))
        self.files[rel] = result
        return result

    def frame(self, folder, f, weapons, lab):
        def sleeve(part):
            if self.actor == 'summoner': return [-1]*len(TONES)
            return [i for s in ('base', 'sleeve') for i in self.layer(folder, f['sleeves'][s][part])]
        pieces = [self.layer(folder, f['weapons'][w]['image'], True) for w in weapons]
        require(pieces[-1] == -1 and min(pieces[:-1]) > 0, f['id'])
        row = dict(ms=f['ms'], body=self.layer(folder,f['body']), hands=self.layer(folder,f['hands']),
                   weapon=pieces, back=sleeve('back'), front=sleeve('front'), behind=f.get('weaponBehind', False))
        require(min(row['body']) > 0, f['id'])
        if lab: row.update(grip=f['gripMain'], off=f['gripOff'], key=f['key'])
        return row


def clip(name, frames, duration):
    require(frames and frames[0]['ms'] == 0 and frames[-1]['ms'] <= duration and
            all(a['ms'] < b['ms'] for a,b in zip(frames,frames[1:])), name)
    return dict(id=name, duration=duration, frames=frames)


def standing(tiles, weapons, lab):
    sword = tiles.actor == 'swordsman'
    first, rest = ('J53','J58') if sword else ('J48','J54')
    source = read(NEXT / first / 'index.json')['frames']
    angles = read(NEXT / rest / 'index.json')['frames']
    if not sword: source = [f for f in source if f['clip']=='idle' and f['side']==1]
    clips = []
    for i, view in enumerate(VIEWS):
        frames = source if i == 0 else [f for f in angles if f['view']==view]
        ms = [0,700,880,1280,1350,1460] if sword else list(range(0,6000,100))
        require([f['ms'] for f in frames] == ms, view)
        rows = [tiles.frame(first if i==0 else rest, f, weapons, lab) for f in frames]
        clips.append(clip(view, rows, 1680 if sword else 6000))
    return clips


def lab_clips(tiles, weapons):
    if tiles.actor == 'summoner':
        frames = read(NEXT/'J48/index.json')['frames'] + read(NEXT/'J48/bridge.json')['frames']
        for action, label in zip(('walk','run','start','stop','accelerate','brake','turn'),
                                 ('步行','跑步','起步','停步','加速','刹车','转身')):
            for side, direction in ((1,'右'), (-1,'左')):
                rows = [tiles.frame('J48',f,weapons,True) for f in frames if f['action']==action and f['side']==side]
                yield clip(label + ' · ' + direction, rows, len(rows)*100)
        return
    anchors = {f['key']: f for f in map(json.loads,(NEXT/'J46/anchors.jsonl').read_bytes().splitlines())}
    def raw(key, ms, sheet, x, y, w=256, h=192, dx=0, dy=0):
        a = anchors['swordsman/' + key]
        return dict(ms=ms,key=a['key'],sheet=sheet,x=x,y=y,w=w,h=h,dx=dx,dy=dy,
                    grip=a['gripMain'],off=a['gripOff'],inspect=a.get('inspectOcclusion',False))
    x = [tiles.frame('J47',f,weapons,True) for f in read(NEXT/'J47/index.json')['frames'] if '/X/' in f['key']]
    require(len(x)==36 and x[17]['ms']==249 and x[-1]['ms']==520, 'Unexpected X pose timeline')
    for f in x: f['inspect'] = anchors.get(f['key'],{}).get('inspectOcclusion',False)
    yield clip('横斩',x,520)  # exit pose at 520 ms: manual stepping only
    poses = read(BASE/'Assets/Resources/P4/hero/poses.json')['frames']
    for name, label, duration in [('idle','战斗站立',1680),('walk','战斗步行',1200),('run','战斗跑步',420),
                                   ('jump','跳跃',700),('hurt','受击',360),('A','追斩',380),('S','破势',600),('D','回风守',410)]:
        rows = [raw(f"hero/{name}/{p['ms']:g}",p['ms'],'P4/hero/@',p['x'],p['y'],p['w'],p['h'],
                    128-p['px'],180+p['py']-p['h']) for p in poses if p['clip']==name]
        yield clip(label, rows, duration)
    for n, ticks in enumerate([27,27,36],1):
        phase = [0,3,5,9,12,16,19,19+(ticks-18)//2]
        rows = [raw(f'cut/{n}/{i}',t*1000/120,'P4/mobility/cut-@',256*i,192*(3-n)) for i,t in enumerate(phase)]
        yield clip('三渡 · '+str(n), rows, ticks*1000/120)
    moves = read(BASE/'Assets/Resources/P4/j14/motions.json')['clips']
    for name, label in [('whirlwind','旋风'), ('parry','招架'), ('skyfall','天落'), ('edge_storm','刃风')]:
        rows, offset = [], 0
        for m in moves:
            if 'swordsman_'+name != m['skill']: continue
            for i, ms in enumerate(m['ms'],m['start']):
                key = f"j14/{m['skill']}/{m['segment']}/{ms}"
                rows.append(raw(key, ms+offset, 'P4/j14/@',336*(i%6),186*(10-i//6),336,186))
            offset += m['duration']
        yield clip(label, rows, offset)
    for kind, label, hold in [('w','行走',50), ('r','奔跑',30), ('s','起步',30), ('p','停步',30),
                              ('a','加速',30), ('b','刹车',30)]:
        entries = sorted((a['slot'],k.split('/')[-1]) for k,a in anchors.items() if k.startswith('swordsman/town/'+kind))
        rows = [raw('town/'+key,i*hold,'town:'+str(slot//64)+'@',256*(slot%8),
                    (1152 if slot<64 else 1536)-192*(slot%64//8+1)) for i,(slot,key) in enumerate(entries)]
        yield clip(label,rows,hold*len(rows))


def metadata(path, project):
    meta = Path(str(path)+'.meta')
    if meta.exists(): return
    guid = sha(('J56/'+path.relative_to(project).as_posix()).encode())[:32]
    meta.write_bytes((f'fileFormatVersion: 2\nguid: {guid}\n' + ('folderAsset: yes\n' if path.is_dir() else '')).encode())


def resources(project, lab):
    palette = read(NEXT/'J55/palette.json')
    require([v['id'] for v in palette['tones']]==TONES,'Unexpected palette')
    template = J49['read_base'](J49['pinned'](),'Assets/Resources/P4/hero/base.png.meta')
    for actor, first in [('swordsman','J53'),('summoner','J48')]:
        weapons = [w['id'] for w in read(NEXT/first/'index.json')['weapons']]
        for debug in ([False,True] if lab else [False]):
            target = project/ART/('lab' if debug else '')/actor
            target.mkdir(parents=True)
            tiles = Tiles(actor,palette)
            clips = list(lab_clips(tiles,weapons)) if debug else standing(tiles,weapons,lab)
            pages, cells = tiles.write(target, template)
            # J49 names pages by actor only. Generate separate deterministic IDs for release and lab.
            for p in target.glob('*.png.meta'):
                data = p.read_bytes()
                guid = sha(('J56/'+p.relative_to(project).as_posix()).encode())[:32].encode()
                p.write_bytes(data.replace(data.split(b'guid: ')[1][:32],guid,1))
            index = dict(actor=actor, tones=TONES, weapons=weapons, pages=pages, cells=cells, clips=clips)
            (target/'index.json').write_bytes(json.dumps(index,ensure_ascii=False,separators=(',',':')).encode())
            print(actor,'lab' if debug else 'player',len(clips),'clips',sum(len(c['frames']) for c in clips),'frames',len(cells),'cells',flush=True)
    for p in [project/ART,*list((project/ART).rglob('*'))]:
        if p.suffix != '.meta': metadata(p,project)


def code(project):
    hooks = {
        'TownAtlas.cs': ('if (atlas == AtlasPage.Lobby) CloseLobby();',
            'if (atlas == AtlasPage.Lobby) CloseLobby();\n            if (atlas == AtlasPage.Wardrobe) CloseWardrobe();'),
        'CampaignHud.cs': ('void ChangeOutfit() => WearWardrobe((world.Look + 1) % 4);',
            'void ChangeOutfit() => SwitchWardrobeSleeve();')}
    changes = {}
    for name,(old,new) in hooks.items():
        dst = project/RT/'Adventure'/name
        data = dst.read_bytes()
        require(data.count(old.encode()) == 1 and new.encode() not in data, name)
        changes[dst] = data.replace(old.encode(),new.encode().replace(b'\n',b'\r\n' if b'\r\n' in data else b'\n'))
    for src in (HERE/CODE).glob('*.cs'):
        dst = project/CODE/src.name
        if src.name in ('Wardrobe.cs','WardrobeStore.cs'):
            require(dst.read_bytes() == (BASE/CODE/src.name).read_bytes(),'Conflict: '+src.name)
        else: require(not dst.exists() and not Path(str(dst)+'.meta').exists(),'Already present: '+src.name)
        changes[dst] = src.read_bytes()
    for dst, data in changes.items():
        dst.write_bytes(data)
        metadata(dst,project)


def apply(project, lab=False):
    project = project.resolve(strict=True)
    require(project.name=='Project' and any(project.is_relative_to(TEMP/d) for d in
            ('p4-j56','p4-j50','p4-j23')),'Use a fresh staging Project under p4-j56/j50/j23')
    require(not (project/ART).exists() and not (project/ART.with_suffix('.meta')).exists(),'Existing mirror resources')
    for path in [project/ART,project/CODE,project/RT/'Adventure']:
        require(path.resolve() == path,'Redirected destination')
    WORK.mkdir(exist_ok=True)
    package = Path(tempfile.mkdtemp(prefix='art-',dir=WORK))
    resources(package,lab)
    code(project)
    shutil.copytree(package/ART,project/ART)
    shutil.copyfile(package/ART.with_suffix('.meta'),project/ART.with_suffix('.meta'))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    cli.add_argument('--lab',action='store_true',help='Only for Editor / development builds; extra action resources')
    args = cli.parse_args()
    apply(args.project,args.lab)
