"""Audit a pinned five-directory source tree; no Unity compilation or Player claims."""
import argparse
import json
import re
import stat
from pathlib import Path
from release import HERE, TEMP, base, manifest, residual, sha

INPUT = ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools')
J23 = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
J50 = TEMP / 'p4-j50/run-6xsufltr'
PINS = {
    'release': ('2ca6803a215a05d73e4f30c95846cd46b3e453e6c5c31f5032c96169cc191533',
                '4316587684c422682258060d4139e45200dd997776368cafa94378909d075610'),
    'development': ('787cbd61579be7fb64e703cfee5fabf7c81e0ffc36f3f37d06f04bfec92a356b',
                    'e3e3d1a78821e2b269ef831a669a713fed700968574f10dce5e8874bb3979edf')
}
ART = 'Assets/Resources/P4/'
ACTORS = ('swordsman', 'summoner')
STANDING = {ART+f'j56/{actor}/index.json' for actor in ACTORS}
DEV_FIELDS = {'grip', 'off', 'key', 'sheet', 'gripMain', 'gripOff', 'inspect'}


def pinned(path, checksum):
    raw = path.read_bytes()
    if sha(raw) != checksum:
        raise ValueError('Upstream manifest differs: ' + path.name)
    return {name: digest for digest, name in base.rows(raw)}


def inventory(root):
    files, dirs = {}, set()

    def visit(path):
        info = path.lstat()
        if base.special(info):
            raise ValueError('Special path: ' + path.name)
        rel = path.relative_to(root).as_posix()
        if stat.S_ISDIR(info.st_mode):
            dirs.add(rel)
            for child in path.iterdir():
                visit(child)
        else:
            with path.open('rb') as fp:
                files[rel] = base.digest(fp)

    if base.special(root.lstat()):
        raise ValueError('Special root')
    for name in INPUT:
        visit(root/name)
    return files, dirs


def index(data, actor, standing):
    doc = json.loads(data)
    if doc['actor'] != actor or not doc['clips']:
        raise ValueError('Invalid actor/clips')
    if standing and [c['id'] for c in doc['clips']] != ['angled', 'right', 'back', 'left', 'front']:
        raise ValueError('Expected only five standing views')
    frames = [f for clip in doc['clips'] for f in clip['frames']]
    if not frames or any(not isinstance(f, dict) for f in frames):
        raise ValueError('Invalid frames')
    return dict(frames=len(frames), debug_frames=sum(bool(DEV_FIELDS & f.keys()) for f in frames),
                debug_fields=sorted(set().union(*(DEV_FIELDS & f.keys() for f in frames))))


def inspect(root, pin):
    files, dirs = inventory(root)
    errors, notes, books = [], [], {}
    digest = sha(manifest(files))
    if digest != pin:
        errors.append(dict(code='SOURCE_HASH', at='five input directories'))
    for name in sorted(dirs | files.keys()):
        if not name.startswith(('Assets/Resources/', 'Assets/StreamingAssets/')):
            continue
        # Unity inputs legitimately include .meta; check the associated resource name too.
        clean = name.removesuffix('.meta')
        issue = residual(clean)
        if issue:
            errors.append(dict(code=issue, at=name))
    for group in ('j50', 'j56'):
        for actor in ACTORS:
            key = ART+f'{group}/{actor}/index.json'
            if key not in files:
                errors.append(dict(code='MISSING_INDEX', at=key))
                continue
            try:
                books[key] = index((root/key).read_bytes(), actor, group == 'j56')
            except (TypeError, KeyError, ValueError):
                errors.append(dict(code='INVALID_INDEX', at=key))
                continue
            if books[key]['debug_frames']:
                errors.append(dict(code='LAB_FRAME', at=key))
    build = 'Assets/Editor/BuildCampaign.cs'
    if build not in files or not re.search(r'options\s*=\s*BuildOptions\.None\s*[,}]',
                                            (root/build).read_text(encoding='utf8')):
        errors.append(dict(code='REVIEW_BUILD_OPTIONS', at=build))
    entry = 'Assets/Campaign/Runtime/Adventure/M4Game.cs'
    if entry in files and '"../CampaignProfile"' in (root/entry).read_text(encoding='utf8'):
        notes.append('INSTALL_RELATIVE_PROFILE: verify P30 migration before read-only install test')
    report = dict(ok=not errors, input_files=len(files), source_sha256=digest,
                  rules_sha256=files.get('Assets/Data/Campaign.json'), errors=errors, notes=notes,
                  indexes=books, scope='source inventory only')
    return report, files


def replay():
    upstream = pinned(TEMP/'p4-j23/candidate.sha256', J23)
    if inventory(TEMP/'p4-j23/Project')[0] != upstream:
        raise ValueError('J23 tree changed')
    reports, trees = {}, {}
    for mode, (delta_pin, source_pin) in PINS.items():
        delta = pinned(HERE.parents[1]/'next/J50'/(mode+'.sha256'), delta_pin)
        reports[mode], trees[mode] = inspect(J50/mode/'Project', source_pin)
        if trees[mode] != {**upstream, **delta} or reports[mode]['source_sha256'] != source_pin:
            raise ValueError('J50 tree changed: '+mode)
    release, dev = trees['release'], trees['development']
    extra = sorted(dev.keys()-release.keys())
    changed = sorted(k for k in dev.keys() & release.keys() if dev[k] != release[k])
    if (release.keys()-dev.keys() or len(extra) != 11 or set(changed) != STANDING
            or not all(n.startswith(ART+'j56/lab/') or n == ART+'j56/lab.meta' for n in extra)):
        raise ValueError('Unexpected release/development difference')
    if not reports['release']['ok'] or {e['code'] for e in reports['development']['errors']} != {'DEV_TRACE','LAB_FRAME'}:
        raise ValueError(str({m: r['errors'][:10] for m, r in reports.items()}))
    for name in changed:
        player, debug = (json.loads((J50/m/'Project'/name).read_bytes()) for m in PINS)
        for clip in debug['clips']:
            for frame in clip['frames']:
                for field in ('grip', 'off', 'key'):
                    del frame[field]
        if player != debug:
            raise ValueError('Additional changes in ' + name)
    return dict(j23_sha256=J23, j23_files=len(upstream), modes=reports,
                dev_only=extra, changed=changed, identical=len(release)-len(changed))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('--pin', required=True)
    args = parser.parse_args()
    try:
        result, _ = inspect(args.project.absolute(), args.pin)
    except base.READ_ERRORS as exc:
        result = dict(ok=False, errors=[dict(code=str(exc))])
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result['ok'] else 1)
