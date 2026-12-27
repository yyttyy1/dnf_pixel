"""Run Echo on a verified, disposable J23 copy. --joined reads an already patched candidate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[4] / 'tmp'
BASE = TMP / 'p4-j23/Project'
PIN = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
OUT = TMP / 'p4-j25-echo'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest(root, files):
    paths = sorted(p.relative_to(root).as_posix() for p in files)
    return ''.join(f'{sha((root/f).read_bytes())}  {f}\n' for f in paths).encode()


def snapshot(root):
    files = [p for d in 'Assets Config Packages ProjectSettings Tools'.split()
             for p in (root/d).rglob('*') if p.is_file()]
    return manifest(root, files)


def run(where, label, cmd):
    env = dict(os.environ, TMP=str(where), TEMP=str(where), DOTNET_CLI_HOME=str(where),
               DOTNET_NOLOGO='1', GIT_CEILING_DIRECTORIES=str(where.parent))
    proc = subprocess.run(cmd, cwd=where, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (where / (label + '.log')).write_bytes(proc.stdout)
    print(proc.stdout.decode('utf8', errors='replace'), flush=True)
    proc.check_returncode()


def compile_check(root, before, folder, patch=False, skills=False):
    folder.mkdir()
    sources = []
    for base in ('Assets/Campaign/Runtime', 'Assets/Scripts/Characters'):
        sources.extend(f for f in (root/base).rglob('*.cs') if f.name != 'UnityKeyboardAdapter.cs')
    for f in [*sources, root/'Assets/Data/Campaign.json']:
        rel = f.relative_to(root)
        raw = f.read_bytes()
        if f'{sha(raw)}  {rel.as_posix()}\n'.encode() not in before:
            raise ValueError(f'changed source: {rel}')
        (folder/rel).parent.mkdir(parents=True, exist_ok=True)
        (folder/rel).write_bytes(raw)
    if patch:
        run(folder, 'apply', ['git', 'apply', '--whitespace=error', HERE/'Echo.patch'])
        files = [folder/line.split('  ')[1] for line in (HERE/'changes.sha256').read_text().splitlines()]
        if manifest(folder, files) != (HERE/'changes.sha256').read_bytes():
            raise ValueError('applied files differ')
    if skills:
        extra = HERE.parent/'Skills/Skills.patch'
        if sha(extra.read_bytes()) != '63c8918be6c6330d90f75da69dd581bd0a7216e71aed58f7878128ae7609385b':
            raise ValueError('preview skill package changed')
        run(folder, 'skills', ['git', 'apply', extra])
    for f in ['EchoCheck.cs', 'EchoPilot.cs']:
        shutil.copyfile(HERE/f, folder/f)
    compiled = sorted(folder.rglob('*.cs'))
    (folder/'inputs.sha256').write_bytes(manifest(folder, [*compiled, folder/'Assets/Data/Campaign.json']))
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    flags = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:EchoCheck.dll']
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    flags += [f'"{p}"' for p in compiled]
    (folder/'compile.rsp').write_text('\n'.join(flags), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm':'net8.0', 'framework':{'name':'Microsoft.NETCore.App', 'version':'8.0.0'}}}
    (folder/'EchoCheck.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    run(folder, 'compile', ['dotnet', csc, '/noconfig', '@compile.rsp'])


def play(folder, step, mode):
    sub = folder/step
    sub.mkdir()
    run(sub, 'run', ['dotnet', folder/'EchoCheck.dll', step, mode])
    return manifest(sub, sub.glob('*.csv'))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode_arg = ap.add_mutually_exclusive_group()
    mode_arg.add_argument('--joined', type=Path)
    mode_arg.add_argument('--preview', type=Path)
    ap.add_argument('--pin', help='SHA-256 of the joined five-directory manifest')
    ap.add_argument('--skills', action='store_true', help='stack J25 Skills on the Preview before replaying')
    args = ap.parse_args()
    if args.skills and not args.preview:
        ap.error('--skills requires --preview')
    root = (args.joined or args.preview or BASE).resolve(strict=True)
    if not root.is_relative_to(TMP) or root.name not in ('Project', 'Preview') or OUT.resolve() != OUT:
        raise ValueError('isolated Project required')
    OUT.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix='run-', dir=OUT))
    print(dest, flush=True)
    before = snapshot(root)
    if sha(before) != (args.pin if args.joined or args.preview else PIN):
        raise ValueError('unexpected input: ' + sha(before))
    (dest/'source.sha256').write_bytes(before)
    project = dest/'Project'
    compile_check(root, before, project, patch=not args.joined, skills=args.skills)
    mode = 'joined' if args.joined or args.skills else 'echo'
    outputs = play(project, 'record', mode)
    if play(project, 'play', mode) != outputs:
        raise ValueError('input replay diverged')
    if not args.joined:
        old = dest/'SwordBaseline'
        compile_check(root, before, old)
        baseline = play(old, 'record', 'sword')
        if baseline != manifest(project/'record', (project/'record').glob('swordsman-*.csv')):
            raise ValueError('sword differs from J23')
        (dest/'sword.sha256').write_bytes(baseline)
    after = snapshot(root)
    if after != before:
        raise ValueError('input changed')
    (dest/'after.sha256').write_bytes(after)
    (dest/'outputs.sha256').write_bytes(outputs)
    print('PASS', mode, sha(before), sha(outputs))


if __name__ == '__main__':
    main()
