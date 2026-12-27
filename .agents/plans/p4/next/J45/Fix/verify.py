"""Reconcile the J45 two-seat map trace with received commands, v6 saves and pair ledgers."""
import base64, csv, hashlib, json, shutil, sys, zipfile
sys.dont_write_bytecode=True
from run import HERE, WORK, frozen, lobby, need, put, sha, text

RECORD=HERE/'evidence'
FILES=('matrix.csv','trace.csv','commands.csv','results.txt','settlement.zip')
TOWN='dusk_town'
PIER='bell_quay'
END='ending:ENDGAME_TRIAL'
def digest(raw): return hashlib.sha256(raw).hexdigest().upper()
def b64(s): return base64.b64encode(s.encode()).decode()
def rows(p): return list(csv.DictReader(text(p).splitlines()))
def xy(r): return (int(r['x']),int(r['y']))

def archive(case):
    need(case.parent==WORK and text(case/'Lobby.cs')==lobby(),'driver mismatch')
    root,=case.glob('synthetic-*')
    with zipfile.ZipFile(case/'settlement.zip','x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted((case/'saves').glob('*.json')): z.write(p,'saves/'+p.name)
        for p in sorted(root.glob('*/Expedition/*')): z.write(p,p.parent.parent.name+'/'+p.name)

def profile(z,key,stage,r):
    raw=z.read(f'saves/{key}-{stage}-{r["client"]}.json')
    s=json.loads(raw)
    need(digest(raw)==r['disk'] and s['version']==6 and digest(s['payload'].encode())==s['checksum'].upper(),key+' v6')
    p=json.loads(s['payload'])
    need(p['level']==50 and p['classId']==r['job'] and p['activePresetId']==r['preset'] and
         p['world']['worldFlags'].count(END)==int(r['claims'])==len(p['world']['claimedWorldRewards']),key+' roster/claims')
    return p

def ledger(z,key,ext,name,value):
    path=key+'/'+digest(name.encode())+'.'+ext
    need(z.read(path)==(value+'\n'+digest(value.encode())).encode(),path)

def requests(m,log,prior):
    key=m['case']; raid=key.endswith('raid'); starts=0; replay=[]; split=[]; failed=[]; lost=0
    for c in log:
        action=c['action']; ok=c['accepted']=='True'; drop=c['dropped']=='True'; stale=c['repeated']=='True'
        body=(c['body'],c['room'],c['seat'],c['transfer'],c['epoch'],action)
        if stale:
            need(body in prior and not ok and not drop and c['seat']!=m['hostSeat'] and
                 int(c['epoch'])<int(c['epochA']),key+' stale command')
            replay.append(action)
        else:
            need(c['room']==m['room'],key+' room')
            prior.add(body)
        if drop:
            need(not ok and action in ('Loaded','Arrived') and c['seat']!=m['hostSeat'],key+' fault')
            lost+=1
        if ok:
            need(c['epoch']==c['epochA'] and c['transfer']==c['transferA'],key+' stale success')
            if action=='LoadFailed': failed.append(int(c['transfer']))
        if c['phase']=='Committed' and action in ('NearGate','Open','Cancel'):
            need(not ok and c['starts']=='0',key+' split start')
            split.append(action)
        if int(c['starts'])!=starts:
            need(ok and int(c['starts'])==starts+1 and c['run'] and
                 (action,c['phase'])==[('Open','Quay'),('Retry','Results')][starts],key+' admission')
            starts+=1
    need(starts==int(m['starts']) and lost==int(m['drops'])>0 and len(replay)==int(m['replays']),key+' totals')
    if raid:
        award='ConfirmFirst' if m['host']=='0' else 'ConfirmAgain'
        need(split==['NearGate','Open','Cancel'] and failed==[2,6] and
             replay==['Loaded','Loaded','Arrived','Open','Open',award,'Arrived'],key+' faults')
        need([c['room']==m['room'] for c in log if c['repeated']=='True']==[False]+[True]*6,key+' old room')

def validate(case):
    matrix,trace,log=[rows(case/name) for name in FILES[:3]]
    order=[f'{team}{h}-{kind}' for team in ('SS','SM','MM') for h in (0,1) for kind in ('town','raid')]
    need([m['case'] for m in matrix]==order and len({m['room'] for m in matrix})==12,'coverage')
    need({r['case'] for r in trace}=={r['case'] for r in log}==set(order),'case keys')
    runs=set(); identities={}; saves={}; prior=set()
    with zipfile.ZipFile(case/'settlement.zip') as z:
        need(len(z.namelist())==len(set(z.namelist()))==72,'archive count')
        for m in matrix:
            key=m['case']; team=m['team']; h=int(m['host']); raid=key.endswith('raid')
            need(key.startswith(team+str(h)) and m['result']=='PASS' and int(m['port'])>0 and
                 [int(m[k]) for k in ('starts','resumes','replays')]==([2,6,7] if raid else [0,0,0]),key+' totals')
            requests(m,[r for r in log if r['case']==key],prior)
            seats=[]
            for i in (0,1):
                stream=[r for r in trace if r['case']==key and int(r['client'])==i]
                ev={r['event']:r for r in stream}; seats.append(ev)
                need(len(stream)==len(ev)==(36 if raid else 4),key+' milestones')
                side=int(m['hostSeat'])^(i!=h); pid=(team,i)
                for r in stream:
                    identity=(r['player'],r['character'],r['seat'],r['job'],r['preset'])
                    need(identity==identities.setdefault(pid,identity) and r['room']==m['room'] and int(r['seat'])==side and
                         r['job']==('swordsman' if team[i]=='S' else 'summoner') and r['preset']=='build_'+'ab'[i],key+' identity')
                    if r['authority']=='Battle': need(r['mapA']==r['map']==PIER and r['locks']=='1',key+' split battle')
                for k in ('transfer','epoch','landing','revision','tick','netRev','starts','resumes','claims'):
                    seq=[int(r[k]) for r in stream]
                    need(seq==sorted(seq),key+' regression '+k)
                before=ev['lobby']; out=ev['host-exit']
                need(before['disk']==saves.get(pid,before['disk']) and out['map']==(PIER if raid else TOWN),key+' retained save')
                after=profile(z,key,'exit',out); saves[pid]=out['disk']
                need((int(m['x'+str(i)]),int(m['y'+str(i)]))==(782 if raid else 846,602),key+' exit')
                for stage in ('one-loaded','cancelled','missing-pier','precommit-aborted','load-expired')[:5 if raid else 2]:
                    r=ev[stage]
                    need(r['map']==TOWN and xy(r)==(846,602) and r['landing']==r['starts']==r['locks']=='0' and
                         r['disk']==before['disk'] and r['phase']==('Loading' if stage=='one-loaded' else 'Lobby'),key+' '+stage)
                if not raid:
                    need(before['disk']==out['disk'] and int(out['claims'])==h,key+' early exit'); continue
                pre=profile(z,key,'before',before); split=ev['split-no-open']
                need(split['mapA']==PIER and split['map']==(PIER if i==h else TOWN) and split['starts']=='0',key+' split')
                for n,kind in enumerate(('precommit','pier','holding','first-frame','before-ack','town')):
                    cut,back=ev['cut-'+kind],ev['resume-'+kind]
                    need(int(back['resumes'])==n+1 and int(back['epoch'])>int(cut['epoch']) and
                         back['arrived']==back['partner']=='True' and back['blocked']=='False' and all(cut[k]==back[k]
                         for k in ('starts','disk','claims','transfer','landing','map','receipt','netRun' if kind!='first-frame' else 'runA')),
                         key+' resume '+kind)
                for stage,y in [('resume-pier',224),('lost',140),('missing-town',140)]:
                    need(ev[stage]['map']==PIER and xy(ev[stage])==(296+48*side,y),key+' '+stage)
                home=ev['home']; won=ev['won']; lost=ev['lost']; retry=ev['retry']
                need(home['map']==TOWN and xy(home)==((720,728) if not h else (782,602)) and home['locks']=='0' and
                     out['locks']==str(int(i!=h)) and ev['resume-holding']['locks']=='0',key+' return')
                need(won['run']==retry['run'] and lost['run']==ev['resume-first-frame']['run'] and
                     lost['run']!=won['run'] and not lost['receipt'] and won['receipt']==ev['resume-before-ack']['receipt'],key+' run')
                claim='expedition.v1.'+b64(won['run'])+'.'+b64(won['player'])+'.'+END
                need(won['receipt'].startswith(claim+'.'+won['character']+'.'),key+' owner')
                ledger(z,key[:3],'ack',won['receipt'],won['receipt'])
                need(profile(z,key,'backup',out)==after,key+' backup before ACK')
                if not h:
                    need(profile(z,key,'blocked',before)==pre,key+' blocked backup')
                    pre['world']['worldFlags'].append(END); pre['world']['claimedWorldRewards'].append(claim)
                need(pre==after and before['disk']==lost['disk']==won['disk'] and
                     out['disk']==home['disk']==ev['cut-before-ack']['disk'] and (not h or before['disk']==out['disk']),key+' payout')
            if raid:
                for phase in ('lost','won'):
                    run=seats[0][phase]['run']
                    need(run and run==seats[1][phase]['run'] and run not in runs,key+' unique run'); runs.add(run)
                ordered=sorted([s['won'] for s in seats],key=lambda r:r['seat'])
                ledger(z,key[:3],'win',run,'\n'.join(r['receipt'] for r in ordered))
    need(len(runs)==12 and len({v[0] for v in identities.values()})==6,'unique roles and runs')
    results=text(case/'results.txt')
    need(results.count('both writer locks blocked ACK')==3 and results.count('PASS solo ')==2 and 'PASS J45/Fix ' in results,'driver results')
    print(f'PASS J45/Fix: 12 rooms; {len(trace)} client rows; {len(log)} requests; 36 resumes; 42 rejected replays; 36 saves; 6 locked and 12 pre-ACK backups; 6 wins; 12 ACKs')

def manifest():
    files=[HERE/p for p in ('run.py','verify.py','Faults.cs','progress.md')]+[RECORD/p for p in FILES]
    return ''.join(f'{sha(p)}  {p.relative_to(HERE).as_posix()}\n' for p in files)

if __name__=='__main__':
    frozen()
    if len(sys.argv)==3 and sys.argv[1]=='--archive':
        case=(WORK/sys.argv[2]).resolve()
        need(case.parent==WORK and case.name.startswith('run-') and not RECORD.exists(),'new record required')
        validate(case); RECORD.mkdir()
        for name in FILES: shutil.copyfile(case/name,RECORD/name)
        put(HERE/'evidence.sha256',manifest())
    elif len(sys.argv)==1:
        need(text(HERE/'evidence.sha256')==manifest(),'evidence drift'); validate(RECORD)
    else: raise SystemExit('python -B verify.py')
