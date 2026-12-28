"""Merge visual polish branches against run-battle01 and compile with the Win64 player response file."""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SOLO = HERE.parent
TMP = HERE.parents[3] / 'tmp'
BASE = TMP / 'p4-battlebuild/run-battle01/Project'
WORK = TMP / 'polish-join'
TOOL = Path('D:/Unity/2022.3.62f3/Editor/Data')
RUNTIME = Path('Assets/Campaign/Runtime')
PARENT = '36b62f7ea68ec0cd3cc7ab41ba2989b2940e45fb23a24c6acdef6eac2b55e37f'
RESPONSE = '97564bc2a8b888b74d2b2c91888791d8a1a6df6a3efe188c4bab152bdfcd6f42'
GROUPS = ('Depth', 'Motion', 'Warning', 'Hit', 'Digits', 'Hud', 'Scene', 'Town', 'Reward', 'Rail')
DIGIT_BASE = {
    RUNTIME / 'Features/report/BattleReport.cs': '4f66370660cd94fb79827af06c67806511f66bc732eda73fea376f4959c98aed',
    RUNTIME / 'Features/report/ReportHud.cs': '5d778c911dbea3e82f39193a588281620f3f096098d0cec56d472013b31c73a1',
}
ALLOWED = re.compile(r'Assets/Campaign/(?:Runtime/(?:[\w-]+/)*[\w.-]+\.cs(?:\.meta)?'
                     r'|Resources\.meta|Resources/[\w.-]+\.shader(?:\.meta)?)')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sums(files, prefix=''):
    return ''.join(f'{sha(files[p])}  {prefix}{p.as_posix()}\n' for p in sorted(files)).encode()


def parent():
    raw = (BASE.parent / 'inputs.sha256').read_bytes()
    require(sha(raw) == PARENT, 'Parent manifest changed')
    hashes = {Path(line[66:]): line[:64] for line in raw.decode().splitlines()}
    scripts = {p.relative_to(BASE): p.read_bytes() for p in (BASE / RUNTIME).rglob('*.cs')}
    require({p: sha(data) for p, data in scripts.items()} ==
            {p: h for p, h in hashes.items() if p.is_relative_to(RUNTIME) and p.suffix == '.cs'},
            'Parent runtime changed')
    return scripts


def read_overlay(folder):
    root = folder / 'overlay'
    files = {}
    require(root.resolve() == root, root)
    for p in root.rglob('*'):
        require(p.resolve() == p and not p.is_symlink() and not p.is_junction(), p)
        if p.is_file():
            rel = p.relative_to(root)
            require(ALLOWED.fullmatch(rel.as_posix()) and rel not in files, p)
            data = p.read_bytes()
            require(data.decode('utf-8-sig').strip(), p)
            files[rel] = data
    return files


def merge(run, rel, left, base, right, group):
    # Temporary inputs only. Refuse overlapping edits unless explicitly reconciled below.
    work = run / 'merges' / group / rel
    work.mkdir(parents=True)
    for name, data in (('left', left), ('base', base), ('right', right)):
        (work / name).write_bytes(data.replace(b'\r\n', b'\n'))
    result = subprocess.run(['git', 'merge-file', '-p', '--diff3', 'left', 'base', 'right'],
                            cwd=work, stdout=subprocess.PIPE)
    merged = result.stdout
    (work / 'merged').write_bytes(merged)
    require(result.returncode == 0, f'Review conflict: {work / "merged"}')
    return merged.replace(b'\n', b'\r\n') if b'\r\n' in base else merged


def collect(groups, original, required):
    branches = {}
    for name in groups:
        folder = SOLO / ('Polish' + name)
        changed = {p: data for p, data in read_overlay(folder).items() if original.get(p) != data}
        if changed:
            branches[name] = changed
        else:
            require(not required, f'No edits for {folder}')
    return branches


def combine(run, branches, original):
    files = {}
    for name, changed in branches.items():
        print(name, len(changed))
        if name == 'Digits':
            # Unlike all other branches, Digits forks from the approved Hit changes, not run-battle01.
            for p, pin in DIGIT_BASE.items():
                require(p in files and sha(files[p]) == pin, f'Wrong PolishHit base for Digits: {p}')
        for rel, data in sorted(changed.items()):
            if name == 'Digits' and rel in DIGIT_BASE:
                print('Apply Digits over pinned PolishHit', rel)
            elif rel in files and files[rel] != data:
                require(rel in original, f'New file conflict: {rel}')
                print('Three-way merge', name, rel)
                data = merge(run, rel, files[rel], original[rel], data, name)
            files[rel] = data
    return files


