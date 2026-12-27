"""Offline Trial probe. Never writes into the supplied source tree."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[5]/'tmp'
BASE = TMP/'p4-j23'
WORK = TMP/'p4-j25-trial'
PIN = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
MERGED = '5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d'
RT = Path('Assets/Campaign/Runtime')
EDITOR = Path('D:/Unity/2022.3.62f3/Editor/Data')

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def run(tag, argv, cwd):
    env = dict(os.environ, TMP=str(case), TEMP=str(case), DOTNET_CLI_HOME=str(case), DOTNET_NOLOGO='1',
               GIT_CEILING_DIRECTORIES=str(WORK))
    cp = subprocess.run(argv,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (case/(tag+'.log')).write_bytes(cp.stdout)
    print(cp.stdout.decode('utf-8',errors='replace'),flush=True)
    cp.check_returncode()

def stage(source, verify):
    manifest = source.parent/'candidate.sha256'
    assert sha(manifest) == (PIN if verify else MERGED)
    shutil.copyfile(manifest,case/'source.sha256')
    pins = {p:h for h,p in (l.split('  ',1) for l in manifest.read_text().splitlines())}
    for pattern in [str(RT/'**/*.cs'), 'Assets/Scripts/Characters/**/*.cs', 'Assets/Data/Campaign.json']:
        for f in source.glob(pattern):
            rel = f.relative_to(source)
            (case/rel).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,case/rel)
            assert pins[rel.as_posix()] == sha(case/rel)
    if verify:
        run('patch',['git','apply',HERE.parent/'trial.patch'],case)

def compile_and_play():
    sources = sorted((case/RT).rglob('*.cs'))
    opts = [line for line in (BASE/'compile.rsp').read_text(encoding='utf-8-sig').splitlines() if line.startswith('-')]
    (case/'compile.rsp').write_text('\n'.join(opts+[f'"{p}"' for p in sources]),encoding='utf-8-sig')
    run('compile',[EDITOR/'NetCoreRuntime/dotnet.exe',EDITOR/'DotNetSdkRoslyn/csc.dll','-noconfig','@compile.rsp'],case)
    print(f'PASS C# 9: {len(sources)} campaign sources before test harness', flush=True)
    if not args.source:
        # J23's global seat limit is removed by J25 itself. Remove this one gate only for local probes.
        f = case/RT/'Progression/CharacterClassCatalog.cs'
        old = b'FirstChapterOnly(string classId) => classId == Summoner;'
        assert old in f.read_bytes()
        f.write_bytes(f.read_bytes().replace(old,b'FirstChapterOnly(string classId) => false;'))
    m4 = TMP.parent/'plans/m4'
    script = (m4/'solo-trial/TrialChecks.cs').read_text(encoding='utf-8-sig')
    pilot = script[script.index('        static CombatCommand X()'):script.index('        static string Replay(')]
    (case/'TrialInputs.cs').write_text((m4/'trial-gate/TrialInputs.cs.in').read_text(encoding='utf-8-sig').replace('// INPUTS',pilot),encoding='utf8')
    shutil.copyfile(HERE/'Replay.cs',case/'Replay.cs')
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    files = sorted(f for f in case.rglob('*.cs') if f.name!='UnityKeyboardAdapter.cs')
    (case/'inputs.sha256').write_bytes(''.join(f'{sha(f)}  {f.relative_to(case).as_posix()}\n' for f in files+[case/'Assets/Data/Campaign.json']).encode())
    flags = ['/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Replay.dll']
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))+sorted((EDITOR/'Managed/UnityEngine').glob('*.dll'))]
    (case/'replay.rsp').write_text('\n'.join(flags+[f'"{p}"' for p in files]),encoding='utf-8-sig')
    cfg = {'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (case/'Replay.runtimeconfig.json').write_text(json.dumps(cfg),encoding='utf8')
    run('build',['dotnet',csc,'/noconfig','@replay.rsp'],case)
    for sub in ['record','play']:
        (case/sub).mkdir()
        run(sub,['dotnet',case/'Replay.dll','integrated' if args.source else 'standalone'],case/sub)
    assert sha(case/'record/result.csv')==sha(case/'play/result.csv')
    print('PASS identical runs; inputs',sha(case/'inputs.sha256'),'result',sha(case/'record/result.csv'))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,help='locked J25 project, copied read-only; its own seat and input routing are tested')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(case,flush=True)
    stage(args.source.resolve() if args.source else BASE/'Project',not args.source)
    compile_and_play()
