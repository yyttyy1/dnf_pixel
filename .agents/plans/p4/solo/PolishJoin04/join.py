"""Swap only the approved spacing renderer into the frozen six-style overlay."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOLO = HERE.parent
THIRD = SOLO / 'PolishJoin03'
SPACING = SOLO / 'PolishSpacing04'
sys.dont_write_bytecode = True
sys.path.insert(0, str(SOLO / 'PolishJoin'))
from join import (TMP, RUNTIME, require, sha, parent, read_overlay, manifests,
                  emit, verify, compile_player)

WORK = TMP / 'polish-join04'
DIGITS = RUNTIME / 'Features/report/ArtDigits.cs'
PIN = 'ddbc78c5ccc53066fa3e4a6caae04d140b6436fde9ae5c40678a42ee5f0cbf45'


def preview(run, files, original):
    spec = importlib.util.spec_from_file_location('third', THIRD / 'join.py')
    third = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(third)
    first = third.pinned(third.FIRST, third.FIRST_PIN)
    delta = {p: data for p, data in files.items() if first.get(p) != data}
    third.rehearse(run, files, delta, original)


def main(action, approved):
    original = parent()
    before, old = verify(THIRD, original)
    require(len(before) == 37 and sha(old['SHA256SUMS']) == PIN, 'Prior freeze changed')
    edits = read_overlay(SPACING)
    require(edits.keys() == {DIGITS} and edits[DIGITS] != before[DIGITS], 'Expected spacing edit only')
    digit_hash = sha(edits[DIGITS])
    if action == 'freeze' or approved:
        require(approved == digit_hash, 'Unapproved spacing change: ' + digit_hash)
    files = before | edits
    records = manifests(files, original)
    require(records['base.sha256'] == old['base.sha256'], 'Runtime parent mismatch')
    if action != 'check':
        WORK.mkdir(exist_ok=True)
        run = Path(tempfile.mkdtemp(prefix=action+'-', dir=WORK))
        print(run, flush=True)
        emit(run, files, records)
        compile_player(run, files, original)
        report = json.loads((run / 'report.json').read_bytes())
        require(report['sources'] == 268 and not (run / 'compile.log').read_bytes(), 'Expected a clean player compile')
        require(parent() == original and read_overlay(THIRD) == before and read_overlay(SPACING) == edits,
                'Inputs changed during compilation')
        if action == 'preview':
            preview(run, files, original)
            print('Preview:', run / 'Project', digit_hash)
            return
        require(not (HERE / 'overlay').exists() and not any((HERE / n).exists() for n in records),
                'Refusing to overwrite a release')
        emit(HERE, files, records)
    require(read_overlay(HERE) == files and all((HERE / name).read_bytes() == data
            for name, data in records.items()), 'Frozen release mismatch')
    print('Verified 37 files; ArtDigits.cs:', digit_hash, 'SHA256SUMS:', sha(records['SHA256SUMS']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('preview', 'freeze', 'check'))
    parser.add_argument('--approved', help='Final ArtDigits.cs SHA-256 (required for freeze)')
    opts = parser.parse_args()
    main(opts.action, opts.approved)
