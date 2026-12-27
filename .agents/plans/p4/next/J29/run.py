"""Offline compile and loopback replay of J26 + E2 + J29. No editor, player or real saves."""
from hashlib import sha256
import importlib.util
from pathlib import Path
import tempfile
import sys

sys.dont_write_bytecode = True
from apply import HERE, PREP, TMP, PIN, SEATS, apply, digest

WORK = TMP / 'p4-j29'
BASE = TMP / 'p4-j26'
J26 = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
P19 = PREP / 'P19'
P19_PIN = 'd5d668cbfa89bd2c78fa024047b5d911e4be772e6927d5b12875fade867d02c9'
BUILDER_PIN = 'f7887fb3b6d2ba942aa6c425453c6b180e44e4fe23924acdf543556eea922015'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def start():
    require(WORK.resolve() == WORK, 'private scratch area required')
    WORK.mkdir(exist_ok=True)
    require(digest(P19 / 'run.py') == BUILDER_PIN, 'P19 builder drift')
    spec = importlib.util.spec_from_file_location('p19', P19 / 'run.py')
    p = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(p)
    p.WORK = WORK
    p.folder = root = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(root, flush=True)
    p.put(root / 'run.py', HERE / 'run.py')
    base = p.manifest(BASE / 'candidate.sha256', J26)
    require(len(base) == 2165, 'J26 list')
    def audit():
        src = BASE / 'Project'
        listing = {f.relative_to(src).as_posix(): digest(f) for name in
                   ['Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools']
                   for f in (src / name).rglob('*') if f.is_file()}
        require(listing == base and digest(BASE / 'candidate.sha256') == J26, 'J26 changed')

    audit()
    for name, code in base.items():
        rel = Path(name)
        if rel == p.DATA or rel.suffix == '.cs' and (rel.is_relative_to(p.RT) or rel.is_relative_to(p.CHAR)):
            p.put(root / rel, BASE / 'Project' / rel, code)
    p.put(root / 'base.rsp', BASE / 'compile.rsp', '165a746700c33dafc340152aa37941c80c7605ec8430e55ee465b40a193fbafc')
    original = p.manifest(P19 / 'evidence/inputs.sha256', P19_PIN)
    fixed = p.manifest(SEATS, PIN)
    for name, code in original.items():
        if name.startswith('P1'):
            p.put(root / name, PREP / name, code)
    for patch in ['Seats.patch', 'Driver.patch']:
        p.patch(P19 / 'SeatCheck' / patch, pin=fixed['patches/' + patch])
    for name, code in fixed.items():
        if name.startswith('P1'):
            require(digest(root / name) == code, 'E2 mismatch ' + name)
    p.patch(PREP / 'P13/TrialHooks.patch', pin=fixed['patches/TrialHooks.patch'])
    outputs = apply(root)
    (root / 'runtime.sha256').write_bytes(''.join(f'{code}  {path}\n' for path, code in outputs.items()).encode())
    p.put(root / 'patches/P19.patch', HERE / 'P19.patch')
    p.put(root / 'Checks.cs', HERE / 'Checks.cs')
    p.put(root / 'P15/Verify/Check.cs', PREP / 'P15/Verify/Check.cs',
          '6588fdc18240bba0c0ea37183be2f83161d6ef8fcc6ed10c041c423e4b254a6b')
    p.patch(HERE / 'Checks.patch')
    p.put(root / 'cases.json', HERE.parents[2] / 'm5/reward-cases/cases.json',
          '5e1d60698a07566f7a27eb969f6bfb11f4c66c67e22bc07016d55291f11f29da')
    p.build(True)
    p.invoke('play', ['dotnet', 'Pairs.dll', 'matrix', 'drop'])
    audit()
    from verify import check
    check(root)
    print('PASS J26 2,165 before/after; runtime', digest(root / 'runtime.sha256'))


if __name__ == '__main__':
    start()
