"""Reproduce the SwordJourney admission boundary using only copied WalkBuild inputs."""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SOLO, P4, AG = HERE.parent, HERE.parents[1], HERE.parents[3]
BASE = AG/'tmp/p4-walkbuild/run-walk01'
OUT = AG/'tmp/p4-echofive'
PIN = '528de53f65196aecd46318cf73f6b0f2fa50f3e34e351ab2574b4df9f7cd5a84'
RT = Path('Assets/Campaign/Runtime')
TOWN = Path('Assets/Resources/TownV02')
RES = [Path('Assets/Data/Campaign.json')] + [TOWN/(name+'.bytes') for name in
       ['broken','repaired','Quay/bell_quay_objects','Quay/bell_quay_walkmask','Quay/quay']]
WINS = (0,2,3,4)


def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def pin(f, expected):
    assert f.resolve()==f and sha(f)==expected, f
    return f


def load(f, name, expected):
    spec = importlib.util.spec_from_file_location(name, pin(f,expected))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify():
    index = pin(BASE/'inputs.sha256', PIN)
    rows = [row.split('  ',1) for row in index.read_text().splitlines()]
    files = {Path(k):h for h,k in rows}
    assert len(files)==len(rows)==1557
    project=BASE/'Project'
    assert {p.relative_to(project) for root in ['Assets','Tools'] for p in (project/root).rglob('*.cs')} == {p for p in files if p.suffix=='.cs'}
    for k,h in files.items():
        assert k.parts[0] in ('Assets','ProjectSettings','Config','Tools','Packages') and '..' not in k.parts
        pin(project/k,h)
    print('PASS WalkBuild 1557 inputs',PIN,flush=True)
    return files


