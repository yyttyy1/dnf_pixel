"""Run from P05 or project root. Only the private engine copy writes records."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
from PIL import Image

BASE = Path(__file__).resolve().parent
AGENTS = BASE.parents[3]
TMP = AGENTS / 'tmp/p4-prep-p05'
ENGINE = TMP / 'engine'
OUT = BASE / 'Resources/P4/chapterfx'
PROJECT = AGENTS / 'tmp/p4-j16/Project'
RECORDS = ENGINE / 'records/dnf'
W, H, COLS = 320, 208, 6
CONFIG = [
    ('rill-draw', 'MpDrained', 'rift_ebb|rift_flood|rift_reflux', 'point', 12, 25),
    ('brine-ram', 'EnemyAttack', 'rift_hammer', 'source', 9, 30),
    ('pearl-cut', 'EnemyAttack', 'rift_flash', 'source', 6, 30),
    ('lock-reverse', 'Interrupted', 'rift_rebound', 'point', 15, 25),
]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def frames(name):
    source = RECORDS / name
    with Image.open(source / (name+'.png')) as image:
        data = json.loads((source / (name+'.json')).read_bytes())
        fx = data['meta']['pixelfx']
        assert image.mode=='RGBA' and fx['frameSize']==[W,H] and fx['pivot']==[160,200] and not fx['loop']
        parts=[]
        for cell in data['frames']:
            r=cell['frame']
            assert (r['w'],r['h'])==(W,H)
            parts.append(image.crop((r['x'],r['y'],r['x']+W,r['y']+H)))
        assert parts.pop().getbbox() is None, name+' retained paint at t=duration'
        return fx,parts

def pack():
    OUT.mkdir(exist_ok=True,parents=True)
    total=sum(c[4] for c in CONFIG)
    atlas=Image.new('RGBA',(W*COLS,H*((total+COLS-1)//COLS)))
    result=dict(frameWidth=W,frameHeight=H,columns=COLS,ppu=32,filterMode='Point',
                wrapMode='Clamp',mipmaps=False,compression='None',npotScale='None',clips=[])
    cursor=0
    for name,event,detail,anchor,n,fps in CONFIG:
        fx,cells=frames(name)
        assert len(cells)==n and fx['fps']==fps
        result['clips'].append(dict(id=name.replace('-','_'),event=event,detail=detail,start=cursor,
            count=n,fps=fps,anchor=anchor,pivotX=160,pivotY=200,loop=False,
            positiveDamageOnly=event=='MpDrained',mirrorByFacing=anchor=='source',
            durationMs=round(n*1000/fps),frameStartMs=[round(i*1000/fps,6) for i in range(n)]))
        for tile in cells:
            assert tile.getbbox(),(name,cursor)
            atlas.paste(tile,((cursor%COLS)*W,(cursor//COLS)*H))
            cursor+=1
    atlas.save(OUT/'rift.png')
    (OUT/'rift.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print(f'{cursor} RGBA frames / {atlas.width}x{atlas.height} SHA256 {sha(OUT / "rift.png")}')

if __name__=='__main__':
    shutil.copytree(AGENTS/'skills/pixelfx/engine',ENGINE,dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('records'))
    shutil.copytree(BASE/'engine/src',ENGINE/'src',dirs_exist_ok=True)
    ids=['dnf/'+c[0] for c in CONFIG]
    subprocess.run(['node','tools/render.mjs',*ids,'--all','--zoom','1','--sheet'],cwd=ENGINE,check=True)
    subprocess.run(['node','tools/check.mjs',*ids],cwd=ENGINE,check=True)
    pack()
