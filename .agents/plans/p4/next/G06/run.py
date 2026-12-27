"""Run the G06 economy stress test on the pinned, read-only J16 project."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from oracle import audit

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp'
J16 = TEMP / 'p4-j16'
WORK = TEMP / 'p4-g06'
PIN = 'f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def fingerprint(target=None):
    base = J16 / 'Project'
    listing = (J16 / 'built-input.sha256').read_bytes()
    check(digest(listing) == PIN and len(listing.splitlines()) == 1924, 'unexpected J16 build inputs')
    hashes = {}
    for folder in ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools'):
        tree = base / folder
        check(tree.resolve(strict=True) == tree, tree)
        for src in tree.rglob('*'):
            check(not src.is_symlink() and not src.is_junction(), src)
            if not src.is_file():
                continue
            key = src.relative_to(base).as_posix()
            data = src.read_bytes()
            hashes[key] = digest(data)
            if target and (key == 'Assets/Data/Campaign.json' or key.startswith('Config/Campaign/') or
                           (key.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and key.endswith('.cs'))):
                dest = target / key
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
    measured = ''.join(f'{hashes[key]}  {key}\n' for key in sorted(hashes)).encode()
    check(measured == listing, 'J16 differs from built-input.sha256')
    return measured


def run(folder):
    files = sorted((folder / 'Assets').rglob('*.cs'))
    check(len(files) == 153, 'runtime / character script set changed')
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    csc = max((sdk / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    check((engine / 'UnityEngine.CoreModule.dll').is_file(), engine)
    args = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:G06.dll']
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    args += [f'"{f}"' for f in files + [folder / 'Check.cs']]
    (folder / 'build.rsp').write_text('\n'.join(args), encoding='utf-8-sig')
    config = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (folder / 'G06.runtimeconfig.json').write_text(json.dumps(config), encoding='utf8')
    env = dict(os.environ, TEMP=str(folder), TMP=str(folder), DOTNET_CLI_HOME=str(folder), DOTNET_NOLOGO='1')
    for name, cmd in [('build', [csc, '/noconfig', '@build.rsp']), ('run', ['G06.dll'])]:
        result = subprocess.run(['dotnet', *cmd], cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (folder / f'{name}.log').write_bytes(result.stdout)
        print(result.stdout.decode('utf-8', errors='replace'), flush=True)
        result.check_returncode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish', action='store_true', help='update the reviewed evidence here after a full pass')
    options = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    check(WORK.resolve() == WORK, 'redirected G06 workspace')
    folder = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(folder, flush=True)
    sources = ['Check.cs', 'run.py', 'oracle.py']
    for script in sources:
        shutil.copyfile(HERE / script, folder / script)
    before = fingerprint(folder)
    (folder / 'before.sha256').write_bytes(before)
    print('J16 before', PIN, flush=True)
    try:
        run(folder)
    finally:
        after = fingerprint()
        check(before == after, 'J16 changed during run')
        (folder / 'after.sha256').write_bytes(after)
        print('J16 after ', digest(after), flush=True)
    audit(folder)
    for script in sources:
        check((HERE / script).read_bytes() == (folder / script).read_bytes(), 'harness changed during run')
    results = ['balances.csv', 'thresholds.csv', 'failures.csv', 'summary.json']
    manifest = ''.join(f'{digest((folder / f).read_bytes())}  {f}\n' for f in sources + results)
    (folder / 'evidence.sha256').write_bytes(manifest.encode())
    for f in results + ['evidence.sha256']:
        if options.publish:
            shutil.copyfile(folder / f, HERE / f)
        else:
            check((folder / f).read_bytes() == (HERE / f).read_bytes(), 'evidence mismatch: ' + f)
    print('PASS', digest(manifest.encode()))


if __name__ == '__main__':
    main()
