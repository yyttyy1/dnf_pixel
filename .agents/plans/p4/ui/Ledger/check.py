"""Offline J34 verification. All writes go to a unique Ledger scratch folder."""
from pathlib import Path
import hashlib, os, shutil, subprocess, sys, tempfile

here = Path(__file__).resolve().parent
temp = here.parents[3] / 'tmp'
project = temp / ('p4-prep-p74/joined/prepared/Project' if '--p74' in sys.argv else 'p4-j34/Project')
scratch = temp / 'p4-ui-ledger'
scratch.mkdir(exist_ok=True)
run = Path(tempfile.mkdtemp(prefix='run-', dir=scratch))
print(project, run, flush=True)

def command(*args):
    subprocess.run(args, check=True, cwd=run)

def fingerprint():
    return {p.relative_to(run):hashlib.sha256(p.read_bytes()).hexdigest() for p in (run/'Assets').rglob('*.cs')}

for path in [src for root in ('Campaign/Runtime','Scripts/Characters') for src in sorted((project/'Assets'/root).rglob('*.cs'))]:
    target = run/path.relative_to(project)
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(path,target)
before = fingerprint()
patch = ['git','-c','core.autocrlf=false','apply','--no-index',here/'Ledger.patch']
command(*patch)
sources = sorted((run/'Assets').rglob('*.cs'))
for module in ['Ledger','Economy','Auction']:
    sources.extend(sorted((here.parent/module/'Runtime').glob('*.cs')))
sources += [here.parent/'Mail/Runtime/MarketMailBox.cs', here/'CheckLedger.cs',
            here.parent/'Economy/CheckEconomy.cs', here.parent/'Auction/AuctionTests.cs']
sdk = Path(os.environ['ProgramFiles'])/'dotnet'
csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
engine = Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
args = ['/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:check.dll']
args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
(run/'build.rsp').write_text('\n'.join(args+[f'"{p}"' for p in sources]),encoding='utf-8-sig')
(run/'check.runtimeconfig.json').write_text('{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}',encoding='utf8')
command('dotnet', csc, '/noconfig', '@build.rsp')
print('compiled',len(sources),flush=True)
for mode in ('prepare','reopen'):
    command('dotnet', 'check.dll',project/'Assets/Data/Campaign.json', mode)
command(*patch, '--reverse')
assert fingerprint() == before
print('rollback verified', len(before))
