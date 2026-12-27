"""Recompile the frozen baseline + wardrobe against Unity's managed runtime, without opening Unity."""
from pathlib import Path
from subprocess import run
from tempfile import mkdtemp
from PIL import Image

package = Path(__file__).resolve().parent
tmp = package.parents[2] / 'tmp'
base = tmp / 'm4-sound-win64'
scripts = base / 'Project/Assets/Scripts'
(tmp / 'p4-wardrobe').mkdir(exist_ok=True)
work = Path(mkdtemp(prefix='check-', dir=tmp / 'p4-wardrobe'))
unity = Path('D:/Unity/2022.3.62f3/Editor/Data')
mono = unity / 'MonoBleedingEdge/bin/mono.exe'
references = base / 'Player/Campaign_Data/Managed'
compiler = [unity / 'NetCoreRuntime/dotnet.exe', unity / 'DotNetSdkRoslyn/csc.dll',
            '-nologo', '-noconfig', '-nostdlib+', '-langversion:9']
compiler += ['-r:' + str(d) for d in references.glob('*.dll') if d.name != 'Assembly-CSharp.dll']

out = work / 'WardrobeTests.exe'
run([*compiler, '-out:' + str(out), package / 'Runtime/WardrobeStore.cs', package / 'StoreTests.cs'], check=True)
run([mono, out, work], check=True)

# Neighbours are built by independent teams. Compile against their agreed interfaces only.
hooks = work / 'NeighbourInterfaces.cs'
hooks.write_text('''namespace DnfPixel.Adventure {
 static class BattleHeroArt { public static int Outfit { get; set; } }
 static class ResidentStreet { public static void Draw(WorldDriver world, bool front) {} }
 public sealed partial class M4Game {
    string RosterSavePath() => "save.json";
    string RosterName => "Test";
 }
}''', encoding='utf-8')
sources = [p for p in scripts.rglob('*.cs') if p.name != 'TownCanvas.cs']
sources += list((package / 'Runtime').glob('*.cs')) + list((package / 'Replace').rglob('*.cs'))
run([*compiler, '-target:library', '-out:' + str(work / 'Campaign.dll'), *sources, hooks], check=True)
print('PASS baseline C# compile (neighbour interfaces stubbed)')

hero = scripts.parent / 'Resources/TownV02/Hero'
for outfit in ['base','sleeve','sword','both']:
    count = 0
    for page in range(5):
        path = hero / (outfit + ('-' + str(page) if page else '') + '.bytes')
        with Image.open(path) as im:
            assert im.size == (2048, 1536 if page else 1152)
            alpha = im.getchannel('A')
            for slot in range(48 if page == 0 else 64):
                x, y = slot % 8 * 256, slot // 8 * 192
                box = alpha.crop((x,y,x + 256,y + 192)).getbbox()
                assert bool(box) == (64 * page + slot < 316 and (page != 0 or slot < 44)), (path,slot)
                count += int(bool(box))
    assert count == 296
print('PASS 20 atlas pages, 4 looks x 296 poses, preview loops and transition cells')
