from collections import Counter
from pathlib import Path
import csv, json, io

HERE = Path(__file__).resolve().parent

def require(ok,reason):
    if not ok: raise ValueError(reason)


def compare(data):
    with (HERE.parent/'balance-economy/fixed-seeds.csv').open(encoding='utf-8-sig',newline='') as f:
        projected={(v['C1Route'],v['Preset'],int(v['Seed']),v['Variant']):v for v in csv.DictReader(f) if v['Scenario']=='fixed-draw'}
    runs={(r['shortcut'],r['template'],r['seed'],'base' if case['tag']=='000' else 'wood'):r for case in data['runs'] for r in [case['run']]}
    require(len(runs)==len(data['runs'])==48,'Missing journeys')
    pairs=[]
    for k,a in runs.items():
        way,build,seed,v=k
        paid=[x for x in a['attempts'] if x['code']!='MaterialsInsufficient']
        prediction=projected[k]
        require(a['rooms']==10 and a['claims']==27 and a['xp']==44236 and a['rang']==(way=='clock'),k)
        require(a['attempts'][0]['before'][:2]==[5,2],k)
        if v!='base':continue
        b=runs[way,build,seed,'wood']
        def phase(r,c):return [x for x in r['attempts'] if x['ch']==c]
        require(phase(a,2)==phase(b,2) and a['ticks']==b['ticks'],k)
        require(a['bag']==b['bag'],k)
        again=phase(b,3)
        second=next(x for x in paid if x['target']==2)
        require(second['after'][:2]==[2,0],k)
        if second['code']=='EnhancementFailed':
            require(phase(a,3)[0]['code']=='MaterialsInsufficient' and phase(a,3)[0]['before'][:2]==[2,0],k)
            require(again[0]['target']==2 and again[0]['before'][:2]==[2,1] and again[0]['after'][:2]==[0,0],k)
            require(again[0]['roll']==phase(a,3)[0]['roll'] and again[-1]['code']=='MaterialsInsufficient',k)
            result=again[0]['code']
        else:
            require(a['weaponPlus']==b['weaponPlus'] and all(x['code']=='MaterialsInsufficient' for x in again),k)
            result='NotNeeded'
        pairs.append(dict(route=way,build=build,seed=seed,first=second['code'],firstRoll=second['roll'],retry=result,
            retryRoll=again[0]['roll'] if result!='NotNeeded' else '',basePlus=a['weaponPlus'],woodPlus=b['weaponPlus'],
            predictedBase=int(prediction['WeaponPlus']),predictedWood=int(projected[way,build,seed,'wood']['WeaponPlus']),
            ticks=a['ticks']))
    print('pairs',len(pairs),Counter(p['retry'] for p in pairs),'projection drifts',sum((p['basePlus'],p['woodPlus'])!=(p['predictedBase'],p['predictedWood']) for p in pairs))
    require(all((p['basePlus'],p['woodPlus'])==(p['predictedBase'],p['predictedWood']) for p in pairs),'Mismatched projection')
    require(Counter(p['retry'] for p in pairs)=={'NotNeeded':18,'Ok':4,'EnhancementFailed':2}, 'Retry sample changed')
    stream=io.StringIO(newline='');out=csv.DictWriter(stream,fieldnames=list(pairs[0]),lineterminator='\n');out.writeheader();out.writerows(pairs)
    return stream.getvalue()

if __name__=='__main__': print(compare(json.loads((HERE/'report.json').read_text())))
