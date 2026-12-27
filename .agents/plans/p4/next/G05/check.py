"""Compile the actual campaign, including the HUD. Exercise synthetic files only."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
root = here.parents[4]
base = root / '.agents/tmp/p4-j07'
tmp = root / '.agents/tmp/p4-g05'
tmp.mkdir(exist_ok=True)
work = Path(tempfile.mkdtemp(dir=tmp))
digest = lambda data: hashlib.sha256(data).hexdigest()
manifest = (base / 'built-input.sha256').read_bytes()
pin = '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
if digest(manifest) != pin:
    raise ValueError('J07 fingerprint mismatch')
for line in manifest.decode('utf-8-sig').splitlines():
    key = line[66:]
    if not (key.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and key.endswith('.cs')
            or key == 'Assets/Data/Campaign.json' or key.startswith(('Tools/', 'Config/Campaign/'))):
        continue
    raw = (base / 'Project' / key).read_bytes()
    if digest(raw) != line[:64]:
        raise ValueError('Changed source: ' + key)
    target = work / key
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)

if '--bosses' in sys.argv:
    for name, patch in [('J11', 'J11.patch'), ('J12', 'shared.patch'), ('J13', 'court.patch')]:
        package = here.parent / name
        subprocess.run(['git','apply','--directory='+work.relative_to(root).as_posix(),package / patch], check=True,cwd=root)
        if (package / 'Assets').is_dir():
            shutil.copytree(package/'Assets',work/'Assets',dirs_exist_ok=True)
    subprocess.run(['node','Tools/export-campaign.mjs'],cwd=work,check=True)
if '--join' in sys.argv:
    for name, patches in [('J09', ['hooks.patch']), ('J15', ['hooks.patch']), ('G03', ['build.patch', 'hud.patch'])]:
        folder = here.parent / name
        shutil.copytree(folder/'Assets', work/'Assets', dirs_exist_ok=True)
        subprocess.run(['git','apply','--directory='+work.relative_to(root).as_posix(),
                        *(folder / p for p in patches)], check=True, cwd=root)
    subprocess.run([sys.executable, '-B', here.parent / 'G04/apply.py', work], check=True)
subprocess.run([sys.executable, '-B', here/'apply.py', work], check=True)
sources = sorted((work/'Assets').rglob('*.cs'))
versions = [f'{digest(p.read_bytes())}  {p.relative_to(work).as_posix()}' for p in sources + [work/'Assets/Data/Campaign.json']]
versions.append(f'{digest((here / "Check.cs").read_bytes())}  Check.cs')
fingerprint = '\n'.join(versions).encode()
(work/'sources.sha256').write_bytes(fingerprint)
sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
compiler = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
refs = list(max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0')).glob('*.dll'))
engine = Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
args = ['/nologo', '/nostdlib+', '/nowarn:0649,0414','/langversion:9','/target:exe','/out:EchoCheck.dll']
args += ['/r:"'+str(p)+'"' for p in refs + sorted(engine.glob('*.dll'))]
args += ['"'+str(p)+'"' for p in sources + [here/'Check.cs']]
(work/'build.rsp').write_text('\n'.join(args),encoding='utf-8-sig')
env = dict(os.environ,TEMP=str(work),TMP=str(work),DOTNET_CLI_HOME=str(work),DOTNET_NOLOGO='1')
print('J07',pin,'+',len(sources),'C# sources in',work,'=',digest(fingerprint),flush=True)
subprocess.run(['dotnet',compiler,'/noconfig','@build.rsp'],cwd=work,check=True,env=env)
(work/'EchoCheck.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0',
    'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}),encoding='utf8')
result = subprocess.run(['dotnet','EchoCheck.dll'],cwd=work,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
(work/'results.txt').write_bytes(result.stdout)
print(result.stdout.decode('utf-8', errors='replace'),end='')
sys.exit(result.returncode)
