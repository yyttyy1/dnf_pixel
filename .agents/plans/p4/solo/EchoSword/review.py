"""Pair raw runs, verify cold reopens and export the compact evidence tables."""
import csv, hashlib, io, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[3]/'tmp/p4-echosword'
WIN=(0,2,3,4)
VAR=('original','fixed')


def read(f): return f.read_text(encoding='utf8')
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def rows(f): return list(csv.DictReader(read(f).splitlines()))
def flat(f): return list(csv.reader(read(f).splitlines()))


def tape(f,end):
    # The last pair of no-input frames at the door can merge with the next run.
    seq=[]
    n=0
    for first,count,node,x,y,key in flat(f)[1:]:
        if n>=end: break
        assert int(first)==n+1
        used=min(end-n,int(count))
        seq.append((used,node,x,y,key))
        n+=used
    assert n==end
    return seq


def review(work):
    assert work.parent==OUT and work.resolve()==work and work.name.startswith('pair-')
    report=work/'report'
    report.mkdir(exist_ok=True)
    raw=[]
    def emit(name,header,table):
        buf=io.StringIO()
        w=csv.writer(buf,lineterminator='\n')
        w.writerow(header.split(',')); w.writerows(table)
        data=buf.getvalue().encode('utf8')
        if (HERE/name).exists(): assert data==(HERE/name).read_bytes(),name
        (report/name).write_bytes(data)
    assert '2065 before/after e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f' in read(work/'verified.txt')
    raw.append(work/'verified.txt')
    indexes=[]
    summary=[]; doors=[]; projections=[]; checkpoints=[]; rooms=[]; logs=[]; builds={}; observed={}
    for variant in VAR:
        index=work/variant/'index.sha256'
        raw.append(index)
        indexes.append({k:h for h,k in (r.split('  ',1) for r in read(index).splitlines())})
        for wins in WIN:
            case=work/variant/str(wins)
            denied=variant=='original' and wins>=3
            wire=flat(case/'wire.csv')
            assert [int(r[3]) for r in wire]==[*range(wins+1),wins]
            for r in wire:
                e=int(r[3]); assert r[6]==builds.setdefault(e,r[6])
            projections.extend(wire)
            raw.extend(sorted(f for f in case.iterdir() if f.suffix in ('.csv','.txt','.sha256')))
            receipt=read(case/'receipt.sha256')
            tally=[]
            hashes={}
            for prefix in ('','cold-'):
                first=not prefix
                door,=flat(case/(prefix+'door.csv')); doors.append(door)
                assert door[5]==builds[wins] and door[7]=='True' and (door[8]=='admitted')== (not denied)
                log=read(case/(prefix+'result.txt')).strip(); logs.append(log)
                assert log.startswith('REPRO ' if denied else 'PASS ') and log.endswith('System.Net=0')
                saved=rows(case/(prefix+'journey.csv'))
                fights=rows(case/(prefix+'rooms.csv'))
                for s in saved:
                    digest=s['sha256']
                    if first and int(s['index'])<37: continue
                    checkpoints.append([variant,wins,door[2],*[s[k] for k in ('index','frame','action','level','xp','claims','gold','echoWins','pieces','ended','active','map')],hashes.setdefault(digest,len(hashes)+1)])
                if first:
                    assert saved[0]['xp']=='0' and saved[0]['level']=='1' and saved[0]['claims']=='0'
                    assert len({s['sha256'] for s in saved[:37]})==37
                else:
                    assert {s['sha256'] for s in saved}=={receipt}
                    assert saved[0]['map']=='dusk_town' and saved[0]['action']=='reopen'
                assert saved[-1]['sha256']==receipt and int(saved[-1]['gold'])==840+40*wins
                assert len(fights)==(16+wins if first else 0)+(not denied)
                if denied:
                    assert saved[-1]['action']=='admission-refused' and saved[-2]['sha256']==receipt
                else:
                    assert saved[-1]['action']=='reopen' and saved[-2]['action']=='ending:尾声 · 留门'
                    assert fights[-1]['phase2']=='63' and fights[-1]['result']=='win'
                    if first: assert saved[-3]['sha256']!=receipt
                for r in fights[16 if first else 0:]: rooms.append([variant,wins,door[2],*r.values()])
                tally.extend([int(log.split('frames=')[1].split()[0]),len(saved),len(fights)])
            observed[(variant,wins)]=(int(doors[-2][3]),case)
            summary.append([variant,wins,'REPRO' if denied else 'PASS',*tally,not denied,840+40*wins])
    assert len(indexes[0])==len(indexes[1])==2065
    assert {k for k in indexes[0] if indexes[0][k]!=indexes[1][k]}=={'Assets/Campaign/Runtime/Adventure/RaidBuildWire.cs'}
    for wins in WIN:
        (end,a),(other,b)=[observed[(v,wins)] for v in VAR]
        assert end==other and tape(a/'ticks.csv',end)==tape(b/'ticks.csv',end)
        if wins<=2:
            for name in ('ticks.csv','cold-ticks.csv','rooms.csv','cold-rooms.csv','events.csv','cold-events.csv'):
                assert sha(a/name)==sha(b/name),name
    emit('summary.csv','variant,wins,status,frames,checks,fights,coldFrames,coldChecks,coldFights,ended,gold',summary)
    emit('projection.csv','variant,case,stage,echoWins,profileRound,expectedProjectedRound,wireSha256,result',projections)
    emit('doors.csv','variant,wins,run,frame,profileRound,wireSha256,read,ready,door,active,endedAtDoor',doors)
    emit('journey.csv','variant,wins,run,index,frame,action,level,xp,claims,gold,echoWins,pieces,ended,active,map,profileDigestGroup',checkpoints)
    emit('rooms.csv','variant,wins,run,attempt,node,level,ticks,hp,phase2,interrupts,result',rooms)
    (report/'results.txt').write_bytes(('\n'.join(logs)+'\n').encode())
    (report/'raw.sha256').write_bytes(''.join(f'{sha(f)}  {f.relative_to(work).as_posix()}\n' for f in raw).encode())
    print('PASS',len(summary),'profiles,',len(doors),'doors,',len(projections),'wire checks,',len(raw),'raw files;',report)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2: raise SystemExit('review.py pair-...')
    review(OUT/sys.argv[1])
