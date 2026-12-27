"""Read-only G11 reconciliation. Compares entire saves, ordered ledgers and combat snapshots."""
import base64, csv, gzip, hashlib, json, sys, zipfile
from collections import defaultdict
from copy import deepcopy
sys.dont_write_bytecode = True
from run import HERE, frozen, need, sha, text

ARTIFACTS = ('faults.csv','frames.csv.gz','practice.csv','records.zip')
END = 'ending:ENDGAME_TRIAL'
def digest(b): return hashlib.sha256(b).hexdigest().upper()
def b64(s): return base64.b64encode(s.encode()).decode()
def rows(p): return list(csv.DictReader(text(p).splitlines()))
def key(r): return 'expedition.v1.'+b64(r['run'])+'.'+b64(r['player'])+'.'+END

def read_book(z, path):
    body,checksum=z.read(path).rsplit(b'\n',1)
    need(checksum.decode()==digest(body),path)
    return body.decode().splitlines()

def check_room(group, stage, ev, z, trace):
    tag=group+'-'+stage
    finals=[ev(stage,'victory',i) for i in range(2)]
    run=finals[0]['run']; host=int(finals[0]['host']); path=group+'-'+str(host)+'/'
    tickets=read_book(z,path+digest(run.encode())+'.win')
    need(len(tickets)==2 and run and len(trace)==int(finals[0]['elapsed']),tag+' journal or tick count')
    guest=finals[1-host]; seen=set()
    for n,r in enumerate(trace,1):
        need(r['run']==run and int(r['elapsed'])==n and r['actual']==r['control'] and len(r['actual'])==64,tag+' control')
        if r['away']=='1': need(r['seat'+guest['seat']]=='0',tag+' input while absent')
        seen.add(int(r['step']))
    need(seen==set(range(6)),tag+' incomplete stages')
    labels=['drain','fold']
    if stage=='initial': labels+=(['unwritten'] if 'mixed' in group else [])+['pending']
    for i,v in enumerate(finals):
        ticket=tickets[int(v['seat'])]
        need(v['run']==run and v['frame']==trace[-1]['actual'] and int(v['elapsed'])==len(trace) and
             v['swaps']=='2' and float(v['damage'])>0 and v['locks']=='0' and v['pending']=='1',tag+' terminal')
        need(ticket.startswith(key(v)+'.'+v['character']+'.') and digest(ticket.encode())==v['ticket'] and
             read_book(z,path+v['ticket']+'.ack')==[ticket],tag+' recipient or ACK')
        rejected=ev(stage,'wrong-seat',i)
        need(rejected['ticket']==v['ticket'] and rejected['result']=='Rejected' and rejected['pending']=='1',tag+' wrong seat')
        for label in labels:
            cut,back=(ev(stage,p+label,i) for p in ('cut-','back-'))
            ticks=int(back['tick'])-int(cut['tick'])
            need(cut['run']==run and ticks>0 and int(back['epoch'])>int(cut['epoch']) and
                 all(cut[k]==back[k] for k in 'phase room run player seat disk ticket locks pending'.split()),tag+' '+label)
            start,stop=int(cut['elapsed']),int(back['elapsed'])
            for row,n in ((cut,start),(back,stop)):
                need(row['frame']==trace[n-1]['actual'] and row['step']==trace[n-1]['step'],tag+' checkpoint')
            if label in ('drain','fold'):
                need(stop==start+ticks and cut['locks']=='1' and not cut['ticket'] and
                     any(r['away']=='1' for r in trace[start:stop]),tag+' running battle')
                need(cut['step']==back['step']==('2' if label=='drain' else '4') and
                     cut['swaps']==back['swaps']==('0' if label=='drain' else '1') and
                     (float(cut['mp'])==float(back['mp'])==0 if label=='drain' else
                      max(float(cut['mp']),float(back['mp']))<100),tag+' spent resources')
            else:
                need(start==stop==len(trace) and cut['ticket']==v['ticket'] and cut['pending']=='1',tag+' claim checkpoint')
    return len(labels),run

def profile(z, r):
    name='saves/{case}-{event}-{client}.json'.format(**r)
    raw=z.read(name); env=json.loads(raw); p=json.loads(env['payload'])
    need(digest(raw)==r['disk'] and env['version']==6 and digest(env['payload'].encode())==env['checksum'].upper(),name)
    need(p['activePresetId']==r['preset'] and p['classId']==r['job'] and p['level']==50 and p['gold']==int(r['gold']) and
         p['materials']==[{'itemId':'bell_cord','quantity':int(r['cord'])}] and
         p['echo']['rewarded']-2*len(p['echo']['bought'])==int(r['echo']) and
         p['world']['worldFlags'].count(END)==int(r['ended']) and len(p['world']['claimedWorldRewards'])==int(r['claims']),name)
    return p

