"""Apply and reverse a single J30-fix source patch privately. Compile without Unity or Player."""
from pathlib import Path
from hashlib import sha256
import shutil, subprocess, tempfile

here = Path(__file__).resolve().parent
tmp = here.parents[5] / 'tmp'
out = tmp / 'p4-solo-finale'
src = 'Assets/Campaign/Runtime/Features/finale/FinaleStage.cs'
previous = tmp / 'p4-solo-player/Summon/solo-iyz8v0g1/Project'
candidate = tmp / 'p4-j30-fix/Project'
patch = here / 'FinaleStage.patch'
old = '0e5fcc94692cba320c96a111ecd7c6b7e9b096e8809ad26b9a678345a6310fb5'
new = 'e0f755876835190a2df0f7bdd5ab9164af8d6b1d8045da1bf0dd214f243b3a06'

def pin(f, expected):
    actual = sha256(f.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError((f,actual,expected))

pin(patch,'8caf25e7a9bcbb1c721dd14839c57e410bdb1ed6e6928ca29a213ac5edbfdfd2')
pin(candidate/src,old)
pin(previous/src,old)
out.mkdir(exist_ok=True)
stage = Path(tempfile.mkdtemp(dir=out,prefix='check-'))
print(stage,flush=True)
local = stage/src
local.parent.mkdir(parents=True)
shutil.copyfile(candidate/src,local)
for flags,expected in [([],new),(['-R'],old),([],new)]:
    root = tmp.parents[1]
    subprocess.run(['git','apply','--whitespace=error','--directory='+stage.relative_to(root).as_posix(),*flags,patch],cwd=root,check=True)
    pin(local,expected)
print('apply / reverse / reapply OK',flush=True)

rsp = previous/'Library/Bee/artifacts/1900b0aP.dag/DnfPixel.Campaign.rsp'
lines = rsp.read_text(encoding='utf-8-sig').splitlines()
if lines.count('"'+src+'"') != 1 or '-define:UNITY_EDITOR' in lines:
    raise ValueError(rsp)
args = []
for line in lines:
    if line.startswith(('-out:', '-refout:')):
        continue
    if line.startswith('"Assets/') and line.endswith('.cs"'):
        name = line[1:-1]
        path = local if name == src else candidate/name
        line = '"'+path.as_posix()+'"'
    args.append(line)
dll = stage/'DnfPixel.Campaign.dll'
args.append('-out:"'+dll.as_posix()+'"')
options = stage/'candidate.rsp'
options.write_text('\n'.join(args)+'\n',encoding='utf-8')
data = Path('D:/Unity/2022.3.62f3/Editor/Data')
log = stage/'compile.log'
with log.open('wb') as f:
    rc = subprocess.run([data/'NetCoreRuntime/dotnet.exe',data/'DotNetSdkRoslyn/csc.dll','-noconfig','@'+str(options)],
        cwd=previous,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW).returncode
if rc or not dll.is_file():
    raise RuntimeError(log.read_text(encoding='utf-8',errors='replace')[:2200])
pin(candidate/src,old)
pin(previous/src,old)
print('C# campaign compile OK, DLL bytes',dll.stat().st_size,'diagnostics bytes',log.stat().st_size)
