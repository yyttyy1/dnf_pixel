"""Read back J26's PNG cells. Run in an isolated process per supplier (module names overlap)."""
from pathlib import Path
import json
import shutil
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
NEXT = HERE.parents[1]
TEMP = NEXT.parents[2]/'tmp'
CASE = Path.cwd().resolve()
PACK = sys.argv[1]
if PACK not in ('J50','J51','J52') or CASE.parent != TEMP/'p4-j26-looks':
    raise SystemExit('Run via check.py')
sys.path.insert(0,str(NEXT/PACK))
if PACK=='J51':
    import base
from stage import module, require, digest, read

ART = Path('Assets/Resources/P4')
PROJECT = CASE/'Project'
ROOT = CASE/PACK
RELEASE = TEMP/'p4-j26/release'
PIN = '951819aa3da2fcd8b80f8c0e5279ad5de135cb62fddb27dca48c2ba01bfdb4b6'


def copies():
    # Only the runtime art common to both J26 manifests is used for release comparisons.
    # J26's separate release audit owns symbols, compilation and absence of the lab.
    require(digest(RELEASE/'candidate.sha256') == PIN,'release comparison changed')
    ROOT.mkdir()
    paths={'J50':['j50','j56'],'J51':['j50/swordsman','j51','j56/swordsman'],'J52':['j52/summoner']}[PACK]
    for mode,source in [('development',CASE),('release',RELEASE)]:
        known=read(source/'candidate.sha256')
        for key in [*paths,*(['j56/lab'] if mode=='development' and 'j56' not in paths else [])]:
            for path in (source/'Project'/ART/key).rglob('*'):
                if not path.is_file(): continue
                rel=path.relative_to(source/'Project')
                target=ROOT/mode/'Project'/rel
                target.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(path,target)
                require(digest(target)==known[rel.as_posix()],rel)
                if mode!='release': continue
                if rel.name=='index.json' and rel.parent.parent==ART/'j56':
                    record=json.loads((PROJECT/rel).read_bytes())
                    for c in record['clips']:
                        for frame in c['frames']:
                            for field in ['grip','off','key']: frame.pop(field)
                    require(record==json.loads(target.read_bytes()),rel)
                else: require(digest(target)==digest(PROJECT/rel),rel)


def common():
    import apply
    from PIL import Image, ImageOps
    j50 = module(NEXT/'J50/pixels.py')
    tool = module(NEXT/'J50/check.py').checks
    project=ROOT/'development/Project'
    original=tool.read
    # J51's lab now references the actual X clip instead of keeping a second set of cells.
    # Attach the production cells to lab keys in memory so J56 can compare them to J47.
    def laboratory(path):
        book=original(path)
        if path.parent.parent.name!='lab': return book
        if book['actor']=='summoner':
            book['clips']=book['clips'][:14]
            return book
        moves=original(project/ART/'j50/swordsman/index.json')
        lab=book['clips'][0]['frames']
        frames=moves['clips'][0]['frames']
        require(len(lab)==36 and len(frames)==35,'X keys')
        for i,f in enumerate(frames):
            ref=lab[i]
            require(ref['route']=='X' and ref['slot']==i and f['ms']==ref['ms'] and ref['behind']==f['behind'],ref)
            f.update({k:ref[k] for k in ['key','grip','off']})
        return moves
    # J56 resolves paths relative to its project; X pages live under j50 not j56/lab.
    # Work on an additional synthetic inspection directory only, never either copied source.
    proxy=ROOT/'inspector/Project'
    shutil.copytree(project/ART/'j56',proxy/ART/'j56')
    for page in (project/ART/'j50/swordsman').glob('page*.png'):
        shutil.copyfile(page,proxy/ART/'j56/lab/swordsman'/page.name)
    tool.read=laboratory
    tool.pixels(proxy)
    grips=frames=fx=0
    timing=original(j50.FX/'timing.json')['actions']['X']
    sheets={k:Image.open(j50.FX/v).convert('RGBA') for k,v in timing['layers'].items()}
    for actor in ('swordsman','summoner'):
        stand=j50.Book(project/ART/'j56'/actor)
        moves=j50.Book(project/ART/'j50'/actor)
        lab=laboratory(project/ART/'j56/lab'/actor/'index.json')
        if actor=='summoner': rawbook=j50.Book(project/ART/'j56/lab'/actor)
        refs={r['key']:r for c in lab['clips'] for r in c['frames']}
        work=[(stand,f,f) for seq in stand.clips.values() for f in seq]
        for clip,seq in moves.clips.items():
            source={'X':'J47/index','motion':'J48/index','bridge':'J48/bridge'}[clip]
            rows=original(NEXT/(source+'.json'))['frames']
            src=[r for r in rows if ('/X/' in r['key'] and r['ms']<520 if clip=='X' else r['clip']!='idle')]
            require(len(seq)==len(src),clip)
            for i,f in enumerate(seq):
                raw=refs[src[i]['key']]
                work.append((moves,f,raw))
                if clip!='X':
                    for layer in ['body','back','front','hands','weapon']:
                        for a,b in zip(f[layer],raw[layer],strict=True):
                            require(moves.image(a).tobytes()==rawbook.image(b).tobytes(),(raw['key'],layer))
                    continue
                x,y,w,h=timing['poses'][i]['rect']
                for layer,part in [('rearFx','back'),('frontFx','front')]:
                    a=sheets[part].crop((x,y,x+w,y+h)); b=moves.image(f[layer])
                    box=a.getchannel('A').getbbox()
                    require(a.getchannel('A').tobytes()==b.getchannel('A').tobytes() and
                            (not box or a.crop(box).tobytes()==b.crop(box).tobytes()),('F1',layer,i))
                    fx+=1
        for book,f,ref in work:
            require(f['ms']==ref['ms'] and f['behind']==ref['behind'] and f['weapon'][-1]==-1,ref['key'])
            for n in f['weapon'][:-1]:
                blade=book.image(n)
                for point in (ref['grip'],ref.get('off')):
                    if not point: continue
                    x,y=point
                    require(blade.getpixel((x,y))[3] and ImageOps.mirror(blade).getpixel((255-x,y))==blade.getpixel((x,y)),ref['key'])
                    grips+=1
            frames+=1
    require((frames,grips,fx)==(461,1984,70),'J50 coverage')
    print('PASS J50 keys, grip pixels and F1 layers:',frames,grips,fx)


copies()
if PACK=='J50': common()
elif PACK=='J51':
    import proof
    proof.verify(ROOT)
else:
    j52=module(NEXT/'J52/pixels.py')
    j52.WORK=CASE
    j52.verify(ROOT,joined=TEMP/'p4-j52/run-3qeo7b4w/combo/development/Project')
