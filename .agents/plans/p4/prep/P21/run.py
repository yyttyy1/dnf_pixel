"""P21: isolated old-save audit. No player profile or arbitrary input path is accepted."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p21'
G09 = P4 / 'next/G09'
INPUTS = {
    G09 / 'run.py': '5a190cc8a552ab08e3af345740e55e60522f8708beaf61cef54f7be20263b7f5',
    G09 / 'oracle.py': 'bdedcadcc72f32c11cfab9a2d1da923436929ce133c4d0e475357b954648fe0b',
    G09 / 'evidence.sha256': '27a78959b54165840398d663b5cfa0814b9a12ec7d5d0257cecfb6b4b239d279',
    P4 / 'next/J20/evidence.sha256': '76f75eb238b2e85a4a3b902bac9b128e8e1eeec3b88b1ec0f91cda63bf504737',
    HERE / 'seed.v5.json': '362e428428d1d539f43bf2c5c13b095d5a454a8e507f99582d9d32939758abe8',
}
FILES = ['run.py', 'ledger.py', 'Probe.cs', 'Seat.cs', 'seed.v5.json']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_inputs():
    for path, pin in INPUTS.items():
        if sha(path) != pin:
            raise ValueError('input changed: ' + str(path))


check_inputs()
sys.path.insert(0, str(G09))
spec = importlib.util.spec_from_file_location('g09_tools', G09 / 'run.py')
tools = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tools)
from ledger import fixtures, audit
from oracle import require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', choices=['j23', 'j26', 'j33', 'j34', 'j35'], default='j23')
    parser.add_argument('--sha256', help='mandatory digest for a later locked five-tree candidate')
    parser.add_argument('--record', action='store_true', help='save checked J23 output in P21')
    args = parser.parse_args()
    src = TMP / ('p4-' + args.candidate) / 'Project'
    require(src.resolve(strict=True) == src, 'redirected project')
    pin = args.sha256 or tools.PIN
    if args.candidate == 'j23':
        require(pin == tools.PIN, 'J23 digest is fixed')
    else:
        require(pin != tools.PIN and not args.record, 'later candidate needs separate digest and output')
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, 'redirected work directory')
    folder = Path(tempfile.mkdtemp(prefix=args.candidate + '-', dir=WORK))
    print(folder, flush=True)
    before = tools.fingerprint(src, pin, folder)
    (folder / 'before.sha256').write_bytes(before)
    for name in FILES:
        shutil.copyfile(HERE / name, folder / name)
    try:
        cases = fixtures(folder)
        # G09's compiler takes the isolated source tree. Only our two C# files supply a Main.
        tools.compile_run(folder, 'p21')
        summary = audit(folder, cases)
    finally:
        after = tools.fingerprint(src, pin)
        (folder / 'after.sha256').write_bytes(after)
        require(after == before, 'source drift')
        check_inputs()
        for name in FILES:
            require(sha(HERE / name) == sha(folder / name), 'changed during audit: ' + name)
    copied = [p for p in folder.rglob('*') if p.is_file() and p.relative_to(folder).parts[0] in ('Assets', 'Config')]
    names = {p: p.relative_to(folder).as_posix() for p in copied}
    names.update({p: p.relative_to(P4).as_posix() for p in INPUTS})
    manifest = ''.join(f'{sha(p)}  {name}\n' for p, name in sorted(names.items(), key=lambda pair: pair[1]))
    (folder / 'inputs.sha256').write_bytes(manifest.encode())
    summary.update(candidate=args.candidate, digest=pin, inputs=sha(folder / 'inputs.sha256'),
                   sources=sum(p.suffix == '.cs' for p in copied), candidateFiles=len(before.splitlines()))
    (folder / 'summary.json').write_bytes((json.dumps(summary, indent=2) + '\n').encode())
    outputs = ['inputs.sha256', 'cases.csv', 'ledger.csv', 'summary.json']
    evidence = ''.join(f'{sha(folder / name)}  {name}\n' for name in FILES + outputs)
    (folder / 'evidence.sha256').write_bytes(evidence.encode())
    if args.candidate == 'j23':
        for name in outputs + ['evidence.sha256']:
            if args.record:
                shutil.copyfile(folder / name, HERE / name)
            require(sha(HERE / name) == sha(folder / name), 'different evidence: ' + name)
    print('PASS', summary, sha(folder / 'evidence.sha256'))


if __name__ == '__main__':
    main()
