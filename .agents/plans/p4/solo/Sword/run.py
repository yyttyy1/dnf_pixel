"""Offline J30 sword journey, separate fresh directory for every run. No Unity save folder."""
import csv, hashlib, os, shutil, subprocess, tempfile, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AG = HERE.parents[3]
BASE = AG / 'tmp/p4-j30'
SRC = BASE / 'Project'
RT = SRC / 'Assets/Campaign/Runtime'
OUT = AG / 'tmp/p4-solo-sword'
PIN = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
BUILD = '7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba'
J25=HERE.parents[1]/'next/J25/Replay'

def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()

def check(root, index, pin, count):
    assert sha(index) == pin, index
    paths=[]
    for row in index.read_text().splitlines():
        h,k = row.split('  ',1)
        f = root/k
        assert root in f.resolve().parents and sha(f) == h, k
        paths.append(f)
    assert len(set(paths)) == len(paths) == count
    return paths

def inputs():
    assert sha(J25/'Pilot.cs')=='17b83d28ac123a1851aa315f91aa295d502b7ac68eb7dd9dcb7c261c0d709cb5'
    assert sha(J25/'Replay.cs')=='0091a9c3a76abdc2b94f380e1b86b6af8f4e416a35835c1286b89fa38baf840c'
    assert sha(BASE/'Probe.runtimeconfig.json')=='80e8c7b58970e8d88f9e435007d90f28f707c9012eeb1dc4d5ad57800d7476be'
    a=check(SRC, BASE/'candidate.sha256', PIN, 2235)
    assert set(a) == {f for f in SRC.rglob('*') if f.is_file()}
    return a,check(BASE, BASE/'compiled.sha256', BUILD, 149)

def read(f): return f.read_text(encoding='utf-8-sig')

def main():
    assert __debug__ and len(sys.argv) == 1
    OUT.mkdir(exist_ok=True)
    assert OUT == OUT.resolve()
    dest=Path(tempfile.mkdtemp(prefix='run-',dir=OUT))
    print(dest,flush=True)
    assets,units=inputs()
    for f in assets:
        rel=f.relative_to(SRC).as_posix()
        if rel=='Assets/Data/Campaign.json' or rel.startswith('Assets/Resources/') and f.suffix in ['.png','.bytes']:
            d=dest/'Project'/rel
            d.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,d)
            assert sha(f)==sha(d)

    def add(name,data):
        f=dest/name
        f.write_text(data, encoding='utf8')
        units.append(f)
    # Keep J30's headless host and loaders. Restore the candidate menu and echo keyboard
    # handlers, replacing only the mouse query; provide edge detection for held keys.
    units.remove(BASE/'Check.cs'); units.remove(BASE/'Recorder.cs'); units.remove(BASE/'J30Probe.cs')
    checkcode=read(BASE/'Check.cs')
    checkcode=checkcode[:checkcode.index('        void Qualify(')]+checkcode[checkcode.index('        void Host()'):checkcode.index('        void Walk(')]+'    }\n}\n'
    checkcode=checkcode[:checkcode.index('    public static class UnityKeyboardAdapter')]+checkcode[checkcode.index('\n}\n\nnamespace DnfPixel.Adventure'):]
    checkcode=checkcode.replace('partial void OpenEchoHunt() => throw new Exception("Unexpected echo");','Font font;')
    add('Host.cs',checkcode)
    add('Recorder.cs',read(BASE/'Recorder.cs').replace('void EchoBoardKeys(){}','').replace('static class Input {','static class Input { public static bool GetMouseButton(int i)=>false;'))
    add('Menu.cs',read(RT/'Input/MenuKeys.cs').split('    public sealed partial class KeyBindingOverlay')[0]+'}\n')
    add('EchoBoard.cs',read(RT/'Adventure/EchoHuntHud.cs').split('        void DrawEchoHunt()')[0]+'    }\n}\n')
    replay=read(J25/'Replay.cs')
    add('Keyboard.cs', replay[:replay.index('internal sealed partial class Replay')])
    pilot=read(J25/'Pilot.cs')
    add('Chapters.cs',pilot[:pilot.index('internal sealed partial class Replay')]+'''namespace DnfPixel.Adventure { public sealed partial class M4Game { internal sealed partial class Tour {
        const bool mage=false;
    '''+pilot[pilot.index('    bool linked,'):pilot.index('        var s=B.Summon;')]+'    } } } }\n')
    units.append(HERE/'Tour.cs')
    net=Path(shutil.which('dotnet')).resolve().parent
    csc=sorted((net/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))[-1]
    refs=sorted((net/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
    args=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414,0162,0169','/langversion:9','/target:exe','/out:Probe.dll','/main:DnfPixel.Adventure.SwordCheck']
    args.extend(f'/r:"{f}"' for f in refs.glob('*.dll'))
    args.extend(f'"{f}"' for f in units)
    (dest/'compile.rsp').write_text('\n'.join(args),encoding='utf8')
    shutil.copyfile(BASE/'Probe.runtimeconfig.json',dest/'Probe.runtimeconfig.json')
    env=dict(os.environ,DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',TEMP=str(dest),TMP=str(dest))
    def run(*args):
        subprocess.run(['dotnet',*args],cwd=dest,env=env,timeout=60,check=True)
    run(csc,'@compile.rsp')
    run('Probe.dll')
    inputs()
    for name in ['rooms.csv','ticks.csv','events.csv','result.txt']:
        assert read(dest/name)==read(HERE/name),name
    def journey(folder):
        rows=list(csv.DictReader(read(folder/'journey.csv').splitlines()))
        # Each new character gets its own stored salt. Compare every field except
        # the independent byte digest, plus the exact sequence of save changes.
        hashes=[r.pop('sha256') for r in rows]
        return rows,[hashes.index(k) for k in hashes]
    assert journey(dest)==journey(HERE),'changed progression'
    print('PASS J30 files before/after, scratch',dest)

if __name__=='__main__': main()
