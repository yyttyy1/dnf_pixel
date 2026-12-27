"""Apply just the equipment art to Summit. Every operation produces a new private Project."""
import argparse, runpy, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'Extend15'))
from extend import GAME, TMP, PINS, build, confirm, index, listing, manifest, need, read, sha, write

ROOT = GAME.parent
WORK = TMP/'p4-game-walkjoin'
SUMMIT = TMP/'p4-game-extend15/merge-ru66bbzz/Summit'
SWORD = TMP/'p4-ui-hub/sword-revtwq0e'
BASE = ('c86bbd6531145c14d6910fa43315ce944907832151519cd07de1a3731de943a6',1557)
INCOMING = ROOT/'solo/WalkArt/overlay'
ART = 'Assets/Resources/P4/'
TOWN = ART+'j51/town/'
SHEETS = {TOWN+'index.json', *(TOWN+f'page{i}.png' for i in range(6))}
CLOTH = [ART+'cloth-swordsman-town'+suffix+'.bytes' for suffix in ('-index','')]
PIN = 'c34c39843a454d426ca520407bacfc392665c199cea5a4e35a4f6bb3635cfa0d'


def scratch(prefix):
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,WORK)
    return Path(tempfile.mkdtemp(prefix=prefix,dir=WORK))


def copy_project(out,src,before,delta):
    need(out.is_relative_to(WORK) and out.resolve()==out and not out.exists(),out)
    need(delta.keys() <= SHEETS.union(CLOTH) <= before.keys(),'unexpected asset')
    after = before | {k:sha(b) for k,b in delta.items()}
    project = out/'Project'
    def copy(k): write(project/k,delta[k] if k in delta else read(src/k,before[k]))
    with ThreadPoolExecutor(6) as pool: list(pool.map(copy,sorted(after)))
    need(index(project)==after,'project copy drift')
    need(build.final_layout(project,after)==1054,'GUID count')
    write(out/'candidate.sha256',listing(after))
    print(out,len(after),sha(listing(after)),flush=True)
    return after


def incoming(ancestor,before,scratchpad):
    source = index(INCOMING)
    need(source.keys()<=SHEETS and TOWN+'index.json' in source and len(source)>1,source)
    need(all(before[k]==ancestor[k] for k in SHEETS),'upstream sheet changed')
    if (HERE/'incoming.sha256').is_file():
        need(source==manifest(HERE/'incoming.sha256'),'different WalkArt revision')
    write(scratchpad/'incoming.sha256',listing(source))
    delta = {k:read(INCOMING/k,h) for k,h in source.items() if before[k]!=h}
    for k in sorted(SHEETS):
        write(scratchpad/'bake'/k,delta[k] if k in delta else read(SUMMIT/'Project'/k,before[k]))
        if k.endswith('.png'):
            write(scratchpad/'bake'/(k+'.meta'),read(SUMMIT/'Project'/(k+'.meta'),before[k+'.meta']))
    baker = ROOT/'prep/P34/cloth.py'
    read(baker,PIN)
    need(__debug__,'the baker requires Python assertions')
    header,pixels,size = runpy.run_path(str(baker))['bake'](scratchpad/'bake'/TOWN,'swordsman')
    need(0<size<=8*1024*1024 and len(header)>64,'cloth size')
    delta.update(zip(CLOTH,(header,pixels)))
    need(index(INCOMING)==source and all(sha(v)!=before[k] for k,v in delta.items()),'incoming changed')
    return delta


def merge():
    base = confirm(SWORD,*BASE)
    before = confirm(SUMMIT,*PINS['Summit'])
    run = scratch('merge-')
    delta = incoming(base,before,run)
    after = copy_project(run/'Walk',SUMMIT/'Project',before,delta)
    need(before.keys()==after.keys(),'additions/removals')
    for name,table in [('before',before),('delta',after)]:
        write(run/'Walk'/(name+'.sha256'),listing({k:table[k] for k in delta}))
    for name in ('overlay','rollback'):
        with zipfile.ZipFile(run/'Walk'/(name+'.zip'),'x') as z:
            for k in sorted(delta):
                data = delta[k] if name=='overlay' else read(SUMMIT/'Project'/k,before[k])
                z.writestr(zipfile.ZipInfo(k),data,compress_type=zipfile.ZIP_DEFLATED)
    write(run/'Walk/incoming.sha256',read(run/'incoming.sha256'))
    return run/'Walk'


def replay(src,undo,archive=HERE):
    need(src.is_relative_to(TMP) and src.resolve(strict=True)==src and src.name=='Project',src)
    before = manifest(GAME/'Extend15/Summit/candidate.sha256',PINS['Summit'][0])
    prior = manifest(archive/'before.sha256')
    delta = manifest(archive/'delta.sha256')
    after = manifest(archive/'candidate.sha256')
    need(set(CLOTH)<=delta.keys()<=SHEETS.union(CLOTH) and prior=={k:before[k] for k in delta},'delta scope')
    need(before|delta==after and all(h!=prior[k] for k,h in delta.items()),'layer chain')
    expected,target,files = (after,before,prior) if undo else (before,after,delta)
    need(index(src)==expected,'source drift')
    with zipfile.ZipFile(archive/('rollback.zip' if undo else 'overlay.zip')) as z:
        need(sorted(z.namelist())==sorted(files),'wrong zip entries')
        blobs = {k:z.read(k) for k in files}
    need({k:sha(b) for k,b in blobs.items()}==files,'zip drift')
    out = scratch('undo-' if undo else 'replay-')/('Summit' if undo else 'Walk')
    need(copy_project(out,src,expected,blobs)==target,'output drift')
    return out/'Project'


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['merge','replay','undo'])
    ap.add_argument('project',type=Path,nargs='?')
    args = ap.parse_args()
    if args.mode=='merge':
        archive = merge()
        replay(replay(SUMMIT/'Project',False,archive),True,archive)
    else:
        need(args.project,'provide source Project')
        replay(args.project.absolute(),args.mode=='undo')
