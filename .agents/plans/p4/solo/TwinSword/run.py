"""Rebuild and play Win15Walk's default sword journey, in a new disposable profile."""
import csv, hashlib, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
AG = HERE.parents[3]
P4 = HERE.parents[1]
SRC = AG / 'tmp/p4-win15walk/ready-ddr9mvch/Project'
INDEX = HERE.parent / 'Win15Walk/candidate.sha256'
RT = SRC / 'Assets/Campaign/Runtime'
OUT = AG / 'tmp/p4-twinsword'
PIN = 'e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f'
J25 = P4 / 'next/J25/Replay'
RAID = P4 / 'prep/P13/Checks/RaidPilot.cs'
REF = Path('D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine')


def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f): return f.read_text(encoding='utf-8-sig')


def verify():
    assert sha(INDEX) == PIN and SRC.resolve() == SRC
    rows = [row.split('  ', 1) for row in read(INDEX).splitlines()]
    files = {SRC / k: h for h, k in rows}
    assert len(files) == len(rows) == 2065
    assert set(files) == {p for p in SRC.rglob('*') if p.is_file()}
    for f, h in files.items():
        assert f.resolve() == f and SRC in f.parents and sha(f) == h, f
    assert sha(J25/'Pilot.cs') == '17b83d28ac123a1851aa315f91aa295d502b7ac68eb7dd9dcb7c261c0d709cb5'
    assert sha(J25/'Replay.cs') == '0091a9c3a76abdc2b94f380e1b86b6af8f4e416a35835c1286b89fa38baf840c'
    assert sha(RAID) == 'c6c33d4e65600a5f77dfd3493cce7cd7155c39b1a9d330343e9470ba0ad543c8'
    return files


