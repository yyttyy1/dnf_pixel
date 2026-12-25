"""Offline Roslyn + headless replay. Never opens Unity, a profile or an existing project for writing."""
from pathlib import Path
import os
import subprocess
import sys
import uuid
sys.dont_write_bytecode = True
from install import TMP, HERE, checked, stage, install

work = checked(TMP/'m4-gm-campaign'/('run-' + uuid.uuid4().hex[:10]))
project = work/'Project'
scripts = project/'Assets/Scripts'
stage(project)
install(project)
env = dict(os.environ, TEMP=str(work), TMP=str(work), DOTNET_CLI_TELEMETRY_OPTOUT='1')
data = Path('D:/Unity/2022.3.62f3/Editor/Data')
refs = [data/'NetStandard/ref/2.1.0/netstandard.dll', *(data/'Managed/UnityEngine').glob('UnityEngine*.dll')]
args = ['-nologo','-nostdlib','-target:library','-langversion:9','-out:../Campaign.dll','-define:DEVELOPMENT_BUILD','-nowarn:0649']
args += ['-r:"' + str(r) + '"' for r in refs]
args += [str(p.relative_to(project)) for p in sorted(scripts.rglob('*.cs'))]
(work/'compile.rsp').write_text('\n'.join(args),encoding='utf-8')
subprocess.run([data/'NetCoreRuntime/dotnet.exe', data/'DotNetSdkRoslyn/csc.dll','@../compile.rsp'],cwd=project,check=True,env=env)
print('PASS standalone DEV compiler', flush=True)


def between(file, start, end):
    text = (scripts/'Adventure'/file).read_text(encoding='utf-8')
    if text.count(start) != 1 or text.count(end) != 1: raise ValueError(start)
    return text[text.index(start):text.index(end)]


test = (HERE/'UiProbe.cs.in').read_text(encoding='utf-8')
test = test.replace('// UPDATE', between('M4Game.cs','        void Update()', '        void DrawStage()'))
test = test.replace('// FOCUS', between('M4Game.cs','        void OnApplicationFocus(', '        void OnDestroy()'))
test = test.replace('// TOWN', between('CampaignHud.cs','        void TownHud()', '            if (tab == 5)')+'        }')
(work/'UiProbe.cs').write_text(test,encoding='utf-8')
subprocess.run(['pwsh','-NoProfile','-File',HERE/'verify.ps1',work],cwd=work,env=env,check=True)
print('PASS', work)
