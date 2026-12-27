"""Independently reconcile J31 input tape, room events, pair ledger and v6 snapshots."""
import base64, csv, gzip, hashlib, itertools, json, sys, zipfile
from collections import defaultdict
sys.dont_write_bytecode = True
from run import HERE, WORK, need, frozen, sha, text, write, shutil, lobby

RECORD = HERE/'evidence'
ARTIFACTS = ('matrix.csv','events-j31.csv','input.csv.gz','settlement.zip')
END = 'ending:ENDGAME_TRIAL'
def digest(b): return hashlib.sha256(b).hexdigest().upper()
def b64(s): return base64.b64encode(s.encode()).decode()
def rows(p): return list(csv.DictReader(text(p).splitlines()))

def archive(case):
    need(case.parent==WORK and text(case/'Lobby.cs')==lobby(), 'unexpected probe')
    root, = case.glob('synthetic-*')
    with zipfile.ZipFile(case/'settlement.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted((case/'saves').glob('*.json')): z.write(p,'saves/'+p.name)
        for p in sorted(root.glob('*/Expedition/*')): z.write(p,p.parent.parent.name+'/'+p.name)

def payload(z,r):
    name='saves/{case}-{round}-{event}-{client}.json'.format(**r)
    raw=z.read(name)
    env=json.loads(raw)
    need(digest(raw)==r['disk'] and env['version']==6 and digest(env['payload'].encode())==env['checksum'].upper(),name)
    d=json.loads(env['payload']); w=d['world']
    need(d['classId']==r['job'] and d['level']==50 and d['activePresetId']==r['preset'] and
         w['landmarkChoice']==r['bridge'] and d['materials']==([{'itemId':'bell_cord','quantity':1}] if r['cord']=='1' else [])
         and d['gold']==int(r['gold']) and d['experience']==int(r['xp']) and len(d['inventory'])==int(r['items']),name)
    need(w['claimedWorldRewards']==([r['key']] if r['key'] else []) and w['worldFlags'].count(END)==int(r['claims'])==bool(r['key']),name)
    return d

def book(z,case,key,kind,value):
    name=case+'/'+digest(key.encode())+'.'+kind
    need(z.read(name)==(value+'\n'+digest(value.encode())).encode(),name)

def inputs(case, m, frames, terminal):
    first=frames[0]
    win=terminal['event']=='win'
    need(len(frames)==int(terminal['elapsed']) and len(frames)>0,case+' incomplete input')
    seen=set(); guest=set(); used=set(); sent=set()
    last=None
    for n,r in enumerate(frames):
        need(int(r['elapsed'])==n and int(r['tick'])==int(first['tick'])+n and
             (not last or int(r['hSeq'])>int(last['hSeq']) and int(r['gSeq'])>=int(last['gSeq'])),case+' sequence')
        last=r; seen.add(int(r['step']))
        if r['guestStep']: guest.add(int(r['guestStep']))
        for i in ('0','1'):
            a=int(r['send'+i]); b=int(r['appliedSeat'+i])
            need(0<=a<2**24 and 0<=b<2**24,case+' key range')
            if a: sent.add(i)
            if b: used.add(i)
        need(r['send'+m['host']]==r['appliedSeat'+m['hostSeat']],case+' local input')
    need(used==sent==({'0','1'} if win else set()),case+' seat inputs')
    if win: need(seen==guest==set(range(6)),case+' client step coverage')

def validate(out):
    if out!=RECORD and not (out/'settlement.zip').exists(): archive(out)
    matrix=rows(out/'matrix.csv'); log=rows(out/'events-j31.csv')
    events={ (r['case'],int(r['round']),r['event'],int(r['client'])):r for r in log }
    need(len(events)==len(log),'duplicate event')
    tape=defaultdict(list)
    with gzip.open(out/'input.csv.gz','rt',encoding='utf8') as f:
        for r in csv.DictReader(f): tape[r['case'],int(r['start'])].append(r)
    frames=sum(map(len,tape.values()))
    teams=['SS','SM','MM']; modes=['normal','rtt120','jitter','drop','returns']
    need(len(matrix)==len(set(r['room'] for r in matrix))==30 and {r['case'] for r in matrix}==
         {f'{t}-{m}-{h}' for t,m,h in itertools.product(teams,modes,(0,1))},'matrix')
    runs=set(); clients={}; ends={}; stats=defaultdict(int)
    with zipfile.ZipFile(out/'settlement.zip') as z:
        need(len(z.namelist())==len(set(z.namelist()))==492+126,'expected 492 v6 snapshots and 126 ledger files')
        for m in matrix:
            case=m['case']; team=m['team']; mode=m['mode']; h=int(m['host']); hs=int(m['hostSeat'])
            n=3 if mode=='returns' else 1
            def ev(j,k,i): return events[case,j,k,i]
            def both(j,k): return [ev(j,k,i) for i in (0,1)]
            need(case==f'{team}-{mode}-{h}' and int(m['hSeq'])>0 and int(m['gSeq'])>0 and m['result']=='PASS' and
                 m['hSeq']==m['seenH'] and m['gSeq']==m['seenG'] and
                 [int(m[k]) for k in 'starts losses retries wins returns resumes requests deliveries firsts'.split()]==
                 [n+1,1,1,n,n,3 if mode=='drop' else 0,4,1,2*(1-h)],case+' totals')
            for k in 'starts wins losses resumes deliveries firsts'.split(): stats[k]+=int(m[k])
            net=[int(m[k]) for k in 'delayMs jitterMs batches minTicks maxTicks sumTicks'.split()]
            delay,jit,b,low,high,total=net
            if mode in ('rtt120','jitter'):
                need(m['server']!=m['port'] and delay==120 and b>100 and
                     (jit==35 and low<7 and high>8 if mode=='jitter' else jit==0 and low==7 and high==8 and abs(total/b-7.2)<.1),case+' relay')
            else: need(m['server']==m['port'] and net==[0]*6,case+' direct')
            for i in (0,1):
                key=(team,mode,i)
                before,bridge,replay,loss=[ev(0,k,i) for k in ('before','bridge','replayed','loss')]
                ident=tuple(before[k] for k in ('player','character','seat','job','preset'))
                need(ident==clients.setdefault(key,ident) and int(before['seat'])==(hs if i==h else 1-hs) and
                     before['job']==('summoner' if team[i]=='M' else 'swordsman') and before['preset']=='build_'+'ab'[i],case+' roster')
                need((not h and before['claims']=='0' or h and ends[key]==before['disk']) and
                     int(before['cord'])==int(i>=h) and int(bridge['cord'])==int(i>h) and
                     bridge['disk']==replay['disk']==loss['disk'] and (bridge['disk']!=before['disk'])==(i==h),case+' bridge/death')
                old,post,_,_=[payload(z,r) for r in (before,bridge,replay,loss)]
                if i==h:
                    need(post['processedRequests']==['delivery.v1.'+b64(before['player'])+'.'+before['character']+'.bridge']
                         and post['world']['landmarkChoice']=='bridge',case+' world key')
                    for field in ('processedRequests','materials','world'): old[field]=post[field]
                    need(old==post,case+' other inventory changed')
                if mode=='drop':
                    for label in ('combat','before-save','before-ack'):
                        cut,back=[ev(1,p+label,i) for p in ('cut-','resume-')]
                        need(int(back['epoch'])>int(cut['epoch']) and int(back['tick'])-int(cut['tick'])>=23 and
                             all(cut[k]==back[k] for k in ('run','player','phase','receipt','disk','locks')) and
                             (not cut['receipt'])==(label=='combat'),case+' reconnect '+label)
            for j in range(n+1):
                term=both(j,'win' if j else 'loss'); run=term[0]['run']
                need(run and run not in runs and all(term[0][k]==term[1][k] for k in
                     ('run','frame','state','tick','revision','hSeq','gSeq','elapsed','phase')),case+' terminal digest')
                runs.add(run); inputs(case,m,tape.pop((case,j+1)),term[0])
                if j:
                    pair=sorted(term,key=lambda r:r['seat'])
                    book(z,case,run,'win','\n'.join(r['receipt'] for r in pair))
                for i,r in enumerate(term):
                    start=ev(0 if j<2 else j,'retry' if j==1 else 'battle',i)
                    need(start['run']==run and start['locks']=='1' and r['locks']=='0' and r['frame'] and
                         r['state']==('Cleared' if j else 'Failed') and bool(r['receipt'])==bool(j),case+' start/result')
                    if not j: continue
                    claim='expedition.v1.'+b64(run)+'.'+b64(r['player'])+'.'+END
                    need(r['receipt'].startswith(claim+'.'+r['character']+'.') and int(r['swaps'])==2 and float(r['damage'])>0,case+' award')
                    book(z,case,r['receipt'],'ack',r['receipt'])
                    written,home=ev(j,'written',i),ev(j,'home',i)
                    first=not h and j==1
                    need(r['disk']==ev(j-1,'loss' if j==1 else 'home',i)['disk'] and
                         written['disk']==home['disk'] and home['map']=='dusk_town' and home['phase']=='Lobby' and
                         written['receipt']==r['receipt'] and not home['receipt'] and home['claims']=='1' and
                         home['payout']==('FirstWin' if first else 'AlreadyCompleted'),case+' home')
                    original=payload(z,r)
                    if first:
                        original['world']['claimedWorldRewards'].append(claim)
                        original['world']['worldFlags'].append(END)
                    need(original==payload(z,written)==payload(z,home),case+' expected only first win changes')
                    if j==n:
                        need(home['hSeq']==m['hSeq'] and home['gSeq']==m['gSeq'],case+' last sequences')
                        ends[team,mode,i]=home['disk']
    for r in log:
        m=next(v for v in matrix if v['case']==r['case'])
        need(r['room']==m['room'] and tuple(r[k] for k in ('player','character','seat','job','preset'))==
             clients[m['team'],m['mode'],int(r['client'])],r['case']+' event identity')
    need(not tape and len(runs)==72 and len(set(v[0] for v in clients.values()))==30,'runs / identity')
    print(f'PASS J31 30 rooms; {len(log)} observations; {frames} input pairs; {dict(stats)}; 492 saves, 42 win, 84 ack')

def files(): return [HERE/k for k in ('run.py','verify.py','Matrix.cs','Delay.cs','progress.md')]+[RECORD/k for k in ARTIFACTS]

def manifest(): return ''.join(f'{sha(p)}  {p.relative_to(HERE).as_posix()}\n' for p in files())

if __name__=='__main__':
    frozen()
    if len(sys.argv)==3 and sys.argv[1]=='--archive':
        case=(WORK/sys.argv[2]).resolve()
        need(case.parent==WORK and case.name.startswith('run-') and not RECORD.exists(),'select fresh evidence')
        validate(case)
        RECORD.mkdir()
        for name in ARTIFACTS: shutil.copyfile(case/name, RECORD/name)
        write(HERE/'evidence.sha256',manifest())
    elif len(sys.argv)==1:
        need(text(HERE/'evidence.sha256')==manifest(),'evidence drift')
        validate(RECORD)
    else: raise SystemExit('use python -B verify.py')
