"""Run from D:/dnf with Python 3.10+, PowerShell 7 and Unity's offline Roslyn."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from apply import HERE, SELF, TMP, install

ASSETS = TMP / 'm4-play-build/Project/Assets'
DATA = Path('D:/Unity/2022.3.62f3/Editor/Data')


def prepare(run):
    scripts = run / 'Project/Assets/Scripts'
    files = sorted((ASSETS / 'Scripts').rglob('*.cs'))
    for original in files:
        copy = scripts / original.relative_to(ASSETS / 'Scripts')
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, copy)
    shutil.copyfile(ASSETS / 'Data/CombatConfig.json', run / 'CombatConfig.json')
    for invalid in [run, scripts / 'Adventure', run / 'Extra/../Project/Assets/Scripts']:
        try:
            install(invalid)
        except ValueError:
            continue
        raise AssertionError('invalid destination accepted')
    install(scripts)
    try:
        install(scripts)
    except FileExistsError:
        pass
    else:
        raise AssertionError('duplicate installation')
    assert all(original.read_bytes() == (scripts / original.relative_to(ASSETS / 'Scripts')).read_bytes()
               for original in files)
    assert len(list(scripts.rglob('*.cs'))) == len(files) + 1
    print('PASS private destination guards, no overwrite, exactly one new file', flush=True)
    return scripts


def compile_game(run, scripts, env):
    refs = [DATA / 'NetStandard/ref/2.1.0/netstandard.dll', *(DATA / 'Managed/UnityEngine').glob('UnityEngine*.dll')]
    args = ['-nologo', '-nostdlib', '-langversion:9', '-target:library', '-out:Campaign.dll', '-nowarn:0649']
    args.extend('-r:"' + str(ref) + '"' for ref in refs)
    args.extend('"' + str(p.relative_to(run)) + '"' for p in sorted(scripts.rglob('*.cs')))
    (run / 'compile.rsp').write_text('\n'.join(args), encoding='utf-8')
    subprocess.run([DATA / 'NetCoreRuntime/dotnet.exe', DATA / 'DotNetSdkRoslyn/csc.dll', '@compile.rsp'],
                   cwd=run, check=True, env=env)
    print('PASS full runtime + CourtCues, Unity 2022.3.62f3 Roslyn', flush=True)


def fixtures(run, scripts):
    # C4-04 now requires an explicit branch at both test entry points.
    tests = (HERE.parent / 'combat-c4/CourtTests.cs').read_text(encoding='utf-8-sig')
    assert tests.count('b.StartEncounter(room, branch);') == tests.count('b.StartEncounter("C4-04");') == 1
    tests = tests.replace('b.StartEncounter(room, branch);',
                          'b.StartEncounter(room, room == "C4-04" ? "C4-A" : branch);')
    tests = tests.replace('b.StartEncounter("C4-04");', 'b.StartEncounter("C4-04", "C4-A");')
    (run / 'CourtTests.cs').write_text(tests, encoding='utf-8')
    view = (scripts / 'Adventure/CombatSliceView.cs').read_text(encoding='utf-8-sig')
    step = view.index('private const int PixelsPerUnit')
    pos = view.index('public static Vector3 Position(')
    (run / 'Position.cs').write_text(
        'using UnityEngine; using DnfPixel.Combat; namespace DnfPixel.Adventure { class CombatSliceView {\n' +
        view[step:view.index(';', step) + 1] + '\n' + view[pos:view.index(';', pos) + 1] + '\n} }', encoding='utf-8')


if __name__ == '__main__':
    SELF.mkdir(parents=True, exist_ok=True)
    if SELF.resolve(strict=True) != SELF:
        raise ValueError('linked work directory')
    run = Path(tempfile.mkdtemp(prefix='run-', dir=SELF))
    print(run, flush=True)
    env = dict(os.environ, TMP=str(run), TEMP=str(run), DOTNET_PROCESSOR_COUNT='2', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    scripts = prepare(run)
    compile_game(run, scripts, env)
    fixtures(run, scripts)
    subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'verify.ps1', run], cwd=run, env=env, check=True)
