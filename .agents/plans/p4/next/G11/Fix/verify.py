"""Verify archived G11 Fix captures, including pre-ACK backup blocking and double fallback."""
import csv, gzip, sys, zipfile
from collections import defaultdict
from copy import deepcopy
sys.dont_write_bytecode=True
from common import HERE, frozen, need, original, sha, text

ARTIFACTS=original.ARTIFACTS+('recovery.zip',)

def member(z,team,ev,i,history):
    start=ev('initial','lobby',i); won=ev('initial','victory',i); saved=ev('initial','first',i)
    initial=original.profile(z,start); expected=deepcopy(initial)
    need(start['job']==('swordsman' if team[i]=='S' else 'summoner') and start['ended']==start['claims']=='0' and
         start['echo']==('0' if i else '7') and start['preset']=='build_'+'ab'[i],team+' member')
    old=z.read(f'saves/{team}-backup-initial-lobby-{i}.json')
    new=z.read(f'saves/{team}-backup-initial-first-{i}.json')
    need(old!=new and saved['result']=='FirstWin',team+' first')
    claim=original.key(won); build=start['build']; host=int(start['host'])
    for r in history:
        stage=r['case'].split('-')[-1]; event=r['event']
        if event=='first':
            expected['world']['worldFlags'].append(original.END)
            expected['world']['claimedWorldRewards'].append(claim)
        if event=='changed':
            need(r['build']!=build,team+' build unchanged')
            expected['activePresetId']='build_'+'ca'[i]; build=r['build']
        if r['room']:
            need(all(r[k]==start[k] for k in ('player','character','seat','job')) and
                 int(r['host'])==(1-host if stage=='swap' else host) and
                 r['room']==ev(stage,'lobby',0)['room'],team+' identity')
        need(r['build']==build and original.profile(z,r)==expected,team+' unexpected profile delta '+event)
    for event in ('first','blocked','cut-pending','back-pending','retry'):
        r=ev('initial',event,i)
        need(r['ticket']==won['ticket'] and r['pending']=='1' and r['disk']==saved['disk'],team+' pending '+event)
    need(ev('initial','blocked',i)['result']=='BackupBlocked' and ev('initial','retry',i)['result']=='AlreadyCompleted',team+' block')
    ack=ev('initial','acked',i)
    need((ack['x'],ack['y'])==('720','728') and ack['pending']=='0' and not ack['ticket'],team+' retire')
    corrupt=('G11-truncated-'+str(i)).encode()
    for point in ('first','blocked','acked','damaged','restored','resent'):
        path=f'copies/{team}-{point}-{i}.'
        need(z.read(path+'json')==(corrupt if point=='damaged' else new),team+' main '+point)
        need(z.read(path+'bak')==(old if point in ('first','blocked') else new),team+' backup '+point)
    need(z.read(f'copies/{team}-rejected-{i}.txt')==corrupt,team+' lost original')
    need(ev('restore','restored',i)['result']=='RecoveredBackup+Retry' and
         ev('restore','resent',i)['result']=='AlreadyCompleted' and ev('restore','lobby',i)['pending']=='0' and
         ev('restore','resent',i)['pending']=='0',team+' re-open')
    need(ev('swap','old-ticket',i)['result']=='Rejected+AlreadyCompleted' and
         ev('swap','repeat',i)['result']=='AlreadyCompleted' and ev('swap','home',i)['pending']=='0' and
         ev('swap','reload',i)['disk']==ev('restore','changed',i)['disk'],team+' host switch')

def recovery(out):
    with zipfile.ZipFile(out/'recovery.zip') as z:
        need(len(z.namelist())==len(set(z.namelist()))==278,'backup records')
        log=list(csv.DictReader(z.read('recovery.csv').decode().splitlines()))
        idx={(r['case'],r['event'],int(r['client'])):r for r in log}
        need(len(log)==len(idx)==180,'backup logs')
        tape=defaultdict(list); rooms=set(); runs=set(); players=set(); ticks=resumes=0
        for r in csv.DictReader(gzip.decompress(z.read('frames.csv.gz')).decode().splitlines()): tape[r['case']].append(r)
        for team in ('SS','SM','MM'):
            group=team+'-backup'
            def ev(stage,event,i): return idx[group+'-'+stage,event,i]
            for stage in ('initial','restore','swap'): rooms.add(ev(stage,'lobby',0)['room'])
            for i in (0,1):
                players.add(ev('initial','lobby',i)['player'])
                history=[r for r in log if r['case'].startswith(group+'-') and int(r['client'])==i]
                need(len(history)==30,group+' history')
                member(z,team,ev,i,history)
            for stage in ('initial','swap'):
                trace=tape.pop(group+'-'+stage); ticks+=len(trace)
                n,run=original.check_room(group,stage,ev,z,trace); runs.add(run); resumes+=n
        need(not tape and len(players)==len(runs)==6 and len(rooms)==9 and resumes==15,'backup totals')
        print(f'PASS J30 Fix backup | 9 rooms, 6 wins, 15 reconnects, 6 blocked ACKs, 6 restored, 12 ACKs, 180 profiles, {ticks} frames')

if __name__=='__main__':
    manifest={k:h for h,k in (line.split('  ',1) for line in text(HERE/'evidence.sha256').splitlines())}
    need(set(manifest)=={'Recovery.cs','run.py','common.py','verify.py','progress.md'}|{'evidence/'+k for k in ARTIFACTS},'manifest')
    for k,h in manifest.items(): need(sha(HERE/k)==h,k)
    frozen(); original.validate(HERE/'evidence'); recovery(HERE/'evidence')
