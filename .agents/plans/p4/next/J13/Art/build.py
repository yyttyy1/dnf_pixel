"""Build the original J13 sheet with a private copy of the project's pixelfx engine."""
from pathlib import Path
import json
import shutil
import subprocess
from PIL import Image

here = Path(__file__).resolve().parent
agents = here.parents[4]
engine = agents/'tmp/p4-j13/engine'
src = agents/'skills/pixelfx/engine'
for folder in ('src', 'tools'):
    if not (engine/folder).exists():
        shutil.copytree(src/folder, engine/folder)
for p in src.glob('*.json'):
    shutil.copyfile(p, engine/p.name)
name = 'court-verdict'
fx = engine/'src/fx/dnf'
fx.mkdir(exist_ok=True)
shutil.copyfile(here/(name+'.js'), fx/(name+'.js'))
subprocess.run(['node','tools/render.mjs','dnf/'+name,'--zoom','1','--all','--sheet'],cwd=engine,check=True)
subprocess.run(['node','tools/check.mjs','dnf/'+name],cwd=engine,check=True)
records = engine/'records/dnf'/name
sheet = Image.open(records/(name+'.png')).convert('RGBA')
frames = json.loads((records/(name+'.json')).read_text(encoding='utf8'))['frames']
atlas = Image.new('RGBA',(192*8,144*4))
assert len(frames)==33
for i, frame in enumerate(frames):
    f = frame['frame']
    x,y = f['x'],f['y']
    tile = sheet.crop((x,y,x+192,y+144))
    if i==32:
        assert not tile.getbbox()
        continue
    assert tile.getbbox() and f['w']==192 and f['h']==144 and frame['duration']==50
    atlas.paste(tile,(192*(i%8),144*(i//8)))
dest = here.parent/'Assets/Resources/P4/beast4'
dest.mkdir(exist_ok=True,parents=True)
atlas.save(dest/(name+'.png'))