def manifests(files, original):
    before, changes, guids = {}, [], set()
    for rel, data in sorted(files.items()):
        text = data.decode('utf-8-sig')
        require(not re.search(r'^(?:<<<<<<< |=======|>>>>>>> |\|\|\|\|\|\|\| )', text, re.M), rel)
        if rel in original:
            before[rel] = old = original[rel]
            require(data != old, f'No effective change: {rel}')
        else:
            old = b''
            require(not (BASE / rel).exists(), f'Not a new file: {rel}')
            if rel.suffix == '.meta':
                asset = rel.with_suffix('')
                if asset == Path('Assets/Campaign/Resources'):
                    require('folderAsset: yes' in text and any(p.parent == asset for p in files), rel)
                else:
                    require(asset in files and asset not in original, rel)
                match = re.search(r'^guid: ([0-9a-f]{32})\r?$', text, re.M)
                require(match and match[1] not in guids, f'Invalid or duplicate GUID: {rel}')
                guids.add(match[1])
            else:
                require(Path(str(rel) + '.meta') in files, f'Missing asset metadata: {rel}')
            require((BASE / rel.parent).is_dir() or Path(str(rel.parent) + '.meta') in files,
                    f'Missing folder metadata: {rel.parent}')
        changes.extend(difflib.unified_diff(old.decode('utf-8-sig').splitlines(True),
                       text.splitlines(True), 'a/' + rel.as_posix() if old else '/dev/null',
                       'b/' + rel.as_posix()))
    if guids:
        for p in (BASE / 'Assets').rglob('*.meta'):
            with p.open('rb') as src:
                match = re.search(rb'^guid: ([0-9a-f]{32})', src.read(160), re.M)
            require(not match or match[1].decode() not in guids, f'GUID already used by {p}')
    return {'base.sha256': sums(before), 'changes.diff': ''.join(changes).encode(),
            'SHA256SUMS': sums(files, 'overlay/')}


def verify(folder, original):
    files = read_overlay(folder)
    require(files, f'Empty overlay: {folder}')
    records = manifests(files, original)
    for name, data in records.items():
        require((folder / name).read_bytes() == data, f'Mismatch: {folder / name}')
    return files, records


def emit(folder, files, records):
    for rel, data in files.items():
        output = folder / 'overlay' / rel
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('xb') as f:
            f.write(data)
    require(read_overlay(folder) == files, 'Staging mismatch')
    for name, data in records.items():
        with (folder / name).open('xb') as f:
            f.write(data)


def compile_player(run, files, original):
    rsp, = (BASE / 'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
    require(sha(rsp.read_bytes()) == RESPONSE, 'Player response changed')
    overlay = run / 'overlay'
    rows, seen = [], set()
    for line in rsp.read_text('utf-8-sig').splitlines():
        if line.startswith(('-out:', '-refout:')):
            continue
        if line.startswith('"Assets/'):
            rel = Path(line.strip('"'))
            require(rel in original and rel not in seen, rel)
            seen.add(rel)
            source = (overlay if rel in files else BASE) / rel
            line = f'"{source.as_posix()}"'
        rows.append(line.replace('"Library/', '"' + BASE.as_posix() + '/Library/'))
    require(seen == original.keys(), 'Player source list differs from parent')
    added = sorted(p for p in files if p.suffix == '.cs' and p not in seen)
    rows.extend(f'"{(overlay / rel).as_posix()}"' for rel in added)
    rows.append('-out:"DnfPixel.Campaign.dll"')
    (run / 'player.rsp').write_bytes(('\n'.join(rows) + '\n').encode())
    cmd = [TOOL / 'NetCoreRuntime/dotnet.exe', TOOL / 'DotNetSdkRoslyn/csc.dll', '@player.rsp']
    result = subprocess.run(cmd, cwd=run, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env=dict(os.environ, TEMP=str(run), TMP=str(run)))
    (run / 'compile.log').write_bytes(result.stdout)
    if result.stdout:
        print(result.stdout.decode('utf-8', 'replace')[:3000])
    result.check_returncode()
    report = dict(parent=PARENT, response=RESPONSE, sources=len(seen)+len(added), added=len(added),
                  replaced=len(files.keys() & original.keys()), files=len(files), exit=result.returncode,
                  hashes={name: sha((run / name).read_bytes()) for name in
                          ('SHA256SUMS', 'base.sha256', 'changes.diff', 'player.rsp',
                           'compile.log', 'DnfPixel.Campaign.dll')})
    (run / 'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


def main(action, groups):
    original = parent()
    if action in ('check', 'compile', 'replay'):
        files, records = verify(HERE, original)
        print('Verified', len(files), 'files:', sha(records['SHA256SUMS']))
        if action == 'check':
            return
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=action + '-', dir=WORK))
    print(run, flush=True)
    if action != 'compile':
        branches = collect(groups, original, action != 'preview')
        merged = combine(run, branches, original)
        if action == 'replay':
            require(files == merged, 'Contributor overlays differ from freeze')
        files, records = merged, manifests(merged, original)
    emit(run, files, records)
    if action == 'replay':
        print('Reproduced', len(files), 'files')
        return
    compile_player(run, files, original)
    if action == 'freeze':
        require(parent() == original and collect(GROUPS, original, True) == branches, 'Inputs changed')
        require(not (HERE / 'overlay').exists() and not any((HERE / n).exists() for n in records),
                'Refusing to overwrite an existing release')
        emit(HERE, files, records)
        require(verify(HERE, original) == (files, records), 'Release verification failed')
        print('Frozen:', sha(records['SHA256SUMS']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('preview', 'freeze', 'check', 'compile', 'replay'))
    parser.add_argument('groups', nargs='*', help='Preview only; branch names without Polish prefix')
    args = parser.parse_args()
    if args.groups and (args.action != 'preview' or set(args.groups) - set(GROUPS)):
        parser.error('Preview groups: ' + ', '.join(GROUPS))
    main(args.action, [g for g in GROUPS if not args.groups or g in args.groups])
