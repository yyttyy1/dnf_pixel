"""Private J26 + P30 + P56 + P57 + map/encounter replay. No Editor or player."""
import importlib.util
from io import BytesIO
from pathlib import Path
import runpy
import tempfile
import sys
from PIL import Image
from pack import HERE, BASE, ROOT, ART, TEMP, MANIFEST, RUNTIME, sha256, wire

PREP = HERE.parent


def replay(fixture=False):
    TEMP.mkdir(exist_ok=True)
    if TEMP.resolve()!=TEMP: raise ValueError(TEMP)
    work = Path(tempfile.mkdtemp(prefix='mist-',dir=TEMP))
    print(work,flush=True)
    if fixture: print('DEVELOPMENT FIXTURE: P61 atlas',flush=True)
    inputs = {}
    def read(p, pin=None):
        blob = p.read_bytes()
        key = p.relative_to(ROOT).as_posix()
        inputs[key] = sha256(blob).hexdigest()
        if pin and inputs[key]!=pin: raise ValueError(key)
        return blob
    def take(p,name,pin=None):
        target = work/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(read(p,pin))
    launch = PREP/'P19/run.py'
    read(launch,'f7887fb3b6d2ba942aa6c425453c6b180e44e4fe23924acdf543556eea922015')
    spec = importlib.util.spec_from_file_location('p19',launch)
    p = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(p)
    p.WORK = TEMP
    p.folder = work
    baseline = read(BASE/'candidate.sha256',MANIFEST)
    for line in baseline.decode().splitlines():
        pin, name = line.split('  ',1)
        if name == p.DATA.as_posix() or name.endswith('.cs') and name.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/')):
            take(BASE/'Project'/name,name,pin)
    take(BASE/'compile.rsp','base.rsp','165a746700c33dafc340152aa37941c80c7605ec8430e55ee465b40a193fbafc')
    take(HERE/'run.py','run.py')
    take(PREP/'P15/Verify/ExpeditionFixture.cs','Verify/ExpeditionFixture.cs')
    take(PREP/'P15/Runtime/ExpeditionOwner.cs','Verify/ExpeditionOwner.cs')
    take(PREP/'P30/Runtime/CampaignDataFolder.cs',RUNTIME/'CampaignDataFolder.cs')
    patch = work/'M4Game.patch'
    patch.write_bytes(read(PREP/'P30/M4Game.patch').replace(b'game.ShowHomecoming = OpenHomecoming;',
        b'game.ShowHomecoming = first => world.OnHomecoming(first);'))
    p.patch(patch)
    for pack in ['P56','P57','P44','P43']:
        for src in sorted((PREP/pack).glob('*/**/*.cs')):
            if src.parent.name in ('Runtime','Integration'): read(src)
    for src in [PREP/'P56/apply.py',PREP/'P57/wire.py',HERE/'pack.py',*HERE.glob('Runtime/*.cs'),*HERE.glob('Masks/*')]: read(src)
    runpy.run_path(str(PREP/'P56/apply.py'))['apply'](work)
    runpy.run_path(str(PREP/'P57/wire.py'))['wire'](work,13)
    view = work/RUNTIME/'CombatSliceView.cs'
    data = view.read_bytes()
    new = data.replace(b'sealed class CombatSliceView :',b'sealed partial class CombatSliceView :')
    new = new.replace(b'mine.Dispose();',b'ReleasePilotArt(); mine.Dispose();')
    if data == new or new.count(b'ReleasePilotArt();')!=1: raise ValueError('P44 anchor drift')
    view.write_bytes(new)
    for group in ['P44','P43']:
        for part in ['Runtime','Integration']:
            for src in sorted((PREP/group/part).glob('*.cs')): take(src,p.RT/group/src.name)
    read(PREP/'P43/wire.py')
    runpy.run_path(str(PREP/'P43/wire.py'))['hook'](work)
    if fixture:
        temp = BytesIO()
        Image.new('RGBA',(1920,1080),(40,100,120,255)).save(temp,'PNG')
        atlas=temp.getvalue()
    else:
        atlas=read(ART/'mist-atlas.png')
    wire(work,atlas)
    for src in (HERE/'Checks').glob('*.cs'): take(src,'Verify/'+src.name)
    (work/'sources.sha256').write_bytes(''.join(f'{inputs[key]}  {key}\n' for key in sorted(inputs)).encode())
    p.build(True)
    p.invoke('play',['dotnet','Pairs.dll'])
    return work


if __name__ == '__main__':
    replay('--fixture' in sys.argv)
