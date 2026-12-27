"""Stage only the pinned J30 inputs and run P103's isolated C# 9 fixture offline."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p103'
J30 = TMP / 'p4-j30'
PINS = {
    'P29/conflicts.csv': '7a931c69672a915e7065efe96d7537d6e99d3ff53b04494b00a4166829624fab',
    'P54/Runtime/Budget.cs': '8a2217077eb3fdc58ec9ae815fc9402d5ff0f84da6d6aa04b6de9cb0bac297e0',
    'P54/Runtime/Conversion.cs': 'e6773448dc570f61bd54dc11a4aded99526950d633c0ec67ece09fd14f8f055c',
}


def stage(out, project):
    hashes = {}

    def take(src, name, expected=None):
        data = src.read_bytes()
        digest = sha256(data).hexdigest()
        if expected and digest != expected:
            raise ValueError('Input drift: ' + name)
        hashes[name] = digest
        dest = out / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(data)
        return data.decode('utf-8-sig')

    manifest = take(J30 / 'candidate.sha256', 'J30/candidate.sha256',
                    'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c')
    pins = {line[66:]: line[:64] for line in manifest.splitlines()}
    for path in ('Assets/Campaign/Runtime/Progression/SaveJson.cs',
                 'Assets/Campaign/Runtime/Progression/DeterministicRng.cs', 'Config/Campaign/Items.csv'):
        take(project / path, 'J30/' + path, pins[path])
    for name, digest in PINS.items():
        take(HERE.parent / name, name, digest)
    for name in ('P102/Runtime/StoneState.cs', 'P102/Runtime/StoneStore.cs',
                 'P102/Runtime/StoneCodec.cs', 'P103/Runtime/StoneExchange.cs'):
        take(HERE.parent / name, name)
    for name in ('Check.cs', 'run.py'):
        take(HERE / name, 'P103/' + name)
    return ''.join(f'{hashes[k]}  {k}\n' for k in sorted(hashes)).encode()


def exclusions(out):
    def values(path, *fields):
        with (out / path).open(encoding='utf-8-sig', newline='') as f:
            return {row[key] for row in csv.DictReader(f) for key in fields if row[key]}

    blocked = values('J30/Config/Campaign/Items.csv', 'id', 'name')
    if not {'iron_ore', 'ash_wood', 'gate_shard'} <= blocked:
        raise ValueError('Legacy materials missing')
    blocked |= values('P29/conflicts.csv', '装备或印片', '效果ID', '操作')
    blocked |= {'echo', 'echo_shard', 'echo_fragment', 'echo_chip', '回响片', '旧炉抵扣',
                'ore', 'wood', 'shard', 'stone:share', 'stone:convert', '护石砂', 'mock_a'}
    (out / 'blocked.txt').write_bytes(('\n'.join(sorted(blocked)) + '\n').encode())


def check(out):
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    csc = max((sdk / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    options = ['/nologo', '/nostdlib+', '/langversion:9', '/warnaserror+', '/out:P103.dll']
    options += [f'/r:"{file}"' for file in sorted(refs.glob('*.dll'))]
    options += [f'"{file}"' for file in sorted(out.rglob('*.cs'))]
    (out / 'build.rsp').write_text('\n'.join(options), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (out / 'P103.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    env = dict(os.environ, TMP=str(out), TEMP=str(out), APPDATA=str(out), LOCALAPPDATA=str(out),
               DOTNET_CLI_HOME=str(out), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    for args in ([csc, '/noconfig', '@build.rsp'], ['P103.dll']):
        subprocess.run([sdk / 'dotnet.exe', *args], cwd=out, env=env, check=True, timeout=180)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=J30 / 'Project', help='read-only J30-compatible source copy')
    parser.add_argument('--write', action='store_true', help='record reviewed evidence in P103')
    args = parser.parse_args()
    if WORK.resolve() != WORK:
        raise ValueError('Private scratch directory required')
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(run, flush=True)
    inputs = stage(run, args.project.resolve())
    if not args.write and (HERE / 'inputs.sha256').read_bytes() != inputs:
        raise ValueError('Source drift. Review before compiling.')
    exclusions(run)
    check(run)
    for name, data in [('inputs.sha256', inputs), ('trace.tsv', (run / 'trace.tsv').read_bytes())]:
        if args.write:
            (HERE / name).write_bytes(data)
        if (HERE / name).read_bytes() != data:
            raise ValueError('Evidence drift: ' + name)
        print(name, sha256(data).hexdigest())