def compile_probe(folder, files, fixed, twin, admission):
    # Capture only the headless shell and the AAA route; every role and game rule comes from SwordJourney.
    folder.mkdir()
    def write(name, text):
        target=folder/name
        target.write_bytes(text.encode('utf8'))
        return target

    sources = sorted(k for k in files if k.is_relative_to(RT) and k.suffix=='.cs')
    sources.append(Path('Assets/Scripts/Characters/HeroIdle.cs'))
    assert len(sources)==250
    units=[]
    for rel in sources:
        f=pin(BASE/'Project'/rel,files[rel])
        if rel.stem in ['M4Game','QuayHud','TownAtlas','MenuKeys','UnityKeyboardAdapter']:
            text=twin.capture(f)
        elif rel.stem=='QuayRoom':
            text=twin.read(f).replace('UnityEngine.Input.compositionString','string.Empty')
        elif rel.stem in ['ProfileStorage','InputSettingsStore']:
            text=twin.once(twin.read(f),'Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData)',
                           'System.IO.Path.GetFullPath("mock/local")')
        elif rel.as_posix()==admission.KEY:
            raw=f.read_bytes()
            after=admission.adapt(raw)
            assert admission.patch(raw)==(SOLO/'TwinSummon/admission.patch').read_bytes()
            assert hashlib.sha256(after).hexdigest()=='d56f71a0e21f050b2f08d1629ef17e9055de439011835113f23edf4e4e230a19'
            text=(after if fixed else raw).decode()
        else:
            text=f.read_bytes().decode('utf8')
        units.append(write(f.name,text))
    assert len(set(units))==len(units)
    pin(twin.J25/'Replay.cs','0091a9c3a76abdc2b94f380e1b86b6af8f4e416a35835c1286b89fa38baf840c')
    pilot=twin.read(pin(twin.J25/'Pilot.cs','17b83d28ac123a1851aa315f91aa295d502b7ac68eb7dd9dcb7c261c0d709cb5'))
    chapters=pilot[:pilot.index('internal sealed partial class Replay')]+'''namespace DnfPixel.Adventure {
        public sealed partial class M4Game { internal sealed partial class Tour { const bool mage=false;
    '''+pilot[pilot.index('    bool linked,'):pilot.index('        var s=B.Summon;')]+' } } } }\n'
    tour=twin.read(pin(SOLO/'TwinSword/Tour.cs','c17280b3acd3b2dfc9d45e506a5da320f62f42a42880c44ce48357bef2e7e929'))
    sword=twin.read(pin(SOLO/'Sword/Tour.cs','d43ab49f119c08295d4eb6d93c71597c05b6a4ea223d72812c5923a0a175cfe3'))
    grow=sword[sword.index('    void Grow()'):sword.index('    void WalkTo(')]
    tour=tour[:tour.index('    void Run()')]+grow+tour[tour.index('    void WalkTo('):tour.index('    void Finale(')]+' } } }\n'
    tour=twin.once(tour,'TwinJourney15','SwordJourney')
    tour=twin.once(tour,'Check(game.Running && game.Service.ActiveAdventures==1,"admission");',
                   'if(id==QuayMap.Summit && expectedRefusal) return; Check(game.Running && game.Service.ActiveAdventures==1,"admission");')
    units.extend([write('Route.cs',tour),write('Chapters.cs',chapters),HERE/'Boundary.cs',
                  pin(twin.RAID,'c6c33d4e65600a5f77dfd3493cce7cd7155c39b1a9d330343e9470ba0ad543c8'),
                  pin(P4/'next/J25/Echo/EchoPilot.cs','6e68c2fac437fa966487918841439b175b222b75780c2150365c48853a74576f')])
    net=Path(shutil.which('dotnet')).resolve().parent
    csc=sorted((net/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))[-1]
    refs=sorted((net/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
    args=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414,0162,0169','/langversion:9','/target:exe',
          '/out:Probe.dll','/main:DnfPixel.Adventure.SwordCheck']
    args.extend(f'/r:"{f}"' for f in [*refs.glob('*.dll'),*twin.REF.glob('UnityEngine*.dll')])
    args.extend(f'"{f}"' for f in units)
    write('compile.rsp','\n'.join(args))
    write('Probe.runtimeconfig.json','{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}')
    subprocess.run(['dotnet',csc,'@compile.rsp'],cwd=folder,check=True,timeout=90)
    return {f.name:sha(f) for f in units}


def main():
    if not __debug__ or len(sys.argv)!=1:
        raise SystemExit('No arguments; do not use -O')
    twin=load(SOLO/'TwinSword/run.py','twin','f776aebd07805ca95161689d227ae146ee55e9ff1e8fdfba69d24f28750eebba')
    admission=load(SOLO/'TwinSummon/admission.py','admission','b63943bf235baba15ddde318bb70733530288f2ec043e089924c0d9d6ba1d5c1')
    assert OUT.resolve()==OUT
    OUT.mkdir(exist_ok=True)
    dest=Path(tempfile.mkdtemp(prefix='replay-',dir=OUT))
    print(dest,flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
                      **{k:str(dest) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    files=verify()
    original=compile_probe(dest/'original',files,False,twin,admission)
    fixed=compile_probe(dest/'fixed',files,True,twin,admission)
    assert original.keys()==fixed.keys() and [k for k in original if original[k]!=fixed[k]]==['RaidBuildWire.cs']
    (dest/'sources.json').write_text(json.dumps(dict(original=original,fixed=fixed),indent=2))
    def invoke(case, mode, wins, version='original', parent=None):
        if mode!='restart':
            case.mkdir()
            for rel in RES:
                (case/rel).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(BASE/'Project'/rel,case/rel)
                pin(case/rel,files[rel])
            if parent:
                shutil.copytree(parent/'mock',case/'mock')
        log=subprocess.run(['dotnet',dest/version/'Probe.dll',twin.REF],cwd=case,check=True,timeout=90,
                           env=dict(os.environ,PROBE_MODE=mode,PROBE_WINS=str(wins),PROBE_VARIANT=version),
                           stdout=subprocess.PIPE).stdout
        print('\n'.join(log.decode().splitlines()),flush=True)
        assert b'System.Net=0' in log
        (case/(mode+'.txt')).write_bytes(log)
    prev=None
    for wins in WINS:
        seed=dest/f'seed-{wins}'
        invoke(seed,'seed',wins,parent=prev)
        prev=seed
    for wins in WINS:
        for version in ('original','fixed'):
            case=dest/f'{version}-{wins}'
            invoke(case,'gate',wins,version,dest/f'seed-{wins}')
            invoke(case,'restart',wins,version)
    assert files==verify()
    from check import audit
    audit(dest)


if __name__=='__main__': main()