def member(group,i,ev,z,history,mixed):
    first=ev('initial','victory',i); host=int(first['host']); solo=mixed and i==0
    ident=tuple(first[k] for k in ('player','character','seat','job'))
    base=ev('initial','before-practice',i); changed=ev('initial','changed',i)
    split=ev('initial','split',i); last=ev('swap','reload',i)
    need(base['job']==('swordsman' if group[i]=='S' else 'summoner') and base['preset']=='build_'+'ab'[i] and
         changed['preset']=='build_'+'ca'[i] and changed['build']!=base['build'] and
         [int(base[k]) for k in ('gold','echo','cord','ended','claims')]==[53 if i else 3971,0 if i else 7,1 if i else 3,int(solo),0],group+' profiles')
    need(split['result']==(('AlreadyCompleted' if solo else 'FirstWin') if mixed else
         ('Retry' if i==host else 'FirstWin')) and ev('initial','replay',i)['result']==
         ('' if not mixed and i==host else 'AlreadyCompleted'),group+' replay')
    need(ev('swap','old-ticket',i)['result']=='Rejected+AlreadyCompleted' and
         ev('swap','repeat',i)['result']=='AlreadyCompleted' and ev('swap','victory',i)['ticket']!=first['ticket'],group+' prior run')
    need(last['ended']=='1' and int(last['claims'])==int(not solo),group+' personal ending')
    if mixed:
        home=ev('initial','home',i)
        need((home['x'],home['y'])==(('782','602') if solo else ('720','728')),group+' handoff')
    else:
        for name,wait in [('lobby',1),('locked',1),('partial',int(i==host)),('recovered',0)]:
            carry=ev('recover',name,i)
            need(int(carry['pending'])==wait and carry['ticket']==(first['ticket'] if wait else ''),group+' '+name)
        need(ev('recover','locked',i)['result']==('SaveLocked' if i==host else 'AckLocked'),group+' lock')
    expected=profile(z,base); prev=base; build=base['build']; count=0
    for r in history:
        stage=r['case'].split('-')[-1]; event=r['event']; old=deepcopy(expected)
        need(int(r['host'])==(1-host if stage=='swap' else host),group+' host')
        if r['room']:
            need(tuple(r[k] for k in ('player','character','seat','job'))==ident and
                 r['room']==ev(stage,'lobby',0)['room'],group+' changed roster')
        if event=='changed':
            build=changed['build']; expected['activePresetId']=changed['preset']
        if not solo and ((event=='split' and (mixed or i!=host)) or (event=='recovered' and i==host)):
            expected['world']['worldFlags'].append(END)
            expected['world']['claimedWorldRewards'].append(key(first)); count+=1
        need(expected==profile(z,r) and (old==expected)==(r['disk']==prev['disk']) and r['build']==build,
             f'{group} client={i} {stage}/{event} foreign mutation')
        prev=r
    return count

def validate(out):
    logs=rows(out/'faults.csv'); practices=rows(out/'practice.csv'); tape=defaultdict(list)
    with gzip.open(out/'frames.csv.gz','rt',encoding='utf8') as f:
        for r in csv.DictReader(f): tape[r['case']].append(r)
    events={(r['case'],r['event'],int(r['client'])):r for r in logs}
    need(len(events)==len(logs)==366 and len(practices)==6 and len(tape)==12,'sample counts')
    stats=defaultdict(int); players=set(); rooms=set(); runs=set()
    with zipfile.ZipFile(out/'records.zip') as z:
        need(len(z.namelist())==len(set(z.namelist()))==402,'unexpected ledger records')
        for team in ('SS','SM','MM'):
            for mode in ('carry','mixed'):
                group=team+'-'+mode; mixed=mode=='mixed'
                def ev(stage,event,i): return events[group+'-'+stage,event,i]
                bell,=[r for r in practices if r['case']==group+'-initial']
                need(int(bell['ticks'])>0 and int(bell['pairs'])>0 and bell['hostCore']==bell['guestCore']=='0' and
                     0<int(bell['hostDamage'])<860 and int(bell['hostDamage'])+int(bell['guestDamage'])==860,group+' practice')
                for stage in ('initial','swap'):
                    tag=group+'-'+stage; trace=tape.pop(tag); stats['ticks']+=len(trace)
                    n,run=check_room(group,stage,ev,z,trace); stats['resumes']+=n; runs.add(run)
                    rooms.add(ev(stage,'lobby',0)['room'])
                if not mixed: rooms.add(ev('recover','lobby',0)['room'])
                for i in range(2):
                    who=ev('initial','lobby',i); players.add(who['player'])
                    need(int(who['seat'])==int(who['player']>ev('initial','lobby',1-i)['player']),group+' stable seat')
                    history=[r for r in logs if r['case'].startswith(group+'-') and int(r['client'])==i]
                    stats['first']+=member(group,i,ev,z,history,mixed)
                    stats['snapshots']+=len(history)
    need(len(rooms)==15 and len(players)==12 and len(runs)==12 and stats['resumes']==33 and stats['first']==9 and
         stats['snapshots']==366 and not tape,'totals')
    print('PASS J30 G11 | 15 rooms, 12 formal wins, 6 practice clears, 24 ACKs, 3 prior solo endings |',dict(stats))

if __name__=='__main__':
    manifest={k:h for h,k in (line.split('  ',1) for line in text(HERE/'evidence.sha256').splitlines())}
    need(set(manifest)=={'Fight.cs','Faults.cs','verify.py','run.py','progress.md'}|{'evidence/'+x for x in ARTIFACTS},'manifest')
    for name,h in manifest.items(): need(sha(HERE/name)==h,name)
    frozen()
    validate(HERE/'evidence')
