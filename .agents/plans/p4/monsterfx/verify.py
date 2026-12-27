"""Run from the workspace. Uses offline .NET SDK + read-only Unity managed assemblies."""
from pathlib import Path
from subprocess import run, check_output
import json

d = Path(__file__).resolve().parent
temp = d.parents[2] / 'tmp/p4-monsterfx'
temp.mkdir(parents=True,exist_ok=True)
b = temp.parent / 'm4-sound-win64'
assets = b / 'Project/Assets'
lib = b / 'Player/Campaign_Data/Managed'
sdk = check_output(['dotnet','--list-sdks'],text=True).splitlines()[-1]
ver, loc = sdk.split(' [')
compiler = Path(loc.rstrip(']')) / ver / 'Roslyn/bincore/csc.dll'
src = [*sorted((assets/'Scripts/Combat').glob('*.cs')),assets/'Scripts/World/WorldDefinition.cs',d/'Runtime/MonsterSkillFx.cs']
cli = ['dotnet',compiler,'/nologo','/nostdlib','/langversion:9','/utf8output']
refs = ['System','System.Core','netstandard','mscorlib','UnityEngine.CoreModule','UnityEngine.JSONSerializeModule']
run([*cli,'/target:library','/out:MonsterCheck.dll',*[f'/r:{lib}/{k}.dll' for k in refs],*src,d/'checks/View.cs'],cwd=temp,check=True)
print('Unity DLL references: compile OK', flush=True)
framework = sorted((Path(loc.rstrip(']')).parent / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
args = [f'/r:"{p}"' for p in sorted(framework.glob('*.dll'))]
(temp/'refs.rsp').write_text('\n'.join(args))
run([*cli,'/langversion:latest','/target:exe','/out:Replay.dll','@refs.rsp',*src,*sorted((d/'checks').glob('*.cs'))],cwd=temp,check=True)
(temp/'Replay.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}))
run(['dotnet','Replay.dll',assets/'Data/CombatConfig.json',d/'Resources/P4/monsterfx/cues.json'],cwd=temp,check=True)
