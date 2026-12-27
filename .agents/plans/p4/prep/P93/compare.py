"""Normalize fresh character hashes, compare all played rows across versions and original J30 fixtures."""
import csv
import hashlib
from pathlib import Path

SOLO=Path(__file__).resolve().parents[2]/'solo'

def need(ok,msg):
    if not ok: raise ValueError(str(msg))

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f: return list(csv.reader(f))

def rows(path):
    data=read(path)
    if data[0][-1]=='sha256':
        # Same saved bytes must repeat at the same stations even though a fresh roster has a new salt.
        seen={}
        for row in data[1:]: row[-1]=str(seen.setdefault(row[-1],len(seen)))
    return data

def j30(route,key,actual):
    if key in ('book','input'): return 'probe'
    if route=='sword': root=SOLO/'Sword'
    elif route=='resume': root=SOLO/'Resume/evidence'
    else: root=SOLO/'Summon/evidence'/route
    if route=='resume' and key=='travel': key='events'
    if key=='frames':
        tape=read(root/'frames.rle.csv')
        old=[q[:3]+[str(i)]+q[5:] for q in tape[1:] for i in range(int(q[3]),int(q[4])+1)]
        need(old==actual[1:],(route,key,'J30 tape'))
        return 'same-input'
    old=rows(root/(key+'.csv'))
    result='same'
    if key=='guidance':
        # Compare text actually produced, including the three known stale repair hints.
        old=[row[:-1] for row in old]
        old[0][-1]='candidate'
        result='same-original'
    if key=='checkpoints':
        # The added in-room equip attempt rejects with its own message. No other field may change.
        failed=[row for row in old if row[1]=='defeated']
        need([row[0] for row in failed]==['boss','ending'],'missing retry probes')
        for row in failed:
            need(row[-1]=='南边的铜圈可随时回镇。','unexpected J30 failure text')
            row[-1]='请先完成结算并回镇'
        result='2-added-refusal-messages'
    if route=='bridge':
        if key=='events':
            need(len(actual)==len(old)+36 and all(q[1]=='trial' for q in actual[len(old):]),'bridge trial events')
            actual=actual[:len(old)]
            result='36-additional-trial-events'
        if key=='rooms':
            for row in old[1:]:
                if row[3]=='echo': row[-2]=str(int(row[-2])+14)
            result='echo-run-offset-14'
        if key=='saves':
            old=[row for row in old if row[0]!='resume']
            result='no-midrun-resume'
    need(old==actual,(route,key,'J30 drift'))
    return result

def compare(out,cases):
    report=['case,file,rows,v12-v15,j30,normalized_sha256']
    final=['case,main_wins,echo_wins,trial_ticks,level,xp,claims,map,ended,checkpoints,upgrade_restore']
    for route,mix in cases:
        name=route+('-mix' if mix else '')
        v12,v15=[out/version/name for version in ('v12','v15')]
        files=sorted(p.name for p in v12.glob('*.csv'))
        need(files and files==sorted(p.name for p in v15.glob('*.csv')),name+' file set')
        for file in files:
            a=rows(v12/file)
            need(a==rows(v15/file),name+' drift '+file)
            key=file[:-4]
            ref='new-mix' if mix else j30(route,key,a)
            sha=hashlib.sha256(''.join(','.join(r)+'\n' for r in a).encode()).hexdigest()
            report.append(f'{name},{key},{len(a)-1},same,{ref},{sha}')
        def data(k):
            with (v15/(k+'.csv')).open(encoding='utf-8-sig') as f: return list(csv.DictReader(f))
        if route=='resume':
            states=data('checkpoints')
            end=states[-1]
            ticks=[q['tick'] for q in data('raid') if q['state']=='Cleared']
            wins=end['victories']; echoes=0; ending=end['ending']
        elif route=='sword':
            states=data('journey')
            end=states[-1]
            ticks=[q['ticks'] for q in data('rooms') if q['node'].startswith('summit')]
            wins=end['encounter']; echoes=end['echoWins']; ending=end['ended']
        else:
            states=data('saves')+data('restart')
            end=states[-1]
            ticks=[q['end'] for q in data('phases') if q['state']=='Cleared']
            wins=end['encounters']; echoes=end['echoWins']; ending=end['ended']
        need(ticks and end['level']=='50' and end['xp']=='76433' and end['claims']=='36' and end['map']=='dusk_town' and ending=='True',name)
        final.append(f"{name},{wins},{echoes},{'|'.join(ticks)},{end['level']},{end['xp']},{end['claims']},{end['map']},{ending},{len(states)},PASS")
    for file,lines in [('difference.csv',report),('matrix.csv',final)]:
        (out/file).write_bytes(('\n'.join(lines)+'\n').encode())
    print('PASS',len(report)-1,'cross-version reports;',len(final)-1,'pairs')
