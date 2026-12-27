"""Compile and run the HUD against P13/P14, entirely in a fresh scratch directory."""
from pathlib import Path
import os, hashlib, json, shutil, subprocess, tempfile
from paint import proof

pkg = Path(__file__).resolve().parents[1]
prep, plans, agents = pkg.parent, pkg.parents[1], pkg.parents[3]
base = agents/'tmp/p4-j23'
work = agents/'tmp/p4-prep-p18'
rt = Path('Assets/Campaign/Runtime')
editor = Path('D:/Unity/2022.3.62f3/Editor/Data')
sdk = Path(os.environ['ProgramFiles'])/'dotnet'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def stage(dest):
    pins = {}
    def pin(path, expected=None):
        digest = sha(path)
        if expected and expected != digest:
            raise ValueError('input changed: '+str(path))
        pins[path.relative_to(agents).as_posix()] = digest
        return path

    manifest = pin(base/'candidate.sha256','0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22')
    hashes = {p:h for h,p in (line.split('  ',1) for line in manifest.read_text().splitlines())}
    images = ['duel/actors','duel/eraser','mageart/hero','finale/twilight','finale/dawn','finale/ring','finale/shade']
    for pattern in [str(rt/'**/*.cs'),'Assets/Scripts/Characters/**/*.cs','Assets/Data/Campaign.json','Config/Campaign/Cues.csv'] + ['Assets/Resources/P4/'+p+'.png' for p in images]:
        for source in (base/'Project').glob(pattern):
            rel = source.relative_to(base/'Project')
            (dest/rel).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(source,dest/rel)
            assert sha(dest/rel) == hashes[rel.as_posix()]
            if source.suffix != '.cs' or source.name in ('TrialCueHud.cs','CoopDuel.cs','InputActionCatalog.cs','TrialCues.cs','InputRouter.cs','LanPeer.cs'):
                pin(source,hashes[rel.as_posix()])
    lan = pin(plans/'next/J22/J22.patch','25aea88b8dfb726b38c8afca854a66013999e742e90b7bf9dcf28b111f930bd7')
    run('lan','git','apply','--no-index','--include=Assets/Campaign/Runtime/Features/lan/LanPeer.cs',lan)
    trial = pin(plans/'next/J25/Trial/trial.patch','429c37759547f673a76eacb74be8d193aac4de8751cfcade967c72101e974528')
    for patch in [trial,pin(prep/'P13/TrialHooks.patch')]:
        run(patch.stem,'git','apply','--no-index',patch)
    for folder in ['P13/Runtime','P14/Runtime','P18/Runtime','P18/Adapters']:
        for source in sorted((prep/folder).glob('*.cs')):
            destfile = dest/rt/folder/source.name
            destfile.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(pin(source),destfile)
    for path in ['P13/Checks/RaidPilot.cs','P14/Validation/ExpeditionLoop.cs','P18/Checks/Probe.cs']:
        shutil.copyfile(pin(prep/path),dest/Path(path).name)
    for path in [base/'compile.rsp',plans/'raidart/DECISIONS.md',pkg/'Checks/paint.py',pkg/'Checks/run.py']:
        pin(path)
    (dest/'inputs.sha256').write_bytes(''.join(f'{v}  {k}\n' for k,v in sorted(pins.items())).encode())

def run(tag,*args):
    cp = subprocess.run(args,cwd=case,env=env,timeout=50,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (case/(tag+'.log')).write_bytes(cp.stdout)
    print(cp.stdout.decode('utf-8',errors='replace'),flush=True)
    cp.check_returncode()

def compile_and_run():
    files = sorted(f.relative_to(case) for f in case.rglob('*.cs'))
    flags = [s for s in (base/'compile.rsp').read_text(encoding='utf-8-sig').splitlines() if s.startswith('-')]
    (case/'compile.rsp').write_text('\n'.join(flags+[f'"{f}"' for f in files if rt in f.parents]), encoding='utf-8-sig')
    run('compile',editor/'NetCoreRuntime/dotnet.exe',editor/'DotNetSdkRoslyn/csc.dll','-noconfig','@compile.rsp')
    print('PASS C#9 game library, including IMGUI',flush=True)
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    flags = ['/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Probe.dll','/define:UNITY_5_3_OR_NEWER']
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))+sorted((editor/'Managed/UnityEngine').glob('*.dll'))]
    (case/'probe.rsp').write_text('\n'.join(flags+[f'"{f}"' for f in files]),encoding='utf-8-sig')
    cfg = {'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (case/'Probe.runtimeconfig.json').write_text(json.dumps(cfg),encoding='utf8')
    run('probe-build','dotnet',csc,'/noconfig','@probe.rsp')
    run('probe','dotnet','Probe.dll')

if __name__ == '__main__':
    work.mkdir(parents=True,exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='run-',dir=work))
    print(case,flush=True)
    env = dict(os.environ, TMP=str(case), TEMP=str(case), LOCALAPPDATA=str(case), APPDATA=str(case),
               DOTNET_CLI_HOME=str(case), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1', GIT_CEILING_DIRECTORIES=str(work))
    stage(case)
    compile_and_run()
    proof(case)
    print('PASS inputs',sha(case/'inputs.sha256'))
