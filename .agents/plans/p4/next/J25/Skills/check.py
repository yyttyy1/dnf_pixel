"""Read-only check against J25 assembly, or J25 preview plus Skills.patch."""
from pathlib import Path
from hashlib import sha256
import argparse, os, runpy, shutil, subprocess, tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[4] / 'tmp'
WORK = TMP / 'p4-j25-skills'
PIN = '05179cfd2ce05b01b78350575a9c7758ba6e35ce248d914610c4084b320cf62e'
PREVIEW = '0f762ece6d83aa22fe84539d04286a3ea78d625a9ae2d919a7882cf19d39e9b2'
PATCH = '63c8918be6c6330d90f75da69dd581bd0a7216e71aed58f7878128ae7609385b'


def exercise(stage, expected):
    source = TMP / 'p4-j25' / ('Preview' if stage == 'preview' else 'Project')
    listing = (source.parent / (stage + '.sha256')).read_bytes()
    if sha256(listing).hexdigest() != expected:
        raise ValueError('Input manifest changed; provide the verified --sha256 of this build.')
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('Unexpected temporary path')
    case = Path(tempfile.mkdtemp(prefix='test-', dir=WORK))
    inputs = []
    for row in listing.decode().splitlines():
        key, path = row.split('  ', 1)
        if not (path == 'Assets/Data/Campaign.json' or path.endswith('.cs') and
                path.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            continue
        item = source / path
        target = case / path
        if not target.resolve().is_relative_to(case):
            raise ValueError(path)
        data = item.read_bytes()
        if sha256(data).hexdigest() != key:
            raise ValueError(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        inputs.append(target)
    if stage == 'preview':
        patch = HERE / 'Skills.patch'
        if sha256(patch.read_bytes()).hexdigest() != PATCH:
            raise ValueError('Unexpected patch')
        for extra in (['--check'], [], ['-R','--check']):
            subprocess.run(['git', 'apply', '--no-index', '--whitespace=error', *extra, patch], cwd=case,
                           env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK)), check=True)
    shutil.copyfile(HERE / 'Check.cs', case / 'Check.cs')
    inputs.append(case / 'Check.cs')
    records = ''.join(f'{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(case).as_posix()}\n' for p in sorted(inputs))
    (case / 'inputs.sha256').write_bytes(records.encode())
    print(case, len(inputs), sha256(records.encode()).hexdigest())
    runpy.run_path(str(HERE.parents[1] / 'G08/check.py'))['compile_and_run'](case)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('preview','assembled','candidate'), default='assembled')
    parser.add_argument('--sha256')
    args = parser.parse_args()
    exercise(args.stage, args.sha256 or (PREVIEW if args.stage == 'preview' else PIN))
