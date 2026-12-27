"""Archive one completed G09 full run, checking the J23-to-J25 delta and all source digests."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
G09 = HERE.parent
TMP = G09.parents[3] / 'tmp'
PIN = '5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d'
OLD = '27a78959b54165840398d663b5cfa0814b9a12ec7d5d0257cecfb6b4b239d279'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(file):
    with file.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def evidence(folder):
    manifest = folder / 'evidence.sha256'
    for line in manifest.read_text(encoding='utf8').splitlines():
        digest, filename = line.split('  ',1)
        check(Path(filename).name == filename and digest == sha(folder / filename), filename)
    return sha(manifest)


def main():
    work = Path(sys.argv[1]).resolve(strict=True)
    check(work.parent == TMP / 'p4-g09' and work.name.startswith('full-'), 'G09 full runs only')
    check(evidence(G09) == OLD, 'changed G09 J23 baseline')
    source = TMP / 'p4-j25' / 'candidate.sha256'
    check(sha(source) == PIN and len(source.read_bytes().splitlines()) == 1998, 'locked J25 input')
    check(sha(work / 'before.sha256') == PIN == sha(work / 'after.sha256'), 'before/after')
    run_hash = evidence(work)
    for filename in ('run.py','oracle.py','Accounts.cs','Partners.cs','expected.csv'):
        check(sha(work / filename) == sha(G09 / filename), filename)
    check(sha(work/'EchoPilot.cs') == sha(G09.parent/'J25/Echo/EchoPilot.cs'), 'EchoPilot.cs')
    old, new = [read(f / 'comparison.csv') for f in (G09,work)]
    check(len(old)==len(new)==1650, 'delta count')
    shifted = unchanged = 0
    for a,b in zip(old,new):
        check(all(a[x]==b[x] for x in ('job','lane','plan','step','action','id')) and b['status']=='MATCH', b)
        if a['status']=='J23_GATED':
            check(a['job']=='summoner', a)
            shifted += 1
        else:
            check(a == b, (a,b))
            unchanged += 1
    check((unchanged,shifted)==(912,738), 'status counts')
    routes = read(work/'routes.csv')
    seats = read(work/'seats.csv')
    check(len(routes)==18 and all(r['status']=='FULL_ACCOUNT' and r['observedLevel']=='50' and r['observedPatterns']=='7' for r in routes), 'routes')
    check(len(seats)==9 and all(r['staffGate']=='50' and r['migrationReload']=='identical' for r in seats), 'seats')
    summary = json.loads((work/'summary.json').read_text(encoding='utf8'))
    check(summary['sha256']==PIN and summary['echoBattles']==270 and summary['faceTests']==378 and summary['gatedRows']==0, summary)
    delta = dict(candidate=PIN, inputFiles=1998, fixture=run_hash, prior=OLD, unchanged=unchanged,
                 newlyMeasured=shifted, unmatched=0, echo={})
    for job in ['swordsman','summoner']:
        wins = [r for r in new if r['job']==job and r['action']=='win']
        check(len(wins)==135, job)
        delta['echo'][job] = dict(battles=len(wins), ticks=sum(int(r['ticks']) for r in wins))
    targets = ['routes.csv','comparison.csv','faces.csv','seats.csv','partners.csv','signals.csv','summary.json']
    check(not (HERE/'evidence.sha256').exists(), 'archive already signed')
    for f in targets:
        shutil.copyfile(work/f, HERE/f)
    shutil.copyfile(work/'evidence.sha256', HERE/'run.sha256')
    (HERE/'delta.json').write_text(json.dumps(delta,indent=2)+'\n',encoding='utf8')
    targets.extend(['run.sha256','delta.json','archive.py'])
    data = ''.join(f'{sha(HERE/f)}  {f}\n' for f in targets)
    (HERE/'evidence.sha256').write_bytes(data.encode())
    print(delta)
    print('PASS', evidence(HERE))


if __name__=='__main__':
    main()
