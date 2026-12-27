"""Offline G09: verify a frozen candidate, run its source unchanged, reconcile with independent CSV accounts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from oracle import audit, require

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-g09'
J23 = TMP / 'p4-j23' / 'Project'
PIN = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
SCRIPTS = ['run.py', 'oracle.py', 'Accounts.cs', 'Partners.cs']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(src, pin, dest=None):
    rows = {}
    for tree in 'Assets Config Packages ProjectSettings Tools'.split():
        base = src / tree
        require(base.resolve(strict=True) == base, base)
        for f in base.rglob('*'):
            require(not f.is_symlink() and not f.is_junction(), f)
            if not f.is_file():
                continue
            key = f.relative_to(src).as_posix()
            data = f.read_bytes()
            rows[key] = digest(data)
            if dest and (key == 'Assets/Data/Campaign.json' or key.startswith('Config/Campaign/') or
                         key.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and key.endswith('.cs')):
                target = dest / key
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
    actual = ''.join(f'{rows[key]}  {key}\n' for key in sorted(rows)).encode()
    require(digest(actual) == pin, f'candidate changed: {digest(actual)}')
    if src == J23:
        require(len(rows) == 1994 and actual == (src.parent / 'candidate.sha256').read_bytes(), 'J23 manifest mismatch')
    return actual


def compile_run(folder, stage):
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    csc = max((sdk / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    require((engine / 'UnityEngine.CoreModule.dll').is_file(), engine)
    files = sorted(folder.rglob('*.cs'))
    print('Compiling', len(files) - 2, 'candidate sources + 2 fixture files', flush=True)
    args = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:G09.dll']
    if stage == 'full':
        args.append('/define:G09_FULL')
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    args += [f'"{f}"' for f in files]
    (folder / 'build.rsp').write_text('\n'.join(args), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (folder / 'G09.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    env = dict(os.environ, TEMP=str(folder), TMP=str(folder), DOTNET_CLI_HOME=str(folder), DOTNET_NOLOGO='1')
    for step, cmd in [('build', [csc, '/noconfig', '@build.rsp']), ('run', ['G09.dll', stage])]:
        proc = subprocess.run(['dotnet', *cmd], cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (folder / f'{step}.log').write_bytes(proc.stdout)
        print(proc.stdout.decode('utf-8', errors='replace'), flush=True)
        proc.check_returncode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=['j23', 'full'], default='j23')
    parser.add_argument('--project', type=Path, default=J23)
    parser.add_argument('--sha256', default=PIN)
    parser.add_argument('--publish', action='store_true', help='publish J23 evidence here after passing all checks')
    opts = parser.parse_args()
    src = opts.project.resolve(strict=True)
    if opts.stage == 'j23':
        require(src == J23 and opts.sha256 == PIN, 'invalid J23 input')
    else:
        require(src.parent.parent == TMP and src.parent.name in ('p4-j25', 'p4-j26') and src.name == 'Project' and
                opts.sha256 != PIN and not opts.publish, 'full requires a new J25/J26 digest; J23 evidence is immutable')
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, 'redirected G09 directory')
    folder = Path(tempfile.mkdtemp(prefix=opts.stage + '-', dir=WORK))
    print(folder, flush=True)
    before = fingerprint(src, opts.sha256, folder)
    (folder / 'before.sha256').write_bytes(before)
    for f in SCRIPTS:
        shutil.copyfile(HERE / f, folder / f)
    inputs = list(SCRIPTS)
    if opts.stage == 'full':
        # Additional offline driver for J25/J26 only. Never loaded or compiled in J23.
        pilot = HERE.parent / 'J25/Echo/EchoPilot.cs'
        shutil.copyfile(pilot, folder / 'EchoPilot.cs')
        inputs.append('EchoPilot.cs')
    try:
        compile_run(folder, opts.stage)
        audit(folder, opts.stage, opts.sha256)
    finally:
        after = fingerprint(src, opts.sha256)
        require(before == after, 'candidate changed during run')
        (folder / 'after.sha256').write_bytes(after)
    for f in SCRIPTS:
        require((folder / f).read_bytes() == (HERE / f).read_bytes(), f'fixture changed: {f}')
    files = inputs + sorted(f.name for f in folder.glob('*.csv')) + ['summary.json']
    evidence = ''.join(f'{digest((folder / f).read_bytes())}  {f}\n' for f in files).encode()
    (folder / 'evidence.sha256').write_bytes(evidence)
    if opts.stage == 'j23':
        for f in files[len(SCRIPTS):] + ['evidence.sha256']:
            if opts.publish:
                shutil.copyfile(folder / f, HERE / f)
            else:
                require((folder / f).read_bytes() == (HERE / f).read_bytes(), 'evidence mismatch: ' + f)
    else:
        require((folder / 'expected.csv').read_bytes() == (HERE / 'expected.csv').read_bytes(), 'J23 expected economy changed')
    print('PASS', opts.stage, opts.sha256, digest(evidence))


if __name__ == '__main__':
    main()
