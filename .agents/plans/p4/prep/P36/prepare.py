"""Offline only. Compose P22 and P30 on a pinned release tree, then run P31/P20 and both replays."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
AGENTS = HERE.parents[3]
TMP = AGENTS / 'tmp'
WORK = TMP / 'p4-prep-p36'
J26 = TMP / 'p4-j26'
DEV = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
RELEASE = '951819aa3da2fcd8b80f8c0e5279ad5de135cb62fddb27dca48c2ba01bfdb4b6'
RT = Path('Assets/Campaign/Runtime')
ENTRY = RT / 'Adventure/M4Game.cs'
P22 = PREP / 'P22/P22.patch'
P30 = PREP / 'P30/M4Game.patch'


def pins():
    for row in (HERE / 'inputs.sha256').read_text('utf8').splitlines():
        expected, name = row.split('  ', 1)
        path = AGENTS / name
        if path.resolve(strict=True) != path or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Upstream input changed: ' + name)


pins()
sys.path[:0] = [str(PREP / 'P31'), str(PREP / 'P20')]
import isolated as iso
import projects as audit
from isolated import need, digest, manifest, sha, tree, ROOTS, json_bytes


def replace_once(data, before, after):
    need(data.count(before) == 1, 'Reconcile changed context: ' + repr(before))
    return data.replace(before, after)


def command(root, *args, reject=False):
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK), TEMP=str(root.parent), TMP=str(root.parent))
    proc = subprocess.run(args, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=55)
    with (root.parent / 'commands.log').open('ab') as f:
        f.write((' '.join(map(str, args)) + '\n').encode() + proc.stdout)
    need((proc.returncode != 0) == reject, str(args) + '\n' + proc.stdout.decode('utf8', 'replace')[:1800])
    return proc.stdout


def patch(root, path, reverse=False):
    args = ['git', 'apply', '--no-index', '--whitespace=error']
    if reverse:
        args.append('--reverse')
    command(root, *args, '--check', path)
    command(root, *args, path)


def copy(source, dest, files):
    for key, checksum in files.items():
        target = dest / key
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open('xb') as stream:
            stream.write((source / key).read_bytes())
        need(digest(target) == checksum, 'Copy drift: ' + key)


def compose(run, source, original):
    out = run / 'integrated/Project'
    copy(source, out, original)
    patch(out, P22)
    # P30 targets J25. Keep the J26 town callback, and show the notice after settings/wardrobe init.
    old = b'game.ShowHomecoming = OpenHomecoming;'
    new = b'game.ShowHomecoming = first => world.OnHomecoming(first);'
    need(new in (out / ENTRY).read_bytes(), 'Review the homecoming callback before integration')
    err = command(out, 'git', 'apply', '--no-index', '--check', P30, reject=True)
    need(b'M4Game.cs' in err, 'Unexpected P30 failure')
    adapted = replace_once(P30.read_bytes(), old, new)
    path = run / 'entry.patch'
    path.write_bytes(adapted)
    patch(out, path)
    for suffix in ('cs', 'cs.meta'):
        name = 'CampaignDataFolder.' + suffix
        with (out / ENTRY.parent / name).open('xb') as stream:
            stream.write((PREP / 'P30/Runtime' / name).read_bytes())
    patch(out, HERE / 'Integration.patch')
    files = tree(out, ROOTS)
    delta = {k:v for k,v in files.items() if original.get(k) != v}
    expected = {line[6:] for line in P22.read_text('utf8').splitlines() if line.startswith('+++ b/')}
    expected |= {ENTRY.as_posix(), *(f'{ENTRY.parent.as_posix()}/CampaignDataFolder.{x}' for x in ('cs','cs.meta'))}
    need(set(delta) == expected and not original.keys() - files.keys(), 'Unexpected integration delta')
    (run / 'changes.sha256').write_bytes(manifest(delta))
    (out.parent / 'candidate.sha256').write_bytes(manifest(files))
    # Reverse only a disposable copy of the changed paths. Keep the integrated tree available for J34.
    rollback = run / 'rollback/Project'
    copy(out, rollback, delta)
    for change in (HERE / 'Integration.patch', path, P22):
        patch(rollback, change, reverse=True)
    for key in delta.keys() - original.keys():
        need(digest(rollback / key) == digest(PREP / 'P30/Runtime' / Path(key).name), key)
        (rollback / key).unlink()
    restored = {**{k:v for k,v in files.items() if k not in delta}, **tree(rollback)}
    need(restored == original, 'Reverse patch drift')
    return out, files


def events(run, source, files):
    sys.path.insert(0, str(PREP / 'P22'))
    import check as p22
    replay = run / 'events'
    copy(source, replay, {k:v for k,v in files.items() if k.startswith(RT.as_posix()+'/') and k.endswith('.cs')})
    p22.WORK = WORK
    p22.HERE = replay
    for name in ('Events.cs', 'Offline.cs'):
        (replay / name).write_bytes((PREP / 'P22' / name).read_bytes())
    # Wardrobe rendering isn't part of the offline lobby shell. Fail rather than simulate a wardrobe transition.
    with (replay / 'Offline.cs').open('ab') as f:
        f.write(b'\nnamespace DnfPixel.Adventure { public sealed partial class M4Game { '
                b'void CloseWardrobe() => throw new System.Exception("unexpected wardrobe"); } }\n')
    p22.replay(replay)
    log = (replay / 'replay.log').read_text('utf-8-sig')
    need('PASS P22 104 checks' in log, 'Incomplete P22 replay')
    return 104


def migration(run, source, pin):
    sys.path.insert(0, str(PREP.parent / 'next/G09'))
    from run import compile_run, fingerprint
    folder = run / 'migration'
    fingerprint(source, pin, folder)
    seed = PREP / 'P21/seed.v5.json'
    (folder / seed.name).write_bytes(seed.read_bytes())
    profiles = (PREP / 'P30/Checks/Profiles.cs').read_text('utf8')
    profiles = replace_once(profiles, 'closet.Save(0);', 'closet.Load(out _); closet.Save(default);')
    profiles = replace_once(profiles, 'closet.Save(++look);', 'look++; closet.Save(new WardrobeLook(look, look + 2));')
    profiles = replace_once(profiles,
        'Check(new WardrobeStore(path).Load(out _) == (slot.Id == sword ? 1 : slot.Id == archived ? 2 : 3), "wardrobe");',
        '''var savedLook = new WardrobeStore(path).Load(out _);
                int expected = slot.Id == sword ? 1 : slot.Id == archived ? 2 : 3;
                Check(savedLook.Bits == expected && savedLook.Tone == expected + 2, "W2 bits and tone");''')
    scenarios = (PREP / 'P30/Checks/Scenarios.cs').read_text('utf8')
    scenarios = replace_once(scenarios, 'new DirectoryInfo(".").Parent.Name == "p4-prep-p30"',
        'new DirectoryInfo(".").Name == "migration" && new DirectoryInfo(".").Parent.Parent.Name == "p4-prep-p36"')
    scenarios = replace_once(scenarios, '        Recovery();', '        Recovery();\n        Integrated();')
    (folder / 'Scenarios.cs').write_bytes(scenarios.encode())
    (folder / 'Profiles.cs').write_bytes(profiles.encode() + b'\n' + (HERE / 'Integrated.cs').read_bytes())
    compile_run(folder, 'p36')
    log = (folder / 'run.log').read_text('utf-8-sig')
    count = re.search(r'PASS (\d+) checks', log)
    need(count and int(count[1]) > 100 and 'PASS P36' in log, 'Incomplete migration suite')
    return int(count[1])


def validate(run, output, info):
    from release import probe
    project = output / 'Project'
    report, files = audit.inspect(project, info['prepared'])
    need(report['ok'] and not report['notes'] and report['rules_sha256'] == info['rules'], report)
    need(not any(k.startswith('Packages/' + iso.MCP) for k in files), 'MCP package survived')
    need(not any((output / 'Project' / k).exists() for k in ('.agents','Builds','Library')), 'Non-source files')
    guids = {}
    for asset in (project / 'Assets').rglob('*'):
        if asset.suffix == '.meta':
            need(asset.with_suffix('').exists(), asset)
            continue
        meta = asset.with_name(asset.name + '.meta')
        key, = re.findall(rb'(?m)^guid: ([0-9a-f]{32})\r?$', meta.read_bytes())
        need(key not in guids, asset)
        guids[key] = asset
    scene = (project / 'Assets/Scenes/Campaign.unity').read_bytes()
    refs = set(re.findall(rb'guid: ([0-9a-f]{32}), type: [^0]', scene))
    config, = re.findall(rb'combatConfig: .*guid: ([0-9a-f]{32})', scene)
    need(refs <= guids.keys() and guids[config] == project / 'Assets/Data/Campaign.json', 'Campaign scene')
    for group in info['offline']:
        if group.endswith('-Editor'):
            continue
        dll = output / 'offline' / (group + '.dll')
        with dll.open('rb') as stream:
            _, hits = probe(stream, dll.name)
        need(not hits, f'{dll.name}: {hits}')
    for args in (['export-campaign.mjs', '--verify'], ['export-campaign.mjs', '--tables', '--verify'],
                 ['export-config.mjs', '--check']):
        command(project, 'node', 'Tools/' + args[0], *args[1:])
    # Exercise real checks on a minimal disposable tree, never on the prepared project.
    bad = run / 'negative/Project'
    for folder in ROOTS:
        (bad / folder).mkdir(parents=True)
    keys = [*report['indexes'], ENTRY.as_posix(), 'Assets/Editor/BuildCampaign.cs']
    copy(project, bad, {k:files[k] for k in keys})
    before = sha(manifest(tree(bad, ROOTS)))
    need(audit.inspect(bad, before)[0]['ok'], 'Invalid audit fixture')
    lab = bad / 'Assets/Resources/P4/j56/lab'
    lab.mkdir()
    (lab / 'extra.json').write_bytes(b'{}')
    negative, _ = audit.inspect(bad, before)
    need({e['code'] for e in negative['errors']} == {'SOURCE_HASH', 'DEV_TRACE'}, negative)
    command(project, 'git', 'apply', '--no-index', '--check', P22, reject=True)
    report.update(guids=len(guids), sceneReferences=len(refs), compiledRuntimeGroups=3,
                  rejected=['SOURCE_HASH','DEV_TRACE','duplicate P22'])
    (run / 'audit.json').write_bytes(json_bytes(report))
    return files, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, help='future pinned release Project beneath .agents/tmp')
    parser.add_argument('--pin', help='independently recorded SHA-256 of sibling candidate.sha256')
    args = parser.parse_args()
    if (args.project is None) != (args.pin is None):
        parser.error('Supply --project and --pin together')
    source = iso.local(args.project or J26 / 'release/Project')
    pin = args.pin if args.project else RELEASE
    need(source.name == 'Project' and not source.is_relative_to(WORK) and pin != DEV, 'Expected release input')
    if not args.project:
        need(digest(J26 / 'candidate.sha256') == DEV, 'J26 development manifest drift')
    baseline = iso.plain(source.parent / 'candidate.sha256')
    need(digest(baseline) == pin, 'Unexpected input pin')
    original = tree(source, ROOTS)
    need(manifest(original) == baseline.read_bytes(), 'Changed upstream files')
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='run-', dir=iso.local(WORK)))
    print('P36:', run, flush=True)
    merged, files = compose(run, source, original)
    iso.WORK = run  # Only P31's offline routines run here. Its Editor guard remains intact.
    output, info = iso.prepare(merged, sha(manifest(files)))
    prepared, report = validate(run, output, info)
    print('PASS P31 compilation, P20 source audit, negative tests, scene and exports', flush=True)
    checks = dict(settings=events(run, output / 'Project', prepared),
                  migration=migration(run, output / 'Project', info['prepared']))
    need(tree(output / 'Project', ROOTS) == prepared and tree(merged, ROOTS) == files and
         tree(source, ROOTS) == original and digest(baseline) == pin, 'Tree drift')
    pins()
    result = dict(baseline=pin, originalFiles=len(original), rollback=pin, integrated=info['source'],
                  prepared=info['prepared'], rules=info['rules'], sourceAudit=report, offline=info['offline'],
                  checks=checks, unity='NOT_RUN', player='NOT_RUN', published=False,
                  logs={name:digest(run / name) for name in ('migration/run.log','events/replay.log',
                        'changes.sha256','audit.json','entry.patch')})
    (run / 'results.json').write_bytes(json_bytes(result))
    print('PASS P36', info['prepared'], checks, 'evidence:', digest(run / 'results.json'))


if __name__ == '__main__':
    main()
