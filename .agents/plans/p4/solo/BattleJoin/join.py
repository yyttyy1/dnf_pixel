"""Merge the battle preview sources and compile against run-town02, read only."""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
SOLO = HERE.parent
TMP = HERE.parents[3] / 'tmp'
BASE = TMP / 'p4-townbuild/run-town02/Project'
WORK = TMP / 'p4-battlejoin'
TOOL = Path('D:/Unity/2022.3.62f3/Editor/Data')
RUNTIME = Path('Assets/Campaign/Runtime')
PARENT = 'c11f9558fb9b75ab2443ad3d0f700b3e6b656b35c2b912deb65bbf37a7857a98'
RESPONSE = 'ed227a7fb1d6d7c022489ed8806e041fe1ec5904673709a4056d36e9e23050fc'
LOOK = ('Forge', 'Grove', 'Neon', 'FightRead', 'FightIcons', 'FightNotices')
OWNERS = {
    'BattleHud': ('Adventure/FightHudSkin.cs', 'Adventure/CampaignHud.cs', 'Adventure/M4Game.cs'),
    'BattleMotion': ('Features/j50/LayeredHeroSprites.cs',),
    'BattleAnchor': ('Adventure/CombatSliceView.cs', 'Features/hero/HeroMobilityArt.cs',
                     'Features/finale/FinaleStage.cs', 'Features/monsterfx/MonsterSkillFx.cs'),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sums(files, prefix=''):
    return ''.join(f'{sha(files[p])}  {prefix}{p.as_posix()}\n' for p in sorted(files)).encode()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parent():
    scripts = {p.relative_to(BASE): p.read_bytes() for p in (BASE / RUNTIME).rglob('*.cs')}
    require(sha(sums(scripts)) == PARENT, 'run-town02 runtime differs')
    return scripts


def sources(groups):
    paths = {RUNTIME / 'Adventure' / (name + '.cs'): SOLO / 'BattleLook' / (name + '.cs')
             for name in LOOK} if 'BattleHud' in groups else {}
    for group in groups:
        folder = SOLO / group
        expected = set(OWNERS[group])
        actual = {p.relative_to(folder).as_posix() for p in folder.rglob('*.cs')}
        require(actual == expected, f'{group} inputs differ: {actual ^ expected}')
        for name in expected:
            dest = RUNTIME / name
            require(dest not in paths, f'Overlapping contribution: {dest}')
            paths[dest] = folder / name
    return paths


def metadata(rel):
    guid = uuid.uuid5(uuid.NAMESPACE_URL, 'dnfpixel/campaign/battle/' + rel.as_posix()).hex
    return f'fileFormatVersion: 2\nguid: {guid}\n'.encode()


def assemble(groups, original):
    files = {}
    for rel, source in sources(groups).items():
        files[rel] = source.read_bytes()
        if rel not in original:
            files[rel.with_suffix('.cs.meta')] = metadata(rel)
    return files


def manifests(files, original):
    before, changes, guids = {}, [], set()
    for rel in sorted(files):
        data = files[rel]
        require(rel.is_relative_to(RUNTIME), rel)
        if rel.suffix == '.cs':
            require(data.decode('utf-8-sig').strip(), rel)
            if rel in original:
                before[rel] = old = original[rel]
                require(old != data, f'Unchanged source: {rel}')
                changes.extend(difflib.unified_diff(old.decode('utf-8-sig').splitlines(True),
                    data.decode('utf-8-sig').splitlines(True), 'a/' + rel.as_posix(), 'b/' + rel.as_posix()))
            else:
                require((BASE / rel).parent.is_dir() and not (BASE / rel).exists(), rel)
                require(rel.with_suffix('.cs.meta') in files, f'Missing metadata: {rel}')
        else:
            script = rel.with_suffix('')
            require(rel.name.endswith('.cs.meta') and script in files and script not in original, rel)
            require(not (BASE / rel).exists() and data == metadata(script), rel)
            guid = re.search(rb'guid: ([0-9a-f]{32})', data)[1]
            require(guid not in guids, f'Duplicate GUID: {rel}')
            guids.add(guid)
    if guids:
        for path in (BASE / 'Assets').rglob('*.meta'):
            with path.open('rb') as src:
                match = re.search(rb'guid: ([0-9a-f]{32})', src.read(160))
            require(not match or match[1] not in guids, f'Existing GUID: {path}')
    return {'base.sha256': sums(before), 'changes.diff': ''.join(changes).encode(),
            'SHA256SUMS': sums(files, 'overlay/')}


def emit(folder, files, records):
    for rel, data in files.items():
        output = folder / 'overlay' / rel
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(data)
    for name, data in records.items():
        (folder / name).write_bytes(data)


def verify(folder, original):
    overlay = folder / 'overlay'
    files = {p.relative_to(overlay): p.read_bytes() for p in overlay.rglob('*') if p.is_file()}
    require(files, f'Empty overlay: {folder}')
    records = manifests(files, original)
    for name, data in records.items():
        require((folder / name).read_bytes() == data, f'Checksum or diff mismatch: {folder / name}')
    return files, records


def compile_overlay(run, files, original):
    # Use the exact Windows Player defines, source generators, references and compiler.
    rsp, = (BASE / 'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
    require(sha(rsp.read_bytes()) == RESPONSE, 'Unexpected response file')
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
    require(seen == original.keys(), 'Player sources differ from parent')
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
    report = dict(parent=PARENT, response=RESPONSE, sources=len(seen)+len(added),
                  added=len(added), replaced=len(files)-2*len(added), exit=result.returncode,
                  hashes={name: sha((run / name).read_bytes()) for name in
                          ('SHA256SUMS', 'base.sha256', 'changes.diff', 'player.rsp',
                           'compile.log', 'DnfPixel.Campaign.dll')})
    (run / 'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


def main(action):
    original = parent()
    if action in ('check', 'compile', 'replay'):
        files, records = verify(HERE, original)
        print('Verified', len(files), 'files, SHA256SUMS:', sha(records['SHA256SUMS']))
        if action == 'check':
            return
    else:
        groups = {'hud': ('BattleHud',), 'motion': ('BattleMotion', 'BattleAnchor')}.get(action, OWNERS)
        files = assemble(groups, original)
        records = manifests(files, original)
    if action == 'replay':
        rebuilt = assemble(OWNERS, original)
        require(rebuilt == files, 'Contributor sources differ from the frozen release')
        files = rebuilt
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=action + '-', dir=WORK))
    print(run, flush=True)
    emit(run, files, records)
    require(verify(run, original) == (files, records), 'Staging write failed')
    if action == 'replay':
        print('Reproduced', len(files), 'files from contributor sources')
        return
    compile_overlay(run, files, original)
    if action == 'freeze':
        require(parent() == original and assemble(OWNERS, original) == files, 'Inputs changed during compile')
        require(not (HERE / 'overlay').exists() and not any((HERE / n).exists() for n in records),
                'Refusing to overwrite an existing release')
        emit(HERE, files, records)
        require(verify(HERE, original) == (files, records), 'Release verification failed')
        print('Frozen:', sha(records['SHA256SUMS']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('hud', 'motion', 'preview', 'freeze', 'check', 'compile', 'replay'))
    main(parser.parse_args().action)
