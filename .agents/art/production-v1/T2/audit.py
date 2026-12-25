"""T2: offline link check, independent of the Unity editor. Writes only on --write."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ART = 'Assets/Art'
HERO = ART + '/Characters/Swordsman'
MAP = ART + '/World/DuskTown'
T1 = '.agents/art/production-v1/T1'
STUDY = '.agents/art/swordsman/2026-12-25'
ASSEMBLY = '.agents/art/maps/dusk-town-rework-v1/production-a/assembly'
ORIGIN = '.agents/art/maps/2026-12-25-dusk-town-m3/provenance.json'
BASE = json.loads((HERE / 'baseline.json').read_text('utf-8'))


def text(path):
    return (ROOT / path).read_text('utf-8-sig')


def read(path):
    return json.loads(text(path))


def digest(path):
    return sha256((ROOT / path).read_bytes()).hexdigest()


def unique(values, flag, namespace):
    seen = {}
    for value in values:
        if value.casefold() in seen:
            first = seen[value.casefold()]
            flag('DUPLICATE_ID' if value == first else 'CASE_COLLISION', namespace, [first, value])
        seen[value.casefold()] = value


class Audit:
    def __init__(self):
        self.issues = []
        self.images = {}

    def flag(self, code, key, detail=None, level='regression'):
        self.issues.append(dict(level=level, code=code, key=key, detail=detail))

    def image(self, path, *, canvas=None, background=False, expected_hash=None):
        # Windows can open wrong-case references. Check actual spelling at every component.
        file = ROOT
        if not path.endswith('.png') or any(x in path for x in ('\\', ':')) or any(
                x in ('', '.', '..') for x in path.split('/')):
            self.flag('INVALID_PATH', path)
            return
        for name in path.split('/'):
            found = [f for f in file.iterdir() if f.name.casefold() == name.casefold()] if file.is_dir() else []
            if not found:
                self.flag('MISSING_PNG', path)
                return
            if len(found) > 1 or found[0].name != name:
                self.flag('CASE_MISMATCH', path, [f.name for f in found])
                return
            file = found[0]
        if not file.is_file() or not file.resolve().is_relative_to(ROOT):
            self.flag('INVALID_PATH', path)
            return
        if path not in self.images:
            try:
                with Image.open(file, formats=['PNG']) as src:
                    rgba = src.convert('RGBA')
                    alpha = rgba.getchannel('A')
                    bbox = alpha.getbbox()
                    info = dict(size=list(src.size), mode=src.mode, alpha=list(alpha.getextrema()),
                                nonOpaque=sum(alpha.histogram()[:-1]),
                                bbox=bbox, sha256=digest(path), rgba=sha256(rgba.tobytes()).hexdigest())
            except (ValueError, OSError) as exc:
                self.flag('INVALID_PNG', path, str(exc))
                return
            self.images[path] = info
            if not bbox:
                self.flag('EMPTY_IMAGE', path)
            elif background:
                if info['alpha'][0] != 255:
                    old = path == MAP + '/town_base.png' and info['nonOpaque'] == 189 and info['alpha'][0] == 180
                    self.flag('BACKGROUND_ALPHA', path, info['nonOpaque'], 'existing' if old else 'regression')
            elif info['alpha'][0] != 0:
                self.flag('NO_TRANSPARENCY', path)
            elif 0 in bbox[:2] or bbox[2] == rgba.width or bbox[3] == rgba.height:
                self.flag('EDGE', path, bbox, 'existing' if path == ART + '/Training/TrainingDummy.png' else 'regression')
        info = self.images[path]
        if canvas and info['size'] != canvas:
            self.flag('SIZE', path, dict(actual=info['size'], expected=canvas))
        if expected_hash and info['sha256'] != expected_hash:
            self.flag('HASH', path, expected_hash)
        return info

    def manifest(self, manifest, base):
        if not manifest.get('source') or not manifest.get('license'):
            self.flag('SOURCE_OR_LICENSE', base)
        rows = manifest['frames']
        unique([row['pose_id'] for row in rows], self.flag, base)
        canvas = [v * manifest.get('scale', 1) for v in manifest['canvas']]
        for row in rows:
            self.image(base + '/' + row['file'], canvas=canvas)


def samples():
    results = {}
    for kind in ('good', 'bad', 'missing', 'case', 'duplicate', 'license'):
        base = T1 + '/samples/' + ('bad' if kind == 'bad' else 'good')
        doc = read(base + '/manifest.json')
        if kind in ('missing', 'case'):
            doc['frames'][1]['file'] = 'frames/missing.png' if kind == 'missing' else 'Frames/swordsman_walk_1.png'
        elif kind == 'duplicate':
            doc['frames'][2]['pose_id'] = doc['frames'][1]['pose_id']
        elif kind == 'license':
            del doc['license']
        audit = Audit()
        audit.manifest(doc, base)
        results[kind] = audit.issues
    return results


def unity(audit, report):
    scene = text('Assets/Scenes/DuskTown.unity')
    prefab = text(HERO + '/Hero.prefab')
    view = text('Assets/Scripts/Adventure/CombatSliceView.cs')
    game = text('Assets/Scripts/Adventure/M3TownGame.cs')
    builder = text('Assets/Editor/BuildDuskTown.cs')
    guids = {}
    for meta in sorted((ROOT / ART).rglob('*.meta')):
        guid = re.search(r'^guid: (\w+)', text(meta), re.M)
        if guid:
            key = guid[1]
            path = meta.relative_to(ROOT).with_suffix('').as_posix()
            if key in guids:
                audit.flag('DUPLICATE_GUID', key, [guids[key], path])
            guids[key] = path

    def binding(field, expected):
        match = re.search(rf'^  {field}: .*guid: (\w+)', scene, re.M)
        actual = guids.get(match[1]) if match else None
        if actual != expected:
            audit.flag('SCENE_BINDING', field, dict(expected=expected, actual=actual))
        return actual

    binding('heroPrefab', HERO + '/Hero.prefab')
    dummy = binding('enemySprite', ART + '/Training/TrainingDummy.png')
    idle = re.search(r'^  idleFrames:\n((?:  - .*\n)+)', prefab, re.M)
    frames = [guids.get(g) for g in re.findall('guid: (\\w+)', idle[1])] if idle else []
    default = re.search(r'^  m_Sprite: \{fileID: 21300000, guid: (\w+)', prefab, re.M)
    actor = guids.get(default[1]) if default else None
    expected = [f'{HERO}/IdleV2/hero_idle_{i}.png' for i in range(6)]
    if frames != expected or actor != expected[0]:
        audit.flag('PREFAB_BINDING', HERO, [frames, actor])
    for key in ('actor = hero.sprite;', 'else if (idle) hero.sprite = actor;',
                'watcherSprite = EnemyPlaceholder(0)', 'throwerSprite = EnemyPlaceholder(1)',
                'bossSprite = EnemyPlaceholder(2)'):
        if key not in view:
            audit.flag('REVIEW_VIEW_ADAPTER', key)
    for path in expected:
        audit.image(path, canvas=[128, 128])
    report['runtime'] = dict(idle=frames, combatFallback=actor, unusedEnemyParameter=dummy)

    origins = read(ORIGIN)['files']
    manifest = read(ASSEMBLY + '/runtime-manifest.json')
    files = {f['name']: f for f in manifest['files']}
    unique([f['name'] for f in manifest['files']], audit.flag, 'town A')
    if manifest['target'] != MAP or manifest['provenanceSha256'] != digest(ASSEMBLY + '/provenance.json'):
        audit.flag('MANIFEST_TARGET_OR_PROVENANCE', ASSEMBLY)
    layers = {'townBase': 'town_base', 'bridgeOpen': 'town_bridge_open', 'clockStopped': 'town_clock_stopped',
              'clockRinging': 'town_clock_ringing', 'lampGateOn': 'town_lamp_gate_on', 'lampsAllOn': 'town_lamps_all_on',
              'innOpen': 'town_inn_open', 'lamplighterRescued': 'town_lamplighter_rescued',
              'battleMountain': 'battle_mountain', 'battleTower': 'battle_tower'}
    built = re.findall(r'LoadAsset<Sprite>\(Art\s*\+\s*"([^"]+)"', builder)
    if built != [stem + '.png' for stem in layers.values()] or f'Art = "{MAP}/"' not in builder:
        audit.flag('BUILD_PATH_OR_ORDER', 'BuildDuskTown.cs', built)
    states = {field: key for key, field in re.findall(r'townLayers\["(\w+)"\] = AddTownLayer\("[^"]+", (\w+),', game)}
    enabled = dict(re.findall(r'townLayers\["(\w+)"\].enabled = ([^;]+);', game))
    report['town'] = []
    for field, stem in layers.items():
        name = stem + '.png'
        path = MAP + '/' + name
        town = stem.startswith('town_')
        bg = not town or field == 'townBase'
        canvas = [640, 360] if town else [1194, 672]
        state = states.get(field)
        if not bg and state not in enabled:
            audit.flag('STATE_MAPPING', field, state)
        current = audit.image(path, canvas=canvas, background=bg, expected_hash=origins[name]['sha256'])
        row = dict(state=state, enabled=enabled.get(state), field=field, scene=binding(field, path))
        if town:
            f = files.pop(name, None)
            if not f:
                audit.flag('MISSING_DELIVERY', name)
            else:
                source = ASSEMBLY + '/' + f['source']
                alt = audit.image(source, canvas=canvas, background=bg, expected_hash=f['fileSha256'])
                if Path(source).name != name or (alt and alt['rgba'] != f['rgbaSha256']):
                    audit.flag('DELIVERY_NAME_OR_RGBA', source)
                row.update(candidate=source, status=manifest['status'], samePixels=bool(current and alt and current['rgba'] == alt['rgba']))
        report['town'].append(row)
    if files:
        audit.flag('UNEXPECTED_DELIVERY', ASSEMBLY, list(files))


def content(audit, report):
    # Use the upstream API, not its CLI (which writes report.json in a different package).
    m4 = runpy.run_path(str(ROOT / '.agents/plans/m4/validator/validate_m4.py'))['validate']()
    report['m4'] = m4['summary']
    for finding in m4['findings']:
        if not finding['ok'] and finding['severity'] == 'blocker':
            audit.flag('M4_BLOCKER', 'validator', finding)
    data = json.loads(subprocess.check_output(['node', HERE / 'links.mjs'], cwd=ROOT))
    report['node'] = {scope: data[scope] for scope in ('live', 'draft')}
    for scope, source in report['node'].items():
        if not source['checked']:
            audit.flag('NOT_CHECKED', scope, source['issues'])
            return
        for issue in source['issues']:
            if issue['severity'] == 'error':
                audit.flag('CONTENT_' + issue['code'], scope, issue)

    adapters = runpy.run_path(str(ROOT / T1 / 'sources.py'))
    studies = defaultdict(list)
    report['research'] = {}
    for key in ('walk', 'attack'):
        folder, doc = adapters[key]()
        base = folder.relative_to(ROOT).as_posix()
        audit.manifest(doc, base)
        report['research'][base] = {k: doc[k] for k in ('action', 'source', 'license')}
        for row in doc['frames']:
            if key == 'walk':
                name = row['pose_id']
            else:
                name = next((s['Anim'] for s in data['segments']
                             if s['SkillId'] == doc['action'] and s['Id'] == row['segment']), None)
                if name is None:
                    audit.flag('UNMAPPED_STUDY_SEGMENT', doc['action'], row['segment'])
                    continue
            studies[name].append(base + '/' + row['file'])

    registry = defaultdict(list)
    pngs = sorted(f.relative_to(ROOT).as_posix() for f in (ROOT / ART).rglob('*') if f.suffix.lower() == '.png')
    unique(pngs, audit.flag, 'Assets/Art paths')
    for path in pngs:
        registry[Path(path).name.casefold()].append(path)
        if path not in audit.images:
            audit.image(path, background=path.endswith('/DuskDojo.png'))
    for f in data['frames']:
        name, scope = f['name'], 'draft' if f['draft'] else 'live'
        f['skills'] = [s['SkillId'] + ':' + s['Id'] for s in data['segments'] if s['Anim'] == f['animation']]
        f['study'] = studies.get(name) or studies.get(f['animation'], [])
        f['runtime'] = (None if f['draft'] else report['runtime']['idle'] if f['animation'] == 'idle'
                        else report['runtime']['combatFallback'])
        for path in registry[(name + '.png').casefold()]:
            if path.startswith(ART + '/Characters/') and Path(path).name != name + '.png':
                audit.flag('FRAME_CASE', name, path)
        if not f['paths'] or f['placeholder']:
            known = name in {'swordsman_' + n for n in BASE[scope]}
            audit.flag('FRAME_MISSING' if not f['paths'] else 'PLACEHOLDER', name, len(f['study']),
                       ('existing' if scope == 'live' else 'draft') if known else 'regression')
    report['frames'] = data['frames']

    # No Icon column yet: exact ID filenames are discovery hints, never evidence of binding.
    def asset(kind, key):
        hits = registry[(key + '.png').casefold()]
        if not hits:
            audit.flag('NO_' + kind.upper() + '_PNG', key, level='existing' if key in BASE[kind] else 'regression')
        elif len(hits) > 1 or Path(hits[0]).name != key + '.png':
            audit.flag('AMBIGUOUS_OR_CASE', key, hits)
        else:
            audit.flag('UNVERIFIED_BINDING', key, hits, 'review')
        return hits

    report['items'] = [dict(id=item['Id'], iconCandidates=asset('items', item['Id']),
                            outputOf=[r['Id'] for r in data['Recipe'] if r['OutputItem'] == item['Id']])
                       for item in data['Item']]
    report['enemies'] = [dict(id=e['Id'], bodyCandidates=asset('enemies', e['Id']),
                              attacks=[dict(id=k, candidates=asset('attacks', k)) for k in e['Attacks'].split('|')])
                         for e in data['Enemy']]


def provenance(audit, report):
    by_pixels = defaultdict(list)
    groups = defaultdict(list)
    for path, info in audit.images.items():
        if path.startswith(ART + '/'):
            by_pixels[tuple(info['size']), info['rgba']].append(path)
        if path.startswith(MAP + '/'):
            record = ORIGIN
        elif path.startswith(ASSEMBLY + '/'):
            record = ASSEMBLY + '/provenance.json'
        elif path.startswith(HERO + '/IdleV2/hero_idle_'):
            record = HERO + '/IdleV2/provenance.json'
        elif path.startswith(HERO + '/ShoulderIdleV1/'):
            record = '.agents/art/swordsman/2026-12-22/aseprite-shoulder-idle-v1/provenance.json'
        elif path.startswith(STUDY + '/'):
            record = next(key for key in report['research'] if path.startswith(key + '/'))
        else:
            record = None
        groups[record].append(path)
    report['duplicates'] = [paths for paths in by_pixels.values() if len(paths) > 1]
    report['records'] = []
    for record, paths in groups.items():
        doc = read(record) if record and record.endswith('.json') else report['research'].get(record, {})
        if record and record not in report['research'] and not (ROOT / record).is_file():
            audit.flag('MISSING_RECORD', record)
        if record == HERO + '/IdleV2/provenance.json' and not (ROOT / doc['source']).is_file():
            audit.flag('SOURCE_FILE', record, doc['source'])
        evidence = doc.get('license') or doc.get('licence')
        if not evidence or 'study' in evidence.lower():
            reason = 'STUDY_ONLY' if evidence else ('NO_LICENSE_FIELD' if record else 'NO_LINKED_RECORD')
            audit.flag(reason, record or ART, len(paths), 'review')
        report['records'].append(dict(record=T1 + '/sources.py' if evidence and 'study' in evidence.lower() else record,
                                      license=evidence, claim=doc.get('authorship'), images=sorted(paths)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='save the full T2 audit and fixture results')
    parser.add_argument('--strict', action='store_true', help='also fail on known gaps, drafts and unresolved reviews')
    parser.add_argument('--sample', choices=['good', 'bad', 'missing', 'case', 'duplicate', 'license'])
    args = parser.parse_args()
    results = samples()
    if args.sample:
        print(json.dumps(results[args.sample], ensure_ascii=False, indent=2))
        return int(bool(results[args.sample]))
    audit = Audit()
    for kind, code in dict(good=None, bad='EDGE', missing='MISSING_PNG', case='CASE_MISMATCH',
                           duplicate='DUPLICATE_ID', license='SOURCE_OR_LICENSE').items():
        if [x['code'] for x in results[kind]] != ([code] if code else []):
            audit.flag('SAMPLE_FAILED', kind, results[kind])
    report = dict(baseline=BASE['version'], samples=results)
    unity(audit, report)
    content(audit, report)
    provenance(audit, report)
    levels = Counter(i['level'] for i in audit.issues)
    summary = dict(regressions=levels['regression'], existing=levels['existing'], draft=levels['draft'],
                   reviewGroups=levels['review'], images=len(audit.images), duplicateGroups=len(report['duplicates']),
                   missingFrames={scope: sum(i['level'] == scope and i['code'] == 'FRAME_MISSING' for i in audit.issues)
                                  for scope in ('existing', 'draft', 'regression')})
    rendered = json.dumps(dict(summary=summary, **report, issues=audit.issues, images=audit.images),
                          ensure_ascii=False, indent=2) + '\n'
    if args.write:
        (HERE / 'report.json').write_text(rendered, encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False))
    for issue in audit.issues:
        if issue['level'] == 'regression' or args.strict:
            print(json.dumps(issue, ensure_ascii=False))
    return int(bool(levels['regression'] or (args.strict and audit.issues)))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print('INPUT_ERROR:', exc)
        sys.exit(2)
