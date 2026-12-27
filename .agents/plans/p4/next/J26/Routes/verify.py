"""Cross-check both J26 passes with 50-level G50 outcomes and J25 sword settlements."""
import argparse
import csv
import gzip
import json
from itertools import product
from pathlib import Path
import tempfile
from run import HERE, OUT, ROOT, INDEX, PACK, OUTPUTS, PIN, rows, require, digest, manifest, fingerprint, stage

G50=PACK/'G50/evidence'
J25=PACK/'J25/Replay/evidence'
WAYS=('standard','bridge','clock')
FORKS=[''.join(p) for p in product('AB',repeat=3)]
BUILDS={'chase':'build_a','guard':'build_b','flow':'build_c'}
EXPECTED={f'{t}-{w}-{f}' for t,w,f in product(BUILDS,WAYS,FORKS)}
STEPS=[(10,1880),(20,17043),(35,44236),(50,76433)]
SPECIAL=['gate_wall_charge','mine_vent','rift_reflux','court_echo']
# G50 run-owcmcczq/check-qp6dp109/outputs.sha256. Pin its comparison columns here so
# reruns need only repository fixtures and the frozen J26 candidate, not old temp trees.
G50_RAW={
    'results.csv':'994e3f3d8b170e30c3cae50101f1ea0490b44fc44bb49d85b43eacaa351cc766',
    'ledger.csv':'14ababa1e09d582466f2ab741e22726a85ce60d8bac9e55dc25dbebfc458eadd',
    'signals.csv':'4359c274c5e2e151f8f4c59f5760a97cdaa87f449cb2417234c46bad61f8675f',
}


def groups(path):
    result={}
    for row in rows(path):
        result.setdefault(row['run'],[]).append(row)
    require(set(result)==EXPECTED,path)
    return result


def check_files(folder,pin):
    source=INDEX.read_bytes()
    require(digest(source)==pin and source==fingerprint(ROOT)==(folder/'source.sha256').read_bytes()==
            (folder/'after.sha256').read_bytes(),'candidate mismatch')
    with tempfile.TemporaryDirectory(dir=OUT,prefix='fixtures-') as tmp:
        copy=Path(tmp)
        stage(copy)
        expected=[name for name in copy.iterdir() if name.is_file()]
        require(len(expected)==6,'fixture set')
        require(all(p.read_bytes()==(folder/p.name).read_bytes() for p in expected),'staging inputs changed')
    candidates={}
    for line in source.decode().splitlines():
        h,key=line.split('  ',1)
        if key=='Assets/Data/Campaign.json' or (key.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/'))
                and key.endswith('.cs') and not key.endswith('/UnityKeyboardAdapter.cs')):
            candidates[key]=h
    fixtures=[folder/name for name in ('plans.json','Matrix.cs','Routes.cs','TrialInputs.cs','Pilot.cs','Keys.cs')]
    inputs=manifest(folder,fixtures+[folder/k for k in candidates])
    require(inputs==(folder/'inputs.sha256').read_bytes() and all(digest((folder/k).read_bytes())==h
            for k,h in candidates.items()),'source subset')
    compiled=[s.strip('"') for s in (folder/'build.rsp').read_text(encoding='utf-8-sig').splitlines() if s.endswith('.cs"')]
    require(sorted(compiled)==sorted(str(folder/k) for k in [*candidates,*(p.name for p in fixtures)] if k.endswith('.cs')),
            'compiler source list')
    outputs=(folder/'outputs.sha256').read_bytes()
    for step in ('record','play'):
        d=folder/step
        require(outputs==manifest(d,[d/n for n in OUTPUTS]),step)
    for reference in [G50/'results.csv',G50/'rooms.csv',J25/'journey.csv']:
        index=(reference.parents[1]/'evidence.sha256').read_text(encoding='utf8').splitlines()
        require(f'{digest(reference.read_bytes())}  evidence/{reference.name}' in index,reference)
    return {'candidate':pin,'files':len(source.splitlines()),'sources':len(candidates)-1,'inputs':digest(inputs),
            'outputs':digest(outputs)}


def ledger_check(name,way,ledger,steps):
    for actual,original in zip(ledger,steps,strict=True):
        fields=('cumulativeGrants','level','xp','rooms','grants')
        expected=('step','level','xp','battles','added')
        require([actual[k] for k in fields]==[original[k] for k in expected],(name,actual))
    received=[key for row in ledger for key in row['grants'].split('|')]
    require(len(received)==len(set(received))==36 and len(ledger)==(36 if way=='standard' else 33),name)
    ends=[]
    for c,(lv,xp) in enumerate(STEPS,1):
        step=next(r for r in ledger if r['cumulativeGrants']==str(c*9))
        count=c*4-(0 if way=='standard' else 2)
        require((int(step['level']),int(step['xp']),int(step['rooms']))==(lv,xp,count),(name,c))
        ends.append([name,c,step['level'],step['xp'],step['rooms'],step['cumulativeGrants']])
    return ends


