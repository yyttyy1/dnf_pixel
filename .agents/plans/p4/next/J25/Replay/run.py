"""J25/J26 offline replay. The J23 source and preview are diagnostics, never archived."""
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
OUT = TMP / 'p4-j25-replay'
BASE = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
DIRS = 'Assets Config Packages ProjectSettings Tools'.split()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(root, paths):
    rel = sorted(f.relative_to(root).as_posix() for f in paths)
    return ''.join(f'{digest((root / k).read_bytes())}  {k}\n' for k in rel).encode()


def expand(compact):
    header, *rows = compact.decode().splitlines()
    rebuilt = [header.replace('start,end', 'tick')]
    for row in rows:
        fields = row.split(',')
        for tick in range(int(fields[3]), int(fields[4])+1):
            rebuilt.append(','.join(fields[:3]+[str(tick)]+fields[5:]))
    return ('\r\n'.join(rebuilt)+'\r\n').encode()


def verify(root, index, pin):
    data = index.read_bytes()
    if digest(data) != pin:
        raise ValueError('unexpected candidate digest')
    files = [p for d in DIRS for p in (root / d).rglob('*') if p.is_file()]
    actual = manifest(root, files)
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
    args.add_argument('--stage', choices=['j23','preview','assembled','j25','j26'], default='j25')
    args.add_argument('--pin', required=True, help='frozen candidate.sha256 digest')
    args.add_argument('--j25-input', action='store_true', help='J26: require the exact archived J25 battle input')
    opts = args.parse_args()
    if opts.j25_input and opts.stage!='j26':
        args.error('--j25-input is only for J26')
    preview = opts.stage == 'preview'
    draft = opts.stage in ['preview', 'assembled']
    root = TMP / ('p4-j25' if draft else 'p4-'+opts.stage) / ('Preview' if preview else 'Project')
    index = root.parent / (opts.stage+'.sha256' if draft else 'candidate.sha256')
    if opts.stage == 'j23' and opts.pin != BASE:
        raise ValueError('unexpected baseline')
    OUT.mkdir(exist_ok=True)
    if OUT.resolve() != OUT:
        raise ValueError('unexpected workspace')
    folder = Path(tempfile.mkdtemp(prefix='run-', dir=OUT))
    print(folder, flush=True)
    before = verify(root,index,opts.pin)
    (folder / 'stage').write_text(opts.stage)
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
    tests = [folder / name for name in ['Replay.cs','Pilot.cs']]
    for p in tests:
        shutil.copyfile(HERE / p.name, p)
    compiled = copied + tests
    hashes = manifest(folder, compiled + [folder / 'Campaign.json'])
    (folder / 'inputs.sha256').write_bytes(hashes)
    for f in copied:
        if f'{digest(f.read_bytes())}  {f.relative_to(folder).as_posix()}\n'.encode() not in before:
            raise ValueError('copy differs: ' + str(f))
    if f'{digest((folder / "Campaign.json").read_bytes())}  Assets/Data/Campaign.json\n'.encode() not in before:
        raise ValueError('table differs')
    flags = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:Replay.dll']
    if opts.stage not in ('j23','preview'):
        flags += ['/define:FULL']
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    flags += [f'"{p}"' for p in compiled]
    (folder / 'replay.rsp').write_text('\n'.join(flags), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (folder / 'Replay.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    run(folder, 'build', [csc, '/noconfig', '@replay.rsp'], folder)
    for step in ['record', 'play']:
        if step=='play' and opts.j25_input:
            original=expand((HERE/'evidence/frames.rle.csv').read_bytes())
            if f'{digest(original)}  frames.csv' not in (HERE/'evidence/outputs.sha256').read_text().splitlines():
                raise ValueError('invalid J25 key archive')
            if original!=(folder/'record/frames.csv').read_bytes():
                raise ValueError('J26 generated a new input sequence. Compare record/frames.csv to J25 before accepting.')
        sub = folder / step
        sub.mkdir()
        run(folder, step, [folder / 'Replay.dll', step, opts.stage], sub)
    reports = sorted((folder / 'record').glob('*.csv'))
    for f in reports:
        if f.read_bytes() != (folder / 'play' / f.name).read_bytes():
            raise ValueError('replay differs: ' + f.name)
    (folder / 'after.sha256').write_bytes(verify(root,index,opts.pin))
    proof = manifest(folder / 'record', reports)
    (folder / 'outputs.sha256').write_bytes(proof)
    print('PASS', opts.pin, len(copied), digest(hashes), digest(proof))


if __name__ == '__main__':
    main()
