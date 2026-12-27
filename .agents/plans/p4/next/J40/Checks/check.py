"""Isolated candidate validation; no Unity process, player save or core project changes."""
from pathlib import Path
from hashlib import sha256
import json, os, re, shutil, subprocess, sys, tempfile

pkg=Path(__file__).resolve().parents[1]
tmp=pkg.parents[3]/'tmp'
source=tmp/'p4-j16/Project'
manifest=source.parent/'built-input.sha256'
assert sha256(manifest.read_bytes()).hexdigest()=='f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60'
stage=tmp/'p4-j40'
stage.mkdir(exist_ok=True)
work=Path(tempfile.mkdtemp(dir=stage,prefix='verify-'))/'Project'
work.mkdir()
env=dict(os.environ,TEMP=str(work),TMP=str(work),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1')
inputs=0
for row in manifest.read_text().splitlines():
    digest,path=row.split('  ',1)
    if path.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/')) and path.endswith('.cs') or path=='Assets/Data/Campaign.json' or (path.startswith('Assets/Resources/TownV02/') and path.endswith('.bytes') and '/Hero/' not in path):
        data=(source/path).read_bytes()
        assert sha256(data).hexdigest()==digest,path
        (work/path).parent.mkdir(parents=True,exist_ok=True)
        (work/path).write_bytes(data)
        inputs+=1
print('J16 candidate:',inputs,'selected inputs verified',flush=True)
subprocess.run([sys.executable,'-B',pkg/'apply.py',work],check=True,env=env)
shutil.copyfile(pkg/'Checks/Probe.cs',work/'Probe.cs')
# UnityEngine-independent projection; only the external property signature is supplied here.
(work/'GateFixture.cs').write_text('''using DnfPixel.Progression;
namespace DnfPixel.Adventure
{
    internal sealed partial class WorldDriver
    {
        internal static bool ProbeGate(Campaign game) => EchoLedger.Open(game.P) || game.ReadSummit().Ready;
        internal bool SouthRingOpen => ProbeGate(game);
    }
}''',encoding='utf-8')
(work/'check.csproj').write_text('''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><TargetFramework>net8.0</TargetFramework><LangVersion>9</LangVersion>
<OutputType>Exe</OutputType><NoWarn>0649</NoWarn></PropertyGroup>
<ItemGroup><Reference Include="D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine/UnityEngine.*Module.dll" /></ItemGroup>
</Project>''')
subprocess.run(['dotnet','build','--nologo','-v:q'],cwd=work,check=True,env=env)
subprocess.run(['dotnet',work/'bin/Debug/net8.0/check.dll'],cwd=work,check=True,env=env)
