"""Compile J07 + J11 and record the real 120 Hz simulation and IMGUI draw calls. No player or editor."""
from hashlib import sha256
from pathlib import Path
import os, tempfile, subprocess

here = Path(__file__).resolve().parent
root = here.parents[5]
base = root / '.agents/tmp/p4-j07'
manifest = (base / 'built-input.sha256').read_bytes()
assert sha256(manifest).hexdigest() == '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
tmp = root / '.agents/tmp/p4-j11'
tmp.mkdir(exist_ok=True)
case = Path(tempfile.mkdtemp(prefix='check-', dir=tmp))
env = dict(os.environ, TEMP=str(case), TMP=str(case), PYTHONDONTWRITEBYTECODE='1')
print('Case', case, flush=True)
for line in manifest.decode().splitlines():
    digest, path = line.split('  ', 1)
    if not (path.endswith('.cs') or path == 'Assets/Data/Campaign.json' or
            any(path.startswith('Assets/Resources/P4/'+item+'/') for item in ('hero','mine','beast2'))):
        continue
    raw = (base/'Project'/path).read_bytes()
    assert sha256(raw).hexdigest() == digest, path
    dest = case/path
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_bytes(raw)

def run(*args):
    subprocess.run(args, cwd=case, env=env, check=True)

run('git','apply','--no-index','--whitespace=error',here.parent/'J11.patch')
unity = Path('D:/Unity/2022.3.62f3/Editor/Data')
refs = [unity/'NetStandard/ref/2.1.0/netstandard.dll', *(unity/'Managed/UnityEngine').glob('UnityEngine*.dll')]
src = [*(case/'Assets/Campaign/Runtime').rglob('*.cs'), *(case/'Assets/Scripts/Characters').rglob('*.cs')]
rsp = ['-nologo','-nostdlib','-langversion:9','-target:library','-nowarn:0649','-out:Campaign.dll']
rsp += [f'-r:"{ref}"' for ref in refs] + [f'"{f}"' for f in src]
(case/'compile.rsp').write_text('\n'.join(rsp), encoding='utf8')
run(unity/'NetCoreRuntime/dotnet.exe',unity/'DotNetSdkRoslyn/csc.dll','@compile.rsp')
print('PASS Unity Roslyn 2022.3.62f3: campaign + characters',flush=True)
run('pwsh','-NoProfile','-NonInteractive','-File',here/'check.ps1')
from render import sheet
sheet(case)
