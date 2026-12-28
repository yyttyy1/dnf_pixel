"""Integrate the four encounter presentation edits without changing simulation code."""
import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOLO = HERE.parent
FOURTH = SOLO / 'PolishJoin04'
sys.dont_write_bytecode = True
sys.path.insert(0, str(SOLO / 'PolishJoin'))
from join import (TMP, BASE, RUNTIME, require, sha, sums, parent, read_overlay,
                  manifests, emit, verify, compile_player)

WORK = TMP / 'polish-join05'
PIN = '08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916'
HUD = RUNTIME / 'Adventure'
NOTICE = HUD / 'FightNotices.cs'
COMBO = HUD / 'ComboArt.cs'
META = HUD / 'ComboArt.cs.meta'
COURT = HUD / 'CourtCues.cs'
RING = HUD / 'CombatSliceView.cs'
GROUPS = {'PolishSignals05': {NOTICE}, 'PolishCombo05': {NOTICE, COMBO, META},
          'PolishBossFx05': {COURT}, 'PolishRed05': {RING}}
METHOD = re.compile(rb'^        void NoticeReport\(BattleSimulation b, NoticeSkin s\)\s*\n        \{\n.*?^        \}$', re.S | re.M)


def body(data):
    text = data.replace(b'\r\n', b'\n')
    hits = list(METHOD.finditer(text))
    require(len(hits) == 1, 'Expected exactly one NoticeReport method')
    m = hits[0]
    return text[:m.start()], m[0], text[m.end():]


def merge_notice(original, signals, combo):
    head, old, end = body(original)
    prefix, preserved, suffix = body(signals)
    left, replacement, right = body(combo)
    require(preserved == old, 'Signals edited NoticeReport')
    require((left, right) == (head, end), 'Combo edits outside NoticeReport')
    require(old != replacement and (head, end) != (prefix, suffix), 'Missing changes')
    # The last consumer of the shared plate moved to the lightweight caption.
    # Drop the old helper only when no caller remains in the merged file.
    if (prefix + replacement + suffix).count(b'NoticePlate(') == 1:
        start = prefix.index(b'        void NoticePlate(')
        stop = prefix.index(b'        void FightNotices(', start)
        block = prefix[start:stop]
        require(block in head and block.rstrip().endswith(b'\n        }'), 'Edited plate helper')
        prefix = prefix[:start] + prefix[stop:]
    merged = prefix + replacement + suffix
    require(body(merged) == (prefix, replacement, suffix), 'Method merge mismatch')
    return merged.replace(b'\n', b'\r\n') if b'\r\n' in signals else merged


def branches():
    parts = {}
    for name, targets in GROUPS.items():
        files = read_overlay(SOLO / name)
        require(files.keys() == targets, f'{name} unexpected/missing: {files.keys() ^ targets}')
        parts[name] = files
    return parts


def compose(before, parts):
    signals, combo = parts['PolishSignals05'], parts['PolishCombo05']
    merged = merge_notice(before[NOTICE], signals[NOTICE], combo[NOTICE])
    files = before | parts['PolishBossFx05'] | parts['PolishRed05'] | combo | {NOTICE: merged}
    require({p for p in before if files[p] != before[p]} == {NOTICE, COURT, RING}, 'Changed scope')
    require(files.keys() - before.keys() == {COMBO, META}, 'New resource mismatch')
    return files


