"""Create the compact-number intermediate release without altering the first freeze."""
import argparse
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIRST = HERE.parent / 'PolishJoin'
sys.dont_write_bytecode = True
sys.path.insert(0, str(FIRST))
from join import (TMP, RUNTIME, require, sha, parent, read_overlay, manifests, verify,
                  emit, compile_player)

WORK = TMP / 'polish-join02'
PIN = 'eb00110cd11a6d6c193867e0641eaa0b1ac18f0db85215832bdf056f22efcc57'
DIGITS = RUNTIME / 'Features/report/ArtDigits.cs'
OLD = 'ebd01705e6218a242b54dac19a16d3f9aa33d7fd548104fe38b249327bbf9de4'
NEW = '5b43cdd8ada9db278d328b86f98a18facf0920564a4ed0b9e77172114beca640'


def prepare(original):
    files, records = verify(FIRST, original)
    require(len(files) == 28 and sha(records['SHA256SUMS']) == PIN and sha(files[DIGITS]) == OLD,
            'First release changed')
    edits = read_overlay(HERE.parent / 'PolishDigits02')
    require(edits.keys() == {DIGITS} and sha(edits[DIGITS]) == NEW, 'Expected only approved digit change')
    return files | edits


def main(action):
    original = parent()
    files = prepare(original)
    records = manifests(files, original)
    if action == 'freeze':
        require(not (HERE / 'overlay').exists(), 'Release already exists')
        WORK.mkdir(exist_ok=True)
        run = Path(tempfile.mkdtemp(prefix='freeze-', dir=WORK))
        print(run, flush=True)
        emit(run, files, records)
        compile_player(run, files, original)
        require(original == parent() and files == prepare(original), 'Input drift')
        emit(HERE, files, records)
    require(verify(HERE, original) == (files, records), 'Verification failed')
    require((FIRST / 'base.sha256').read_bytes() == records['base.sha256'], 'Parent mismatch')
    print('Verified 28 files, only ArtDigits.cs changed:', sha(records['SHA256SUMS']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('check', 'freeze'))
    main(parser.parse_args().action)
