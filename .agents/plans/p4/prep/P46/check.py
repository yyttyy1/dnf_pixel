"""Offline C# 9 build. All copied inputs and produced assemblies live under p4-prep-p46."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
from PIL import Image

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp'
J26 = TEMP / 'p4-j26'
RT = Path('Assets/Campaign/Runtime')
HASH = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
SDK = Path(os.environ['ProgramFiles'])/'dotnet'
CSC = max((SDK/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
REF = max((SDK/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
digest = lambda data: hashlib.sha256(data).hexdigest()


def pins(record=False):
    paths = [J26/'candidate.sha256',J26/'compile.rsp', HERE.parent/'P56/apply.py',HERE.parent/'P47/Art/masks.png']
    paths.extend(sorted((HERE.parent/'P56/Runtime').glob('Ferry*.cs')))
    paths.extend(sorted((HERE.parent/'P47/Runtime').glob('*.cs')))
    lines=[]
    for p in paths:
        source=p.relative_to(HERE.parent) if p.is_relative_to(HERE.parent) else p.relative_to(TEMP)
        lines.append(digest(p.read_bytes())+'  '+source.as_posix())
    text='\n'.join(lines)+'\n'
    target=HERE/'inputs.sha256'
    if record:
        target.write_text(text,'utf8',newline='\n')
    elif target.read_text('utf8')!=text:
        raise ValueError('P46 dependency change: inspect before --record')


def check_art(work):
    # Regenerate the original layered map away from its checked-in masters.
    shutil.copytree(HERE/'Source',work/'Source')
    subprocess.run([sys.executable,'-B',work/'Source/paint.py'],cwd=work,check=True)
    for asset in [*(HERE/'Art').glob('*.png'),*(HERE/'Source').glob('*.png')]:
        a,b=Image.open(asset), Image.open(work/asset.relative_to(HERE))
        assert a.mode==b.mode=='RGBA' and a.size==b.size and a.tobytes()==b.tobytes(),asset
    spec=json.loads((HERE/'Art/index.json').read_text('utf8'))
    assert spec==json.loads((work/'Art/index.json').read_text('utf8'))
    atlas=Image.open(HERE/'Art/signs.png')
    seen=set()
    for name,(x,y,w,h) in spec['cells'].items():
        tile=atlas.crop((x,y,x+w,y+h))
        assert tile.getchannel('A').getextrema()==(0,255) and tile.tobytes() not in seen,name
        seen.add(tile.tobytes())
    assert len(seen)==24
    tmx=work/'Source/lantern_walk.tmx'
    anchors={n.get('name'):[int(n.get(k)) for k in ('x','y')] for n in ET.parse(tmx).findall('objectgroup[@id="5"]/object')}
    assert [anchors['copper'],anchors['kite']]==spec['stands'] and anchors['entry']==spec['entry']
    binary=Path(os.environ['ProgramFiles'])/'Tiled/tmxrasterizer.exe'
    subprocess.run([binary,tmx,work/'render.png'],cwd=work,check=True)
    render=Image.open(work/'render.png').convert('RGBA')
    street=Image.open(HERE/'Art/street.png')
    assert render.size==street.size==(640,360) and render.tobytes()==street.tobytes()
    print('PASS: 24 distinct alpha tiles; Tiled 640x360 vs street, 0 changed pixels')


def take_inputs(work, full):
    manifest = (J26/'candidate.sha256').read_bytes()
    if digest(manifest) != HASH:
        raise ValueError('J26 manifest changed')
    project = work/'Project'
    for line in manifest.decode('utf8').splitlines():
        sha, name = line.split('  ',1)
        if not name.startswith(RT.as_posix()+'/') or not name.endswith('.cs'):
            if name != 'Assets/Data/Campaign.json':
                continue
        elif not full and not name.startswith((RT/'Input').as_posix()+'/'):
            continue
        data = (J26/'Project'/name).read_bytes()
        if digest(data) != sha:
            raise ValueError(name)
        dest = project/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    return project


def compile_cs(work, opts, sources):
    lines = opts + ['"'+p.as_posix()+'"' for p in sources]
    (work/'compile.rsp').write_text('\n'.join(lines)+'\n','utf8')
    subprocess.run(['dotnet',CSC,'-noconfig','@compile.rsp'],cwd=work,check=True)


def probe(work, sources, name='RouteProbe', args=()):
    opts = ['-nologo','-nostdlib+','-langversion:9.0','-target:exe','-nowarn:0649,0414',f'-out:{name}.dll']
    opts += ['-r:"'+p.as_posix()+'"' for p in sorted(REF.glob('*.dll'))]
    compile_cs(work,opts,sources)
    (work/f'{name}.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}),'utf8')
    subprocess.run(['dotnet',name+'.dll',*args],cwd=work,check=True)


def main():
    folder = TEMP/'p4-prep-p46'
    folder.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=folder,prefix='check-'))
    project = take_inputs(work, '--route' not in sys.argv)
    src = project/RT
    rules = sorted((HERE/'Runtime').glob('*.cs'))
    probe(work,[HERE/'Checks/RouteProbe.cs',*rules,src/'Input/InputKey.cs',src/'Input/InputActionCatalog.cs'])
    if '--route' in sys.argv:
        return
    if '--record' not in sys.argv:
        pins()
    check_art(work)
    files = sorted((src/'Combat').glob('*.cs'))
    files += [src/p for p in ('World/WorldDefinition.cs','Features/j52/SummonPose.cs','Features/j52/SignalTable.cs',
        'Features/boss1/GateBellFight.cs','Features/hero/BattleHeroPose.cs','Input/InputKey.cs',
        'Input/InputActionCatalog.cs','Input/ActionInputBuffer.cs')]
    files += rules + sorted((HERE.parent/'P47/Runtime').glob('*.cs'))
    probe(work,[*files,HERE/'Join/LanternRun.cs',HERE/'Checks/LinkedProbe.cs'],'LinkedProbe',
          [project/'Assets/Data/Campaign.json'])
    runpy.run_path(str(HERE.parent/'P56/apply.py'))['apply'](project)
    install=runpy.run_path(str(HERE/'apply.py'))['apply']
    staged=install(project)
    try:
        install(project)
        raise AssertionError('double installation')
    except ValueError:
        pass
    opts=[line for line in (J26/'compile.rsp').read_text('utf-8-sig').splitlines() if not line.startswith('"')]
    all_cs=sorted(src.rglob('*.cs'))
    compile_cs(work,opts,all_cs)
    print(f'PASS: J26 + P56 + P46 + P47 full C# 9 library; {len(all_cs)} sources, {len(staged)} added paths')
    if '--record' in sys.argv:
        pins(True)


if __name__ == '__main__':
    main()
