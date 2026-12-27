"""Isolated replay of the signed P19 package plus the fixed-roster overlay."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P19 = HERE.parent
WORK = P19.parents[3] / 'tmp/p4-prep-p19-seats'
BASE = 'd5d668cbfa89bd2c78fa024047b5d911e4be772e6927d5b12875fade867d02c9'
PROOF = '204ea95df47366a8358013de1350258d0e17a0f261f972c04397c5978d9485df'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(path):
    return {n: h for h, n in (line.split('  ', 1) for line in path.read_text().splitlines())}


def baseline():
    source = P19/'evidence'
    require(digest(source/'manifest.sha256') == PROOF, 'original evidence changed')
    for name, h in manifest(source/'manifest.sha256').items():
        require(digest(source/name) == h, 'original evidence changed: '+name)
    require(digest(source/'inputs.sha256') == BASE, 'wrong P19 input revision')
    pins = manifest(source/'inputs.sha256')
    require(digest(P19/'run.py') == pins['run.py'], 'builder changed')
    for name, h in pins.items():
        if name.startswith('P1'):
            require(digest(P19.parent/name) == h, 'package drift: '+name)
    return pins


def replay(mode, case):
    pins = baseline()
    spec = importlib.util.spec_from_file_location('p19', P19/'run.py')
    p = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(p)
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, 'private work area required')
    p.WORK = WORK
    p.folder = root = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(root, flush=True)
    p.put(root/'run.py', P19/'run.py')
    p.stage()
    missing = p.stage_parts()
    require(not missing, str(missing))
    for name, h in pins.items():
        require(digest(root/name) == h, 'base mismatch: '+name)
    print('P19 base inputs', len(pins), 'verified', flush=True)
    p.patch(HERE/'Seats.patch')
    p.patch(HERE/'Driver.patch')
    p.build(True)
    require(set(manifest(root/'inputs.sha256')) == set(pins) | {'patches/Seats.patch', 'patches/Driver.patch'},
            'unexpected compiler input')
    if mode != 'build':
        p.invoke('play', ['dotnet', 'Pairs.dll', mode, case])
    if mode == 'matrix' and case == 'all':
        from verify import validate
        validate(root, live=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['build', 'smoke', 'matrix'], nargs='?', default='matrix')
    parser.add_argument('--case', choices=['all', 'normal', 'rtt120', 'jitter', 'drop', 'returns'], default='all')
    args = parser.parse_args()
    replay(args.mode, args.case)
