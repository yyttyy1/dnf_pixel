"""Offline rule playback and compilation against the frozen M4 campaign source."""
from pathlib import Path
import subprocess

base = Path(__file__).resolve().parent
tmp = base.parents[2] / 'tmp/p4-summon'
tmp.mkdir(parents=True, exist_ok=True)
sound = tmp.parent / 'm4-sound-win64'
unity = Path('D:/Unity/2022.3.62f3/Editor/Data')
mono = unity / 'MonoBleedingEdge/bin/mono.exe'
compile = [unity/'NetCoreRuntime/dotnet.exe', unity/'DotNetSdkRoslyn/csc.dll', '/nologo', '/noconfig', '/nostdlib', '/langversion:9']
libs = ['/r:' + str(p) for p in (sound/'Player/Campaign_Data/Managed').glob('*.dll') if p.name!='Assembly-CSharp.dll']
subprocess.run(compile+libs+['/out:check.exe',base/'Runtime/FamiliarTrial.cs',base/'TrialChecks.cs'],cwd=tmp,check=True)
subprocess.run([mono,'check.exe'],cwd=tmp,check=True)
files = list((sound/'Project/Assets/Scripts').rglob('*.cs')) + list((base/'Runtime').glob('*.cs'))
subprocess.run(compile+libs+['/out:check.dll','/target:library']+files,cwd=tmp,check=True)
print('M4 campaign + trial:',len(files),'sources compiled')
