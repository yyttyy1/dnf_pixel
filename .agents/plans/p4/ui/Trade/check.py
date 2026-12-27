"""Compile the J34 + market runtime in a private folder; exercise only synthetic characters."""
from pathlib import Path
import json, os, shutil, subprocess, tempfile

here = Path(__file__).resolve().parent
temp = here.parents[3] / 'tmp'
project = temp / 'p4-j34/Project'
work = temp / 'p4-ui-trade'
work.mkdir(exist_ok=True)
case = Path(tempfile.mkdtemp(prefix='check-', dir=work))
print(case, flush=True)
env = dict(os.environ, TMP=str(case), TEMP=str(case), DOTNET_CLI_HOME=str(case), DOTNET_CLI_TELEMETRY_OPTOUT='1',
           GIT_CEILING_DIRECTORIES=str(work))

def run(*args):
    subprocess.run(args, cwd=case, check=True, env=env, timeout=55)

for root in ['Assets/Campaign/Runtime', 'Assets/Scripts/Characters']:
    shutil.copytree(project / root, case / root, ignore=shutil.ignore_patterns('*.meta'))
patch = ['git', 'apply', '--no-index', '--whitespace=error', here.parent / 'Ledger/Ledger.patch']
run(*patch)
files = list((case / 'Assets').rglob('*.cs')) + [here/'CheckTrade.cs', here.parent/'Mail/Runtime/MarketMailBox.cs']
for module in ('Ledger', 'Economy', 'Auction', 'Trade'):
    files.extend((here.parent / module / 'Runtime').glob('*.cs'))
sdk = Path(shutil.which('dotnet')).parent
compiler = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
engine = Path('D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine')
args = ['/nologo', '/nostdlib+', '/utf8output', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:TradeTests.dll']
args.extend(f'/r:"{f}"' for f in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll')))
args.extend(f'"{p}"' for p in sorted(files))
(case/'build.rsp').write_text('\n'.join(args), encoding='utf-8-sig')
(case/'TradeTests.runtimeconfig.json').write_text(json.dumps({'runtimeOptions': {'tfm':'net8.0',
    'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}), encoding='utf8')
run('dotnet', compiler, '/noconfig', '@build.rsp')
print('compiled', len(files), flush=True)
for mode in ('prepare', 'reopen'):
    run('dotnet', 'TradeTests.dll', project/'Assets/Data/Campaign.json', mode)
run(*patch, '--reverse')
