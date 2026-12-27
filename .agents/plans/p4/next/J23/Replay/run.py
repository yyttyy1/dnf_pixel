"""J23 offline inputs: validate the five directories, copy only the tested sources, run in a new local sandbox."""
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
OUT = TMP / 'p4-j23-replay'
PROJECT = TMP / 'p4-j23/Project'
DIRS = 'Assets Config Packages ProjectSettings Tools'.split()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(root, paths):
    rel = sorted(f.relative_to(root).as_posix() for f in paths)
    return ''.join(f'{digest((root / k).read_bytes())}  {k}\n' for k in rel).encode()


def verify(pin):
    data = (PROJECT.parent / 'candidate.sha256').read_bytes()
    if digest(data) != pin:
        raise ValueError('unexpected candidate digest')
    files = [p for d in DIRS for p in (PROJECT / d).rglob('*') if p.is_file()]
    actual = manifest(PROJECT, files)
    if data != actual:
        raise ValueError('candidate changed: ' + digest(actual))
    return actual


def run(folder, tag, command, cwd):
    env = dict(os.environ, TEMP=str(folder), TMP=str(folder), DOTNET_CLI_HOME=str(folder), DOTNET_NOLOGO='1')
    call = subprocess.run(['dotnet', *command], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (folder / (tag + '.log')).write_bytes(call.stdout)
    print(call.stdout.decode('utf8', errors='replace'), flush=True)
    call.check_returncode()


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--pin', required=True, help='frozen J23 candidate.sha256 digest')
    opts = args.parse_args()
    root = PROJECT
    OUT.mkdir(exist_ok=True)
    if OUT.resolve() != OUT:
        raise ValueError('unexpected workspace')
    folder = Path(tempfile.mkdtemp(prefix='run-', dir=OUT))
    print(folder, flush=True)
    before = verify(opts.pin)
    (folder / 'source.sha256').write_bytes(before)
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    csc = max((sdk / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    copied = []
    for base in ('Assets/Campaign/Runtime', 'Assets/Scripts/Characters'):
        for f in sorted((root / base).rglob('*.cs')):
            if f.name == 'UnityKeyboardAdapter.cs':
                continue
            dest = folder / f.relative_to(root)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)
            copied.append(dest)
    shutil.copyfile(root / 'Assets/Data/Campaign.json', folder / 'Campaign.json')
    shutil.copyfile(HERE / 'Replay.cs', folder / 'Replay.cs')
    compiled = copied + [folder / 'Replay.cs']
    hashes = manifest(folder, compiled + [folder / 'Campaign.json'])
    (folder / 'inputs.sha256').write_bytes(hashes)
    for f in copied:
        if f'{digest(f.read_bytes())}  {f.relative_to(folder).as_posix()}\n'.encode() not in before:
            raise ValueError('copy differs: ' + str(f))
    if f'{digest((folder / "Campaign.json").read_bytes())}  Assets/Data/Campaign.json\n'.encode() not in before:
        raise ValueError('table differs')
    flags = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:Replay.dll']
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    flags += [f'"{p}"' for p in compiled]
    (folder / 'replay.rsp').write_text('\n'.join(flags), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (folder / 'Replay.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    run(folder, 'build', [csc, '/noconfig', '@replay.rsp'], folder)
    for step in ['record', 'play']:
        sub = folder / step
        sub.mkdir()
        run(folder, step, [folder / 'Replay.dll', step], sub)
    reports = sorted((folder / 'record').glob('*.csv'))
    for f in reports:
        if f.read_bytes() != (folder / 'play' / f.name).read_bytes():
            raise ValueError('replay differs: ' + f.name)
    (folder / 'after.sha256').write_bytes(verify(opts.pin))
    proof = manifest(folder / 'record', reports)
    (folder / 'outputs.sha256').write_bytes(proof)
    print('PASS', opts.pin, len(copied), digest(hashes), digest(proof))


if __name__ == '__main__':
    main()
