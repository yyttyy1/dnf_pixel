"""Compile frozen M4 with hero + FX + enemy display, replay representative attack snapshots and inspect real atlases."""
from pathlib import Path
import json, os, subprocess, sys

here = Path(__file__).resolve().parent
tmp = here.parents[2] / 'tmp/p4-monsters'
tmp.mkdir(parents=True, exist_ok=True)
b = tmp.parent / 'm4-sound-win64'
unity = Path('D:/Unity/2022.3.62f3/Editor/Data')
libs = b / 'Player/Campaign_Data/Managed'
refs = ['/r:' + str(p) for p in libs.glob('*.dll') if p.name != 'Assembly-CSharp.dll']
cmd = [unity/'NetCoreRuntime/dotnet.exe', unity/'DotNetSdkRoslyn/csc.dll', '/nologo', '/noconfig',
       '/nostdlib', '/langversion:9', '/nowarn:0649,0414', '/out:pose.exe'] + refs
scripts = b / 'Project/Assets/Scripts'
files = {p.relative_to(scripts): p for p in scripts.rglob('*.cs')}
for p in (here/'Replace').rglob('*.cs'):
    files[p.relative_to(here/'Replace')] = p
entry = Path('Adventure/M4Game.cs')
source = files[entry].read_text(encoding='utf-8-sig')
for old, new in [
    ('view = new CombatSliceView(heroPrefab, battleMountain, enemySprite);',
     'view = new CombatSliceView(heroPrefab, battleMountain, enemySprite); game.Signal += view.OnMonsterSignal;'),
    ('view.SetBackdrop(game.Battle.EncounterId.EndsWith("04") ? battleTower : battleMountain);',
     'view.SetCampaignBackdrop(game, battleMountain, battleTower);')]:
    assert source.count(old) == 1
    source = source.replace(old, new)
files[entry] = tmp/'M4Game.cs'
files[entry].write_text(source, encoding='utf-8')
sources = list(files.values())
for group in ['hero', 'monsterfx', 'monsters']:
    sources.extend((here.parent/group/'Runtime').rglob('*.cs'))
subprocess.run(cmd + sources + [here/'PoseReplay.cs'], cwd=tmp, check=True)
print('Compiled', len(sources), 'sources and the replay harness', flush=True)
config = json.loads((scripts.parent/'Data/CombatConfig.json').read_text(encoding='utf-8-sig'))
(tmp/'rooms.txt').write_text(''.join(room['nodeId']+'\n' for room in config['chapterRooms']), encoding='utf-8')
levels = {a['id']:a['phase'] for a in config['enemyAttacks']}
enemies = {e['id']:e for e in config['enemies']}
casts = [(e['id'],e['kind'],a, str(phase)) for e in enemies.values() for a in e['attacks']
         for phase in range(levels[a], 3 if e['phaseThreshold'] else 2)]
(tmp/'casts.tsv').write_text(''.join('\t'.join(row)+'\n' for row in casts), encoding='utf-8')
subprocess.run([unity/'MonoBleedingEdge/bin/mono.exe','pose.exe'],cwd=tmp,check=True,
               env=dict(os.environ, MONO_PATH=str(libs)))
if '--runtime' in sys.argv:
    sys.exit(0)
from PIL import Image
scenes = (tmp/'scenes.txt').read_text(encoding='utf-8-sig').splitlines()
assert len(scenes) == 11, scenes
for key in scenes:
    png = here.parent/key.split('/')[1]/'Resources'/(key+'.png')
    with Image.open(png) as bg:
        assert bg.size == (1194,672), png
        assert bg.convert('RGBA').getchannel('A').getextrema() == (255,255), png
print('Opaque 1194 x 672 backgrounds:',len(scenes))
paths = (tmp/'paths.txt').read_text(encoding='utf-8-sig').splitlines()
absent = []
for key in paths:
    parent = key.split('/')[1]
    png = here.parent / parent / 'Resources' / (key+'.png')
    if not png.exists():
        absent.append(key)
        continue
    with Image.open(png) as canvas:
        boss = any(png.stem.startswith(e['id']) and e['kind']=='boss' for e in enemies.values())
        assert canvas.size == ((2048,1344) if boss else (1024,768)), png
        assert canvas.mode == 'RGBA', png
        w, h = canvas.width // 8, canvas.height // 6
        alpha = canvas.getchannel('A')
        for row in range(6):
            for col in range(8):
                cell = alpha.crop((col*w,row*h,col*w+w,row*h+h))
                assert cell.getbbox() and cell.getextrema() == (0,255), (key, row, col)
print('Valid atlas slots:', (len(paths)-len(absent)) * 48)
if absent:
    sys.exit('Missing: '+', '.join(absent))
