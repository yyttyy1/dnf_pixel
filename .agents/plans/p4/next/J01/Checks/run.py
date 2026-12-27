"""Recreate a fresh isolated campaign from the pinned archive. Never launch Unity."""
import argparse
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zipfile

here = Path(__file__).resolve().parent
package = here.parent
root = package.parents[4]
baseline = root / '.agents/tmp/p4-baseline-1226'
stamp = '462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8'
parser = argparse.ArgumentParser()
parser.add_argument('--unity-data', type=Path, default=Path('D:/Unity/2022.3.62f3/Editor/Data'))
parser.add_argument('--rules-only', action='store_true')
args = parser.parse_args()
manifest = (baseline / 'sources.sha256').read_bytes()
if hashlib.sha256(manifest).hexdigest() != stamp:
    raise SystemExit('wrong source manifest')
temp = package / 'tmp'
temp.mkdir(exist_ok=True)
case = Path(tempfile.mkdtemp(prefix='case-', dir=temp))
print(case, flush=True)
art = ['Assets/Resources/P4/monsters/field.png','Assets/Resources/P4/beast1/watcher_guard.png']
extras = [*art, 'Assets/Resources/TownV02/broken.bytes', 'Assets/Resources/TownV02/repaired.bytes',
          'Assets/Data/Campaign.json', '.agents/plans/m4/battle-join/BattlePilot.cs']
count = 0
with zipfile.ZipFile(baseline / 'source.zip') as archive:
    for entry in manifest.decode('utf-8-sig').splitlines():
        expected, name = entry.split('  ', 1)
        if name in extras or (name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and name.endswith('.cs')):
            raw = archive.read(name)
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError(name)
            dest = case / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(raw.replace(b'\r\n', b'\n') if name.endswith('.cs') else raw)
            count += 1
print(f'PASS {count} input hashes · {stamp}', flush=True)
for path, size in [(case/art[0],(1194,672)), (case/art[1],(1024,768)),
                   (package/'Resources/P4/j01/markers.png',(144,48))]:
    head = path.read_bytes()[:26]
    if head[:8] != b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',head[16:24]) != size:
        raise ValueError(path)
    if path.name == 'markers.png' and head[25] != 6:
        raise ValueError('Expected RGBA markers')
print('PASS field / 8 x 6 guard / 3 x 1 marker atlas dimensions', flush=True)
subprocess.run(['git','apply','--whitespace=error','--directory='+case.relative_to(root).as_posix(),
                str(package/'integration.patch')], cwd=root, check=True)
scripts = case / 'Assets/Campaign/Runtime'
shutil.copytree(package / 'Runtime', scripts / 'Features/j01')
shutil.copytree(package / 'Resources', case / 'Assets/Resources', dirs_exist_ok=True)
# Replay the actual pause picker and the button callbacks without emulating Unity's GUI.
# Failing to locate a callback is an error, not permission to substitute a test action.
hud = (scripts/'Adventure/CampaignHud.cs').read_text(encoding='utf-8-sig')
settings = (scripts/'Adventure/SettingsHud.cs').read_text(encoding='utf-8-sig')
trail = (scripts/'Features/j01/WhiteStoneHud.cs').read_text(encoding='utf-8-sig')
callbacks = [hud[hud.index('        void TouchSite()'):hud.index('        void TownHud()')],
             settings[settings.index('        void PausePick(int i)'):settings.index('        string NavHelp')]]
for source, marker, method in [(hud, 'game.PickSiteRow(i);', 'void Pick(int i)'),
                              (trail, 'world.TouchTrail();', 'void Touch()')]:
    line, = [line for line in source.splitlines() if marker in line]
    start = source.index(marker)
    body = source[source.rindex('{',0,start):source.index('}',start)+1]
    callbacks.append(method + ' ' + body)
(case/'Callbacks.cs').write_text('namespace DnfPixel.Adventure { internal sealed partial class ProbeHud {\n' +
                                '\n'.join(callbacks) + '\n} }\n',encoding='utf-8')
subprocess.run(['pwsh','-NoProfile','-File',str(here/'probe.ps1'),'-CasePath',str(case)], check=True)

if not args.rules_only:
    unity = args.unity_data
    stub = case / 'BaselineHooks.cs'
    stub.write_text('namespace DnfPixel.Adventure { public sealed partial class M4Game { '
                    'partial void ShowBoss1(DnfPixel.Combat.BattleSimulation battle); '
                    'bool TickAtlas()=>false; void ReloadRoster(){} } }')
    refs = [unity/'NetStandard/ref/2.1.0/netstandard.dll', *sorted((unity/'Managed/UnityEngine').glob('*.dll'))]
    files = [*sorted((case/'Assets').rglob('*.cs')), stub]
    rsp = case / 'compile.rsp'
    rsp.write_text('\n'.join(['-langversion:9','-nologo','-nostdlib+','-target:library','-nowarn:0649,0414',
                               '-out:"'+str(case/'Joined.dll')+'"', *[f'-r:"{x}"' for x in refs],
                               *[f'"{x}"' for x in files]]),encoding='utf-8')
    subprocess.run([str(unity/'NetCoreRuntime/dotnet.exe'),str(unity/'DotNetSdkRoslyn/csc.dll'),
                    '-noconfig','@'+str(rsp)],check=True)
    print('PASS C# 9 · Unity references · 3 test-only declarations (ShowBoss1/TickAtlas/ReloadRoster)')
