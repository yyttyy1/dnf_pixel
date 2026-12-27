"""Run the signed G09 full fixture against the locked J26 development candidate, offline."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
G09 = HERE.parents[1] / 'G09'
TMP = HERE.parents[4] / 'tmp'
WORK = TMP / 'p4-j26-growth'
PROJECT = TMP / 'p4-j26/Project'
LOCK = PROJECT.parent / 'candidate.sha256'
J25 = G09 / 'J25'
BASE = 'fa998d3eedfe464bdd6ea6182b0a0f4f49efcd16c2d8b707d5fed2343aafd495'
TABLES = ['routes.csv', 'comparison.csv', 'faces.csv', 'seats.csv', 'partners.csv', 'signals.csv']


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def baseline():
    need(sha(J25 / 'evidence.sha256') == BASE, 'G09/J25 archive changed')
    for manifest in ['evidence.sha256', 'run.sha256']:
        for line in (J25 / manifest).read_text(encoding='utf8').splitlines():
            digest, name = line.split('  ')
            path = J25 / name
            if name == 'EchoPilot.cs':
                path = G09.parent / 'J25/Echo/EchoPilot.cs'
            elif not path.exists():
                path = G09 / name
            need(sha(path) == digest, path)


def payload(path, version):
    envelope = json.loads(path.read_bytes())
    need(envelope['version'] == version, path)
    return json.loads(envelope['payload'])


def audit_slots(folder, oracle):
    """Inspect actual save files independently of the fixture's in-process checks."""
    results = []
    blades = ['tempered_blade', 'gatebreaker_edge', 'watchman_blade']
    for row in oracle.read(folder / 'seats.csv'):
        lane, plan = row['lane'], row['plan']
        root = folder / f'{lane}-{plan}'
        old = payload(root / 'save.json', 6)
        original = payload(root / 'save.json.v5.original', 5)
        need('classId' not in original and original['level'] == 90 and
             dict(original, classId='swordsman', level=50) == old == payload(root / 'source.json', 6), root)
        roster = payload(root / 'characters.json', 2)
        new, = (root / 'Characters').glob('*/save.json')
        need(roster['selected'] == new.parent.name and
             [(s[0], s[3]) for s in roster['slots']] == [('default', 'swordsman'), (new.parent.name, 'summoner')], root)
        for job, save in [('swordsman', root / 'save.json'), ('summoner', new)]:
            wanted = blades if job == 'swordsman' else [oracle.STAFF[x] for x in blades]
            for suffix in ['', '.bak']:
                p = payload(Path(str(save) + suffix), 6)
                inv = {i['instanceId']: i['itemId'] for i in p['inventory']}
                weapons = {s['id']: inv[s['weapon']] for s in p['presets']}
                need(p['classId'] == job and p['level'] == 50 and len(inv) == 18 and
                     weapons == dict(zip(oracle.EARLY, wanted)) and not p['echo']['found'] and
                     len(p['echo']['bought']) == 7 and len(set(p['claimedRewards'])) == 36, save)
                if not suffix:
                    need(p['activePresetId'] == plan, save)
                results.append(dict(lane=lane, plan=plan, job=job, file='backup' if suffix else 'main',
                                    active=p['activePresetId'], **weapons, direct=len(p['echo']['found']),
                                    patterns=len(p['echo']['bought']), claims=len(p['claimedRewards'])))
    need(len(results) == 36, 'slot count')
    oracle.write(folder, 'slots.csv', results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sha256', required=True, help='locked candidate.sha256 digest')
    parser.add_argument('--archive', action='store_true', help='save verified results here once')
    args = parser.parse_args()
    need(PROJECT.resolve(strict=True) == PROJECT and LOCK.is_file() and LOCK.resolve() == LOCK and
         sha(LOCK) == args.sha256, 'J26 development candidate missing or unlocked')
    locked = LOCK.read_bytes()
    baseline()
    sys.path.insert(0, str(G09))
    import run as g09
    import oracle
    need(g09.HERE == G09 and Path(oracle.__file__).parent == G09, 'wrong G09 module')
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, WORK)
    g09.WORK = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    sys.argv = [str(G09 / 'run.py'), '--stage', 'full', '--project', str(PROJECT), '--sha256', args.sha256]
    g09.main()
    folder, = g09.WORK.glob('full-*')
    need(locked == (folder / 'before.sha256').read_bytes() == (folder / 'after.sha256').read_bytes()
         == LOCK.read_bytes(), 'candidate lock drift')
    baseline()
    summary = json.loads((folder / 'summary.json').read_bytes())
    need(summary == dict(json.loads((J25 / 'summary.json').read_bytes()), sha256=args.sha256), summary)
    for name in TABLES:
        need((folder / name).read_bytes() == (J25 / name).read_bytes(), f'J25 delta: {name}')
    audit_slots(folder, oracle)
    shutil.copyfile(folder / 'evidence.sha256', folder / 'run.sha256')
    shutil.copyfile(__file__, folder / 'verify.py')
    record = dict(candidate=args.sha256, files=len(locked.splitlines()),
                  sources=len(list((folder / 'Assets').rglob('*.cs'))), before=sha(folder / 'before.sha256'),
                  after=sha(folder / 'after.sha256'), baseline=BASE, identicalToJ25=TABLES,
                  rawLedger=sha(folder / 'ledger.jsonl'), fixture=sha(folder / 'run.sha256'))
    (folder / 'record.json').write_bytes((json.dumps(record, indent=2) + '\n').encode())
    names = TABLES + ['summary.json', 'slots.csv', 'record.json', 'run.sha256', 'verify.py']
    data = ''.join(f'{sha(folder / f)}  {f}\n' for f in names).encode()
    (folder / 'growth.sha256').write_bytes(data)
    if args.archive:
        need(not (HERE / 'evidence.sha256').exists(), 'archive already signed')
        for f in names[:-1]:
            shutil.copyfile(folder / f, HERE / f)
        (HERE / 'evidence.sha256').write_bytes(data)
    if (HERE / 'evidence.sha256').exists():
        need((HERE / 'evidence.sha256').read_bytes() == data, 'J26 archive drift')
        for f in names:
            need(sha(HERE / f) == sha(folder / f), f)
    print('PASS J26 Growth', record, sha(folder / 'growth.sha256'))


if __name__ == '__main__':
    main()
