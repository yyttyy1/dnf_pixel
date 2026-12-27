"""Private C# 9 replay of J26 + J30, P54, P57. No restore, editor or player."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[3]
TMP = AGENTS / 'tmp'
WORK = TMP / 'p4-prep-p101'
PREP = HERE.parent
NEXT = PREP.parent / 'next'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stage(out):
    inputs = {}

    def copy(src, dest, expected=None):
        data = src.read_bytes()
        if expected and sha(data) != expected:
            raise ValueError(f'Input changed: {src}')
        inputs[src.relative_to(AGENTS).as_posix()] = sha(data)
        path = out / dest
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
        return data

    def manifest(src, name, digest):
        data = copy(src, name, digest).decode('utf8')
        return {path: pin for pin, path in (s.split('  ', 1) for s in data.splitlines())}

    j26, j30 = TMP / 'p4-j26', TMP / 'p4-j30'
    base = manifest(j26 / 'candidate.sha256', 'base.sha256',
                    'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e')
    merged = manifest(j30 / 'candidate.sha256', 'merged.sha256',
                      'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c')
    if len(base) != 2165 or len(merged) != 2235 or base.keys() - merged.keys():
        raise ValueError('Candidate lineage')
    for name, pin in merged.items():
        if name == 'Assets/Data/Campaign.json' or (name.endswith('.cs') and
                name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            # Only use merged files for the J30 delta. The base provides all unchanged code.
            parent = j26 if base.get(name) == pin else j30
            copy(parent / 'Project' / name, name, pin)
    pilots = manifest(NEXT / 'J30/evidence/inputs.sha256', 'drivers.sha256',
                      '54b4dd7bd3fe310d52a01d475b59059ee4b38dd84f9a0f824a35a53b271aa1d3')
    for rel in ['next/J25/Echo/EchoPilot.cs', 'prep/P13/Checks/RaidPilot.cs',
                'prep/P16/Checks/RaidProfiles.cs', 'prep/P15/Verify/ExpeditionFixture.cs']:
        name = 'plans/p4/' + rel
        copy(AGENTS / name, rel, pilots[name])
    p54 = manifest(PREP / 'P54/inputs.sha256', 'p54.sha256',
                   '3bdf3220ccc06e2413bb883f2a46d3bdcb898f8da6661f38b0d4c6acdcc80a56')
    for name in ['Runtime/Budget.cs', 'Runtime/Conversion.cs', 'P57/Runtime/SideRequest.cs',
                 'P57/Runtime/SideKeepsakes.cs']:
        path = name if name.startswith('P57') else 'P54/' + name
        copy(PREP / path, path, p54[name])
    for path in [HERE / 'run.py', *sorted(HERE.rglob('*.cs'))]:
        copy(path, path.relative_to(HERE))
    return ''.join(f'{inputs[k]}  {k}\n' for k in sorted(inputs)).encode()


def build(out):
    dotnet = Path(os.environ['ProgramFiles']) / 'dotnet'
    csc = max((dotnet / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((dotnet / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    unity = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    args = ['/nologo', '/nostdlib+', '/langversion:9', '/nowarn:0649,0414', '/target:exe', '/out:P101.dll']
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(unity.glob('*.dll'))]
    args += [f'"{p}"' for p in sorted(out.rglob('*.cs'))]
    (out / 'build.rsp').write_text('\n'.join(args), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (out / 'P101.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    env = dict(os.environ, TMP=str(out), TEMP=str(out), APPDATA=str(out), LOCALAPPDATA=str(out),
               DOTNET_CLI_HOME=str(out), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    for cmd in [[csc, '/noconfig', '@build.rsp'], ['P101.dll', '--synthetic']]:
        subprocess.run(['dotnet', *cmd], cwd=out, env=env, check=True, timeout=240)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh the reviewed local fingerprints and vectors')
    args = parser.parse_args()
    if WORK.resolve() != WORK:
        raise ValueError('Private directory required')
    WORK.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(out, flush=True)
    inputs = stage(out)
    if not args.write and inputs != (HERE / 'inputs.sha256').read_bytes():
        raise ValueError('Unexpected inputs')
    build(out)
    for name, data in [('inputs.sha256', inputs), ('vectors.tsv', (out / 'vectors.tsv').read_bytes())]:
        if args.write:
            (HERE / name).write_bytes(data)
        if (HERE / name).read_bytes() != data:
            raise ValueError('Evidence changed: ' + name)
        print(name, len(data.splitlines()), sha(data))
