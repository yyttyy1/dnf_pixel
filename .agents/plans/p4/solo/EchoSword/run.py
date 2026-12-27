"""Independent paired runs; the only candidate delta comes from TwinSummon.admission.adapt."""
import hashlib, os, runpy, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'TwinSword'
SUMMON=HERE.parent/'TwinSummon'
OUT=HERE.parents[3]/'tmp/p4-echosword'
ECHO=HERE.parents[1]/'next/J25/Echo/EchoPilot.cs'
WINS=(0,2,3,4)
VARIANTS=('original','fixed')


def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
if not __debug__: raise RuntimeError('run without -O')
assert sha(BASE/'run.py')=='f776aebd07805ca95161689d227ae146ee55e9ff1e8fdfba69d24f28750eebba'
assert sha(BASE/'Tour.cs')=='c17280b3acd3b2dfc9d45e506a5da320f62f42a42880c44ce48357bef2e7e929'
assert sha(SUMMON/'admission.py')=='b63943bf235baba15ddde318bb70733530288f2ec043e089924c0d9d6ba1d5c1'
assert sha(ECHO)=='6e68c2fac437fa966487918841439b175b222b75780c2150365c48853a74576f'
host=runpy.run_path(str(BASE/'run.py'))
adapter=runpy.run_path(str(SUMMON/'admission.py'))
src,refs,read,once=(host[k] for k in ('SRC','REF','read','once'))
key=adapter['KEY']
after='d56f71a0e21f050b2f08d1629ef17e9055de439011835113f23edf4e4e230a19'


def driver():
    text=read(BASE/'Tour.cs')
    text=text[:text.index('    void Run(){')]+text[text.index('    void WalkTo('):]
    text=once(text,'        Check(game.Running && game.Service.ActiveAdventures==1,"admission");',
              '''        if(id==QuayMap.Summit) { DoorAudit(); if(blocked) return; }
        Check(game.Running && game.Service.ActiveAdventures==1,"admission");''')
    text=once(text,'Cross();Enter(QuayMap.Summit);','Cross();Enter(QuayMap.Summit); if(blocked) return;')
    text=once(text,'P.echo.Wins==0 && P.echo.Count==0','P.echo.Wins==wins && P.echo.Pieces==wins')
    text=text.replace('new StreamWriter("','new StreamWriter(prefix+"')
    text=once(text,'var report=$"PASS swordsman','var report=$"{(blocked?"REPRO":"PASS")} {variant} echo={wins} cold={cold} swordsman')
    text=once(text,'reloads={tour.restarts-1} endings=1','endings={(tour.game.Ended?1:0)}')
    return once(text,'File.WriteAllText("result.txt"','File.WriteAllText(prefix+"result.txt"')


def verify_copy(root, expected):
    assert set(root.rglob('*.cs'))=={root/k for k in expected if k.endswith('.cs')}
    assert {p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file()}==expected


def run(cwd,*args,**case):
    env=dict(os.environ,DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',**case)
    env.update({k:str(cwd) for k in ('USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    subprocess.run(['dotnet',*args],check=True,timeout=60,cwd=cwd,env=env)


def compile_case(folder):
    root=folder/'Project'
    def write(name, text):
        dst=folder/name
        dst.write_text(text,encoding='utf8')
        return dst
    units=sorted((root/'Assets/Campaign/Runtime').rglob('*.cs'))+[root/'Assets/Scripts/Characters/HeroIdle.cs']
    assert len(units)==377
    for name in ('M4Game','QuayHud','TownAtlas','MenuKeys','UnityKeyboardAdapter'):
        f,=(p for p in units if p.stem==name)
        units[units.index(f)]=write(f.name,host['capture'](f))
    pilot=read(host['J25']/'Pilot.cs')
    chapters=pilot[:pilot.index('internal sealed partial class Replay')]+'''namespace DnfPixel.Adventure { public sealed partial class M4Game { internal sealed partial class Tour {
        const bool mage=false;
    '''+pilot[pilot.index('    bool linked,'):pilot.index('        var s=B.Summon;')]+'    } } } }\n'
    units.extend([write('Chapters.cs',chapters),write('Tour.cs',driver()),host['RAID'],ECHO,HERE/'Echo.cs'])
    net=Path(shutil.which('dotnet')).resolve().parent
    csc=sorted((net/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))[-1]
    dotnet=sorted((net/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
    args=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414,0162,0169','/langversion:9','/target:exe','/out:Probe.dll','/main:DnfPixel.Adventure.SwordCheck']
    args.extend(f'/r:"{f}"' for f in dotnet.glob('*.dll'))
    args.extend(f'/r:"{f}"' for f in refs.glob('UnityEngine*.dll'))
    args.extend(f'"{f}"' for f in units)
    write('compile.rsp','\n'.join(args))
    write('Probe.runtimeconfig.json','{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}')
    run(folder,csc,'@compile.rsp')


def play(folder,variant,count):
    case=folder/str(count)
    case.mkdir()
    for name in ('Data/Campaign.json','Resources/TownV02/broken.bytes','Resources/TownV02/repaired.bytes',
                 'Resources/TownV02/Quay/quay.bytes','Resources/TownV02/Quay/bell_quay_objects.bytes',
                 'Resources/TownV02/Quay/bell_quay_walkmask.bytes'):
        f=folder/'Project/Assets'/name
        target=case/'Assets'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(f,target)
        assert sha(f)==sha(target)
    for cold in ('0','1'):
        run(case,folder/'Probe.dll',refs,ECHO_COLD=cold,ECHO_VARIANT=variant,ECHO_WINS=str(count))


def main():
    assert len(sys.argv)==1
    OUT.mkdir(exist_ok=True)
    assert OUT.resolve()==OUT
    work=Path(tempfile.mkdtemp(prefix='pair-',dir=OUT))
    print(work,flush=True)
    files=host['verify']()
    indexes={}
    for variant in VARIANTS:
        folder=work/variant
        root=folder/'Project'
        expected={p.relative_to(src).as_posix():h for p,h in files.items()}
        for name in expected:
            f=root/name
            f.parent.mkdir(parents=True,exist_ok=True)
            if name==key and variant=='fixed':
                f.write_bytes(adapter['adapt']((src/key).read_bytes()))
                expected[key]=after
            else: shutil.copyfile(src/name,f)
        verify_copy(root,expected)
        indexes[variant]=expected
        (folder/'index.sha256').write_bytes(''.join(f'{v}  {k}\n' for k,v in expected.items()).encode())
        compile_case(folder)
        for count in WINS: play(folder,variant,count)
        verify_copy(root,expected)
    assert [k for k,h in indexes['original'].items() if indexes['fixed'][k]!=h]==[key]
    assert host['verify']()==files
    (work/'verified.txt').write_text(f'2065 before/after {host["PIN"]}\n{after}  {key}\n',encoding='utf8')
    print('PASS original and fixed candidate verification; 8 cases, 16 processes',work)


if __name__=='__main__': main()
