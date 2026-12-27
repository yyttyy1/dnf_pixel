"""Offline C# 9 verification isolated from the read-only candidate and the game."""
from pathlib import Path
from hashlib import sha256
import argparse
import os
import subprocess
import sys

pack = Path(__file__).resolve().parent
work = pack.parents[3] / 'tmp/p4-prep-p47'
base = pack.parents[3] / 'tmp/p4-j26'
locked = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
args = argparse.ArgumentParser()
args.add_argument('--record', action='store_true', help='Refresh review evidence in P47 after verification')
args.add_argument('--combat-only', action='store_true')
opt = args.parse_args()
manifest = (base/'candidate.sha256').read_bytes()
if sha256(manifest).hexdigest() != locked:
    sys.exit('Unexpected J26 candidate')
work.mkdir(exist_ok=True)
files = dict(line.split('  ', 1)[::-1] for line in manifest.decode().splitlines())
core = 'Assets/Campaign/Runtime/'
inputs = [k for k in files if k.startswith(core+'Combat/') and k.endswith('.cs')]
inputs += [core+'World/WorldDefinition.cs', core+'Features/j52/SummonPose.cs', core+'Features/j52/SignalTable.cs',
           core+'Features/boss1/GateBellFight.cs', core+'Features/hero/BattleHeroPose.cs', 'Assets/Data/Campaign.json']
records = [f'{locked}  J26/candidate.sha256']


def take(name, path, expected=None):
    data = path.read_bytes()
    actual = sha256(data).hexdigest()
    if expected is not None and actual != expected:
        sys.exit(f'Input changed: {name}')
    records.append(f'{actual}  {name}')
    (work / path.name).write_bytes(data)


for key in inputs:
    take('J26/Project/'+key, base/'Project'/key, files[key])
for key in ['LanternContract.cs', 'LanternRoute.cs']:
    take('P46/Runtime/'+key, pack.parent/'P46/Runtime'/key)
for src in sorted((pack/'Runtime').glob('*.cs')):
    take('P47/Runtime/'+src.name, src)
take('P47/Check.cs', pack/'Check.cs')
fingerprint = '\n'.join(records)+'\n'
if not opt.record and (pack/'inputs.sha256').exists():
    if (pack/'inputs.sha256').read_text('utf-8') != fingerprint:
        sys.exit('Dependencies differ from inputs.sha256. Check upstream before --record.')
(work/'Check.csproj').write_text('''<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup><TargetFramework>net8.0</TargetFramework><LangVersion>9</LangVersion>
    <OutputType>Exe</OutputType><NuGetAudit>false</NuGetAudit><UseAppHost>false</UseAppHost>
  </PropertyGroup>
</Project>''', 'utf-8')
(work/'NuGet.Config').write_text('<configuration><packageSources><clear /></packageSources></configuration>', 'utf-8')
env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1')
subprocess.run(['dotnet', 'build', 'Check.csproj', '-c', 'Release', '-v:q'], cwd=work, env=env, check=True)
result = subprocess.check_output(['dotnet', 'bin/Release/net8.0/Check.dll'], cwd=work, env=env)
print(result.decode('utf-8').strip())
if not opt.combat_only:
    subprocess.run([sys.executable, '-B', str(pack/'Art/paint.py'), '--check'], cwd=work, check=True)
if opt.record:
    (pack/'inputs.sha256').write_text(fingerprint, 'utf-8', newline='\n')
    (pack/'results.txt').write_bytes(result)
    (pack/'replay.csv').write_bytes((work/'replay.csv').read_bytes())
else:
    def normalized(data):
        return data.replace(b'\r\n', b'\n')
    for filename, data in [('results.txt', result), ('replay.csv', (work/'replay.csv').read_bytes())]:
        if normalized((pack/filename).read_bytes()) != normalized(data):
            sys.exit(f'Different replay evidence: {filename}')
