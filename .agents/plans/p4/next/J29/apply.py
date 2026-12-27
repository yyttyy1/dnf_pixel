"""Apply J29 once to the E2 (Seats.patch) staging tree before copying into the runtime assembly."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PREP = HERE.parents[1] / 'prep'
TMP = HERE.parents[3] / 'tmp'
SEATS = PREP / 'P19/SeatCheck/evidence/inputs.sha256'
PIN = '147e1a0a61b54e2feac945dec2a386ededf57045bce6592941d5d3cc9edf5438'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def apply(folder):
    root = Path(folder).resolve(strict=True)
    if not any(root.is_relative_to(TMP / f'p4-j{n}') for n in (29, 30)):
        raise ValueError('use a J29 or J30 private staging tree')
    if digest(SEATS) != PIN:
        raise ValueError('wrong E2 input manifest')
    expected = {n: h for h, n in (line.split('  ', 1) for line in SEATS.read_text().splitlines())
                if n.startswith('P15/Runtime/') or n in ('P19/Runtime/ExpeditionSession.cs', 'P19/Runtime/ExpeditionView.cs')}
    for rel, h in expected.items():
        if (root / rel).resolve() != root / rel or digest(root / rel) != h:
            raise ValueError(f'expected unmodified E2: {rel}')
    extra = root / 'P15/Runtime/ExpeditionSettlement.cs'
    if extra.exists():
        raise ValueError('J29 already applied')
    subprocess.run(['git', 'apply', '--no-index', str(HERE / 'P19.patch')], cwd=root, check=True,
                   env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(root.parent)))
    extra.write_bytes((HERE / 'Runtime' / extra.name).read_bytes())
    return {rel: digest(root / rel) for rel in [*expected, extra.relative_to(root).as_posix()]}


if __name__ == '__main__':
    for path, code in apply(sys.argv[1]).items():
        print(code, path)