def project(run, files, original, complete, prepare=False):
    # Materialize ordinary files only; do not link the QA project to any prior build.
    pinned = {Path(row[66:]): row[:64] for row in (BASE.parent / 'inputs.sha256').read_text().splitlines()}
    inputs = pinned | {p:sha(data) for p, data in files.items()}
    snapshot = {}
    for rel, digest in inputs.items():
        if prepare and rel in (NOTICE, RING, COURT):
            continue
        if not complete and not rel.is_relative_to(RUNTIME):
            continue
        dest = run / 'Project' / rel
        if not dest.exists():
            data = files[rel] if rel in files else (BASE / rel).read_bytes()
            require(sha(data) == digest, f'Input drift: {rel}')
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as f:
                f.write(data)
        data = dest.read_bytes()
        require(sha(data) == digest, f'Readback mismatch: {rel}')
        if rel.is_relative_to(RUNTIME):
            snapshot[rel] = data
    if prepare:
        (run / 'prepared').write_text(PIN, encoding='ascii')
        print('Prepared', run.name, len(inputs)-3, 'unchanged inputs')
        return
    if complete:
        require({p.relative_to(run / 'Project') for p in (run / 'Project').rglob('*') if p.is_file()} == inputs.keys(), 'Unexpected project files')
    require({p:d for p,d in snapshot.items() if p.suffix == '.cs'} ==
            {p:d for p,d in (original | files).items() if p.suffix == '.cs'}, 'Mirror does not match compiled sources')
    (run / 'runtime.sha256').write_bytes(sums(snapshot))
    if complete:
        (run / 'inputs.sha256').write_bytes(''.join(f'{inputs[p]}  {p.as_posix()}\n' for p in sorted(inputs, key=lambda p:p.as_posix())).encode())
    print('Mirrored', len(snapshot), 'runtime files;', 'full inputs:' if complete else 'runtime only', len(inputs) if complete else '', flush=True)


def main(action, approved, prepared):
    original = parent()
    if action == 'base':
        before, prev = verify(FOURTH, original)
    else:
        before = read_overlay(FOURTH)
        prev = {n:(FOURTH / n).read_bytes() for n in ('SHA256SUMS', 'base.sha256')}
        require(prev['SHA256SUMS'] == sums(before, 'overlay/'), 'Prior sources changed')
    require(len(before) == 37 and sha(prev['SHA256SUMS']) == PIN, 'Prior freeze changed')
    body(before[NOTICE])
    if action == 'base':
        print('Verified parent and prior freeze:', PIN)
        return
    WORK.mkdir(exist_ok=True)
    if action == 'prepare':
        run = Path(tempfile.mkdtemp(prefix='freeze-', dir=WORK))
        print(run, flush=True)
        project(run, before, original, True, prepare=True)
        return
    parts = branches()
    sources = {Path(g) / p:d for g, files in parts.items() for p,d in files.items()}
    approvals = sums(sources)
    print(approvals.decode(), 'Branch digest:', sha(approvals), flush=True)
    if approved or action == 'freeze':
        require(approved == sha(approvals), 'Contributor source pins do not match')
    files = compose(before, parts)
    records = manifests(files, original)
    require(prev['base.sha256'] == records['base.sha256'], 'Parent runtime scope mismatch')
    if action != 'check':
        if prepared:
            require(action == 'freeze' and re.fullmatch('freeze-[a-z0-9_]+', prepared), 'Invalid preparation')
            run = WORK / prepared
            require(run.resolve() == run and (run / 'prepared').read_text('ascii') == PIN and not (run / 'overlay').exists(), 'Invalid or used preparation')
        else:
            run = Path(tempfile.mkdtemp(prefix=action+'-', dir=WORK))
        print(run, flush=True)
        emit(run, files, records)
        (run / 'branches.sha256').write_bytes(approvals)
        (run / 'delta.sha256').write_bytes(sums({p:d for p,d in files.items() if before.get(p) != d}))
        compile_player(run, files, original)
        report = json.loads((run / 'report.json').read_bytes())
        require(report['sources'] == 269 and not (run / 'compile.log').read_bytes(), 'Expected clean 269 source compile')
        project(run, files, original, action == 'freeze')
        require(parent() == original and read_overlay(FOURTH) == before and branches() == parts, 'Inputs changed during integration')
        if action == 'preview':
            print('Preview:', run / 'Project', sha(records['SHA256SUMS']))
            return
        records['branches.sha256'] = approvals
        require(not (HERE / 'overlay').exists() and not any((HERE / n).exists() for n in records), 'Refusing to overwrite release')
        emit(HERE, files, records)
    require(read_overlay(HERE) == files and all((HERE / name).read_bytes() == data for name,data in records.items()) and
            (HERE / 'branches.sha256').read_bytes() == approvals, 'Output verification failed')
    print('Verified', len(files), 'files; SHA256SUMS:', sha(records['SHA256SUMS']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('base', 'prepare', 'preview', 'freeze', 'check'))
    parser.add_argument('--prepared', help='Private project staged by prepare')
    parser.add_argument('--approved', help='SHA-256 of all approved contributor hashes')
    opts = parser.parse_args()
    main(opts.action, opts.approved, opts.prepared)
