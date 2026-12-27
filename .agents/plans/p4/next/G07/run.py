"""G07 | python .agents/plans/p4/next/G07/run.py (PowerShell 7.4+)."""
import hashlib
import os
from pathlib import Path
import subprocess
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
SRC = TMP/'p4-j16/Project'
WORK = TMP/'p4-g07'
PIN = 'f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def manifest(paths, relative_to):
    return ''.join(f'{digest(p.read_bytes())}  {p.relative_to(relative_to).as_posix()}\n'
                   for p in sorted(paths)).encode()


def check(ok, context):
    if not ok:
        raise ValueError(context)


def fingerprint(case, stage):
    expected = (SRC.parent/'built-input.sha256').read_bytes()
    check(digest(expected) == PIN and len(expected.splitlines()) == 1924, 'J16 manifest')
    files = {}
    for name in ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools'):
        base = SRC/name
        check(base.resolve(strict=True) == base, base)
        for path in base.rglob('*'):
            check(not path.is_symlink() and not path.is_junction(), path)
            if not path.is_file():
                continue
            key = path.relative_to(SRC).as_posix()
            raw = path.read_bytes()
            files[key] = digest(raw)
            if stage == 'before' and (key == 'Assets/Data/Campaign.json' or
                    key.startswith('Assets/Campaign/Runtime/') and key.endswith('.cs')):
                dest = case/key
                dest.parent.mkdir(exist_ok=True, parents=True)
                dest.write_bytes(raw)
    actual = ''.join(f'{files[k]}  {k}\n' for k in sorted(files)).encode()
    (case/(stage+'.sha256')).write_bytes(actual)
    check(actual == expected, stage + ': J16 content changed')
    print(stage, len(files), digest(actual), flush=True)


def main():
    check(WORK.resolve() == WORK, WORK)
    WORK.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(case, flush=True)
    fingerprint(case, 'before')
    try:
        for name in ['rules.ps1', 'Replay.cs', 'inputs.txt', 'run.py', 'report.py']:
            shutil.copyfile(HERE/name, case/name)
        tools = manifest([p for p in case.iterdir() if p.is_file() and p.name!='before.sha256'], case)
        (case/'harness.sha256').write_bytes(tools)
        env = dict(os.environ, TEMP=str(case), TMP=str(case))
        subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-File', 'rules.ps1'],
                       cwd=case, env=env, check=True)
        subprocess.run(['python', '-B', 'report.py'], cwd=case, env=env, check=True)
    finally:
        fingerprint(case, 'after')
    evidence = manifest((case/'results').glob('*.csv'), case)
    (case/'evidence.sha256').write_bytes(evidence)
    for name, data in [('harness.sha256',tools),('evidence.sha256',evidence)]:
        print(name, digest(data))
        if (HERE/name).is_file():
            check((HERE/name).read_bytes()==data, name+' changed; see '+str(case))
    if (HERE/'results').is_dir():
        check(manifest((HERE/'results').glob('*.csv'), HERE)==evidence,'packaged CSVs differ')


if __name__ == '__main__':
    main()
