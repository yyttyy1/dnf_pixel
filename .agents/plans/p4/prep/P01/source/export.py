"""Run from any directory in the project. Only the P01 packet and its temp copy are writable."""
from pathlib import Path
import subprocess, shutil, json
from PIL import Image

src = Path(__file__).resolve().parent
out = src.parent
root = out.parents[4]
tmp = root / '.agents/tmp/p4-prep-p01'
engine = tmp / 'engine'
states = ['idle','respond','depart','arrive']

def pixelfx(*args):
    subprocess.run(['node', *args], cwd=engine,check=True)

def export():
    if not engine.exists():
        shutil.copytree(root/'.agents/skills/pixelfx/engine',engine,ignore=shutil.ignore_patterns('records','.git'))
    dest=engine/'src/fx/dnf'
    dest.mkdir(exist_ok=True)
    for f in src.glob('*.js'): shutil.copyfile(f,dest/f.name)
    ids=['dnf/quay-'+s for s in states]
    pixelfx('tools/render.mjs',*ids,'--sheet','--max','6','--zoom','2')
    pixelfx('tools/check.mjs',*ids)
    atlas=Image.new('RGBA',(640,640))
    data={'image':'quay.png','size':[640,640],'columns':8,'cell':[80,80],'pivot':[40,60],
          'units':'world px, top left, +x east, +y south','frameOrder':'row major, zero based',
          'maps':{'dusk_town':{'ring':'south_ring','center':[846,602],'solo':[782,602]},
                  'bell_quay':{'ring':'home_ring','center':[320,280],'solo':[320,224],'pair':[[296,224],[344,224]]}},'clips':{}}
    i=0
    for state in states:
        fx='quay-'+state
        bundle=engine/'records/dnf'/fx
        meta=json.loads((bundle/(fx+'.json')).read_text('utf8'))
        info=meta['meta']['pixelfx']
        assert info['pivot']==data['pivot'] and info['frameSize']==data['cell']
        parts=meta['frames']
        page=Image.open(bundle/(fx+'.png')).convert('RGBA')
        keys=[]
        for step in parts:
            rect=step['frame']
            x,y=rect['x'],rect['y']
            keys.append(page.crop((x,y,x+80,y+80)))
        if not info['loop']:
            assert keys.pop().getbbox() is None  # endpoint is a check, not a 50 ms hold
        ms=parts[0]['duration']
        assert all(part['duration']==ms for part in parts)
        data['clips'][state]={'first':i,'count':len(keys),'frameMs':ms,'durationMs':len(keys)*ms,
                              'loop':info['loop'],'anchor':'landing' if state=='arrive' else 'center'}
        for key in keys:
            assert key.getbbox()
            atlas.paste(key,((i%8)*80,(i//8)*80)); i+=1
    assert i==64
    atlas.save(out/'quay.png')
    (out/'quay.json').write_text(json.dumps(data,indent=2)+'\n','utf8')

if __name__=='__main__': export()
