"""Build a new private cumulative copy. The --project source is always read-only."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
from join import ADV, GAME, HERE, PREP, RT, TMP, WORK, bump, common, markers, module

merge = module('../next/J43/merge.py')
merge.WORK = WORK
merge.SRC = TMP/'p4-j30/Project'
PIN = {
    'J30': 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c',
    'P78': 'f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50',
    'P80': 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0',
}
TREES = {'Assets','Config','Packages','ProjectSettings','Tools'}


def need(condition, detail):
    if not condition:
        raise ValueError(str(detail))


def digest(raw):
    return sha256(raw).hexdigest()


def fresh(destination):
    if not destination:
        return Path(tempfile.mkdtemp(prefix='run-', dir=WORK)) / 'Project'
    p = destination.absolute()
    need(p.resolve() == p and p.is_relative_to(WORK) and p.name == 'Project' and p.parent != WORK, p)
    p.parent.mkdir(parents=True, exist_ok=False)
    return p


def snapshot(project, label, pin=None):
    """Store each file once by hash; all stage indexes are complete and independent."""
    blob = project.parent / 'objects.zip'
    index = project.parent / (label + '.sha256')
    need(not index.exists(), index)
    rows = {}
    with zipfile.ZipFile(blob,'a',compression=zipfile.ZIP_STORED) as archive:
        seen = set(archive.namelist())
        for folder in sorted(TREES):
            tree = project / folder
            need(tree.is_dir() and tree.resolve() == tree, tree)
            for path in tree.rglob('*'):
                need(not path.is_symlink() and not path.is_junction(), path)
                if path.is_file():
                    raw = path.read_bytes()
                    key = digest(raw)
                    rows[path.relative_to(project).as_posix()] = key
                    if key not in seen:
                        archive.writestr(key, raw)
                        seen.add(key)
    data = merge.manifest(rows)
    actual = digest(data)
    if pin:
        need(actual == pin, f'{label} drift {actual} vs {pin}')
    index.write_bytes(data)
    line = f'{actual}  {label}.sha256'
    with (project.parent/'stages.sha256').open('ab') as file:
        file.write((line+'\n').encode())
    print(label, len(rows), actual, flush=True)
    return data


def restore(index, destination=None):
    """Never rewind in place. Reconstruct only a clean sibling, verifying manifest and payload."""
    index = index.absolute()
    need(index.resolve(strict=True) == index and index.is_relative_to(WORK), index)
    data = index.read_bytes()
    stages = merge.index((index.parent/'stages.sha256').read_bytes())
    need(stages.get(index.name) == digest(data), 'unknown stage or corrupt manifest')
    rows = merge.index(data)
    need(merge.manifest(rows) == data and len(rows) > 2200, 'bad manifest')
    for name, key in rows.items():
        path = Path(name)
        need(not path.drive and not path.is_absolute() and '..' not in path.parts and ':' not in name
             and path.parts[0] in TREES and re.fullmatch('[a-f0-9]{64}',key), name)
    dest = fresh(destination)
    with zipfile.ZipFile(index.parent/'objects.zip') as archive:
        for name, key in rows.items():
            payload = archive.read(key)
            need(digest(payload) == key, name)
            target = dest / name
            target.parent.mkdir(exist_ok=True,parents=True)
            with target.open('xb') as writer:
                writer.write(payload)
    need(merge.fingerprint(dest) == data, 'rollback mismatch')
    print('RESTORED', index.name, digest(data), dest, flush=True)
    return dest


def check_stage(p, version, label, ports):
    startup = (p/GAME).read_text('utf8')
    need(all(startup.count(m) == 1 for m in markers(version)), 'mixed save versions')
    need(startup.count('world?.Ferries.Close();') == 1 and startup.count('DrawMistStage()') == 1,
         'conflicting shared scene hooks')
    code = '\n'.join(s.read_text('utf-8-sig') for s in (p/RT).rglob('*.cs'))
    for n, route in enumerate(('Mist','Lantern','Mirror')):
        need(code.count('partial void Register'+route+'()') == 1 + int(n < ports), route)
    need('FerrySolo => Party == null;' in code and 'HuntPending || EndingRetry' in code,
         'J44 party guard or P78 reward gate missing')
    merge.compile_campaign(p)
    for suffix in ('log', 'rsp'):
        (p.parent/f'{label}.compile.{suffix}').write_bytes((p.parent/f'compile.{suffix}').read_bytes())
    return snapshot(p, label)


def build(source, out, until, maps_only, extras, modes):
    src = source.absolute()
    need(src.resolve(strict=True) == src and src.is_relative_to(TMP) and src.name == 'Project', src)
    need({p.name for p in src.iterdir()} == TREES, 'expected five source trees only')
    expected = merge.fingerprint(src)
    start = next((k for k,v in PIN.items() if digest(expected) == v), None)
    need(start, 'expected pinned J30, P78 or P80 project')
    need(digest((merge.SRC.parent/'candidate.sha256').read_bytes()) == PIN['J30'], 'J30 baseline drift')
    p = fresh(out)
    print('P88', p, flush=True)
    need(merge.fingerprint(src, p) == expected, 'source changed while copying')
    snapshot(p, start, PIN[start])
    if start == 'J30':
        module('P78/join.py').apply(p)
        snapshot(p, 'P78', PIN['P78'])
    if start != 'P80':
        module('P80/join.py').apply(p)
        snapshot(p, 'P80', PIN['P80'])
    if modes:
        module('P80/modes.py').apply(p)
        snapshot(p, 'V12-Modes')
    common(p, 13)
    snapshot(p, 'Common13')
    module('P83/install.py').apply(p)
    final = check_stage(p, 13, 'V13', 1)
    if until >= 14:
        bump(p,13,14)
        module('P84/join.py').apply(p)
        final = check_stage(p, 14, 'V14', 2)
    if until == 15:
        v15 = module('P85/join.py')
        if not maps_only:
            need(hasattr(v15, 'apply'), 'P85.apply pending; V14 is the last complete step')
        bump(p,14,15)
        if maps_only:
            v15.install_mirror(p)
            v15.install_review(p)
        else:
            v15.apply(p)
        if extras:
            module('P89/wire.py').apply(p,15)
            module('P90/wire.py').apply(p)
        label = ('V15-Maps' if maps_only else 'V15') + ('-Archives' if extras else '')
        final = check_stage(p, 15, label, 3)
    need(merge.fingerprint(src) == expected, 'source changed during build')
    need(merge.fingerprint(p) == final, 'untracked changes after checks')
    (p.parent/'candidate.sha256').write_bytes(final)
    return p


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--project', type=Path, default=merge.SRC)
    cli.add_argument('--out', type=Path, help='new p4-prep-p88/<run>/Project')
    cli.add_argument('--until', type=int, choices=(13,14,15),default=15)
    cli.add_argument('--maps-only', action='store_true', help='Use P48 + review only instead of P85.apply')
    cli.add_argument('--extras', action='store_true', help='Add P89 and P90 after V15')
    cli.add_argument('--modes', action='store_true', help='Add P79, P81 and P82 after P80')
    cli.add_argument('--restore', type=Path, help='Reconstruct a previous stage as a new private Project')
    args = cli.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, 'redirected output')
    if args.restore:
        restore(args.restore, args.out)
    else:
        need(args.until == 15 or not (args.extras or args.maps_only), 'V15-only options')
        build(args.project, args.out, args.until, args.maps_only, args.extras, args.modes)