def fight_check(name,way,forks,fights,bosses,signals):
    nodes=[f'C{c}-0{i}' for c in range(1,5) for i in range(1,5)
           if way=='standard' or c>1 or i in (1,4)]
    require([r['node'] for r in fights]==nodes and all(r['clears']=='1' and float(r['hp'])>0 and
            int(r['ticks'])>0 for r in fights),name)
    for f in fights:
        c=int(f['node'][1])
        if c>1 and f['node'][-1] in '34':
            require(f['branch']==f'C{c}-{forks[c-2]}',(name,f))
    found=[]
    for c,(actual,before) in enumerate(zip((f for f in fights if f['node'].endswith('-04')),bosses,strict=True),1):
        for key in ('run','node','branch','level','attackScale','maxHp','ticks','phase2','bossDied'):
            require(actual[key]==before[key],(name,c,key,actual[key],before[key]))
        seen=[s for s in signals if s['node']==actual['node'] and s['phase']=='2']
        def when(event,move=None):
            times=[int(s['tick']) for s in seen if s['event']==event and (move is None or s['detail']==move)]
            require(len(times)==1,(name,c,event,move,times))
            return times[0]
        move=SPECIAL[c-1]
        p,w,a,d=when('EnteredPhase'),when('EnemyWarning',move),when('EnemyAttack',move),when('EnemyDied')
        require(0<p<w<a<d<=int(actual['ticks']) and p==int(actual['phase2']) and d==int(actual['bossDied']),(name,c))
        found.append([name,actual['node'],actual['branch'],p,move,w,a,d,actual['ticks']])
    return found


def trial_check(name,trial,result):
    require([(r['attempt'],r['step']) for r in trial]==list(product('12','123456')),name)
    for first,again in zip(trial[:6],trial[6:],strict=True):
        require(all(first[k]==again[k] for k in ('ticks','hp','mp','boss')) and int(first['ticks'])>0,name)
    require(trial[-1]['boss']=='0' and sum(int(r['ticks']) for r in trial[:6])==int(result['trialTicks']),name)


def audit(folder,summary):
    replay=folder/'record'
    results=groups(replay/'results.csv')
    old=groups(G50/'results.csv')
    require(results==old,'G50 summary mismatch; compare by route before accepting')
    bosses=groups(G50/'rooms.csv')
    reference=rows(J25/'journey.csv')
    claims=groups(replay/'ledger.csv')
    fights=groups(replay/'fights.csv')
    signals=groups(replay/'signals.csv')
    trials=groups(replay/'trials.csv')
    ends=[]
    phases=[]
    ticks=0
    for name in sorted(EXPECTED):
        template,way,forks=name.split('-')
        result,=results[name]
        require(result['preset']==BUILDS[template] and result['way']==way and result['forks']==forks and
                result['rooms']==('16' if way=='standard' else '14') and result['state']=='PASS',name)
        steps=[r for r in reference if r['route']=='swordsman-'+way]
        ends.extend(ledger_check(name,way,claims[name],steps))
        phases.extend(fight_check(name,way,forks,fights[name],bosses[name],signals[name]))
        trial_check(name,trials[name],result)
        ticks+=sum(int(r['ticks']) for r in fights[name]+trials[name])+25  # trial withdrawal
    require(len(ends)==len(phases)==288 and ticks*6==(replay/'keys.bin').stat().st_size,'missing samples')
    summary.update(routes=len(results),rooms=sum(map(len,fights.values())),settlements=sum(map(len,claims.values())),
                   claimKeys=len(results)*36,bosses=len(phases),signals=sum(map(len,signals.values())),
                   trialStages=sum(map(len,trials.values())),ticksPerPass=ticks)
    require((summary['rooms'],summary['settlements'],summary['trialStages'])==(1056,2448,864),summary)
    require({name:digest((replay/name).read_bytes()) for name in G50_RAW}==G50_RAW,'different G50 ledger, boss signals or results')
    summary['identicalToG50']=list(G50_RAW)
    return ends,phases


def write(folder,summary,ends,phases,publish):
    root=Path(tempfile.mkdtemp(dir=folder,prefix='audit-'))
    for name in ('source.sha256','inputs.sha256','outputs.sha256','plans.json'):
        (root/name).write_bytes((folder/name).read_bytes())
    for name in OUTPUTS:
        data=(folder/'record'/name).read_bytes()
        if name=='keys.bin':
            name+='.gz'
            packed=gzip.compress(data,mtime=0)
            require(gzip.decompress(packed)==data,'invalid tape')
            data=packed
        (root/name).write_bytes(data)
    for report,columns,data in [
        ('chapters','run,chapter,level,xp,cumulativeFights,grants',ends),
        ('bosses','run,node,branch,phase2,skill,warning,attack,bossDied,ticks',phases)]:
        with (root/(report+'.csv')).open('w',encoding='utf8',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(columns.split(','))
            w.writerows(data)
    (root/'summary.json').write_bytes((json.dumps(summary,indent=2)+'\n').encode())
    print(root,summary,flush=True)
    if not publish:
        return
    evidence=HERE/'evidence'
    require(evidence.resolve()==evidence and digest(INDEX.read_bytes())==summary['candidate'],'bad archive target')
    evidence.mkdir(exist_ok=True)
    targets=[HERE/name for name in ('Routes.cs','run.py','verify.py')]
    for src in root.iterdir():
        dest=evidence/src.name
        require(not dest.is_symlink(),dest)
        dest.write_bytes(src.read_bytes())
        targets.append(dest)
    index=manifest(HERE,targets)
    (HERE/'evidence.sha256').write_bytes(index)
    print('archived',len(targets),digest(index),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',help='run-... below .agents/tmp/p4-j26-routes/')
    parser.add_argument('--pin',default=PIN)
    parser.add_argument('--publish',action='store_true',help='archive verified results in this package only')
    opts=parser.parse_args()
    folder=(OUT/opts.folder).resolve(strict=True)
    require(folder.parent==OUT and folder.name.startswith('run-'),folder)
    summary=check_files(folder,opts.pin)
    ends,phases=audit(folder,summary)
    write(folder,summary,ends,phases,opts.publish)
