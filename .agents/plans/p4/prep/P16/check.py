"""P16 isolated offline compiler/runner. No Unity process, no real profile paths."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
PIN = {'j23': '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22',
       'j25': '5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(ok, why):
    if not ok:
        raise ValueError(why)


def run(stage, pin, g09):
    work = TMP / 'p4-prep-p16'
    work.mkdir(exist_ok=True)
    verify(work.resolve() == work, 'unexpected work directory')
    out = Path(tempfile.mkdtemp(dir=work, prefix=stage + '-'))
    print(out, flush=True)
    source = TMP / ('p4-' + stage)
    stamp = source / 'candidate.sha256'
    manifest = stamp.read_bytes()
    verify(digest(manifest) == pin, 'pass approved --sha256 for changed candidate: ' + digest(manifest))
    inputs = {}
    for line in manifest.decode('utf-8').splitlines():
        sha, name = line.split('  ', 1)
        if name == 'Assets/Data/Campaign.json' or (name.endswith('.cs') and
                name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            path = source / 'Project' / name
            verify(path.resolve().is_relative_to(source / 'Project'), name)
            inputs[name] = (path, sha)
    for name in ('Runtime', 'Checks'):
        for f in sorted((HERE / name).glob('*.cs')):
            inputs[f.relative_to(HERE).as_posix()] = (f, digest(f.read_bytes()))
    inputs['check.py'] = (HERE / 'check.py', digest((HERE / 'check.py').read_bytes()))
    if g09:
        # Optional, read-only integration test. Never discover profiles outside the named G09 run.
        verify(stage != 'j23' and Path(g09).name == g09 and g09.startswith('full-'), 'G09 requires a full-* run')
        ledger = TMP / 'p4-g09' / g09
        verify(ledger.resolve() == ledger, 'unexpected ledger path')
        for tag in ('before', 'after'):
            verify((ledger / (tag + '.sha256')).read_bytes() == manifest, 'G09 candidate mismatch')
        if stage == 'j25':
            verify((ledger / 'evidence.sha256').read_bytes() ==
                   (HERE.parents[1] / 'next/G09/J25/run.sha256').read_bytes(), 'G09 evidence mismatch')
        for lane in ('standard', 'bridge', 'clock'):
            for preset in ('build_a', 'build_b', 'build_c'):
                pair = ledger / f'{lane}-{preset}'
                for job, path in [('swordsman', pair / 'save.json'), ('summoner',
                                  next((pair / 'Characters').glob('*/save.json')))]:
                    verify(path.resolve() == path, 'unexpected fixture link')
                    inputs[f'G09/{lane}-{preset}-{job}.json'] = (path, digest(path.read_bytes()))
    for name, (path, sha) in inputs.items():
        data = path.read_bytes()
        verify(sha == digest(data), 'input changed: ' + name)
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_bytes(data)
    rows = ''.join(f'{sha}  {name}\n' for name, (_, sha) in sorted(inputs.items())).encode('utf-8')
    (out / 'inputs.sha256').write_bytes(rows)
    print('manifest', pin, 'checked inputs', len(inputs), digest(rows), flush=True)

    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    compiler = max((sdk / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    args = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:P16.dll']
    if stage != 'j23':
        args.append('/define:P16_FULL')
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    args += [f'"{name}"' for name in inputs if name.endswith('.cs')]
    (out / 'build.rsp').write_text('\n'.join(args), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (out / 'P16.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    env = dict(os.environ, TEMP=str(out), TMP=str(out), DOTNET_CLI_HOME=str(out), DOTNET_NOLOGO='1')
    for phase, cmd in [('compile', [compiler, '/noconfig', '@build.rsp']), ('checks', ['P16.dll', stage])]:
        proc = subprocess.run(['dotnet', *cmd], cwd=out, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (out / f'{phase}.log').write_bytes(proc.stdout)
        print(proc.stdout.decode('utf-8', errors='replace'), flush=True)
        proc.check_returncode()
    verify(stamp.read_bytes() == manifest, 'manifest changed')
    for name, (path, sha) in inputs.items():
        verify(digest(path.read_bytes()) == sha, 'original changed: ' + name)
    lines = (out / 'checks.log').read_text(encoding='utf8').splitlines()
    verify(lines[-1].startswith('PASS ' + stage + ' '), 'missing checks result')
    (out / 'panels.csv').write_bytes(('\n'.join(lines[:-1]) + '\n').encode('utf8'))
    files = ('actions.csv', 'reject.csv', 'panels.csv', 'inputs.sha256')
    sums = ''.join(f'{digest((out / f).read_bytes())}  {f}\n' for f in files)
    (out / 'evidence.sha256').write_bytes(sums.encode('utf8'))
    print('evidence', digest(sums.encode('utf8')), flush=True)
    print('PASS', stage, 'input bytes unchanged', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=['j23', 'j25', 'j26'], default='j25')
    parser.add_argument('--sha256')
    parser.add_argument('--g09', help='name of a completed full-* synthetic G09 offline run of the same version')
    opts = parser.parse_args()
    if opts.stage == 'j23' and opts.sha256 and opts.sha256 != PIN['j23']:
        parser.error('J23 pin is fixed')
    if opts.stage == 'j26' and not opts.sha256:
        parser.error('J26 requires its confirmed --sha256')
    run(opts.stage, opts.sha256 or PIN[opts.stage], opts.g09)
