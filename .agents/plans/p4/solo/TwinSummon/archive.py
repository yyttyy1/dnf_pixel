"""Check the raw replay, archive its compact report, or check the archived evidence."""
from pathlib import Path
import csv, hashlib, io, itertools, sys

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[3]/'tmp/p4-twinsummon'
ARCHIVE=HERE/'evidence'
CASES=('direct','repro','fixed')
ROUTES=('bridge','clock')
BAD='市场轮次、货架或订单数量异常'


def need(ok,why):
    if not ok: raise ValueError(why)


def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def table(rows):
    text=io.StringIO()
    csv.writer(text,lineterminator='\n').writerows(rows)
    return text.getvalue().encode()


def report(dest):
    need(dest.resolve(strict=True)==dest and dest.parent==OUT and dest.name.startswith('replay-'),dest)
    files={}
    raw=[]
    ids=set()
    stats=[['scenario','route','main','echo','trial','combatTicks','walkingFrames','saveChecks','defaultChecks','episode','restart']]
    for route in ROUTES:
        cases={}
        for mode in CASES:
            d=dest/mode/route
            data={}
            for f in sorted(d.iterdir()):
                if f.suffix not in ('.csv','.log'): continue
                raw.append(f'{digest(f)}  {f.relative_to(OUT).as_posix()}\n')
                if f.suffix=='.csv':
                    with f.open(encoding='utf8',newline='') as stream: data[f.stem]=list(csv.DictReader(stream))
            cases[mode]=data
            failed=mode=='repro'
            count=0 if mode=='direct' else 4
            checkpoints=data['saves']+data.get('restart',[])
            owners=data['owners']
            need([o['station'] for o in owners]==['before-create']+[s['station'] for s in checkpoints],d)
            need(len({(o['sha256'],o['mtime'],o['bak']) for o in owners})==1 and all(
                (o['job'],o['level'],o['claims'],o['encounters'],o['weapon'])==('swordsman','1','0','0','worn_sword') for o in owners),d)
            slot=owners[-1]['selected']
            need(slot not in ids and owners[0]['selected']=='default' and all(o['selected']==slot for o in owners[1:]),d)
            ids.add(slot)
            profile=d/'mock/DuskBell/TwinJourney15/CampaignProfile'
            need(digest(profile/'save.json').upper()==owners[0]['sha256'] and
                 digest(profile/'Characters'/slot/'save.json').upper()==checkpoints[-1]['sha256'],d)
            first=checkpoints[0]
            need([first[k] for k in ('level','xp','claims','encounters','inventory')]==['1','0','0','0','worn_staff'],first)
            need([tuple(map(int,(r['level'],r['xp'],r['battles'],r['claims']))) for r in data['journey'] if int(r['step'])%9==0]==
                 [(10,1880,2,9),(20,17043,6,18),(35,44236,10,27),(50,76433,14,36)],d)
            need([r['step'] for r in data['journey'] if r['summit']=='True']==['36'],d)
            need([r['attempt'] for r in data['rooms']]==['main']*14+['echo']*count,d)
            need(sum(int(r['bells']) for r in data['rooms'])==int(route=='clock'),d)
            need(all(r['result']=='first' and int(r['petHits'])>0 for r in data['rooms']),d)
            frames=data.pop('frames')
            events=data.pop('events')
            tape=[['room','attempt','start','end','x','y','key']]
            for key,g in itertools.groupby(frames,key=lambda r:tuple(r[k] for k in ('room','attempt','x','y','key'))):
                t=[int(r['tick']) for r in g]
                need(t==list(range(t[0],t[-1]+1)),d)
                tape.append([*key[:2],t[0],t[-1],*key[2:]])
            trial=[e for e in events if e['room']=='trial']
            phases=data['phases']
            need(len(phases)==(0 if failed else 6),d)
            need(len(frames)==sum(int(r['ticks']) for r in data['rooms'])+(0 if failed else int(phases[-1]['end'])),d)
            need([r['read'] for r in data['projection']]==[BAD if failed and i>=3 else 'OK' for i in range(count+1)],d)
            need([int(r['echo']) for r in data['projection']]==list(range(count+1)),d)
            need(checkpoints[-1]['landmark']==route and checkpoints[-1]['claims']=='36',d)
            logs=(d/'start.log').read_text(encoding='utf8').strip()+'\n'
            need(f'PASS {route} start System.Net=0' in logs,d)
            if failed:
                need('REPRO' in logs and BAD in logs and not trial and 'restart' not in data and
                     checkpoints[-1]['station']=='admission-refused' and checkpoints[-1]['ended']=='False' and
                     checkpoints[-2]['sha256']==checkpoints[-1]['sha256'],d)
            else:
                logs+=(d/'restart.log').read_text(encoding='utf8').strip()+'\n'
                need(f'PASS {route} restart System.Net=0' in logs,d)
                need([r['station'] for r in checkpoints[-5:]]==['solo-entry','victory','south-gate','restart','reread'],d)
                need(len({r['sha256'] for r in checkpoints[-3:]})==1 and checkpoints[-3]['sha256']!=checkpoints[-4]['sha256']==checkpoints[-5]['sha256'],d)
                need([r['ended'] for r in checkpoints[-5:]]==['False','False','True','True','True'] and
                     all(r['map']=='dusk_town' for r in checkpoints[-3:]),d)
                need(phases[-1]['state']=='Cleared' and phases[-1]['boss']=='0' and int(phases[-1]['coreDamage'])>0,d)
                need([int(r['command']) for r in trial if r['event'].startswith('summon.command.')]==list(range(1,19)),d)
                need(any(e['event'].startswith('summon.hit.') and int(e['pet'])!=0 for e in trial),d)
            stats.append([mode,route,14,count,int(not failed),len(frames),max(int(r['walkFrames']) for r in data['travel']),
                          len(checkpoints),len(owners),checkpoints[-1]['station'],'-' if failed else 'OK'])
            key=mode+'/'+route+'/'
            files[key+'output.txt']=logs.encode()
            for name in ['owners','travel','saves','projection']+([] if failed else ['phases','restart']):
                files[key+name+'.csv']=table([list(data[name][0])]+[list(r.values()) for r in data[name]])
            if mode=='fixed':
                for name in ['journey','menu','mechanics','skills','rooms','results']:
                    files[key+name+'.csv']=table([list(data[name][0])]+[list(r.values()) for r in data[name]])
                files[key+'frames.rle.csv']=table(tape)
            if trial: files[key+'trial.csv']=table([list(trial[0])]+[list(r.values()) for r in trial])
        for mode in ('direct','repro'):
            for k in ('journey','menu','results','skills'):
                need(cases[mode][k]==cases['fixed'][k],(mode,route,k))
            need(cases[mode]['rooms']==cases['fixed']['rooms'][:len(cases[mode]['rooms'])],route)
            need([r['wireSha256'] for r in cases[mode]['projection']]==
                 [r['wireSha256'] for r in cases['fixed']['projection'][:len(cases[mode]['projection'])]],route)
    files['raw.sha256']=''.join(raw).encode()
    files['summary.csv']=table(stats)
    print(files['summary.csv'].decode(),end='')
    return files


def index():
    paths=sorted([*ARCHIVE.rglob('*'),*HERE.glob('*.py'),HERE/'Host.cs',HERE/'admission.patch',HERE/'delta.sha256'])
    return ''.join(f'{digest(f)}  {f.relative_to(HERE).as_posix()}\n' for f in paths if f.is_file()).encode()


if __name__=='__main__':
    if len(sys.argv)>1:
        need(len(sys.argv)==3 and sys.argv[1] in ('--check','--collect'),'--check or --collect replay-<id>')
        output=report(OUT/sys.argv[2])
        if sys.argv[1]=='--check': sys.exit(0)
        for path,data in output.items():
            f=ARCHIVE/path
            f.parent.mkdir(parents=True,exist_ok=True)
            need(not f.exists() or f.read_bytes()==data,f)
            if not f.exists(): f.write_bytes(data)
        (HERE/'evidence.sha256').write_bytes(index())
    need((HERE/'evidence.sha256').read_bytes()==index(),'archive drift')
    print('PASS archive')
