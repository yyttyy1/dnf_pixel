"""Run real J07 campaign sources against synthetic slots only (no Unity process)."""
from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from apply import HERE, TMP, RUNTIME, apply


digest = lambda data: sha256(data).hexdigest()
ref = TMP / 'p4-j07'
manifest = (ref / 'built-input.sha256').read_bytes()
if digest(manifest) != '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f':
    raise RuntimeError('Wrong J07 input')
(TMP/'p4-g04').mkdir(exist_ok=True)
work = Path(tempfile.mkdtemp(dir=TMP/'p4-g04', prefix='forge-'))
print('Evidence:', work, flush=True)
for line in manifest.decode('utf8').splitlines():
    expected, name = line.split('  ', 1)
    if not (name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and name.endswith('.cs')
            or name == 'Assets/Data/Campaign.json'):
        continue
    content = (ref/'Project'/name).read_bytes()
    if digest(content) != expected:
        raise RuntimeError('Wrong source: ' + name)
    path = work/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)

if '--g03' in sys.argv:
    package = HERE.parent/'G03'
    subprocess.run(['git', 'apply', '--no-index', package/'build.patch'], cwd=work, check=True,
                   env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(work.parent)))
    preview = RUNTIME/'Progression/BuildPreview.cs'
    (work/preview).write_bytes((package/preview).read_bytes())
apply(work)
(work/'Check.cs').write_bytes((HERE/'Check.cs').read_bytes())
sources = sorted(work.rglob('*.cs'))
inputs = sources + [work/'Assets/Data/Campaign.json']
stamp = ''.join(f'{digest(p.read_bytes())}  {p.relative_to(work).as_posix()}\n' for p in inputs)
(work/'input.sha256').write_text(stamp, encoding='utf8', newline='\n')
print('G03 + G04' if '--g03' in sys.argv else 'J07 + G04', digest(stamp.encode()), flush=True)
env = dict(os.environ, TEMP=str(work), TMP=str(work), DOTNET_CLI_HOME=str(work),
           DOTNET_NOLOGO='1', DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
dotnet = Path(os.environ['ProgramFiles']) / 'dotnet'
compiler = max((dotnet/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
refs = list(max((dotnet/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0')).glob('*.dll'))
unity = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
args = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:Check.dll']
args += [f'/r:"{p}"' for p in refs + sorted(unity.glob('*.dll'))]
args += [f'"{p}"' for p in sources]
(work/'build.rsp').write_text('\n'.join(args), encoding='utf-8-sig')
subprocess.run(['dotnet', compiler, '/noconfig', '@build.rsp'], cwd=work, check=True, env=env)
(work/'Check.runtimeconfig.json').write_text(
    '{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}',
    encoding='utf8')
result = subprocess.run(['dotnet', 'Check.dll'], cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
(work/'results.log').write_bytes(result.stdout)
print(result.stdout.decode('utf8', errors='replace'))
result.check_returncode()
