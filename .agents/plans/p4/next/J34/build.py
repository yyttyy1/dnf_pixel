"""Reconstruct J34 from signed J30/Fix in an empty, private folder. Offline only."""
from pathlib import Path
import hashlib
import runpy
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
P74 = P4 / 'prep/P74'
TMP = P4.parents[1] / 'tmp'
SOURCE = TMP / 'p4-j30-fix'
WORK = TMP / 'p4-j34'
PIN = '69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389'
CANDIDATE = 'a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78'
ATLAS = P4 / 'solo/Player/Atlas/Texture2D.patch'
FINALE = P4 / 'solo/Player/Summon/Fix/FinaleStage.patch'
PATCHES = [P74/'Expedition.patch', P74/'Join.patch', ATLAS, FINALE]
if hashlib.sha256((P74/'prepare.py').read_bytes()).hexdigest() != '726425ae336bc7f29827832a7a03be2ffd24a614ec6808b3e3b7b5b1e4c38e9f':
    raise ValueError('Review changed P74')
p74 = runpy.run_path(str(P74/'prepare.py'))
from prepare import iso, RT, digest, tree, manifest, need, sha, json_bytes
base = p74['base']


def journal_stage(run, src, original):
    removed, updated = p74['release_map'](original)
    dest = run/'p4-prep-j34/Project'
    stage = {k:v for k,v in original.items() if k not in removed and k not in updated}
    base.copy(src, dest, stage)
    base.copy(iso.local(base.J26/'release/Project'), dest, updated)
    wire = runpy.run_path(str(P4/'prep/P73/wire.py'))['apply']
    # Restrict the P73 disposable staging root to this private run only.
    wire.__globals__['TMP'] = iso.local(run)
    changed, patches = wire(dest)
    need(len(changed) == 11, 'Journal delta drift')
    for name,data in patches.items():
        (run/name).write_bytes(data)
    expected = {**stage, **updated, **{k.relative_to(dest).as_posix():sha(v) for k,v in changed.items()}}
    need(tree(dest) == expected, 'Journal stage drift')
    (dest.parent/'candidate.sha256').write_bytes(manifest(expected))
    return dest, expected


def assemble(run):
    p74['verify'](P74,P74/'evidence.sha256')
    src = iso.local(SOURCE/'Project')
    original = p74['index'](SOURCE/'candidate.sha256', PIN)
    need(tree(src) == original and len(original) == 2235, 'J30/Fix drift')
    old = p74['index'](TMP/'p4-j30/candidate.sha256', p74['PIN'])
    fixed = {k:v for k,v in original.items() if old.get(k) != v}
    need(len(fixed) == 3 and manifest(fixed) == (SOURCE/'changes.sha256').read_bytes(), 'unexpected fixes')
    need(digest(ATLAS) == '139ed82aa9d221c36e8553aa3e0f88e76c66a8409e8aef4799d88f0e9f093267' and
         digest(FINALE) == '8caf25e7a9bcbb1c721dd14839c57e410bdb1ed6e6928ca29a213ac5edbfdfd2', 'Check graphics patches')
    base.WORK = iso.WORK = run
    journal, names = journal_stage(run, src, original)
    base.P22 = p74['settings_patch'](run)
    merged, before = base.compose(run, journal, names)
    touched = set()
    for patch in PATCHES:
        base.patch(merged, patch)
        touched.update(line[6:] for line in patch.read_text('utf8').splitlines() if line.startswith('+++ b/'))
    files = tree(merged)
    need(len(touched) == 5 and {k for k,v in files.items() if before.get(k) != v} == touched, 'Unexpected delta')
    need(files['Assets/Editor/PixelArtTextureImporter.cs'] == '796b697c95030a11f9d596067cfe18154b9f3d2634c52506ef0b845d323cea55' and
         files[(RT/'Features/finale/FinaleStage.cs').as_posix()] == 'e0f755876835190a2df0f7bdd5ab9164af8d6b1d8045da1bf0dd214f243b3a06', 'Unexpected graphics sources')
    undo = run/'undo/Project'
    base.copy(merged, undo, {k:files[k] for k in touched})
    for patch in reversed(PATCHES):
        base.command(merged,'git','apply','--no-index','--check',patch,reject=True)
        base.patch(undo, patch, reverse=True)
    need(tree(undo) == {k:before[k] for k in touched}, 'Rollback mismatch')
    (merged.parent/'candidate.sha256').write_bytes(manifest(files))
    out, info = iso.prepare(merged, sha(manifest(files)))
    ready, report = base.validate(run, out, info)
    need(sha(manifest(ready)) == CANDIDATE and info['prepared'] == CANDIDATE, 'J34 hash mismatch')
    need(tree(out/'Project') == ready and len(ready) == 1488 and tree(src) == original, 'Changed source')
    need(all(ready[k] == v for k,v in fixed.items()), 'Lost J30/Fix changes')
    need((out/'Project'/RT/'Adventure/QuayWorld.cs').read_bytes().count(b'bool connectedLobby =') == 1, 'Join drift')
    p74['inputs']()
    base.pins()
    (run/'delta.sha256').write_bytes(manifest({k:v for k,v in ready.items() if original.get(k)!=v}))
    (run/'removed.sha256').write_bytes(manifest({k:original[k] for k in original.keys()-ready.keys()}))
    info.update(development=PIN, journal=sha(manifest(names)), audit=report, player='NOT_RUN', published=False)
    (run/'build.json').write_bytes(json_bytes(info))
    (out/'Project').rename(run/'Project')
    (run/'candidate.sha256').write_bytes(manifest(ready))
    print('PASS J34:', run, info['prepared'], len(ready), flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--initial']:
        WORK.mkdir()
        assemble(iso.local(WORK))
    elif len(sys.argv) == 1:
        assemble(Path(tempfile.mkdtemp(dir=iso.local(WORK), prefix='r-')))
    else:
        raise SystemExit('build.py [--initial]')
