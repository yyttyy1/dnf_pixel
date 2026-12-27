"""From D:/dnf: python .agents/plans/p4/prep/P13/Checks/run.py. No Unity Editor / real profile."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, tempfile

PKG = Path(__file__).resolve().parents[1]
TMP = PKG.parents[3]/'tmp'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--j23', action='store_true', help='J23 plus Trial only; default locked J25')
j23 = parser.parse_args().j23
BASE = TMP/('p4-j23' if j23 else 'p4-j25')
RT = Path('Assets/Campaign/Runtime')
WORK = TMP/'p4-prep-p13'
WORK.mkdir(exist_ok=True)
RUN = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
ENV = dict(os.environ, TMP=str(RUN), TEMP=str(RUN), DOTNET_CLI_HOME=str(RUN), DOTNET_NOLOGO='1',
           DOTNET_CLI_TELEMETRY_OPTOUT='1', GIT_CEILING_DIRECTORIES=str(WORK))
print(RUN, flush=True)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def run(name, *argv):
    cp = subprocess.run(argv,cwd=RUN,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (RUN/(name+'.log')).write_bytes(cp.stdout)
    print(cp.stdout.decode('utf8',errors='replace'),flush=True)
    cp.check_returncode()

def stage():
    manifest = BASE/'candidate.sha256'
    trial = PKG.parents[1]/'next/J25/Trial/trial.patch'
    expected = ('0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22' if j23 else
                '5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d')
    assert sha(manifest)==expected
    if j23:
        assert sha(trial)=='429c37759547f673a76eacb74be8d193aac4de8751cfcade967c72101e974528'
    pins = {p:h for h,p in (l.split('  ',1) for l in manifest.read_text().splitlines())}
    for pattern in (str(RT/'**/*.cs'), 'Assets/Scripts/Characters/**/*.cs', 'Assets/Data/Campaign.json'):
        for file in (BASE/'Project').glob(pattern):
            rel = file.relative_to(BASE/'Project')
            (RUN/rel).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(file,RUN/rel)
            assert sha(RUN/rel)==pins[rel.as_posix()]
    for patch in ([trial] if j23 else []) + [PKG/'TrialHooks.patch']:
        run(patch.stem,'git','apply',patch)
    shutil.copytree(PKG/'Runtime',RUN/RT/'Expedition')
    for probe in (PKG/'Checks').glob('*.cs'):
        shutil.copyfile(probe, RUN/probe.name)

def compile_and_play():
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    unity = Path('D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine')
    sources = sorted(f.relative_to(RUN) for f in RUN.rglob('*.cs') if f.name!='UnityKeyboardAdapter.cs')
    (RUN/'inputs.sha256').write_text(''.join(f'{sha(RUN/f)}  {f.as_posix()}\n' for f in sources+[Path('Assets/Data/Campaign.json')]),encoding='utf8')
    flags = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Replay.dll']
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))+sorted(unity.glob('*.dll'))]
    (RUN/'replay.rsp').write_text('\n'.join(flags+[f'"{p}"' for p in sources]),encoding='utf-8-sig')
    cfg = {'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (RUN/'Replay.runtimeconfig.json').write_text(json.dumps(cfg),encoding='utf8')
    run('build','dotnet',csc,'/noconfig','@replay.rsp')
    run('results','dotnet','Replay.dll')
    print('C# 9',len(sources),'sources; inputs',sha(RUN/'inputs.sha256'),'stages',sha(RUN/'runs.csv'))

if __name__ == '__main__':
    stage()
    compile_and_play()
