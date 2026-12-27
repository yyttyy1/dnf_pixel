"""Compile the campaign against local reference DLLs, run pure C# rules on a fresh synthetic profile."""
from pathlib import Path
from hashlib import sha256
import subprocess, os, tempfile, shutil, sys
from PIL import Image

pkg = Path(__file__).resolve().parents[1]
tmp = pkg.parents[3]/'tmp'
source = tmp/'p4-j07/Project'
stage = tmp/'p4-j09'
stage.mkdir(exist_ok=True)
work = Path(tempfile.mkdtemp(dir=stage, prefix='verify-'))
manifest = source.parent/'built-input.sha256'
assert sha256(manifest.read_bytes()).hexdigest()=='61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(stage),TEMP=str(work),TMP=str(work), DOTNET_CLI_TELEMETRY_OPTOUT='1')
for line in manifest.read_text().splitlines():
    digest, path = line.split('  ',1)
    if path in {'Assets/Data/Campaign.json','Assets/Resources/TownV02/broken.bytes','Assets/Resources/TownV02/repaired.bytes'} or (
        path.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/')) and path.endswith('.cs')):
        data=(source/path).read_bytes()
        assert sha256(data).hexdigest()==digest
        (work/path).parent.mkdir(parents=True,exist_ok=True)
        (work/path).write_bytes(data)
shutil.copyfile(pkg/'Checks/Probe.cs', work/'Probe.cs')
def run(*args): subprocess.run(args,cwd=work,env=env,check=True)
if '--with-j10' in sys.argv:
    run(sys.executable,'-B',pkg.parent/'J10/apply.py',work)
    run(sys.executable,'-B',pkg/'apply.py',work,'--with-j10')
else:
    run(sys.executable,'-B',pkg/'apply.py',work)
assert b'OfferRumorLead(next)' in (work/'Assets/Campaign/Runtime/Adventure/Campaign.cs').read_bytes()
layers = work/'Assets/Resources/TownV02/Rumors'
for name in ['shift','shift_lit','ferry','ferry_rope','ferry_lit','well','well_lit','copper','gate']:
    path=layers/(name+'.bytes')
    with Image.open(path) as image:
        assert image.format == 'PNG' and image.mode=='RGBA' and image.size==(128,96)
        assert image.getchannel('A').getextrema()==(0,255)
        assert len(image.getcolors(256)) < 256
print('PASS 9 transparent landmark layers',flush=True)
(work/'check.csproj').write_text('''<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><TargetFramework>net8.0</TargetFramework><LangVersion>9</LangVersion>
<OutputType>Exe</OutputType><NoWarn>0649</NoWarn></PropertyGroup>
<ItemGroup><Reference Include="D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine/UnityEngine.*Module.dll" /></ItemGroup>
</Project>''')
print('J07:',manifest.read_text().count('\n'),'indexed ·',work,flush=True)
run('dotnet','build','--nologo','-v:q')
run('dotnet',work/'bin/Debug/net8.0/check.dll')
