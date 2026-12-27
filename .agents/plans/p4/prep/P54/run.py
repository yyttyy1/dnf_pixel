"""Rebuild P54 in a private directory. No Unity, package restore, profiles or network."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p54'
J26 = TMP / 'p4-j26'
J29 = HERE.parents[1] / 'next/J29'


def stage(folder):
    hashes = {}

    def take(path, expected=None, name=None):
        name = name or path.name
        data = path.read_bytes()
        digest = sha256(data).hexdigest()
        if expected and digest != expected:
            raise ValueError(f'Input drift: {path}')
        hashes[name] = digest
        dest = folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return data

    manifest = take(J26 / 'candidate.sha256', 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e')
    for line in manifest.decode().splitlines():
        pin, name = line.split('  ', 1)
        if name.endswith('.cs') and name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')):
            take(J26 / 'Project' / name, pin, name)
    receipt = take(J29 / 'evidence/runtime.sha256', 'cd2d38200d6cd4b741d57aced6753ff6ec65d744ab287d23260d1b57a66cbcf8')
    for line in receipt.decode().splitlines():
        pin, name = line.split('  ', 1)
        if name.startswith('P15/'):
            src = J29 / 'Runtime/ExpeditionSettlement.cs' if name.endswith('ExpeditionSettlement.cs') else HERE.parent / name
            take(src, pin, name)
    take(J29 / 'evidence/balances.csv', '0455f378bef3563c5995c3e77b41bfbb33eb4fce6dd5540e9312538be31acb87')
    take(HERE.parent / 'P29/report.json', 'ba43e259304e24ae6ac46ed4a99c0d214c6c4d4e80118fc68591a0fdc9703da7')
    take(HERE.parent / 'P29/conflicts.csv', '7a931c69672a915e7065efe96d7537d6e99d3ff53b04494b00a4166829624fab')
    for name, pin in [('SideKeepsakes.cs', '3f51e6d2bd863499b15ecadafc3c6ed31aa7cac359a60097e63422cd0117f743'),
                      ('SideRequest.cs', 'd02d8785cf1be5b4cb3e031fb6e80e9f94b14682740976446897ddfd1966c545')]:
        take(HERE.parent / 'P57/Runtime' / name, pin, 'P57/Runtime/' + name)
    for src in [HERE / 'run.py', HERE / 'Check.cs', *sorted((HERE / 'Runtime').glob('*.cs'))]:
        take(src, name=src.relative_to(HERE).as_posix())
    return ''.join(f'{hashes[k]}  {k}\n' for k in sorted(hashes)).encode()


def check(folder):
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    csc = max((sdk / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    args = ['/nologo', '/nostdlib+', '/langversion:9', '/nowarn:0649,0414', '/target:exe', '/out:P54.dll']
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    args += [f'"{p}"' for p in sorted(folder.rglob('*.cs'))]
    (folder / 'build.rsp').write_text('\n'.join(args), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (folder / 'P54.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    env = dict(os.environ, TMP=str(folder), TEMP=str(folder), APPDATA=str(folder), LOCALAPPDATA=str(folder),
               DOTNET_CLI_HOME=str(folder), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    for cmd in [[csc, '/noconfig', '@build.rsp'], ['P54.dll']]:
        subprocess.run(['dotnet', *cmd], cwd=folder, env=env, check=True, timeout=55)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh P54 evidence after review')
    args = parser.parse_args()
    if WORK.resolve() != WORK:
        raise ValueError('Private scratch directory required')
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(run, flush=True)
    inputs = stage(run)
    check(run)
    for name, data in [('inputs.sha256', inputs), ('trace.tsv', (run / 'trace.tsv').read_bytes())]:
        if args.write:
            (HERE / name).write_bytes(data)
        if (HERE / name).read_bytes() != data:
            raise ValueError('Evidence drift: ' + name)
        print(name, sha256(data).hexdigest())
