"""Merge the damage style branches, compile and freeze against run-battle01."""
import argparse
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOLO = HERE.parent
FIRST = SOLO / 'PolishJoin'
SECOND = SOLO / 'PolishJoin02'
sys.dont_write_bytecode = True
sys.path.insert(0, str(FIRST))
from join import (TMP, RUNTIME, require, sha, sums, parent, read_overlay, manifests,
                  verify, emit, compile_player)

WORK = TMP / 'polish-join03'
SOURCE = TMP / 'polish-build/run-polish01'
PIN = 'ddc848a9a0a329ff793048cf084f7ae395414271bc008de31ab1b3055f3fd942'
FIRST_PIN = 'eb00110cd11a6d6c193867e0641eaa0b1ac18f0db85215832bdf056f22efcc57'
SOURCE_PIN = '6fa54d8b984fd4ec91b15b8563e149eb79c73eabca5e2cec35049f84621750ab'
REPORT = RUNTIME / 'Features/report'
MARKET = RUNTIME / 'Features/Market'
PROFILE = RUNTIME / 'Progression'
GROUPS = {
    'PolishDigits03': {REPORT / 'ArtDigits.cs', REPORT / 'ArtDigitForms.cs',
                       REPORT / 'ArtDigitForms.cs.meta'},
    'PolishDigitHook': {REPORT / 'ReportHud.cs', MARKET / 'CharacterView.cs'},
    'PolishDigitSave': {PROFILE / 'ProfileCodec.cs',
                        PROFILE / 'DigitStyles.cs', PROFILE / 'DigitStyles.cs.meta'},
    'PolishDigitUI': {MARKET / 'ShopHud.cs', MARKET / 'DigitShopHud.cs',
                      MARKET / 'DigitShopHud.cs.meta'},
}


def pinned(folder, digest):
    files = read_overlay(folder)
    listing = (folder / 'SHA256SUMS').read_bytes()
    require(sha(listing) == digest and listing == sums(files, 'overlay/'),
            f'Prior freeze changed: {folder}')
    return files


def baseline():
    prior = pinned(FIRST, FIRST_PIN)
    compact = pinned(SECOND, PIN)
    require(prior.keys() == compact.keys() and {p for p in prior if prior[p] != compact[p]}
            == {REPORT / 'ArtDigits.cs'}, 'Expected only compact digits in intermediate version')
    return compact


def collect(compact, original):
    base = original | compact
    edits = {}
    for group, paths in GROUPS.items():
        files = read_overlay(SOLO / group)
        require(files.keys() == paths, f'{group}: missing or out of scope: {paths ^ files.keys()}')
        require(not (edits.keys() & files.keys()), f'Duplicate edit in {group}')
        for p, data in files.items():
            require(data != base.get(p), f'No effective change in {group}: {p}')
        edits.update(files)
    return edits


def rehearse(run, files, edits, original):
    # Only a runtime source mirror, for the QA drivers in isolated copies of run-polish01.
    listing = (SOURCE / 'inputs.sha256').read_bytes()
    require(sha(listing) == SOURCE_PIN, 'Prior project manifest changed')
    hashes = {Path(line[66:]): line[:64] for line in listing.decode().splitlines()
              if Path(line[66:]).is_relative_to(RUNTIME)}
    prior = {p: (SOURCE / 'Project' / p).read_bytes() for p in hashes}
    require({p: sha(data) for p, data in prior.items()} == hashes, 'Prior project drift')
    snapshot = prior | edits
    expected = {p: data for p, data in (original | files).items() if p.suffix == '.cs'}
    require({p: data for p, data in snapshot.items() if p.suffix == '.cs'} == expected,
            'Rehearsal and compilation sources differ')
    for rel, data in snapshot.items():
        dest = run / 'Project' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as out:
            out.write(data)
        require(dest.read_bytes() == data, rel)
    (run / 'runtime.sha256').write_bytes(sums(snapshot))
    (run / 'delta.sha256').write_bytes(sums(edits))


def main(action):
    original = parent()
    compact = baseline()
    if action == 'base':
        verify(FIRST, original)
        verify(SECOND, original)
        print('Verified 01 and 02:', PIN)
        return
    edits = collect(compact, original)
    files = compact | edits
    records = manifests(files, original)
    if action != 'check':
        WORK.mkdir(exist_ok=True)
        run = Path(tempfile.mkdtemp(prefix=action+'-', dir=WORK))
        print(run, flush=True)
        emit(run, files, records)
        compile_player(run, files, original)
        require(parent() == original and baseline() == compact and
                collect(compact, original) == edits, 'Inputs changed during compilation')
        if action == 'preview':
            rehearse(run, files, edits, original)
            print('Preview:', run / 'Project', sha(records['SHA256SUMS']))
            return
        require(not (HERE / 'overlay').exists() and not any((HERE / n).exists() for n in records),
                'Refusing to overwrite an existing freeze')
        emit(HERE, files, records)
    require(read_overlay(HERE) == files and all((HERE / n).read_bytes() == data
            for n, data in records.items()), 'Frozen inputs do not match')
    print('Verified', len(files), 'files:', sha(records['SHA256SUMS']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('base', 'preview', 'freeze', 'check'))
    main(parser.parse_args().action)
