"""Replay J32 against the frozen J30/Fix probe inputs. Only fresh J32 scratch is writable on replay."""
import hashlib, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[4]
WORK = AGENTS / 'tmp/p4-j32-fix'
BASE = AGENTS / 'tmp/p4-j30-fix'
SRC = BASE / 'Project'
PIN = '69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389'
COMPILED = '47e37a27b23444d5d875a228ab4485ce53e12c11a087322dbf193d2666647047'
PROOF = ('phases.csv', 'builds.csv', 'saves.csv', 'practice.csv', 'events.csv', 'results.txt')
ORIGINAL = '2fd87d32ce8997909e9c0301c137acf21b1a0bbcfd41302b20432be759bc48e2'


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def check(root, listing, pin, count):
    require(sha(listing) == pin, listing)
    rows = {}
    for row in listing.read_text(encoding='utf-8').splitlines():
        h, key = row.split('  ', 1)
        f = root / key
        require(f.resolve().is_relative_to(root) and sha(f) == h and key not in rows, key)
        rows[key] = h
    require(len(rows) == count, listing)
    return rows


def candidate():
    rows = check(SRC, BASE / 'candidate.sha256', PIN, 2235)
    require(set(rows) == {f.relative_to(SRC).as_posix() for f in SRC.rglob('*') if f.is_file()}, 'extra J30 files')
    return rows


def manifest(root, files):
    return ''.join(sorted(f'{sha(f)}  {f.relative_to(root).as_posix()}\n' for f in files)).encode()


def replay():
    rows = candidate()
    j30 = HERE.parents[1] / 'J30'
    inputs = [BASE / 'candidate.sha256', BASE / 'compiled.sha256', BASE / 'Probe.runtimeconfig.json',
              j30 / 'Probe.cs', j30 / 'probe.py', j30 / 'Fix/evidence/compiled.sha256', HERE.parent / 'evidence.sha256']
    require((HERE / 'inputs.sha256').read_bytes() == manifest(AGENTS, inputs), 'changed J30 test boundary')
    check(HERE.parent, inputs[6], ORIGINAL, 10)
    units = check(BASE, inputs[1], COMPILED, 149)
    require(sha(inputs[5]) == COMPILED and sha(inputs[3]) == units['J30Probe.cs'], 'J30 probe drift')
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, 'redirected J32 scratch')
    case = Path(tempfile.mkdtemp(dir=WORK, prefix='run-'))
    print('scratch', case, flush=True)
    for k, h in rows.items():
        if not (k == 'Assets/Data/Campaign.json' or k.startswith('Assets/Resources/') and k.endswith(('.png', '.bytes'))):
            continue
        p = case / 'Project' / k
        p.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(SRC / k, p)
        require(sha(p) == h, k)
    # Same 149 compilation inputs as J30/probe.py, including its original Main (not selected).
    # Resolve the local net8 reference pack directly, without restore or an SDK build.
    net = Path(shutil.which('dotnet')).resolve().parent
    compilers = sorted((net / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = sorted((net / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    require(compilers and refs, 'local .NET SDK 8 required')
    args = ['/nologo', '/nostdlib+', '/utf8output', '/nowarn:0649,0414', '/langversion:9', '/target:exe',
            '/out:Probe.dll', '/main:DnfPixel.Adventure.J32FixProbe']
    args.extend(f'/r:"{dll}"' for dll in sorted(refs[-1].glob('*.dll')))
    args.extend(f'"{BASE / k}"' for k in units)
    features = SRC / 'Assets/Campaign/Runtime/Features'
    args.extend(f'"{features / k}"' for k in ('sword/SwordYard.cs', 'summon/FamiliarTrial.cs'))
    args.append(f'"{HERE.parent / "Solo.cs"}"')
    args.append(f'"{HERE / "Restart.cs"}"')
    (case / 'probe.rsp').write_text('\n'.join(args), encoding='utf-8')
    shutil.copyfile(inputs[2], case / 'Probe.runtimeconfig.json')
    env = {**os.environ, 'DOTNET_CLI_TELEMETRY_OPTOUT': '1', 'DOTNET_NOLOGO': '1', 'TMP': str(case), 'TEMP': str(case)}
    def run(*args, **opts):
        subprocess.run(['dotnet', *args], cwd=case, env=env, check=True, timeout=60, **opts)
    run(compilers[-1], '@probe.rsp')
    with (case / 'results.txt').open('wb') as log:
        run('Probe.dll', stdout=log)
    print((case / 'results.txt').read_text(encoding='utf-8'))
    for k in PROOF:
        require(sha(case / k) == sha(HERE.parent / 'evidence' / k), f'J32 regression: {k}')
    run('Probe.dll', '--restart')
    require(rows == candidate(), 'candidate drift')
    return case


if __name__ == '__main__':
    require(len(sys.argv)==1, 'unexpected option')
    dest = HERE / 'evidence'
    files = [HERE / k for k in ('Restart.cs', 'verify.py', 'inputs.sha256', 'progress.md')] + [dest / k for k in (*PROOF, 'restart.csv')]
    require(manifest(HERE, files) == (HERE / 'evidence.sha256').read_bytes(), 'J32 evidence drift')
    case = replay()
    for k in (*PROOF, 'restart.csv'):
        require(sha(case / k) == sha(dest / k), f'different replay: {k}')
    print('PASS J32/Fix: 2235 files before and after; 149 frozen inputs; 6 identical J32 reports + restart.csv')
