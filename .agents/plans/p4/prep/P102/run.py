"""Compile the isolated C# 9 store and replay P89 fixtures. No Unity or in-place installs."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p102'
J30 = TMP / 'p4-j30'
MANIFEST = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
PINS = {
    'P89/fixtures.zip': 'a1be996b296b7f3e8f842b5f64e984de6d797d6edb5fdc3fc187cf91ca88d9d7',
    'P54/Runtime/Conversion.cs': 'e6773448dc570f61bd54dc11a4aded99526950d633c0ec67ece09fd14f8f055c',
    'P71/Runtime/StoneDesk.cs': 'd1da82e0dba5cc2d6b33410adeb35d2f3b29c2548d568e3150a6fb8eca9ea569',
}


def stage(out, project):
    hashes = {}

    def take(path, name, expected=None, copy=True):
        data = path.read_bytes()
        digest = sha256(data).hexdigest()
        if expected and expected != digest:
            raise ValueError('Source drift: ' + name)
        hashes[name] = digest
        if copy:
            target = out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        return data

    manifest = take(J30 / 'candidate.sha256', 'J30/candidate.sha256', MANIFEST)
    pins = {line[66:]: line[:64] for line in manifest.decode('utf-8-sig').splitlines()}
    for file in ('Progression/SaveJson.cs', 'Progression/ProfileCodec.cs', 'Features/roster/CharacterRoster.cs',
                 'Features/j28/ExpeditionSeat.cs', 'Adventure/ExpeditionHall.cs', 'Adventure/ExpeditionOwner.cs'):
        name = 'Assets/Campaign/Runtime/' + file
        take(project / name, 'J30/' + name, pins[name], copy=file.endswith('/SaveJson.cs'))
    for name, pin in PINS.items():
        take(HERE.parent / name, name, pin)
    for path in [HERE / 'Check.cs', HERE / 'run.py', *sorted((HERE / 'Runtime').glob('*.cs'))]:
        take(path, path.relative_to(HERE.parent).as_posix())
    with ZipFile(out / 'P89/fixtures.zip') as archive:
        for name in archive.namelist():
            if not name.endswith(('save.json', 'characters.json', 'expedition.id')):
                continue
            target = (out / 'legacy' / name).resolve()
            target.relative_to(out / 'legacy')
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(archive.read(name))
    return ''.join(f'{hashes[k]}  {k}\n' for k in sorted(hashes)).encode()


def tree(out):
    return {p.relative_to(out): sha256(p.read_bytes()).digest() for p in out.rglob('*') if p.is_file()}


def check(out):
    readonly = tree(out / 'legacy')
    if len(readonly) != 30:
        raise ValueError('Missing fixture')
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    csc = max((sdk / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    options = ['/nologo', '/nostdlib+', '/langversion:9', '/warnaserror+', '/out:P102.dll']
    options.extend(f'/r:"{p}"' for p in sorted(refs.glob('*.dll')))
    options.extend(f'"{p}"' for p in sorted(out.rglob('*.cs')))
    (out / 'build.rsp').write_text('\n'.join(options), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (out / 'P102.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    env = dict(os.environ, TMP=str(out), TEMP=str(out), APPDATA=str(out), LOCALAPPDATA=str(out),
               DOTNET_CLI_HOME=str(out), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    for args in ([csc, '/noconfig', '@build.rsp'], ['P102.dll'], ['P102.dll', 'reopen']):
        subprocess.run([sdk / 'dotnet.exe', *args], cwd=out, env=env, check=True, timeout=45)
    if readonly != tree(out / 'legacy'):
        raise ValueError('Legacy files changed')
    print('P89: 30 immutable input files byte-identical')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=J30 / 'Project', help='read-only source copy matching J30')
    parser.add_argument('--write', action='store_true', help='record reviewed inputs and test evidence')
    args = parser.parse_args()
    if WORK.resolve() != WORK:
        raise ValueError('Private scratch directory required')
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(run, flush=True)
    inputs = stage(run, args.project.resolve())
    if not args.write and (HERE / 'inputs.sha256').read_bytes() != inputs:
        raise ValueError('Review source changes before compiling')
    check(run)
    for name, data in [('inputs.sha256', inputs), ('trace.tsv', (run / 'trace.tsv').read_bytes())]:
        if args.write:
            (HERE / name).write_bytes(data)
        if (HERE / name).read_bytes() != data:
            raise ValueError('Evidence drift: ' + name)
        print(name, sha256(data).hexdigest())
