"""Rebuild the combined town, market and currency revision from the pinned fifth release."""
import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOLO = HERE.parent
PREVIOUS = SOLO / 'PolishJoin05'
sys.dont_write_bytecode = True
sys.path.insert(0, str(SOLO / 'PolishJoin'))
from join import (TMP, BASE, RUNTIME, require, sha, sums, parent, read_overlay,
                  manifests, emit, verify, compile_player, merge)

WORK = TMP / 'polish-join06'
PIN = 'da364d6d706520015d35a0de2d2ff1f6b5eb625ea17f59bd14a592c2f4bdfc15'
FIRST = ('Gold', 'Portal', 'PortalArt', 'Travel', 'Result', 'Shop', 'Auction', 'Money')
SECOND = ('ZTown', 'ZMarket', 'ZFight', 'ZSettings')
THIRD = ('ButtonCore', 'ButtonOther')
FOURTH = ('TextCore', 'TextTrade', 'TextFit')
GROUPS = FIRST + SECOND + THIRD + FOURTH
Z_PARENT = WORK / 'preview-obfjcra4'
Z_RUNTIME = 'b9f7874baf30e6fcdccdfc539fc6d31df7de39d891d1f84eb1da3fad7dbec8a1'
# The button authors forked from the merged preview-umbwt31h (including Z edits).
BUTTON_BASE = '1305b09fc3d0442911b67a5546c67eb1e21867be7ffc388fa1aad491e7a8cf07'
# Keep the reviewed 21-file centering pass as the parent of the width changes.
WIDTH_BASE = '6ea22a628815f39460947f50e2bb2c7aa8f0a9ea57d5c7421a06c60da9b4464d'


def branches(original, groups):
    result = {}
    for key in groups:
        name = f'Polish{key}06'
        files = read_overlay(SOLO / name)
        require(files, f'No changes from {name}')
        for path, data in files.items():
            require(path.is_relative_to(RUNTIME), f'Outside runtime: {name}/{path}')
            require(path.suffix == '.cs' or (path.suffix == '.meta' and path.with_suffix('') in files),
                    f'Unpaired metadata: {name}/{path}')
            require(original.get(path) != data, f'Unchanged copy: {name}/{path}')
        result[name] = files
    return result


def compose(run, original, parts):
    edits = {}
    for name, files in parts.items():
        for path, data in sorted(files.items()):
            if path in edits and edits[path] != data:
                require(path in original and path.suffix == '.cs', f'New file clash: {path}')
                print('Three-way merge:', name, path, flush=True)
                data = merge(run, path, edits[path], original[path], data, name)
            require(original.get(path) != data, f'Reverted change: {path}')
            edits[path] = data
    return edits


def layer(run, prior, parts):
    # The key-label edits forked from a compiled 06 preview, not from 05.
    # Rebase on the latest portal/layout edits and preserve only the divergent
    # merge bases for replay without having to retain the temporary preview.
    upper = {n:d for n,d in parts.items() if n.startswith('PolishZ')}
    edits = compose(run, prior, {n:d for n,d in parts.items() if n not in upper})
    if not upper:
        return edits, {}
    pinned = (HERE / 'z-runtime.sha256').read_bytes() if (HERE / 'z-runtime.sha256').exists() else (Z_PARENT / 'runtime.sha256').read_bytes()
    require(sha(pinned) == Z_RUNTIME, 'Wrong secondary base')
    hashes = {Path(line[66:]):line[:64] for line in pinned.decode().splitlines()}
    newer = prior | edits
    saved = json.loads((HERE / 'z-bases.json').read_bytes()) if (HERE / 'z-bases.json').exists() else {}
    bases, exceptions = {}, {}
    for path in sorted({p for files in upper.values() for p in files}):
        require(path in hashes and path in newer and path.suffix == '.cs', f'Unknown secondary source: {path}')
        data = newer[path]
        if sha(data) != hashes[path]:
            key = path.as_posix()
            data = saved[key].encode() if key in saved else (Z_PARENT / 'Project' / path).read_bytes()
            require(sha(data) == hashes[path], f'Damaged secondary base: {path}')
            exceptions[key] = data.decode()
        bases[path] = data
    updates = compose(run, bases, upper)
    for path, data in updates.items():
        if newer[path] != bases[path] and newer[path] != data:
            print('Rebase 06 UI:', path, flush=True)
            data = merge(run, path, newer[path], bases[path], data, 'ZRebase')
        edits[path] = data
    records = {'z-runtime.sha256': pinned}
    if exceptions:
        records['z-bases.json'] = json.dumps(exceptions, ensure_ascii=False, sort_keys=True).encode()
    return edits, records


def project(run, files, original, complete, prepare=False):
    # A prepared project contains only immutable non-runtime inputs; the runtime
    # comes from the exact source bytes that passed compilation in this run.
    pinned = {Path(row[66:]): row[:64] for row in (BASE.parent / 'inputs.sha256').read_text().splitlines()}
    inputs = pinned | {p:sha(data) for p, data in files.items()}
    snapshot = {}
    for rel, digest in inputs.items():
        if prepare and rel.is_relative_to(RUNTIME):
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
        print('Prepared', run.name, sum(not rel.is_relative_to(RUNTIME) for rel in inputs), 'non-runtime inputs')
        return
    if complete:
        require({p.relative_to(run / 'Project') for p in (run / 'Project').rglob('*') if p.is_file()} == inputs.keys(), 'Unexpected project files')
    require({p:d for p,d in snapshot.items() if p.suffix == '.cs'} ==
            {p:d for p,d in (original | files).items() if p.suffix == '.cs'}, 'Mirror does not match compiled sources')
    (run / 'runtime.sha256').write_bytes(sums(snapshot))
    if complete:
        (run / 'inputs.sha256').write_bytes(''.join(f'{inputs[p]}  {p.as_posix()}\n' for p in sorted(inputs, key=lambda p:p.as_posix())).encode())
    print('Mirrored', len(snapshot), 'runtime files;', 'full inputs:' if complete else 'runtime only', len(inputs) if complete else '', flush=True)


