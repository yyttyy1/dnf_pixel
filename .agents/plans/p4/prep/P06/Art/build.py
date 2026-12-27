"""Rebuild the private P06 court sheet. No writes to Assets, the skill, or J16."""
import csv
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image

here=Path(__file__).resolve().parent
pack=here.parent
agents=here.parents[4]
project=agents/'tmp/p4-j16/Project'
out=pack/'Assets/Resources/P4/chapterfx'
tmp=agents/'tmp/p4-prep-p06'
engine=tmp/'engine'

def build():
    source=agents/'skills/pixelfx/engine'
    if not engine.exists():shutil.copytree(source,engine)
    fx=engine/'src/fx/dnf'
    fx.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(here/'court.js',fx/'court.js')
    def node(*args):
        result=subprocess.run(['node',*args],cwd=engine,capture_output=True,check=True,timeout=55)
        return result.stdout.decode('utf8').strip()
    print(node('tools/render.mjs','dnf/court','--zoom','1','--all','--sheet'))
    check=node('tools/check.mjs','dnf/court')
    print(check)
    assert '0 fail, 0 with warnings' in check
    data=node('--input-type=module','-e',"import {clips} from './src/fx/dnf/court.js'; console.log(JSON.stringify(clips))")
    clips=json.loads(data)
    records=engine/'records/dnf/court'
    frames=json.loads((records/'court.json').read_text(encoding='utf8'))['frames']
    original=Image.open(records/'court.png').convert('RGBA')
    w,h,cols=176,192,11
    parsed={"frameWidth":w,"frameHeight":h,"columns":cols,"clips":clips}
    atlas=Image.new('RGBA',(cols*w,10*h))
    assert len(frames)==111
    for i,info in enumerate(frames):
        f=info['frame'];x,y=f['x'],f['y']
        assert (f['w'],f['h'])==(w,h)
        tile=original.crop((x,y,x+w,y+h))
        if i==110:
            assert tile.getbbox() is None
            continue
        l,t,r,b=tile.getbbox()
        assert l>=2 and t>=2 and r<=w-2 and b<=h-2,(i,l,t,r,b)
        atlas.paste(tile,(i%cols*w,i//cols*h))
    with (project/'Config/Campaign/EnemyAttacks.csv').open(encoding='utf-8-sig') as data:
        attacks={row['id']:row for row in csv.DictReader(data) if row['id'].startswith('court_')}
    assert {c['detail'] for c in clips if c['event']=='EnemyWarning'}==set(attacks)
    assert {c['detail'] for c in clips if c['event']=='EnemyAttack'}==set(attacks)|{'court_echo'}
    assert len({c['id'] for c in clips})==len({(c['event'],c['detail']) for c in clips})==13
    cursor=0; ymin=672; ymax=0
    for c in clips:
        assert c['start']==cursor and 0<c['pivotX']<w and 0<c['pivotY']<h
        if c['event']=='EnemyWarning':
            ms=int(attacks[c['detail']]['warningMs'])
            assert (c['count']-1)*125 < ms <= c['count']*125 and c['fps']==8
        else:assert c['count']==8 and c['fps']==20
        for j in range(cursor,cursor+c['count']):
            x,y=j%cols*w,j//cols*h
            _,a,_,b=atlas.crop((x,y,x+w,y+h)).getbbox()
            ymin=min(ymin,424+a-c['pivotY'])
            ymax=max(ymax,582+b-c['pivotY'])
        cursor+=c['count']
    assert cursor==110
    # 1194x672 battle, 1280x720 IMGUI, y=198 bottom of keeper hint and
    # y=634 top of slot bar. Use exclusive last row of each nonzero alpha box.
    assert ymin*720/672>198 and ymax*720/672<634,(ymin,ymax)
    print(f'All 110 frames between y={ymin} and {ymax} (exclusive), including the outermost lanes.')
    out.mkdir(parents=True,exist_ok=True)
    atlas.save(out/'court.png')
    (out/'court.json').write_text(json.dumps(parsed,indent=2)+'\n',encoding='utf8',newline='\n')
    for ext,template in [('png','beast4/court-verdict.png.meta'),('json','monsterfx/cues.json.meta')]:
        path=out/f'court.{ext}.meta'
        text=(project/'Assets/Resources/P4'/template).read_text(encoding='utf8')
        lines=text.splitlines()
        lines[1]='guid: '+hashlib.sha256(('P06:chapterfx:'+ext).encode()).hexdigest()[:32]
        path.write_text('\n'.join(lines)+'\n',encoding='utf8',newline='\n')
    print('13 clips / 110 cells, clean margin >= 2px, one blank terminal removed.')
    for path in sorted(out.glob('court.*')):
        print(hashlib.sha256(path.read_bytes()).hexdigest(),path.name)
if __name__=='__main__':build()
