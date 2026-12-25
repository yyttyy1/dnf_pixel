"""Offline M4 release and GM isolation checks. No Editor, Player or real profile is opened."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from itertools import product
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WORK = ROOT / '.agents/tmp/m4-gm-release-check'
BASE = WORK.parent / 'm4-play-world-join'
MANIFEST = '9ffcec62c63d4760c8cbe1f2bcd139260a51f03655670e16ed7cfb7c0fc4ed9f'
OLD_DLL = BASE / 'Player/Campaign_Data/Managed/Assembly-CSharp.dll'
OLD_HASH = '71a5e1bae398142e75a6eb54841c0841da61b9561fbd765881f622fde2e2e2a8'
SCRIPTS = Path('Assets/Scripts')
CONFIG = Path('Assets/Data/CombatConfig.json')
DEFINES = ('DEVELOPMENT_BUILD', 'UNITY_EDITOR', 'DEBUG')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(str(reason))


def report(*parts):
    print(*parts, flush=True)
    with (work / 'results.log').open('a', encoding='utf-8') as stream:
        print(*parts, file=stream)


def checked(path, folder):
    require(path.resolve() == path and path.is_relative_to(folder), path)
    if path.is_file():
        require(path.stat().st_nlink == 1, path)
    return path


def snapshot(project):
    manifest = checked(BASE / 'inputs.json', BASE)
    require(digest(manifest) == MANIFEST and digest(checked(OLD_DLL, BASE)) == OLD_HASH, 'M4 baseline drift')
    files = json.loads(manifest.read_bytes())['files']
    for name, sha in files.items():
        if name != CONFIG.as_posix() and not name.endswith('.cs'):
            continue
        source = checked(BASE / 'Project' / name, BASE / 'Project')
        require(digest(source) == sha, name)
        copy = checked(project / name, project)
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, copy)
    require((project / CONFIG).is_file(), 'No combat config')


def run(*command):
    result = subprocess.run(command, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding='utf-8', errors='replace', timeout=75)
    if result.returncode:
        raise RuntimeError(result.stdout)
    return result.stdout.strip()


def compile_dll(project, name, symbols, extra=None):
    out = work / name
    out.mkdir()
    if 'UNITY_EDITOR' in symbols:
        managed = data / 'Managed/UnityEngine'
    else:
        variant = 'development' if 'DEVELOPMENT_BUILD' in symbols else 'nondevelopment'
        managed = data / f'PlaybackEngines/windowsstandalonesupport/Variations/win64_player_{variant}_mono/Data/Managed'
    refs = [data / 'NetStandard/ref/2.1.0/netstandard.dll', *sorted(managed.glob('UnityEngine*.dll'))]
    require((managed / 'UnityEngine.CoreModule.dll').is_file(), managed)
    flags = ['/nologo', '/nostdlib+', '/target:library', '/langversion:9', '/optimize+', '/deterministic+',
             '/utf8output', '/nowarn:0649', '/out:"' + str(out / 'Campaign.dll') + '"',
             '/define:' + ';'.join(('UNITY_STANDALONE_WIN', *symbols))]
    flags += [f'/r:"{p}"' for p in refs]
    flags += [f'"{checked(p, project)}"' for p in sorted((project / SCRIPTS).rglob('*.cs'))]
    if extra:
        flags.append(f'"{extra}"')
    rsp = out / 'compile.rsp'
    rsp.write_text('\n'.join(flags), encoding='utf-8-sig')
    log = run(data / 'NetCoreRuntime/dotnet.exe', data / 'DotNetSdkRoslyn/csc.dll', '/noconfig', '@' + str(rsp))
    (out / 'compile.log').write_text(log, encoding='utf-8')
    return out / 'Campaign.dll'


def inspect(*flags):
    report(run('pwsh', '-NoProfile', '-NonInteractive', '-File', HERE / 'inspect.ps1',
               '-Data', data, '-Work', work, '-Old', OLD_DLL, *flags))


def compare(original, candidate):
    if original.read_bytes() != candidate.read_bytes():
        raise ValueError('runtime assembly differs from pre-GM build: ' + str(candidate))


def faults(base, release):
    # Deliberately anonymous, unused non-GM method: name-based searches should miss it.
    fake = work / 'bad.cs'
    fake.write_text('#if DEBUG || UNITY_EDITOR\nclass Misc { static int Open() => 5; }\n#endif\n')
    for tag, symbols in [('debug', ['DEBUG']), ('editor', ['UNITY_EDITOR', 'DEVELOPMENT_BUILD'])]:
        faulty = compile_dll(base, 'bad-' + tag, symbols, fake)
        normal = compile_dll(base, 'clean-' + tag, symbols)
        try:
            compare(normal, faulty)
        except ValueError:
            report('PASS rejected hidden member in', tag)
        else:
            raise ValueError('Missed injected member: ' + tag)
    compare(release, compile_dll(base, 'clean-release', (), fake))
    probe = compile_dll(base, 'io-fault', ('DEVELOPMENT_BUILD',), HERE / 'Fault.cs')
    inspect('-Fault', probe)


def main():
    global work, data, env
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('D:/Unity/2022.3.62f3/Editor/Data'))
    parser.add_argument('--self-test', action='store_true', help='baseline and negative controls only')
    parser.add_argument('--project', type=Path, help='read existing private M4 Project instead of installing')
    parser.add_argument('--player', type=Path, help='also inspect a prebuilt development Assembly-CSharp.dll')
    args = parser.parse_args()
    require(not args.self_test or not (args.project or args.player), 'self-test cannot certify a candidate')
    data = args.data.resolve()
    checked(WORK, ROOT).mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='run-', dir=WORK)).resolve()
    report('Run:', work)
    env = dict(os.environ, TEMP=str(work), TMP=str(work), TMPDIR=str(work), PYTHONDONTWRITEBYTECODE='1',
               DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_PROCESSOR_COUNT='3')
    base = work / 'Baseline'
    snapshot(base)
    release = compile_dll(base, 'base-release', ())
    inspect('-Release', release)
    if args.self_test:
        faults(base, release)
        return
    project = work / 'Project'
    if args.project:
        project = checked(args.project.absolute(), WORK.parent)
        require(project.name == 'Project' and project.is_dir(), project)
    else:
        shutil.copytree(base, project)
        report(run(sys.executable, '-B', '-X', 'utf8', HERE.parent / 'gm-campaign/install.py', '--project', project))
    require(digest(checked(project / CONFIG, project)) == digest(base / CONFIG), 'Different config')
    for src in (project / 'Assets').rglob('*.cs'):
        require(src.is_relative_to(project / SCRIPTS) or src.is_relative_to(project / 'Assets/Editor'), src)
    sources = {p.relative_to(project).as_posix():digest(checked(p, project)) for p in sorted((project / SCRIPTS).rglob('*.cs'))}
    (work / 'sources.json').write_text(json.dumps(sources, indent=2), encoding='utf-8')
    report('Runtime C# sources:', len(sources), digest(work / 'sources.json'))
    for bits in product([False, True], repeat=3):
        symbols = tuple(s for s, enabled in zip(DEFINES, bits) if enabled)
        tag = ''.join('1' if bit else '0' for bit in bits)
        candidate = compile_dll(project, 'gm-' + tag, symbols)
        if bits[0] and not bits[1]:
            inspect('-Dev', candidate)
            evidence = 'GM connected'
        else:
            original = compile_dll(base, 'base-' + tag, symbols) if symbols else release
            compare(original, candidate)
            evidence = 'byte-identical to no-GM assembly'
        report('PASS', tag, '+'.join(symbols) or 'release', evidence, digest(candidate))
    if args.player:
        player = checked(args.player.absolute(), WORK.parent)
        require(player.name == 'Assembly-CSharp.dll', player)
        inspect('-Dev', player)
        report('Inspected prebuilt development DLL', digest(player))
    probe = compile_dll(project, 'memory', ('DEVELOPMENT_BUILD',), HERE / 'MemoryProbe.cs')
    inspect('-Probe', probe, '-Config', project / CONFIG)
    require(sources == {p.relative_to(project).as_posix():digest(checked(p, project))
                        for p in sorted((project / SCRIPTS).rglob('*.cs'))}, 'Source changed during verification')
    report('PASS offline matrix and guarded rule replay; no Player launch')


if __name__ == '__main__':
    main()