def once(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


def capture(f):
    # The actual rules, save code, key polling, trial, homecoming and world driver are unmodified.
    s = read(f)
    if f.name == 'M4Game.cs':
        s = once(s, 'M4Game : MonoBehaviour', 'M4Game')
        s = s[:s.index('        void Awake()')] + '''
        GameObject gameObject => throw new InvalidOperationException("native game object");
        void Destroy(UnityEngine.Object target) => throw new InvalidOperationException("native destroy");
        SpriteRenderer Layer(GameObject parent, Sprite sprite, int order) => throw new InvalidOperationException("native layer");
        void Boot(string data, string persistent)
        {
            DataFolder = CampaignDataFolder.Open(data,persistent,false,out string folderNotice);
            if (folderNotice != null) throw new Exception(folderNotice);
''' + s[s.index('                string savePath = RosterSavePath();'):s.index('                bindings = gameObject')] + '''
            bindings = (KeyBindingOverlay)System.Runtime.CompilerServices.RuntimeHelpers.GetUninitializedObject(typeof(KeyBindingOverlay));
            prefs = new SettingsSession(new PreferenceStore(DataFolder), new ScreenProbe());
            world = controls.OpenWorld(Mask("broken"),Mask("repaired"));
            AttachTravel();
''' + s[s.index('                game.ShowEchoBoard ='):s.index('                trial = new GameObject')] + '''
        }
''' + s[s.index('        void Update()'):s.index('        void DrawStage()')] + '''
        void DrawStage() => world.Sync();
    }
}
'''
        return s.replace('Time.unscaledDeltaTime', '(1f/120)').replace('SyncSound();', '')
    if f.name == 'QuayHud.cs':
        return s.replace('canvas.PrepareQuay','LoadQuay').replace('canvas.PrepareTown','LoadTown').replace('canvas.LoadTravelMarks()', 'Mask("Quay/quay").Length > 0')
    if f.name == 'TownAtlas.cs':
        return s.replace('UnityEngine.Input.compositionString','string.Empty')
    if f.name == 'MenuKeys.cs':
        return once(s, 'UnityEngine.Input.GetMouseButton(0)', 'false')
    if f.name == 'UnityKeyboardAdapter.cs':
        src=read(J25/'Replay.cs')
        k=src[src.index('        static readonly HashSet'):src.index('        internal static InputKey FromKeyCode')]
        return 'using System.Collections.Generic;\nusing static DnfPixel.Input.InputKey;\n'+s[:s.index('        public static bool IsDown')]+k+s[s.index('        public static KeyCode ToKeyCode'):]
    raise ValueError(f)


def build(dest, files):
    def write(name, text):
        f=dest/name
        f.write_text(text, encoding='utf8')
        return f
    for f in files:
        if f == SRC/'Assets/Data/Campaign.json' or ('TownV02' in f.parts and f.name in ('broken.bytes','repaired.bytes','bell_quay_objects.bytes','bell_quay_walkmask.bytes','quay.bytes')):
            copy = dest / f.relative_to(SRC)
            copy.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,copy)
            assert sha(copy) == files[f]
    units = sorted(RT.rglob('*.cs')) + [SRC/'Assets/Scripts/Characters/HeroIdle.cs']
    assert len(units)==377
    for name in ['M4Game','QuayHud','TownAtlas','MenuKeys','UnityKeyboardAdapter']:
        f, = (p for p in units if p.stem==name)
        units[units.index(f)] = write(f.name,capture(f))
    pilot=read(J25/'Pilot.cs')
    chapters = pilot[:pilot.index('internal sealed partial class Replay')]+'''namespace DnfPixel.Adventure { public sealed partial class M4Game { internal sealed partial class Tour {
        const bool mage=false;
    '''+pilot[pilot.index('    bool linked,'):pilot.index('        var s=B.Summon;')]+'    } } } }\n'
    units.extend([write('Chapters.cs',chapters),RAID,HERE/'Tour.cs'])
    net=Path(shutil.which('dotnet')).resolve().parent
    csc=sorted((net/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))[-1]
    refs=sorted((net/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
    args=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414,0162,0169','/langversion:9','/target:exe','/out:Probe.dll','/main:DnfPixel.Adventure.SwordCheck']
    args.extend(f'/r:"{f}"' for f in refs.glob('*.dll'))
    args.extend(f'/r:"{f}"' for f in REF.glob('UnityEngine*.dll'))
    args.extend(f'"{f}"' for f in units)
    write('compile.rsp','\n'.join(args))
    write('Probe.runtimeconfig.json','{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}')
    env=dict(os.environ,DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',**{k:str(dest) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    def run(*args):
        subprocess.run(['dotnet',*args],cwd=dest,env=env,timeout=60,check=True)
    run(csc,'@compile.rsp')
    run('Probe.dll',REF)


def main():
    if not __debug__ or len(sys.argv) != 1:
        raise SystemExit('Run without arguments and without -O')
    OUT.mkdir(exist_ok=True)
    assert OUT == OUT.resolve()
    dest=Path(tempfile.mkdtemp(prefix='run-',dir=OUT))
    print(dest,flush=True)
    files=verify()
    print('verified 2065 candidate inputs',PIN,flush=True)
    build(dest,files)
    assert verify()==files
    for name in ('ticks.csv','events.csv','rooms.csv','result.txt'):
        assert read(dest/name)==read(HERE/name),name
    def checkpoints(folder):
        rows=list(csv.DictReader(read(folder/'journey.csv').splitlines()))
        # Different fresh profiles have their own salt. Preserve all equality and
        # change points of the on-disk digest, including the final seven checks.
        hashes=[r.pop('sha256') for r in rows]
        assert len(hashes)==46 and len(set(hashes[:37]))==37
        assert hashes[36:39]==[hashes[36]]*3 and hashes[38]!=hashes[39]
        assert hashes[39:]==[hashes[39]]*7
        return rows,[hashes.index(h) for h in hashes]
    assert checkpoints(dest)==checkpoints(HERE),'progression changed'
    print('PASS candidate unchanged, 46 checkpoints and playback match; scratch',dest)


if __name__=='__main__': main()
