"""Build the frozen P58 fixture in a new sandbox, or locate the first divergent observation."""
import argparse
import csv
import importlib.util
from itertools import zip_longest
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP, NEXT = HERE.parent, HERE.parents[1] / 'next'
WORK = HERE.parents[3] / 'tmp/p4-prep-p58'
CLI = 'python -B -X utf8 .agents/plans/p4/prep/P58/run.py'


def load(path, pin):
    from hashlib import sha256
    if sha256(path.read_bytes()).hexdigest() != pin:
        raise ValueError('builder changed: ' + str(path))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.WORK = WORK
    return module


def stage():
    j = load(NEXT / 'J28/apply.py', '2cc17146757eae42cb7ee75c5d28da5c3e81677092ab51ef5f39f9ad1eaa93eb')
    p = load(PREP / 'P19/run.py', 'f7887fb3b6d2ba942aa6c425453c6b180e44e4fe23924acdf543556eea922015')
    j.require(WORK.resolve() == WORK, 'private path')
    WORK.mkdir(exist_ok=True)
    root = p.folder = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(root, flush=True)
    raw = j.manifest(j.BASE / 'candidate.sha256', j.PIN)
    inputs = j.manifest(j.HERE / 'evidence/inputs.sha256', 'e09e484cd7b3e23d96e945a03725b64934f381b30b808c053c2d9b05863fa99c')
    added = j.manifest(j.HERE / 'evidence/changes.sha256', '2d2957ffb52dc56be847c5544b4a68e77bb500b03adcaa460b135ce9e2a1e0bc')
    pay = j.manifest(NEXT / 'J29/evidence/runtime.sha256', 'cd2d38200d6cd4b741d57aced6753ff6ec65d744ab287d23260d1b57a66cbcf8')
    j.require(len(raw) == 2165 and len(inputs) == 220 and len(pay) == 6, 'input count')
    for name, pin in inputs.items():
        if name.startswith('Assets/'):
            j.require(raw[name] == pin, name)
            j.copy(j.BASE / 'Project' / name, root / name, pin)
    j.copy(j.BASE / 'compile.rsp', root / 'base.rsp', inputs['base.rsp'])
    seats = root / 'Seats'
    j.overlay(seats)
    j.copy(PREP / 'P13/TrialHooks.patch', seats / 'TrialHooks.patch', inputs['Seats/TrialHooks.patch'])
    for part in ('J29', 'G10'):
        for name, pin in inputs.items():
            if name.startswith('Seats/' + part + '/'):
                j.copy(NEXT / name[6:], root / name, pin)
                if name.endswith('.patch'):
                    j.patch(seats, root / name)
        if part == 'J29':
            for name, pin in pay.items():
                target = 'J29/Runtime/ExpeditionSettlement.cs' if name.endswith('/ExpeditionSettlement.cs') else name
                j.require(j.digest(seats / target) == pin, target)
    for name, pin in inputs.items():
        j.require(j.digest(root / name) == pin, name)
    # Same four source bytes as the J28 combined install. E2 link/wire are already in Seats.
    for name in ('Runtime/ExpeditionControls.cs', 'Adapters/ExpeditionSeat.cs'):
        j.copy(j.HERE / name, root / 'J28' / name, added[(j.DEST / Path(name).name).as_posix()])
    for name in ('ExpeditionLink.cs', 'ExpeditionWire.cs'):
        j.require(j.digest(seats / 'P14/Runtime' / name) == added[(j.DEST / name).as_posix()], name)
    print('PASS J26 selected inputs; J29 6/6 before G10; J28 inputs 220/220, runtime 4/4', flush=True)
    j.patch(root, seats / 'TrialHooks.patch')
    for source in [HERE / 'run.py', *HERE.glob('*/*.cs')]:
        j.copy(source, root / source.relative_to(HERE), j.digest(source))
    p.build(True)
    return p


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as src:
        return list(csv.DictReader(src, delimiter='\t'))


def compare(path, case, host):
    reference = [r for r in rows(HERE / 'evidence/trace.tsv') if
                 (case == 'all' or r['case'] == case) and (host == 'both' or r['host'] == host)]
    if not reference:
        raise ValueError('unknown case or host')
    for expected, actual in zip_longest(reference, rows(path)):
        if expected != actual:
            row = expected or actual
            print('FIRST', row['target'], row['probe'], 'expected:', expected, 'observed:', actual)
            print(CLI, '--case', row['case'], '--host', row['host'])
            return 1
    print('PASS comparison', len(reference), 'observations')
    return 0


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--case', default='all')
    args.add_argument('--host', choices=['both', '0', '1'], default='both')
    args.add_argument('--compare', type=Path, help='compare a normalized trace from the same selection, without building')
    cli = args.parse_args()
    if cli.compare:
        sys.exit(compare(cli.compare, cli.case, cli.host))
    build = stage()
    build.invoke('play', ['dotnet', 'Pairs.dll', cli.case, cli.host])
    if (HERE / 'evidence/trace.tsv').exists():
        sys.exit(compare(build.folder / 'trace.tsv', cli.case, cli.host))
