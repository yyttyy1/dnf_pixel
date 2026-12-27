"""Check gate equivalence and measured shortest paths; archive only nonsave evidence."""
from bisect import bisect_right
from hashlib import sha256
from itertools import combinations
import argparse
import json
from apply import HERE, J16, WORK, CFG, PIN, read, write, require, verify, thresholds, fingerprint


def validate(case):
    project = case/'Project'
    original = verify(J16)
    require(original == (case/'j16-before.sha256').read_bytes() == (case/'j16-after.sha256').read_bytes(), 'J16 changed')
    baseline = set(original.splitlines(keepends=True))
    candidate = fingerprint(project)
    for file in ('source.sha256','after.sha256','built-input.sha256','economy/before.sha256','economy/after.sha256','balance/before.sha256'):
        require((case/file).read_bytes() == candidate, file)
    require((case/'changes.sha256').read_bytes() == b''.join(r for r in candidate.splitlines(keepends=True) if r not in baseline), 'changes')
    for file in (HERE/CFG).glob('*.csv'):
        require((project/CFG/file.name).read_bytes() == file.read_bytes(), file)
    before, after = [read(src/CFG/'Progression.csv') for src in (J16,project)]
    old, new = thresholds(before), thresholds(after)
    require(len(after) == 50 and int(after[-1]['expToNext']) == 0 and old[-1] == new[-1] == 76433, 'cap')
    for field in ('baseHp','baseMp','baseAttack'):
        require(all(r[field] == before[old.index(n)][field] for r,n in zip(after,new)),field)
    def gates(rows, points):
        return {flag:xp for row,xp in zip(rows,points) for flag in row['unlocks'].split('|') if flag}
    require(gates(before,old)==gates(after,new), 'unlock XP moved')
    for table, keys in (('Items',['requiredLevel']), ('EquipmentSlots',['level']), ('Ascensions',['requiredLevel']),
                        ('Regions',['EntryLevel','ExitLevel']),('Nodes',['RequiredLevel']),('Rules',['RequiredLevel'])):
        rows, updated = [read(src/CFG/(table+'.csv')) for src in (J16,project)]
        for a,b in zip(rows,updated,strict=True):
            for field in keys:
                require(old[int(a.pop(field))-1] == new[int(b.pop(field))-1], (table,field))
            require(a==b,(a,b))
    for name in ('Ledger','FirstClears','Enhancements','Recipes','DropTable','Routes'):
        require((J16/CFG/(name+'.csv')).read_bytes() == (project/CFG/(name+'.csv')).read_bytes(), name)
    migration = read(HERE/'migration.csv')
    for total in range(76434):
        i = bisect_right(old,total)-1
        mapped = migration[i]
        n, r = int(mapped['newLevel']), int(mapped['newRemainder'])+total-old[i]
        require(n==bisect_right(new,total) and r==total-new[n-1] and (n<50 or r==0), total)
    ledger = read(project/CFG/'Ledger.csv')
    optional = [int(r['XP']) for r in ledger if r['Required']=='0']
    for size in range(5):
        for subset in combinations(optional,size):
            require(sum(subset) + 67812 < 76433, 'early cap before final fight')
    report = json.loads((case/'economy/summary.json').read_bytes())
    for key, count in {'comparisons':1073,'rejected':827,'thresholds':147,'echoWins':45}.items():
        require(sum(row[key] for row in report['routes'].values())==count,key)
    require(len(read(case/'balance/results/traces.csv'))==56 and len(read(case/'balance/results/trial.csv'))==9,'G07')
    require('72 routes, 288 bosses, 195 focused' in (case/'verified.txt').read_text(encoding='utf8'),'J17')
    clean = read(case/'clean/ledger.csv')
    output = []
    for path in ('standard','bridge','clock'):
        runs = sorted({r['run'] for r in clean if '-'+path+'-' in r['run']})
        require(len(runs)==24,path)
        for chapter,(level,xp) in enumerate([(10,1880),(20,17043),(35,44236),(50,76433)],1):
            count = 4 if chapter>1 or path=='standard' else 2
            for run in runs:
                steps = [r for r in clean if r['run']==run and (chapter-1)*9<int(r['cumulativeGrants'])<=chapter*9]
                last = steps[-1]
                require((int(last['level']),int(last['xp']))==(level,xp),run)
                expected = chapter*4 - (2 if path!='standard' else 0)
                require(int(last['rooms'])==expected and len(steps)==(9 if count==4 else 6),run)
            output.append(dict(route=path,chapter=chapter,cases=len(runs),fights=count,extraFights=0,
                               cumulativeFights=expected,cumulativeXP=xp,endLevel=level,claims=chapter*9))
    write(case/'paths.csv',output)
    print('PASS',PIN,'->',sha256(candidate).hexdigest(),'76434 XP states, 72 journeys, 3 balanced routes')


def collect(case,publish):
    audited = next(p for p in case.glob('check-*') if (p/'outputs.sha256').exists())
    files = {'changes.sha256':case/'changes.sha256','evidence/paths.csv':case/'paths.csv'}
    for folder, names in [(audited,['results.csv','zero.csv','summary.csv','rooms.csv']),
                          (case/'economy',['summary.json','thresholds.csv','balances.csv','failures.csv']),
                          (case/'balance/results',['pairs.csv','trial.csv','combat.csv','traces.csv'])]:
        for name in names:
            files['evidence/'+name] = folder/name
    for dest,src in files.items():
        if publish:
            (HERE/dest).parent.mkdir(exist_ok=True,parents=True)
            (HERE/dest).write_bytes(src.read_bytes())
        require(src.read_bytes()==(HERE/dest).read_bytes(),dest)
    names = sorted([*files,'apply.py','check.py','evidence.py','migration.csv',
                    *(f.relative_to(HERE).as_posix() for f in (HERE/CFG).glob('*.csv'))])
    data = ''.join(f'{sha256((HERE/file).read_bytes()).hexdigest()}  {file}\n' for file in names).encode()
    if publish:
        (HERE/'evidence.sha256').write_bytes(data)
    require((HERE/'evidence.sha256').read_bytes()==data,'evidence mismatch')
    print(len(names),'items',sha256(data).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case')
    parser.add_argument('--publish',action='store_true')
    opts = parser.parse_args()
    folder = (WORK/opts.case).resolve(strict=True)
    require(folder.parent==WORK and folder.name.startswith('run-'),folder)
    validate(folder)
    collect(folder,opts.publish)
