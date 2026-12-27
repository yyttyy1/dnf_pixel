"""Check traces and optionally write a compact evidence pack. Full logs stay in tmp/."""
import argparse
import csv
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json

package = Path(__file__).resolve().parent

def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as fp:
        yield from csv.DictReader(fp)

def write(path, records):
    with path.open('w', encoding='utf-8', newline='') as fp:
        w = csv.DictWriter(fp, fieldnames=records[0], lineterminator='\n')
        w.writeheader()
        w.writerows(records)

def key(r):
    return r['run'], r['mode'], r['node'], r['branch']

def check(run, patched, tempo, quick, save=None):
    run = run.resolve()
    if run.parent != (package / 'tmp').resolve():
        raise ValueError('Expected a run under tmp/')
    matrix = list(rows(run / 'matrix/results.csv'))
    expected = 9 if quick else 72
    assert len(matrix) == expected
    pinned = set(tuple(r.items()) for r in rows(run.with_name(run.name+'-src') / '.agents/plans/p4/routeqa/results.csv'))
    assert all(tuple(r.items()) in pinned for r in matrix), 'Route timings or grants changed vs. pinned routeqa results'
    assert len({(r['way'],r['template'],r['forks']) for r in matrix}) == expected
    assert all(r['grants']=='36' and r['seed']=='20261224' and r['state']=='PASS' for r in matrix)
    visibility = {('-'.join((r['template'],r['way'],r['forks'])),r['chapter']): r
                  for r in rows(run / 'matrix/visibility.csv')}
    rooms = list(rows(run / 'rooms.csv'))
    moves = list(rows(run / 'moves.csv'))
    steps = defaultdict(int)
    attacks = defaultdict(list)
    for r in rows(run / 'input.csv'):
        assert int(r['first']) == steps[key(r)] + 1 and int(r['count']) > 0, r
        steps[key(r)] += int(r['count'])
    for m in moves:
        attacks[key(m)].append(m)
        assert int(m['seq']) == len(attacks[key(m)]), m
        if int(m['check']):
            assert 0 < int(m['first']) <= int(m['lock']) <= int(m['activation']) <= int(m['check']) <= int(m['lastCheck']) <= int(m['end']), m
        else:
            assert m['cancel'], m
    assert len(rooms) == len(steps) == len(attacks)
    errors=[]
    bymode=defaultdict(list)
    collisions=0
    for r in rooms:
        k=key(r)
        mode=r['mode']
        chapter=r['node'][:2]
        bymode[mode,chapter].append(r)
        assert int(r['ticks']) == steps[k], k
        p=[m for m in attacks[k] if m['phase']=='2']
        if mode=='natural':
            v=visibility[r['run'],chapter]
            assert v['combatTicks']==r['ticks'] and v['phase2AliveTicks']==r['phaseTicks'], k
        if mode in ('natural','fast') and r['reason']!='victory': errors.append((k,'no victory'))
        if mode in ('idle','retry') and r['reason']!='defeat': errors.append((k,'not defeated'))
        if mode=='counter' or mode=='guard':
            if r['specialCounter']!='1' or r['rescue']!='False': errors.append((k,'counter'))
        if mode=='cross' and r['phase2']!=r['ticks']: errors.append((k,'phase threshold'))
        if mode=='break':
            if not any(m['cancel']=='break' and m['check']=='0' for m in p): errors.append((k,'break'))
            if chapter=='C2' and r['specialP2']!='0': errors.append((k,'vent after interrupt'))
        if mode=='evade':
            if not any(m['kind'] in ('bell','vent','stamp','echo') and m['result']=='no-hit' for m in p):
                errors.append((k,'escape'))
        if mode=='quake' and not any(m['kind']=='quake' and m['result']=='no-hit' for m in p): errors.append((k,'quake'))
        if mode in ('edge','edgeR'):
            if r['bell']=='0' or (r['rescue']=='True')==patched: errors.append((k,'edge'))
            if int(r['wall']) and int(r['bell']): collisions+=1
        if mode in ('wall','wallR'):
            if r['wall']=='0' or int(r['bell']) or r['rescue']!='True': errors.append((k,'wall'))
        if mode=='tower' and (r['tower']=='0' or int(r['bell']) or int(r['wall']) or r['rescue']!='False'):
            errors.append((k,'tower'))
    if errors: raise ValueError(errors)
    assert sum(len(v) for (m,c),v in bymode.items() if m=='natural') == expected*4
    assert collisions == (0 if patched else 12), collisions
    for c in ('C1','C2','C3','C4'):
        paths = 3 if c=='C1' else 2
        for mode in ('counter','evade','break','cross','idle','retry','fast'):
            assert len(bymode[mode,c]) == paths * (3 if mode=='fast' else 2), (c,mode)
    summary=[]
    for (mode,c),group in sorted(bymode.items()):
        record={'mode':mode,'chapter':c,'runs':len(group)}
        for field in ('ordinaryP2','specialP2','specialWarn','specialChecked','specialCounter','bell','wall','tower'):
            record[field]=sum(bool(int(r[field])) for r in group)
        record['rescued']=sum(r['rescue']=='True' for r in group)
        summary.append(record)
    if tempo and not all(int(r['specialWarn']) for r in bymode['natural','C1']):
        raise ValueError('First lock did not occur')
    print(f'{len(matrix)} routes / {len(rooms)} rooms / {len(moves)} moves / {collisions} double triggers')
    if save:
        export(run,save,summary,moves,rooms)

def export(run,save,summary,moves,rooms):
    dest=(package / 'evidence' / save).resolve()
    if dest.parent != (package / 'evidence').resolve(): raise ValueError(save)
    dest.mkdir(parents=True,exist_ok=True)
    write(dest/'summary.csv',summary)
    write(dest/'rooms.csv',rooms)
    write(dest/'moves.csv',moves)
    sources=json.loads((run / 'inputs.json').read_text(encoding='utf-8-sig'))
    manifest=''.join(sorted(f"{s['Hash'].lower()}  {Path(s['Path']).name}\n" for s in sources))
    (dest/'compile.sha256').write_text(manifest,encoding='utf-8',newline='\n')
    names=['input.csv','matrix/results.csv','matrix/visibility.csv','moves.csv','rooms.csv']
    hashes=''.join(f'{sha256((run/name).read_bytes()).hexdigest()}  {name}\n' for name in names)
    (dest/'outputs.sha256').write_text(hashes,encoding='utf-8',newline='\n')
    print('Normalized compilation inputs:',sha256(manifest.encode()).hexdigest())

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--quick',action='store_true')
    parser.add_argument('--bell',action='store_true')
    parser.add_argument('--tempo',action='store_true')
    parser.add_argument('--save')
    args=parser.parse_args()
    check(package/'tmp'/args.run,args.bell,args.tempo,args.quick,args.save)
