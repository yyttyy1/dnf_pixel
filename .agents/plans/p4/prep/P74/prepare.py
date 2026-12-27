"""Build the non-development J30 source and its P31 isolated counterpart. Offline only."""
import argparse
import hashlib
import os
from pathlib import Path
import runpy
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
AGENTS = HERE.parents[3]
TMP = AGENTS / 'tmp'
WORK = TMP / 'p4-prep-p74'
J30 = TMP / 'p4-j30/Project'
PIN = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'


def verify(root, path):
    for line in path.read_text('utf8').splitlines():
        key, name = line.split('  ', 1)
        f = root / name
        if f.resolve(strict=True) != f or hashlib.sha256(f.read_bytes()).hexdigest() != key:
            raise ValueError('Changed input: ' + name)


def inputs():
    verify(AGENTS, HERE / 'inputs.sha256')
    verify(PREP / 'P73', PREP / 'P73/evidence.sha256')


inputs()
sys.path.insert(0, str(PREP / 'P36'))
import prepare as base
from prepare import iso, RT, ROOTS, digest, need, tree, manifest, sha, json_bytes, replace_once as once


def index(path, pin):
    data = iso.plain(iso.local(path)).read_bytes()
    need(sha(data) == pin, 'Unexpected input: ' + str(path))
    return {k:v for v,k in (line.split('  ',1) for line in data.decode().splitlines())}


def release_map(original):
    # Only the two stripped look indexes differ; never carry J26 scripts/maps into J30.
    dev = index(base.J26 / 'candidate.sha256', base.DEV)
    pub = index(base.J26 / 'release/candidate.sha256', base.RELEASE)
    removed = dev.keys() - pub.keys()
    updated = {k:v for k,v in pub.items() if v != dev.get(k)}
    prefix = 'Assets/Resources/P4/j56/'
    need(len(removed) == 11 and all(k.startswith(prefix + 'lab/') or k == prefix+'lab.meta' for k in removed), removed)
    need(set(updated) == {prefix+x+'/index.json' for x in ('swordsman','summoner')}, updated)
    need(all(original[k] == dev[k] for k in removed | updated.keys()), 'J30 atlas drift')
    return removed, updated


def settings_patch(run):
    data = (PREP / 'P22/P22.patch').read_text('utf8')
    data = once(data, '                 if (room.Fighting) { room.Return(); Fence(); }',
                '                 if (openingExpedition) { StopExpedition(); Fence(); }')
    data = once(data, 'lobbySession?.Active==true ?',
                'lobbySession?.Active==true || openingExpedition || world.Party!=null ?')
    path = run / 'settings.patch'
    path.write_bytes(data.encode())
    return path


def journal_stage(run, src, original):
    removed, updated = release_map(original)
    dest = run / 'journal/Project'
    base.copy(src, dest, {k:v for k,v in original.items() if k not in removed and k not in updated})
    base.copy(iso.local(base.J26 / 'release/Project'), dest, updated)
    changed, patches = runpy.run_path(str(PREP / 'P73/wire.py'))['apply'](dest)
    need(len(changed) == 11, 'Journal delta drift')
    for name, data in patches.items():
        (run / name).write_bytes(data)
    expected = {k:v for k,v in original.items() if k not in removed}
    expected.update(updated)
    expected.update({k.relative_to(dest).as_posix():sha(v) for k,v in changed.items()})
    need(tree(dest, ROOTS) == expected, 'Journal stage drift')
    (dest.parent / 'candidate.sha256').write_bytes(manifest(expected))
    return dest, expected


def build(run, src, original, fix_join=False):
    base.WORK = run
    journal, names = journal_stage(run, src, original)
    base.P22 = settings_patch(run)
    merged, before = base.compose(run, journal, names)
    patches = [HERE/'Expedition.patch']
    touched = [(RT / 'Adventure' / (k+'.cs')).as_posix() for k in ('CampaignDataFolder','ExpeditionLedger')]
    if fix_join:
        patches.append(HERE/'Join.patch')
        touched.append((RT/'Adventure/QuayWorld.cs').as_posix())
    for patch in patches:
        base.patch(merged, patch)
    files = {**before, **{k:digest(merged/k) for k in touched}}
    need(tree(merged, ROOTS) == files, 'Migration delta drift')
    undo = run / 'undo/Project'
    base.copy(merged, undo, {k:files[k] for k in touched})
    for patch in reversed(patches):
        base.patch(undo, patch, reverse=True)
    need(tree(undo) == {k:before[k] for k in touched}, 'Migration rollback drift')
    src_pin = sha(manifest(files))
    (merged.parent/'candidate.sha256').write_bytes(manifest(files))
    print('J30 + P73 + P36 + expedition:', src_pin, len(files), flush=True)
    iso.WORK = run
    prepared, info = iso.prepare(merged, src_pin)
    ready, audit = base.validate(run, prepared, info)
    need(tree(merged, ROOTS) == files and tree(prepared/'Project', ROOTS) == ready, 'Output drift')
    need(tree(src,ROOTS) == original, 'Input drift')
    inputs()
    base.pins()
    (run/'delta.sha256').write_bytes(manifest({k:v for k,v in files.items() if original.get(k)!=v}))
    (run/'removed.sha256').write_bytes(manifest({k:original[k] for k in original.keys()-files.keys()}))
    (prepared/'candidate.sha256').write_bytes(manifest(ready))
    # Both paths are freshly allocated, under the validated disposable output root.
    for src_path, dest in ((merged,run/'Project'), (prepared,run/'prepared')):
        need(iso.local(src_path).resolve().is_relative_to(run) and dest.resolve().parent == run and
             not dest.exists(), 'Unsafe destination')
        src_path.rename(dest)
    (run/'candidate.sha256').write_bytes(manifest(files))
    info.update(development=PIN, journal=sha(manifest(names)), audit=audit, player='NOT_RUN', published=False)
    (run/'build.json').write_bytes(json_bytes(info))
    print('PASS P31 P20 J30 release sources:', info['prepared'], len(ready), flush=True)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='New folder under .agents/tmp/p4-prep-*/')
    parser.add_argument('--fix-join',action='store_true',help='Include the J34 F1-during-expedition handshake fix')
    parser.add_argument('--project', type=Path, default=J30, help='A byte-identical J30 Project with adjacent candidate.sha256')
    args = parser.parse_args()
    src = iso.local(args.project)
    original = index(src.parent/'candidate.sha256', PIN)
    need(src.name == 'Project' and tree(src, ROOTS) == original, 'Input is not the frozen J30 project')
    if args.out:
        run = Path(os.path.abspath(args.out))
        need(run.is_relative_to(TMP) and len(run.relative_to(TMP).parts) >= 2 and
             run.relative_to(TMP).parts[0].startswith('p4-prep-') and not run.is_relative_to(src) and
             all(n.casefold()!='project' for n in run.relative_to(TMP).parts), 'Invalid output')
        iso.local(run.parent)
        run.mkdir()
    else:
        WORK.mkdir(exist_ok=True)
        run = Path(tempfile.mkdtemp(prefix='run-',dir=iso.local(WORK)))
    print('P74:', iso.local(run), flush=True)
    build(run,src,original,args.fix_join)


if __name__ == '__main__':
    main()
