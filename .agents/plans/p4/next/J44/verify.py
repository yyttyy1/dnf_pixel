"""Verify the archived evidence, or verify a fresh run and exercise apply/revert in a new mirror."""
import argparse
import csv
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode=True
from apply import apply, read, digest, expect, BASE, HERE, PIN
from build import WORK, SOURCE, PRE, fingerprint, manifest, index, merge


EVIDENCE=HERE/'evidence'
KEYS=('compiled.sha256','linked.sha256','trace.csv','matrix.csv','results.txt','compile.log')


def sources():
    deps=[BASE,SOURCE.parent/'compile.rsp',merge.base['REPLAY']/'inputs.sha256']
    for item in ['J43/merge.py','J43/run.py','J43/Dual.cs.in','J43/Cases.cs.in','J43/Recorder.cs.in',
                 'J16/Checks/run.py','J16/Checks/Check.cs','G05/Check.cs','J42/Checks/Check.cs.in',
                 'J25/Echo/EchoPilot.cs','J40/Checks/Probe.cs','J27/J27.patch','J27/changes.sha256',
                 'J28/apply.py','J28/Adapters/ExpeditionSeat.cs','J28/Runtime/ExpeditionControls.cs',
                 'J28/evidence/changes.sha256','J29/P19.patch','J29/Runtime/ExpeditionSettlement.cs',
                 'G10/apply.py','G10/P16.patch','G10/P19.patch','G10/Runtime/RaidBuildGate.cs',
                 'G10/Runtime/GuestBuildGate.cs','G10/evidence/runtime.sha256']:
        deps.append(HERE.parent/item)
    deps.extend(PRE/item for item in ['P17/wire.py','P17/J43/QuayEndpoint.cs.in','P17/J43/QuayWorld.cs.in',
                                     'P19/SeatCheck/Seats.patch','P19/SeatCheck/evidence/inputs.sha256'])
    signed=read(PRE/'P19/SeatCheck/evidence/inputs.sha256')
    deps.extend(PRE/item for item in signed if item.startswith('P1') and item!='P19/Checks/Driver.cs')
    return manifest({p.relative_to(HERE.parents[3]).as_posix():digest(p) for p in deps})


def check(folder):
    original=read(BASE)
    delta=read(HERE/'changes.sha256')
    linked=read(folder/'linked.sha256')
    merged={**original,**delta,**read(HERE.parent/'J28/evidence/changes.sha256'),**read(HERE.parent/'J27/changes.sha256')}
    expect(digest(BASE)==PIN and len(original)==2165 and len(linked)==2233 and
           all(linked.get(k)==h for k,h in merged.items()),'wrong runtime build')
    expect(len(read(folder/'compiled.sha256'))==144,'probe source count')
    for p,h in read(HERE.parent/'G10/evidence/runtime.sha256').items():
        expect(linked['Assets/Campaign/Runtime/Adventure/'+Path(p).name]==h,p)
    for p,h in read(folder/'compiled.sha256').items():
        if p.startswith('Project/'): expect(linked[p[8:]]==h,p)
    def rows(name):
        with (folder/name).open(encoding='utf-8-sig') as stream: return list(csv.DictReader(stream))
    matrix=rows('matrix.csv'); trace=rows('trace.csv')
    ids={f'{a}-{b}' for a in ('SS','SM','MM') for b in (0,1)}
    expect(len(trace)==300 and len(matrix)==6 and {r['room'] for r in matrix}==ids,'coverage')
    expect('PASS 1260 checks, 300 observations' in (folder/'results.txt').read_text('utf8'),'assertions')
    runs=set()
    for row in matrix:
        room=row['room']; host=int(room[-1]); guest=1-host
        expect(row['result']=='PASS' and row['starts']==row['reconnects']=='2' and
               int(row['host'])==host and int(row['guest'])==guest and row['first']==str(host==0),room)
        for seat in (0,1):
            points={r['step']: r for r in trace if r['room']==room and int(r['seat'])==seat}
            expect(len(points)==25,room)
            for step,r in points.items():
                expect(r['player']=='player'+str(seat) and r['class']==('summoner' if room[seat]=='M' else 'swordsman') and
                       r['preset']==('build_a','build_b')[seat],room+step)
                holds=step in ('open-hold','open-again','open-clock','before-battle','retry-hold','host-exit','permanent-outage')
                lock=(holds and seat==guest) or step in ('battle','battle-rejoin','retry-battle')
                expect(int(r['locks'])==int(lock),room+step)
            for step,x,y in [('landed',296+48*seat,224),('lost',296+48*seat,140),('missing-town',296+48*seat,140),
                             ('home',782 if host else 720,602 if host else 728)]:
                r=points[step]
                expect((int(r['x']),int(r['y']))==(x,y) and r['map']==('dusk_town' if step=='home' else 'bell_quay'),step)
            expect(points['home']['claims']=='1' and points['joined']['claims']==str(host),'same archive')
            a=points['battle']['run']; b=points['retry-battle']['run']
            expect(a and b and a!=b and a==points['battle-rejoin']['run']==points['lost']['run'] and
                   b==points['won']['run'],room+' run')
            runs.update((a,b))
    expect(len(runs)==12,'unique runs')
    print('PASS 6 rooms / 12 runs / 300 map and lock observations; J28/J27/G10 and J44 deltas')


def replay(case):
    expect(case.resolve()==case and case.parent==WORK and case.name.startswith('run-'),case)
    check(case)
    for item in ('J44.patch','changes.sha256'): expect(digest(HERE/item)==digest(case/item),item)
    for key,code in read(case/'compiled.sha256').items(): expect(digest(case/key)==code,key)
    expect(fingerprint(case/'Project')==(case/'linked.sha256').read_bytes(),'linked drift')
    mirror=Path(tempfile.mkdtemp(prefix='undo-',dir=WORK))/'Project'
    source=fingerprint(SOURCE,mirror)
    expect(source==BASE.read_bytes(),'J26 changed')
    apply(mirror)
    expect(fingerprint(mirror)==(case/'map.sha256').read_bytes()==manifest({**index(source),**read(HERE/'changes.sha256')}),'apply mismatch')
    try: apply(mirror)
    except ValueError: pass
    else: raise ValueError('duplicate accepted')
    apply(mirror,True)
    expect(fingerprint(mirror)==source,'reverse mismatch')
    print('PASS',mirror.parent.name,'2165 -> 2181 -> 2165, duplicate refused, byte-identical rollback')


def package():
    files=sorted(p for p in HERE.rglob('*') if p.is_file() and p.name not in ('manifest.sha256','progress.md') and '__pycache__' not in p.parts)
    return manifest({p.relative_to(HERE).as_posix():digest(p) for p in files})


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--run',help='name of a fresh run-... in p4-j44')
    cli.add_argument('--seal',action='store_true')
    args=cli.parse_args()
    if args.run: replay(WORK/args.run)
    if args.seal:
        expect(args.run,'seal requires --run')
        EVIDENCE.mkdir(exist_ok=True)
        for key in KEYS: shutil.copyfile(WORK/args.run/key,EVIDENCE/key.replace('compile.log','compile.txt'))
        (EVIDENCE/'inputs.sha256').write_bytes(sources())
        (EVIDENCE/'manifest.sha256').write_bytes(package())
    expect(sources()==(EVIDENCE/'inputs.sha256').read_bytes(),'input drift')
    expect(package()==(EVIDENCE/'manifest.sha256').read_bytes(),'evidence drift')
    check(EVIDENCE)
    print('PASS package',len(read(EVIDENCE/'manifest.sha256')),digest(EVIDENCE/'manifest.sha256'))
