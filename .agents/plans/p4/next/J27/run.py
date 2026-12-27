"""Build and replay J27 on a fresh, pinned J26 copy. No Editor, Player, user profile or source mutation."""
import argparse, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREP = HERE.parents[1]/'prep'
TMP = HERE.parents[3]/'tmp'
J26, WORK = TMP/'p4-j26', TMP/'p4-j27'
RT = Path('Assets/Campaign/Runtime')
PATCH = HERE/'J27.patch'
SEAT = PREP/'P19/SeatCheck'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
EDITOR = Path('D:/Unity/2022.3.62f3/Editor/Data')
SDK = Path(os.environ['ProgramFiles'])/'dotnet'
sys.dont_write_bytecode = True

def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f): return {p:h for h,p in (r.split('  ',1) for r in f.read_text('utf8').splitlines())}
def write(f, pairs): f.write_bytes(''.join(f'{h}  {p}\n' for p,h in sorted(pairs.items())).encode())
def tree(folder): return {f.relative_to(folder).as_posix():sha(f) for f in folder.rglob('*') if f.is_file()}

def run(tag, cwd, *args):
    cp = subprocess.run(args,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=55)
    (case/(tag+'.log')).write_bytes(cp.stdout)
    print(cp.stdout.decode('utf8',errors='replace').strip(),flush=True)
    cp.check_returncode()

def stage():
    assert sha(J26/'candidate.sha256')==PIN
    original = read(J26/'candidate.sha256')
    assert len(original)==2165
    for part in ['Assets','Config','Packages','ProjectSettings','Tools']:
        shutil.copytree(J26/'Project'/part, project/part)
    assert tree(project)==original
    # Keep P13..19 siblings for the *whole* shared seat transformation, then select owned files.
    for index in range(13,20):
        for section in ['Runtime','Adapters']:
            source=PREP/f'P{index}'/section
            if source.is_dir(): shutil.copytree(source, case/f'P{index}'/section)
    assert sha(SEAT/'Seats.patch')=='ba55542b0ff7aff672c25d64fa6bacabe2ae4c80486ed06608eb0a740be88394'
    run('seats',case,'git','apply','--no-index',SEAT/'Seats.patch')
    pins=SEAT/'evidence/inputs.sha256'
    assert sha(pins)=='147e1a0a61b54e2feac945dec2a386ededf57045bce6592941d5d3cc9edf5438'
    paths=read(pins)
    for f in case.glob('P1?/*/*.cs'):
        key=f.relative_to(case).as_posix()
        if key in paths: assert sha(f)==paths[key],key
    for key in ['P13/Checks/RaidPilot.cs','P14/Validation/ExpeditionLoop.cs','P16/Checks/RaidProfiles.cs']:
        assert sha(PREP/key)==paths[key]
    print('PASS J26 2165 entries + fixed seats',flush=True)
    return original

def compose():
    hook=PREP/'P13/TrialHooks.patch'
    assert sha(hook)=='57b70fc5a2a73190521c5b4d7bc2e4dc18c570ae23770dfd2a7a83e2f3fd07e3'
    run('hooks',project,'git','apply','--no-index',hook)
    dest=project/RT/'Eraser'
    dest.mkdir()
    for folder in ['P13/Runtime','P18/Runtime','P18/Adapters']:
        for src in (case/folder).glob('*.cs'): shutil.copyfile(src,dest/src.name)
    for f in [dest,*sorted(dest.glob('*.cs'))]:
        guid=hashlib.sha256(('DnfPixel/J27/'+f.name).encode()).hexdigest()[:32]
        extra='folderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n' if f.is_dir() else ''
        f.with_name(f.name+'.meta').write_bytes(f'fileFormatVersion: 2\nguid: {guid}\n{extra}'.encode())

def compile_game():
    # P14 E2 is a compile dependency only. J28 supplies its own installation at merge time.
    game=sorted((project/RT).rglob('*.cs'))+sorted((case/'P14/Runtime').glob('*.cs'))
    flags=[s for s in (J26/'compile.rsp').read_text('utf-8-sig').splitlines() if s.startswith('-')]
    assert not any(s.startswith('-out:') and s!='-out:DnfPixel.Campaign.dll' for s in flags)
    (case/'game.rsp').write_text('\n'.join(flags+[f'"{f}"' for f in game]),'utf-8-sig')
    run('game',case,EDITOR/'NetCoreRuntime/dotnet.exe',EDITOR/'DotNetSdkRoslyn/csc.dll','-noconfig','@game.rsp')
    print('PASS C#9 Win64 library',len(game),'game sources including P14 E2',flush=True)
    return game

