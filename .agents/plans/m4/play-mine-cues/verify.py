"""Offline compile against Unity; replay actual combat with a recording renderer."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import tempfile

from apply import HERE, PRIVATE, TMP, install


BASE = TMP / 'm4-play-build' / 'Project' / 'Assets'
RULE = HERE.parent / 'combat-c2'
UNITY = Path(os.environ.get('MINE_UNITY_DATA', 'D:/Unity/2022.3.62f3/Editor/Data'))


def once(body, before, after):
    if body.count(before) != 1:
        raise ValueError('Unexpected upstream: ' + before)
    return body.replace(before, after)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    PRIVATE.mkdir(exist_ok=True)
    if PRIVATE.resolve(strict=True) != PRIVATE:
        raise ValueError('Unexpected linked sandbox')
    run = Path(tempfile.mkdtemp(prefix='run-', dir=PRIVATE))
    print(run, flush=True)
    scripts = run / 'Project' / 'Assets' / 'Scripts'
    inputs = [*sorted((BASE / 'Scripts/Combat').glob('*.cs')),
              BASE / 'Scripts/Adventure/CombatSliceView.cs', BASE / 'Scripts/World/WorldDefinition.cs',
              BASE / 'Data/CombatConfig.json', RULE / 'MineTests.cs', RULE / 'tapes.txt']
    before = {str(p): digest(p) for p in inputs}
    for src in inputs:
        dst = run / 'Project/Assets' / src.relative_to(BASE) if src.is_relative_to(BASE) else run / src.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    view = scripts / 'Adventure/CombatSliceView.cs'
    mine = scripts / 'Adventure/MineCues.cs'
    probe = scripts / 'Adventure/CombatSliceView.backup'
    os.link(view, probe)
    try:
        install(scripts)
        raise AssertionError('Accepted linked dependency')
    except ValueError:
        probe.unlink()
    assert not mine.exists()
    install(scripts)
    for path in (scripts, run / 'Project/Assets', run / 'copy/Assets/Scripts'):
        try:
            install(path)
            raise AssertionError('Accepted duplicate or wrong target')
        except (FileExistsError, ValueError):
            pass
    assert digest(mine) == digest(HERE / 'Adventure/MineCues.cs')
    assert all(digest(run / 'Project/Assets' / p.relative_to(BASE)) == before[str(p)] for p in inputs if p.is_relative_to(BASE))
    print('PASS isolated, add-only install; hardlink/duplicate/invalid path rejected', flush=True)
    refs = UNITY / 'UnityReferenceAssemblies/unity-4.8-api'
    engine = UNITY / 'Managed/UnityEngine'
    dependencies = [refs / f'{m}.dll' for m in ('mscorlib','System','System.Core','Facades/netstandard')]
    dependencies += [engine / f'UnityEngine.{m}Module.dll' for m in ('Core','Animation','TextRendering')]
    (run / 'ViewArt.cs').write_text('''using UnityEngine;
namespace DnfPixel.Characters { public class HeroIdle : MonoBehaviour {} }
namespace DnfPixel.Training { public class TrainingSprites {
    public Sprite Shadow, Sweep, Warning; public void Dispose() {} } }
''', encoding='utf-8')
    env = dict(os.environ, TEMP=str(run), TMP=str(run))
    subprocess.run([UNITY / 'NetCoreRuntime/dotnet.exe', UNITY / 'DotNetSdkRoslyn/csc.dll',
                    '-nologo', '-noconfig', '-nostdlib+', '-target:library', '-langversion:9', '-out:View.dll',
                    *[f'-r:{p}' for p in dependencies], *sorted(scripts.rglob('*.cs')), 'ViewArt.cs'],
                   cwd=run, check=True, env=env)
    print('PASS Unity reference compile:', UNITY, flush=True)
    replay(run, view)
    subprocess.run(['pwsh', '-NoLogo', '-NoProfile', '-NonInteractive', '-File', HERE / 'tests/Replay.ps1'],
                   cwd=run, check=True, env=env)
    assert all(digest(path) == before[str(path)] for path in inputs)
    (run / 'inputs.sha256').write_text(''.join(f'{v}  {k}\n' for k, v in before.items()), encoding='utf-8')
    print('PASS unchanged inputs; MineCues.cs SHA256', digest(mine))


def replay(run, view):
    # Use the baseline projection unchanged even when the native renderer is unavailable.
    source = view.read_text(encoding='utf-8')
    position = source[source.index('public static Vector3 Position('):source.index('public void Draw(')]
    ppu = next(line for line in source.splitlines() if 'private const int PixelsPerUnit' in line)
    (run / 'Position.cs').write_text('using DnfPixel.Combat; using UnityEngine; namespace DnfPixel.Adventure { '
        'internal static class CombatSliceView { ' + ppu + '\n' + position + '}}', encoding='utf-8')
    tests = run / 'MineTests.cs'
    text = once(tests.read_text(encoding='utf-8'), 'b.StartMineEncounter("C2-0" + n, branch);',
        'b.StartEncounter("C2-0" + n, n == 4 ? "C2-A" : branch); Probe.Draw(b);')
    text = once(text, 'b.Tick(input);', 'b.Tick(input); Probe.Draw(b);')
    assert text.count('b.RetryRoom();') == 2
    tests.write_text(text.replace('b.RetryRoom();', 'b.RetryRoom(); Probe.Draw(b);'), encoding='utf-8')


if __name__ == '__main__':
    verify()
