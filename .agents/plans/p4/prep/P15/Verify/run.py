"""From repository root: python -B -X utf8 .agents/plans/p4/prep/P15/Verify/run.py"""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile

PACKAGE = Path(__file__).resolve().parents[1]
PLANS = PACKAGE.parents[2]
TMP = PLANS.parent / 'tmp'
SOURCE = TMP / 'p4-j23/Project'
PIN = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
M5 = PLANS / 'm5/reward-cases'
G08 = PLANS / 'p4/next/G08/check.py'


def digest(data):
    return sha256(data).hexdigest()


def run():
    work = TMP / 'p4-prep-p15'
    if work.resolve() != work:
        raise ValueError('redirected temporary root')
    work.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='run-', dir=work))
    print(case, flush=True)
    manifest = SOURCE.parent / 'candidate.sha256'
    data = manifest.read_bytes()
    if digest(data) != PIN:
        raise ValueError('wrong J23 version')
    records = {}

    def take(file, relative=None, expected=None):
        data = file.read_bytes()
        records[file] = digest(data)
        if expected and records[file] != expected:
            raise ValueError(f'changed J23 input: {file.name}')
        if relative:
            destination = case / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)

    take(manifest, expected=PIN)
    for line in data.decode().splitlines():
        code, path = line.split('  ', 1)
        if path == 'Assets/Data/Campaign.json' or (path.endswith('.cs') and path.startswith(
                ('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            take(SOURCE / path, path, code)
    take(G08)
    for file in sorted(M5.glob('*.json')):
        take(file, file.name)
    take(M5 / 'verify.py', 'verify.py')
    take(Path(__file__))
    for file in sorted((PACKAGE / 'Runtime').glob('*.cs')):
        take(file, 'Assets/P15/' + file.name)
    take(PACKAGE / 'Verify/ExpeditionFixture.cs', 'Assets/ExpeditionFixture.cs')
    take(PACKAGE / 'Verify/Check.cs', 'Check.cs')
    inputs = ''.join(f'{h}  {file.relative_to(PLANS.parent).as_posix()}\n' for file, h in records.items()).encode()
    (case / 'inputs.sha256').write_bytes(inputs)
    print('inputs', len(records), digest(inputs), flush=True)
    subprocess.run([sys.executable, '-B', '-X', 'utf8', 'verify.py'], cwd=case, check=True)
    run_path(str(G08))['compile_and_run'](case)
    if not all(digest(file.read_bytes()) == h for file, h in records.items()):
        raise ValueError('discard result: source drift')
    print('PASS read-only inputs; J23', PIN)


if __name__ == '__main__':
    run()