def suite(game):
    # Use the same keyboard replay as P13 and real P16 admission fixtures. Only replace the hardware sampler.
    inputs={'J26.sha256':PIN,'Seats.patch':sha(SEAT/'Seats.patch'),'J27.patch':sha(PATCH),'compile.rsp':sha(J26/'compile.rsp')}
    lib=[f for f in game if f.name!='UnityKeyboardAdapter.cs']+sorted((project/'Assets/Scripts/Characters').rglob('*.cs'))
    # Exercise P19's real ExpeditionView serializer and guest guard, with synthetic tickets.
    for part in ('P15','P16','P17','P19'):
        lib+=sorted((case/part/'Runtime').glob('*.cs'))
    tests = [PREP/'P14/Validation/ExpeditionLoop.cs',PREP/'P16/Checks/RaidProfiles.cs',PREP/'P18/Checks/Probe.cs']
    tests+=sorted((PREP/'P13/Checks').glob('*.cs'))+sorted((HERE/'Checks').glob('*.cs'))
    for p in lib+tests+[PREP/'P18/Checks/paint.py']:
        rel=p.relative_to(case) if p.is_relative_to(case) else p.relative_to(HERE.parents[1])
        inputs[rel.as_posix()]=sha(p)
    write(case/'inputs.sha256',inputs)
    csc=max((SDK/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs=max((SDK/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    flags=['/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Run.dll','/define:UNITY_5_3_OR_NEWER']
    flags+=[f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))+sorted((EDITOR/'Managed/UnityEngine').glob('*.dll'))]
    (case/'tests.rsp').write_text('\n'.join(flags+[f'"{p}"' for p in lib+tests]),'utf-8-sig')
    cfg={'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (case/'Run.runtimeconfig.json').write_text(json.dumps(cfg),'utf8')
    test=case/'tests'
    (test/'Assets/Data').mkdir(parents=True)
    shutil.copyfile(project/'Assets/Data/Campaign.json',test/'Assets/Data/Campaign.json')
    for name in ['duel/actors','duel/eraser','mageart/hero','finale/twilight','finale/dawn','finale/ring','finale/shade']:
        rel=Path('Assets/Resources/P4')/(name+'.png')
        (test/rel).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(project/rel,test/rel)
    for main in ['Replay','Probe','Joined']:
        run(main+'-build',case,'dotnet',csc,'/noconfig','@tests.rsp','/main:'+main)
        run(main,test,'dotnet',case/'Run.dll')
    assert sha(test/'runs.csv')==sha(PREP/'P13/Evidence/runs.csv')
    spec=importlib.util.spec_from_file_location('paint',PREP/'P18/Checks/paint.py')
    paint=importlib.util.module_from_spec(spec); spec.loader.exec_module(paint)
    paint.proof(test)

def verify(original):
    run('apply',project,'git','apply','--no-index',PATCH)
    after=tree(project)
    changes={p:h for p,h in after.items() if original.get(p)!=h}
    assert len(changes)==23 and original.keys()<=after.keys()
    assert changes==read(HERE/'changes.sha256')
    write(case/'candidate.sha256',after)
    guids=set()
    for f in (project/'Assets').rglob('*.meta'):
        guid,=re.findall(rb'(?m)^guid: ([0-9a-f]{32})\r?$',f.read_bytes())
        assert guid not in guids and f.with_suffix('').exists()
        guids.add(guid)
    print('PASS',len(changes),'differences',len(guids),'GUIDs',sha(case/'candidate.sha256'),flush=True)
    suite(compile_game())
    assert tree(project)==after
    run('undo',project,'git','apply','--no-index','-R',PATCH)
    assert tree(project)==original
    run('restore',project,'git','apply','--no-index',PATCH)
    assert tree(project)==after
    print('PASS round trip to J26. Inputs',sha(case/'inputs.sha256'),flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--prepare',action='store_true',help='stage unmodified P13 + P18 for isolated authoring')
    args=cli.parse_args()
    WORK.mkdir(exist_ok=True)
    case=Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(case,flush=True)
    env=dict(os.environ,TMP=str(case),TEMP=str(case),LOCALAPPDATA=str(case),APPDATA=str(case),
          DOTNET_CLI_HOME=str(case),DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',GIT_CEILING_DIRECTORIES=str(WORK))
    project=case/'Project'
    original=stage()
    if args.prepare: compose()
    else: verify(original)
