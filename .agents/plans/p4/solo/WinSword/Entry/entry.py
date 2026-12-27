"""Apply the sword-only entry delta to a private copy; no staging, no data migration."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import os
import subprocess

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[4] / 'tmp'
PATCH = HERE / 'Entry.patch'
PIN = '43db018ad2fc51ede3999c0d62ca3e9ead87d273c8b5a5f357096bb5fc75f3b4'


def apply(project, reverse=False, check=False):
    project = Path(project).resolve(strict=True)
    if not project.is_relative_to(TMP) or project.relative_to(TMP).parts[:1] in (
        ('p4-j30',), ('p4-j30-fix',), ('p4-prep-p74',), ('p4-j34',)):
        raise ValueError('Use a private copy under .agents/tmp')
    patch = PATCH.read_bytes()
    if sha256(patch).hexdigest() != PIN:
        raise ValueError('Entry.patch drift')
    files = [project / line[6:] for line in patch.decode('utf8').splitlines() if line.startswith('+++ b/')]
    for f in files:
        if f.resolve(strict=True) != f or f.stat().st_nlink != 1:
            raise ValueError('Not a private source file: ' + str(f))
    opts = ['git', 'apply', '--no-index', '--whitespace=error'] + (['--reverse'] if reverse else [])
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(project.parent))
    for option in ([['--check']] if check else [['--check'], []]):
        subprocess.run(opts + option + ['-'], input=patch, cwd=project, env=env, check=True)
    return {f.relative_to(project).as_posix():sha256(f.read_bytes()).hexdigest() for f in files}


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--project', required=True, type=Path)
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    changed = apply(args.project, args.reverse, args.check)
    print('PASS', 'check' if args.check else 'write', 'reverse' if args.reverse else 'forward', len(changed), PIN)
