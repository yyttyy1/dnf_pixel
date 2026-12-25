"""Compile against the installed Unity reference DLLs and replay Combat without running the editor."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import tempfile

from apply import HERE, TMP, install

DATA = Path(os.environ.get('RIFT_EDITOR_DATA', 'D:/Unity/2022.3.62f3/Editor/Data'))
SOURCE = TMP / 'm4-play-build/Project/Assets'
SCRATCH = TMP / 'm4-play-rift-cues'


def verify():
    SCRATCH.mkdir(exist_ok=True)
    assert SCRATCH.resolve(strict=True) == SCRATCH
    run = Path(tempfile.mkdtemp(dir=SCRATCH, prefix='run-'))
    scripts = run / 'Project/Assets/Scripts'
    adventure = scripts / 'Adventure'
    adventure.mkdir(parents=True)
    (scripts / 'Combat').mkdir()
    for file in (SOURCE / 'Scripts/Combat').glob('*.cs'):
        shutil.copyfile(file, scripts / 'Combat' / file.name)
    view = adventure / 'CombatSliceView.cs'
    shutil.copyfile(SOURCE / 'Scripts/Adventure' / view.name, view)
    cfg = run / 'CombatConfig.json'
    shutil.copyfile(SOURCE / 'Data' / cfg.name, cfg)
    inputs = {p: p.read_bytes() for p in scripts.glob('*/*.cs')}
    install(scripts)
    cue = adventure / 'RiftCues.cs'
    assert {p: p.read_bytes() for p in scripts.glob('*/*.cs')} == {**inputs, cue: (HERE / cue.name).read_bytes()}
    # Negative cases are inside our own scratch root only.
    for invalid in (scripts, scripts / 'Adventure', run / 'Assets/Scripts', scripts / '..' / 'Scripts'):
        try:
            install(invalid)
        except (ValueError, FileExistsError):
            continue
        raise AssertionError('unsafe install: ' + str(invalid))
    print('PASS private install: one new file, no changed sources; duplicate/wrong/parent paths rejected')
    print('Config SHA256', hashlib.sha256(cfg.read_bytes()).hexdigest())
    print('RiftCues SHA256', hashlib.sha256(cue.read_bytes()).hexdigest())
    combat = sorted((scripts / 'Combat').glob('*.cs'))
    # Only the three unrelated JSON field types and the outer view's art components are missing.
    world = run / 'WorldFields.cs'
    world.write_text('namespace DnfPixel.World { public class WorldAreaDefinition {} '
                     'public class WorldInteractableDefinition {} public class WorldRouteDefinition {} }')
    art = run / 'ArtFields.cs'
    art.write_text('namespace DnfPixel.Characters { public class HeroIdle : UnityEngine.MonoBehaviour {} } '
                   'namespace DnfPixel.Training { public class TrainingSprites { '
                   'public UnityEngine.Sprite Shadow, Sweep, Warning; public void Dispose() {} } }')
    unity = DATA / 'Managed/UnityEngine'
    refs = [DATA / 'NetStandard/ref/2.1.0/netstandard.dll'] + [unity / ('UnityEngine.' + m + 'Module.dll')
            for m in ('Core', 'Animation', 'TextRendering')]
    subprocess.run(['dotnet', DATA / 'DotNetSdkRoslyn/csc.dll', '-nologo', '-nostdlib+', '-target:library',
                    '-langversion:9', '-out:RiftCompile.dll', *['-r:' + str(p) for p in refs],
                    world, art, *combat, view, cue], cwd=run, check=True)
    print(f'PASS Unity Roslyn: {len(combat)} Combat files + real CombatSliceView + RiftCues, {DATA.parent.parent.name}')
    # Replay the same public C# view with an in-memory pixel sink and the exact parent Position function.
    source = view.read_text(encoding='utf-8-sig')
    position = source.split('public static Vector3 Position', 1)[1].split(';', 1)[0]
    ppu = source.split('private const int PixelsPerUnit = ', 1)[1].split(';', 1)[0]
    assert ppu == '32'
    (run / 'ViewPosition.cs').write_text('using UnityEngine; using DnfPixel.Combat; namespace DnfPixel.Adventure { '
        'internal sealed class CombatSliceView { const int PixelsPerUnit = ' + ppu +
        '; public static Vector3 Position' + position + '; } }')
    for fixture in ('Sink', 'Replay'):
        shutil.copyfile(HERE / (fixture + '.cs.in'), run / (fixture + '.cs'))
    subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', '''
        $ErrorActionPreference = 'Stop'
        $files = Get-ChildItem -File -Path WorldFields.cs, ViewPosition.cs, Sink.cs, Replay.cs,
            Project/Assets/Scripts/Combat/*.cs, Project/Assets/Scripts/Adventure/RiftCues.cs
        Add-Type -Path $files.FullName
        $options = [System.Text.Json.JsonSerializerOptions]::new()
        $options.IncludeFields = $true
        $config = [System.Text.Json.JsonSerializer]::Deserialize((Get-Content -Raw CombatConfig.json),
            [DnfPixel.Combat.CombatConfig], $options)
        [Replay]::Run($config)
    '''], cwd=run, check=True)
    print('Private evidence:', run.relative_to(TMP.parent.parent))


if __name__ == '__main__':
    verify()