def main(action, groups, approved, prepared):
    original = parent()
    before = read_overlay(PREVIOUS)
    require(len(before) == 39 and sha(sums(before, 'overlay/')) == PIN and
            sha((PREVIOUS / 'SHA256SUMS').read_bytes()) == PIN, 'Prior freeze changed')
    WORK.mkdir(exist_ok=True)
    if action == 'prepare':
        run = Path(tempfile.mkdtemp(prefix='freeze-', dir=WORK))
        print(run, flush=True)
        project(run, before, original, True, prepare=True)
        return
    prior = original | before
    parts = branches(prior, groups)
    approvals = sums({Path(g) / p:d for g, files in parts.items() for p,d in files.items()})
    print('Branches:', {name:len(files) for name, files in parts.items()}, flush=True)
    print('Branch digest:', sha(approvals), flush=True)
    if approved or action == 'freeze':
        require(approved == sha(approvals), 'Contributor source pins do not match')
    if prepared:
        require(action == 'freeze' and re.fullmatch('freeze-[a-z0-9_]+', prepared), 'Invalid preparation')
        run = WORK / prepared
        require(run.resolve() == run and (run / 'prepared').read_text('ascii') == PIN and not (run / 'overlay').exists(), 'Invalid or used preparation')
    else:
        run = Path(tempfile.mkdtemp(prefix=action+'-', dir=WORK))
    print(run, flush=True)
    def subset(keys):
        names = {f'Polish{key}06' for key in keys}
        return {name:files for name, files in parts.items() if name in names}

    edits, layers = layer(run, prior, subset(FIRST + SECOND))
    # Rebuild and pin each complete parent so a stale full-file edit cannot
    # silently discard a portal, currency, key-label or button change.
    for label, group, pin in [('button', THIRD, BUTTON_BASE), ('width', FOURTH, WIDTH_BASE)]:
        updates = subset(group)
        if not updates:
            continue
        manifest = sums(before | edits, 'overlay/')
        require(sha(manifest) == pin, f'{label} parent has changed')
        layers[f'{label}-base.sha256'] = manifest
        current = prior | edits
        for files in updates.values():
            for path in files:
                require(path in current and path.suffix == '.cs', f'Unknown {label} source: {path}')
        edits.update(compose(run, current, updates))
    files = before | edits
    records = manifests(files, original) | layers
    records['branches.sha256'] = approvals
    records['delta.sha256'] = sums(edits)
    print('Changed from 05:', len(edits), 'files;', 'Combined:', sha(records['SHA256SUMS']), flush=True)
    if action != 'check':
        emit(run, files, records)
        compile_player(run, files, original)
        report = json.loads((run / 'report.json').read_bytes())
        require(report['sources'] == sum(p.suffix == '.cs' for p in prior | edits) and
                not (run / 'compile.log').read_bytes(), 'Expected clean compile')
        project(run, files, original, action == 'freeze')
        if action == 'preview':
            print('Preview:', run / 'Project', sha(records['SHA256SUMS']))
            if branches(prior, groups) != parts:
                print('New edits arrived during preview: use branches.sha256 for the captured source pins')
            return
        require(parent() == original and read_overlay(PREVIOUS) == before and branches(prior, groups) == parts, 'Inputs changed during integration')
        require(not (HERE / 'overlay').exists() and not any((HERE / n).exists() for n in records), 'Refusing to overwrite release')
        emit(HERE, files, records)
    require(read_overlay(HERE) == files and all((HERE / name).read_bytes() == data for name,data in records.items()), 'Output verification failed')
    print('Verified', len(files), 'files; SHA256SUMS:', sha(records['SHA256SUMS']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'preview', 'freeze', 'check'))
    parser.add_argument('groups', nargs='*', help='Optional subset for previews: ' + ', '.join(GROUPS))
    parser.add_argument('--prepared', help='Private project staged by prepare')
    parser.add_argument('--approved', help='SHA-256 of all approved contributor hashes')
    opts = parser.parse_args()
    if opts.groups and (opts.action != 'preview' or set(opts.groups) - set(GROUPS)):
        parser.error('Only previews may specify a subset of the known groups')
    if set(opts.groups).intersection(SECOND) and not set(FIRST) <= set(opts.groups):
        parser.error('The key-label layer requires all eight primary groups')
    if set(opts.groups).intersection(THIRD) and not set(FIRST + SECOND) <= set(opts.groups):
        parser.error('The button layer requires the complete pre-button preview')
    if set(opts.groups).intersection(FOURTH) and not set(FIRST + SECOND + THIRD) <= set(opts.groups):
        parser.error('The width layer requires the complete button preview')
    main(opts.action, [g for g in GROUPS if not opts.groups or g in opts.groups], opts.approved, opts.prepared)
