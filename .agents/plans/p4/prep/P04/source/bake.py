"""Build the small P07 runtime atlas using the local pixelfx skill, in a private engine copy."""
from capture import AGENTS, PACKAGE, TEMP
from pathlib import Path
from PIL import Image,ImageDraw
import json, shutil, subprocess, sys

ENGINE=TEMP/'engine'
OUT=PACKAGE/'Resources/P4/chapterfx'
W,H,COLS,Y=256,192,8,166
# clip, event detail, binding, visible cels, fps, pivotY
LIST=[('cart','mine_cart','source',12,24,Y),('tip','mine_ore','source',6,30,Y),
      ('ore','mine_ore','target',10,25,Y),('hammer','mine_hammer','target',8,25,Y),
      ('steam','mine_vent','source',6,30,184),('pin','mine.pin','point',12,25,Y),
      ('recoil','mine.recoil','source',14,25,Y)]

def bake(draft):
    if not ENGINE.is_dir(): shutil.copytree(AGENTS/'skills/pixelfx/engine', ENGINE)
    src=ENGINE/'src/fx/dnf'
    src.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(PACKAGE/'source/mine.js',src/'_mine.js')
    ids=[]; clips=[]; total=0
    for name,detail,anchor,n,fps,py in LIST:
        ids.append('dnf/mine-'+name)
        meta=dict(name='Copper rail '+name,desc=detail+' at '+anchor,tags=['dnf','mine'],
                  size=[W,H],origin=[128,py],duration=n/fps,loop=False,fps=fps,bg='dark',options={'seed':4})
        code="import {paint} from './_mine.js';\nexport const meta="+json.dumps(meta)+";\n"
        code+="export function draw(p,t){paint('"+name+"',p,t,meta.duration);}\n"
        (src/('mine-'+name+'.js')).write_text(code,encoding='utf8')
        event='WallStunned' if detail.startswith('mine.') else 'EnemyAttack'
        clips.append(dict(id=name,event=event,detail=detail,start=total,count=n,fps=fps,anchor=anchor,pivotX=128,pivotY=py,
                          durationMs=round(1000*n/fps),frameStartsMs=[round(i*1000/fps,3) for i in range(n)]))
        total+=n
    subprocess.run(['node','tools/render.mjs',*ids,'--all','--sheet','--zoom','1'],cwd=ENGINE,check=True,stdout=subprocess.DEVNULL)
    report=subprocess.check_output(['node','tools/check.mjs',*ids],cwd=ENGINE,text=True)
    print(report)
    if not draft: assert '0 fail, 0 with warnings' in report
    atlas=Image.new('RGBA',(COLS*W,((total+COLS-1)//COLS)*H))
    preview=Image.new('RGB',(W*5,len(ids)*141),'#242032')
    for r,(ident,clip) in enumerate(zip(ids,clips)):
        root=ENGINE/'records'/ident/ident.split('/')[1]
        raw=Image.open(root.with_suffix('.png')).convert('RGBA')
        desc=json.loads(root.with_suffix('.json').read_text(encoding='utf8'))
        assert len(desc['frames'])==clip['count']+1
        for j,fr in enumerate(desc['frames']):
            box=fr['frame'];x,y=box['x'],box['y']
            tile=raw.crop((x,y,x+W,y+H))
            if j==clip['count']:
                assert tile.getbbox()==None
                continue
            idx=clip['start']+j
            atlas.paste(tile,(W*(idx%COLS),H*(idx//COLS)))
            if not draft: assert tile.getbbox(),(ident,j)
            picks=[0,1,clip['count']//3,clip['count']//2,clip['count']-2]
            if j in picks:
                top=0 if clip['id'] in ('recoil','steam') else 50
                p=tile.crop((0,top,W,top+140))
                preview.paste(p,(W*picks.index(j),r*141),p)
        ImageDraw.Draw(preview).text((5,r*141+4),clip['id'],fill='#ddc8b8')
    spec=dict(frameWidth=W,frameHeight=H,columns=COLS,clips=clips,ppu=32,filterMode='Point',
              mipmaps=False,compression='Uncompressed',wrapMode='Clamp',maxSize=2048,origin='top-left',facing='right')
    dest=TEMP if draft else OUT
    atlas.save(dest/'mine.png',compress_level=9)
    (dest/'mine.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf8')
    preview.save(TEMP/'draft.png')
    print('BAKED',total,atlas.size,dest)

if __name__=='__main__': bake('--draft' in sys.argv)
