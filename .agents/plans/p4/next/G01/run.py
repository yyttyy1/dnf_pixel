"""Rebuild and run the G01/G02 synthetic transaction suite, without opening Unity."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile

here = Path(__file__).resolve().parent
baseline = here.parents[3] / 'tmp/p4-baseline-1226'
manifest = (baseline / 'sources.sha256').read_bytes()
digest = lambda data: hashlib.sha256(data).hexdigest()
if digest(manifest) != '462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8':
    raise SystemExit('Baseline mismatch')
index = {line[66:]: line[:64] for line in manifest.decode('utf-8-sig').splitlines()}
(here/'tmp').mkdir(exist_ok=True)
work = Path(tempfile.mkdtemp(dir=here/'tmp'))
print(work, flush=True)
with zipfile.ZipFile(baseline/'source.zip') as archive:
    for name, expected in index.items():
        if name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and name.endswith('.cs') or name == 'Assets/Data/Campaign.json':
            if digest(archive.read(name)) != expected:
                raise SystemExit('Wrong file: ' + name)
            archive.extract(name, work)

packages = [here.parent/'G02', here]
if '--with-trail' in sys.argv:
    packages.append(here.parent/'J03')
for package in packages:
    subprocess.run([sys.executable, '-B', package/'apply.py', work], check=True)
sources = sorted((work/'Assets').rglob('*.cs'))
fingerprints = {p.relative_to(work).as_posix(): digest(p.read_bytes()) for p in sources + [work/'Assets/Data/Campaign.json']}
fingerprints['ForgeChecks.cs'] = digest((here/'ForgeChecks.cs').read_bytes())
fingerprint = digest(json.dumps(fingerprints, sort_keys=True, separators=(',', ':')).encode())
print(' + '.join(p.name for p in packages) + ' + synthetic harness:', fingerprint, flush=True)
env = dict(os.environ, TEMP=str(work), TMP=str(work), DOTNET_CLI_HOME=str(work), DOTNET_NOLOGO='1', DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
dotnet = Path(os.environ['ProgramFiles']) / 'dotnet'
compiler = max((dotnet/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
refs = list(max((dotnet/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0')).glob('*.dll'))
unity = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
if not (unity/'UnityEngine.CoreModule.dll').exists():
    raise SystemExit('Set UNITY_EDITOR_DIR to a 2022.3 Editor directory')
args = ['/nologo','/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:ForgeChecks.dll']
args.extend('/r:"' + str(p) + '"' for p in refs + sorted(unity.glob('*.dll')))
args.extend('"' + str(p) + '"' for p in sources + [here/'ForgeChecks.cs'])
(work/'build.rsp').write_text('\n'.join(args), encoding='utf-8-sig')
subprocess.run(['dotnet',compiler,'/noconfig','@build.rsp'], cwd=work, check=True, env=env)
(work/'ForgeChecks.runtimeconfig.json').write_text(json.dumps({'runtimeOptions': {'tfm': 'net8.0',
    'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}), encoding='utf-8')
subprocess.run(['dotnet','ForgeChecks.dll', fingerprint], cwd=work, check=True, env=env)
