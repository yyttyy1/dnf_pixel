"""Join unmodified CSV rows from the two bridge sessions; verify all recorded inputs and saves."""
import csv, itertools, sys
from run import HERE, OUT, sha, candidate

evidence=HERE/'evidence'
sessions={'bridge':('replay-soapvygn','replay-x6e97v2l'),'clock':('replay-hu15xd0k',)}

def read(p):
    with p.open(encoding='utf8',newline='') as f: return list(csv.reader(f))

def write(p,rows):
    with p.open('w',encoding='utf8',newline='') as f: csv.writer(f,lineterminator='\n').writerows(rows)

def require(ok,reason):
    if not ok: raise ValueError(reason)

def archive():
    candidate()
    for route,entries in sessions.items():
        src=[OUT/n/route for n in entries]
        path=evidence/route; path.mkdir(parents=True,exist_ok=True)
        hashes=[]
        for name in 'results journey skills rooms frames events mechanics menu saves travel phases restart'.split():
            data=[]
            for d in src:
                p=d/(name+'.csv')
                if not p.exists(): continue
                hashes.append(f'{sha(p)}  {p.relative_to(OUT).as_posix()}')
                chunk=read(p)
                if not data: data=chunk
                else:
                    require(chunk[0]==data[0],p)
                    if name=='saves': require(chunk[1][0]=='resume' and chunk[1][1:]==data[-1][1:],'bridge chain')
                    data.extend(chunk[1:])
            if name=='frames':
                tape=[['route','room','attempt','start','end','x','y','key']]
                for k,g in itertools.groupby(data[1:],key=lambda row:row[:3]+row[4:]):
                    ticks=[int(r[3]) for r in g]
                    require(ticks==list(range(ticks[0],ticks[-1]+1)),k)
                    tape.append(k[:3]+[ticks[0],ticks[-1]]+k[3:])
                write(path/'frames.rle.csv',tape)
            else: write(path/(name+'.csv'),data)
        (path/'raw.sha256').write_text('\n'.join(hashes)+'\n',encoding='utf8')
        modes=['continue','restart'] if route=='bridge' else ['start','restart']
        (path/'output.txt').write_text('\n'.join((src[-1]/(m+'.txt')).read_text(encoding='utf8').strip().replace('\n\n','\n') for m in modes)+'\n',encoding='utf8')

def verify():
    for route in sessions:
        def rows(name): return read(evidence/route/(name+'.csv'))[1:]
        rooms=rows('rooms'); saves=rows('saves'); phases=rows('phases'); frames=rows('frames.rle'); events=rows('events')
        require(len(rooms)==18 and sum(r[3]=='main' for r in rooms)==14 and len(phases)==6 and phases[-1][-2:]==['0','Cleared'],route)
        require(saves[-1][-1]==rows('restart')[0][-1]==rows('restart')[-1][-1] and saves[-1][-3:-1]==['True','False'],'restart')
        require(saves[-2][-1]==saves[-3][-1]!=saves[-1][-1] and saves[-2][-3]=='False','unconfirmed')
        require(rows('journey')[-1][1:6]==['36','50','76433','14','36'] and rows('journey')[-1][-1]=='True','ledger')
        if route=='bridge':
            j=next(i for i,s in enumerate(saves) if s[0]=='resume')
            require(saves[j][1:]==saves[j-1][1:] and saves[j-1][0]=='main:36','bridge handoff')
        for r in rooms:
            ev=[e for e in events if (e[1],e[2])==(r[1],r[3])]
            require([int(e[8]) for e in ev if e[4].startswith('summon.command.')]==list(range(1,int(r[7])+1)),r)
            require(sum(e[4]=='Hit' and e[5].startswith('pet.') for e in ev)==int(r[8]) and all(e[5]=='player' for e in ev if e[4]=='EnemyDied'),r)
        ticks=sum(int(x[4])-int(x[3])+1 for x in frames)
        require(ticks==sum(int(r[5]) for r in rooms)+int(phases[-1][3]),'inputs')
        print(route,'ticks',ticks,'checks',len(saves)+len(rows('restart')),'main+echo',*[sum(int(x[i]) for x in rooms) for i in (7,8,9,10)])

if __name__=='__main__':
    if sys.argv[1:]==['--collect']: archive()
    verify()
