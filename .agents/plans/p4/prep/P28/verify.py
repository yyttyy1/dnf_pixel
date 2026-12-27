"""Rebuild all P28 variants and check archived inputs, patches, results and rollback."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from runpy import run_path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[3]
TMP = AGENTS/'tmp/p4-prep-p28'
TARGETS = ('j23', 'j25-p23', 'j43')


def check_files(root, manifest):
    root = root.resolve()
    files = {}
    for line in manifest.read_text('utf8').splitlines():
        expected, name = line.split('  ', 1)
        path = (root / name).resolve()
        if not path.is_relative_to(root) or name in files or sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Manifest drift: ' + name)
        files[name] = path
    return files


def verify(case, label, record):
    if case.resolve().parent != TMP or not case.name.startswith('hunt-'):
        raise ValueError('Unexpected working directory')
    if (case/'preview').exists() != (label == 'j25-p23') or (case/'quay').exists() != (label == 'j43'):
        raise ValueError('Wrong integration variant')
    inputs = check_files(AGENTS, case/'inputs.sha256')
    changes = check_files(case, case/'changes.sha256')
    if len(changes) != 39 or 'PASS ' not in (case/'run.log').read_text('utf8').splitlines()[-1]:
        raise ValueError('Incomplete run')
    # Round-trip only a fresh copy of the delta. Keep the compiled case and all candidates intact.
    replay = Path(tempfile.mkdtemp(prefix='patch-', dir=TMP))
    for name, path in changes.items():
        out = replay/name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(path.read_bytes())
    for args in (['-R','--check'], ['-R'], ['--check'], []):
        subprocess.run(['git','apply','--no-index','--whitespace=error',*args,case/'SideHunts.patch'],
                       cwd=replay, env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(TMP)), check=True)
    check_files(replay, case/'changes.sha256')
    archive = HERE/'evidence'/label
    if record:
        archive.mkdir(parents=True, exist_ok=True)
    for name in ['inputs.sha256','changes.sha256','SideHunts.patch','smoke.log','run.log']:
        data = (case/name).read_bytes()
        if name.endswith('.log'):
            name += '.txt'
            data = data.replace(b'\r\n', b'\n')
        output = archive/name
        if record:
            output.write_bytes(data)
        elif output.read_bytes() != data:
            raise ValueError(f'{label}: evidence drift: {name}')
    print(f'{label}: {len(inputs)} inputs, {len(changes)} outputs, patch reverse + reapply OK')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', nargs=3, metavar=('J23', 'J25_P23', 'J43'),
                        help='archive three completed hunt-* folder names instead of rebuilding')
    args = parser.parse_args()
    manifest = HERE/'evidence.sha256'
    if not args.record:
        check_files(HERE, manifest)
    run = run_path(str(HERE/'run.py'))['run']
    for i, label in enumerate(TARGETS):
        case = TMP/args.record[i] if args.record else run('P28', preview=i == 1, j43=i == 2)
        verify(case, label, bool(args.record))
    if args.record:
        files = sorted(f for f in HERE.rglob('*') if f.is_file() and f.suffix in {'.cs','.py','.sha256','.patch','.txt'} and f != manifest)
        manifest.write_bytes(''.join(f'{sha256(f.read_bytes()).hexdigest()}  {f.relative_to(HERE).as_posix()}\n' for f in files).encode())
    print('P28 PASS:', len(check_files(HERE, manifest)), 'archived files')
