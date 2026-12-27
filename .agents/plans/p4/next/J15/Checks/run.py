"""Build isolated J07 + J09 + J15 sources using the existing player response file, without Unity."""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

here = pathlib.Path(__file__).resolve().parent
root = here.parents[5]
base = root / '.agents/tmp/p4-j07/Project'
tmp = root / '.agents/tmp/p4-j15'
tmp.mkdir(exist_ok=True)
case = pathlib.Path(tempfile.mkdtemp(dir=tmp, prefix='check-'))
print(case, flush=True)
runtime = pathlib.Path('Assets/Campaign/Runtime')
editor = pathlib.Path('D:/Unity/2022.3.62f3/Editor/Data')
fingerprint = hashlib.sha256((base.parent/'built-input.sha256').read_bytes()).hexdigest()
assert fingerprint == '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
manifest = {path: sha for sha,path in (line.split('  ',1) for line in (base.parent/'built-input.sha256').read_text().splitlines())}
for path in [*(base/runtime).rglob('*.cs'), base/'Assets/Data/Campaign.json']:
    rel = path.relative_to(base)
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == manifest[rel.as_posix()]
    (case/rel).parent.mkdir(exist_ok=True,parents=True)
    (case/rel).write_bytes(data)
for package in (here.parents[1]/'J09', here.parent):
    for file in (package/runtime).rglob('*.cs'):
        dest = case / file.relative_to(package)
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(file,dest)
    subprocess.run(['git','apply',package/'hooks.patch'], cwd=case, check=True,
                   env={**os.environ, 'GIT_CEILING_DIRECTORIES': str(tmp)})
assert 'ConfirmEnding()' in (case/runtime/'Adventure/Campaign.cs').read_text(encoding='utf8')
rsp = next((base/'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp'))
args = []
for line in rsp.read_text(encoding='utf-8-sig').splitlines():
    if line.startswith(('-out:', '-refout:', '-analyzer:', '/additionalfile:', '"Assets/')): continue
    args.append(line.replace('"Library/', f'"{base.as_posix()}/Library/'))
args.append('-out:"DnfPixel.Campaign.dll"')
files = sorted((case/runtime).rglob('*.cs'))
args.extend(f'"{p.relative_to(case).as_posix()}"' for p in files)
(case/'compile.rsp').write_text('\n'.join(args),encoding='utf8')
subprocess.run([editor/'NetCoreRuntime/dotnet.exe',editor/'DotNetSdkRoslyn/csc.dll','@compile.rsp'],cwd=case,check=True)
print(f'PASS Roslyn C# 9: {len(files)} runtime files; J07 {fingerprint}',flush=True)
if '--compile' in sys.argv: sys.exit(0)
m4 = root/'.agents/plans/m4'
checks = (m4/'solo-trial/TrialChecks.cs').read_text(encoding='utf-8-sig')
pilot = checks[checks.index('        static CombatCommand X()'):checks.index('        static string Replay(')]
inputs = (m4/'trial-gate/TrialInputs.cs.in').read_text(encoding='utf-8-sig').replace('// INPUTS',pilot)
(case/'TrialInputs.cs').write_text(inputs,encoding='utf8')
subprocess.run(['pwsh','-NoProfile','-NonInteractive','-File',here/'rules.ps1'],check=True,cwd=case)
