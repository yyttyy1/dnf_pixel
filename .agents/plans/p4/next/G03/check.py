"""Compile the patched J07 campaign and test synthetic profiles, without running Unity."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

here = Path(__file__).resolve().parent
root = here.parents[4]
base = root / '.agents/tmp/p4-j07'
tmp = root / '.agents/tmp/p4-g03'
tmp.mkdir(exist_ok=True)
work = Path(tempfile.mkdtemp(dir=tmp))
digest = lambda data: hashlib.sha256(data).hexdigest()
manifest = (base / 'built-input.sha256').read_bytes()
pin = '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
if digest(manifest) != pin:
    raise ValueError('J07 input mismatch')
for line in manifest.decode('utf-8-sig').splitlines():
    key = line[66:]
    if not (key.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and key.endswith('.cs')
            or key == 'Assets/Data/Campaign.json'):
        continue
    data = (base / 'Project' / key).read_bytes()
    if digest(data) != line[:64]:
        raise ValueError('Changed source: ' + key)
    target = work / key
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
shutil.copytree(here/'Assets', work/'Assets', dirs_exist_ok=True)
subprocess.run(['git','apply','--directory='+work.relative_to(root).as_posix(), here/'build.patch', here/'hud.patch'],
               check=True, cwd=root)
sources = sorted((work/'Assets').rglob('*.cs'))
dotnet = Path(os.environ['ProgramFiles']) / 'dotnet'
compiler = max((dotnet/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
refs = list(max((dotnet/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0')).glob('*.dll'))
unity = Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
args = ['/nologo', '/nostdlib+', '/nowarn:0649,0414','/langversion:9','/target:exe','/out:Outfits.dll']
args += ['/r:"'+str(p)+'"' for p in refs+sorted(unity.glob('*.dll'))]
args += ['"'+str(p)+'"' for p in sources+[here/'OutfitChecks.cs']]
(work/'build.rsp').write_text('\n'.join(args),encoding='utf-8-sig')
env = dict(os.environ,TEMP=str(work),TMP=str(work),DOTNET_CLI_HOME=str(work),DOTNET_NOLOGO='1')
print('J07',pin,'+',len(sources),'C# sources in',work,flush=True)
subprocess.run(['dotnet',compiler,'/noconfig','@build.rsp'],cwd=work,check=True,env=env)
(work/'Outfits.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0',
    'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}),encoding='utf8')
out = subprocess.run(['dotnet','Outfits.dll'],cwd=work,check=True,env=env,stdout=subprocess.PIPE)
(work/'results.txt').write_bytes(out.stdout)
print(out.stdout.decode('utf8'),end='')
