"""Compile with local player references. No Editor launch, generated project, download or player profile."""
from argparse import ArgumentParser
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
parser = ArgumentParser()
parser.add_argument('--data', type=Path, default=Path('D:/Unity/2022.3.62f3/Editor/Data'))
parser.add_argument('--levels', type=Path, help='optional existing level-cap mirror root')
args = parser.parse_args()
data = args.data.resolve()


def run(*cmd, cwd=ROOT):
    subprocess.run(cmd, check=True, cwd=cwd)


def build(tree, name, defines, player):
    managed = data / 'PlaybackEngines/windowsstandalonesupport/Variations' / ('win64_player_' + player + '_mono/Data/Managed')
    refs = [data / 'NetStandard/ref/2.1.0/netstandard.dll']
    refs.extend((data / 'NetStandard/compat/2.1.0/shims').rglob('*.dll'))
    refs.extend(managed.glob('UnityEngine*.dll'))
    ui = ROOT / 'Builds/DuskTown/DnfPixelM3_Data/Managed/UnityEngine.UI.dll'
    refs.append(ui if ui.is_file() else ROOT / 'Library/ScriptAssemblies/UnityEngine.UI.dll')
    assert len(refs) > 100 and (managed / 'UnityEngine.IMGUIModule.dll').is_file(), managed
    rsp = tree / (name + '.rsp')
    assembly = tree / (name + '.dll')
    flags = ['/target:library', '/nostdlib+', '/nologo', '/langversion:9', '/optimize+', '/utf8output',
             '/define:' + defines, '/out:"' + str(assembly) + '"']
    flags.extend('/r:"' + str(p) + '"' for p in sorted(refs))
    flags.extend('"' + str(p) + '"' for p in sorted((tree / 'Assets/Scripts').rglob('*.cs')))
    rsp.write_text('\n'.join(flags), encoding='utf-8-sig')
    compiler = [data / 'NetCoreRuntime/dotnet.exe', data / 'DotNetSdkRoslyn/csc.dll', '/noconfig', '@' + str(rsp)]
    result = subprocess.run(compiler, cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        output = result.stdout.decode('utf-8')
    except UnicodeDecodeError:
        output = result.stdout.decode('gb18030', 'replace')
    if result.returncode:
        raise RuntimeError(output)
    if name == 'Dev' and output.strip():
        print(output, flush=True)
    markers = [b'DevSandbox', b'DrawDevPanel', b'JumpDevLayer', b'devJumpLayer', b'ToggleDiscovery',
               '开发工具 · 仅内存'.encode('utf-16le'), 'm4-sandbox'.encode('utf-16le')]
    compiled = assembly.read_bytes()
    for marker in markers:
        assert (marker in compiled) == (name == 'Dev'), (name, marker)
    for marker in ['-capture-m3', '-m3-smoke', '-m3-shot']:
        assert (marker.encode('utf-16le') in compiled) == (name in ('Dev', 'Editor')), (name, marker)
    print(f'PASS {name}: {defines} / {managed.parent.parent.name} / {len(compiled)} bytes / '
          f'panel markers {sum(m in compiled for m in markers)}/{len(markers)}', flush=True)
    if name in ('Dev', 'Release'):
        probe = tree / 'Probe.cs'
        probe.write_text('class Probe { object Make() => new DnfPixel.Progression.ProgressionService.DevSandbox(null); }')
        result = subprocess.run([*compiler, str(probe)], cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        assert result.returncode == 0 if name == 'Dev' else (result.returncode != 0 and b'CS0426' in result.stdout), result.stdout
        print('PASS constructor probe: ' + ('available' if name == 'Dev' else 'rejected CS0426'), flush=True)


def check_service(work, source, cap):
    run('pwsh', '-NoProfile', '-File', HERE / 'Run-Tests.ps1', work, source / 'Assets/Data/CombatConfig.json', str(cap))


with tempfile.TemporaryDirectory(dir=HERE, prefix='.verify-') as tmp:
    work = Path(tmp)
    shutil.copytree(ROOT / 'Assets/Scripts', work / 'Assets/Scripts', ignore=shutil.ignore_patterns('*.meta'))
    stage = work / 'Assets/Scripts'
    run('git', 'apply', '--no-index', '--directory=' + work.relative_to(ROOT).as_posix(), HERE / 'integration.patch')
    assert 'devJumpLayer' in (stage / 'Progression/ProgressionService.cs').read_text(encoding='utf-8')
    shutil.copy(HERE / 'DevSandbox.cs', stage / 'Progression')
    shutil.copy(HERE / 'M3DevPanel.cs', stage / 'Adventure')
    build(work, 'Dev', 'UNITY_STANDALONE_WIN;DEVELOPMENT_BUILD', 'development')
    build(work, 'Release', 'UNITY_STANDALONE_WIN', 'nondevelopment')
    build(work, 'Debug', 'UNITY_STANDALONE_WIN;DEBUG', 'nondevelopment')
    build(work, 'Editor', 'UNITY_EDITOR;DEVELOPMENT_BUILD', 'development')
    check_service(work, ROOT, 10)
    if args.levels:
        levels = args.levels.resolve()
        for module in ('Combat', 'Progression', 'World'):
            for source in (levels / 'Assets/Scripts' / module).glob('*.cs'):
                shutil.copy(source, stage / module)
        # Reapply just the service edits over the mirrored 90-level sources.
        run('git', 'apply', '--no-index', '--directory=' + work.relative_to(ROOT).as_posix(),
            '--include=*/ProgressionService.cs', HERE / 'integration.patch')
        assert 'devJumpLayer' in (stage / 'Progression/ProgressionService.cs').read_text(encoding='utf-8')
        check_service(work, levels, 90)
