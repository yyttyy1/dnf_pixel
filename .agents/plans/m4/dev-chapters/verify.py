"""Build the four-chapter dev sandbox in a private journey copy and run real battle checks."""
from argparse import ArgumentParser
from pathlib import Path
import os
import runpy
import shutil
import subprocess
import tempfile

from assemble import HERE, M4, SOURCE, install

ROOT = M4.parents[2]


def compile_player(tree, data, dev):
    variant = 'development' if dev else 'nondevelopment'
    managed = data / f'PlaybackEngines/windowsstandalonesupport/Variations/win64_player_{variant}_mono/Data/Managed'
    refs = [data / 'NetStandard/ref/2.1.0/netstandard.dll']
    refs.extend((data / 'NetStandard/compat/2.1.0/shims').rglob('*.dll'))
    refs.extend(managed.glob('UnityEngine*.dll'))
    ui = ROOT / 'Builds/DuskTown/DnfPixelM3_Data/Managed/UnityEngine.UI.dll'
    refs.append(ui if ui.is_file() else ROOT / 'Library/ScriptAssemblies/UnityEngine.UI.dll')
    target = tree / f'{variant}.dll'
    args = ['/nologo', '/langversion:9', '/nostdlib+', '/optimize+', '/target:library', '/out:' + target.name,
            '/define:UNITY_STANDALONE_WIN' + (';DEVELOPMENT_BUILD' if dev else '')]
    args += [f'/r:"{ref}"' for ref in refs]
    args += [f'"{src}"' for src in sorted((tree / SOURCE).rglob('*.cs'))]
    rsp = tree / 'compile.rsp'
    rsp.write_text('\n'.join(args), encoding='utf-8-sig')
    compiler = [data / 'NetCoreRuntime/dotnet.exe', data / 'DotNetSdkRoslyn/csc.dll', '/noconfig', '@compile.rsp']
    subprocess.run(compiler, cwd=tree, check=True)
    dll = target.read_bytes()
    markers = [b'DevSandbox', b'DrawDevPanel', b'DevLedger', b'JumpDevChapter', b'TickDevPractice',
               b'PreviewChapter', b'StartDevPractice', '节点练习完成'.encode('utf-16le'),
               'm4-sandbox'.encode('utf-16le'), '-m3-smoke'.encode('utf-16le'), '-capture-m3'.encode('utf-16le')]
    if any((marker in dll) != dev for marker in markers):
        raise RuntimeError([marker for marker in markers if (marker in dll) != dev])
    probe = tree / 'Probe.cs'
    probe.write_text('class Probe { bool Check(DnfPixel.Progression.AdventureSession s) => s.DevPracticing; }')
    test = subprocess.run([*compiler, 'Probe.cs'], cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if (dev and test.returncode) or (not dev and (not test.returncode or b'CS1061' not in test.stdout)):
        raise RuntimeError(test.stdout)
    print(f'PASS {variant}: {len(dll)} bytes; markers {sum(m in dll for m in markers)}/{len(markers)}; '
          f'practice probe {"allowed" if dev else "rejected CS1061"}', flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('D:/Unity/2022.3.62f3/Editor/Data'))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as tmp:
        tree = Path(tmp).resolve()
        stamp = runpy.run_path(str(M4 / 'journey/verify.py'))['assemble'](tree)
        print('JOURNEY', stamp, flush=True)
        install(tree)
        subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'Run.ps1'], cwd=tree,
                       env=dict(os.environ, TEMP=tmp, TMP=tmp, TMPDIR=tmp), check=True)
        for src in (ROOT / SOURCE).rglob('*.cs'):
            target = tree / src.relative_to(ROOT)
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(src, target)
        for dev in [True, False]:
            compile_player(tree, args.data.resolve(), dev)


if __name__ == '__main__':
    main()
