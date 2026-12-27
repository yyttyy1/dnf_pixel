"""Compare the same nine paths and input policies before and after the two changes."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from verify import rows, key, write

package = Path(__file__).resolve().parent
if len(sys.argv) != 4:
    raise SystemExit('compare.py BASE_RUN BELL_RUN BOTH_RUN')
dirs = [(package/'tmp'/name).resolve() for name in sys.argv[1:]]
assert all(path.parent==(package/'tmp').resolve() for path in dirs)

def table(path):
    return {key(r):r for r in rows(path/'rooms.csv')}

def stream(path):
    traces={}
    for row in rows(path/'input.csv'):
        traces.setdefault(key(row),[]).extend([(row['key'],row['x'],row['y'])]*int(row['count']))
    return traces

base,bell,both=map(table,dirs)
tapes=list(map(stream,dirs))
assert base.keys()==bell.keys()==both.keys()
results=[]
for k,r in base.items():
    if r['node']!='C1-04':
        assert r==bell[k]==both[k]
        continue
    tape=[v[k] for v in tapes]
    if r['mode'] in ('edge','edgeR','wall','wallR'):
        # A and B: identical inputs through whichever hit occurs first.
        end=min(int(r['wall']),int(bell[k]['bell']) or int(bell[k]['wall']))
        assert end>0 and tape[0][:end]==tape[1][:end]
    elif r['mode'] in ('natural','fast'):
        assert tape[0]==tape[1]==tape[2]
        assert r['bossDied']==bell[k]['bossDied']==both[k]['bossDied']
        assert r['specialWarn']==bell[k]['specialWarn']=='0' and both[k]['specialWarn']=='1'
        assert r['specialChecked']==bell[k]['specialChecked']==both[k]['specialChecked']=='0'
    else:
        assert r==bell[k]
        continue
    row={'run':k[0],'mode':k[1],'sameInputsThrough':end if r['mode'].startswith(('edge','wall')) else len(tape[0])}
    for name,t in zip(('base','bell','both'),(base,bell,both)):
        for field in ('bell','wall','rescue','specialWarn','bossDied'):
            row[name+'_'+field]=t[k][field]
    results.append(row)
assert len(results)==42
write(package/'evidence/comparison.csv',results)
selected={'chase-standard-'+s for s in ('edge','edgeR','wall','wallR','counter','fast','quake')}
selected.update({'chase-clock-tower','chase-C2-A-counter','chase-C2-A-guard','chase-C3-A-counter','chase-C4-A-counter'})
write(package/'evidence/sample-input.csv',[row for row in rows(dirs[0]/'input.csv') if row['run'] in selected])
print('PASS: identical input through first impact in 24 wall scenarios, identical kill tick on all 18 C1 bursts, other chapters identical')
