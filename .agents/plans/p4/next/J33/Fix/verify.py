"""Recheck archived Fix reports, then exercise J30/Fix on fresh synthetic profiles only."""
import csv, hashlib, json, os, runpy, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[4]
BASE = AGENTS/'tmp/p4-j30-fix'
WORK = AGENTS/'tmp/p4-j33-fix'
JOBS = {k: HERE.parents[1]/k/'Fix' for k in ('J30','J31','J32','G11','J45')}
PIN = '69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389'
COMP = '47e37a27b23444d5d875a228ab4485ce53e12c11a087322dbf193d2666647047'

def need(ok, msg):
    if not ok: raise ValueError(str(msg))

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return p.read_text(encoding='utf-8-sig')
def put(p,s): p.write_bytes(s.encode('utf8'))

def verify(root, listing):
    checked = {}
    for line in read(listing).splitlines():
        h,k = line.split('  ',1)
        f = root/k
        need(k not in checked and f.resolve()==f and f.is_relative_to(root) and sha(f)==h,f)
        checked[k] = h
    return checked

def frozen():
    need(len(verify(AGENTS,HERE/'inputs.sha256'))==8,'input count')
    reports = {job:verify(folder,folder/'evidence.sha256') for job,folder in JOBS.items()}
    need([len(v) for v in reports.values()]==[29,11,11,10,9],'report coverage')
    need(reports['J30']['evidence/candidate.sha256']==sha(BASE/'candidate.sha256')==PIN,'wrong candidate')
    need(reports['J30']['evidence/compiled.sha256']==sha(BASE/'compiled.sha256')==COMP,'wrong sources')
    rows = verify(BASE/'Project',BASE/'candidate.sha256')
    units = verify(BASE,BASE/'compiled.sha256')
    need(len(rows)==2235 and len(units)==149,'J30/Fix input count')
    need(rows.keys()=={p.relative_to(BASE/'Project').as_posix() for p in (BASE/'Project').rglob('*') if p.is_file()},'extra files')
    return reports, units

def reports(case, pins):
    lines = [f'candidate {PIN} 2235; compiled {COMP} 149']
    for job,folder in JOBS.items():
        lines.append(f'{job}/Fix {len(pins[job])} {sha(folder/"evidence.sha256")}')
        if job=='J30': continue
        need(PIN in read(folder/'progress.md') and COMP in read(folder/'progress.md'),job)
        if job=='J32':
            mod = runpy.run_path(str(folder/'verify.py'))
            mod['replay'].__globals__['WORK'] = case/'solo'
            solo = mod['replay']()
            for name in (*mod['PROOF'],'restart.csv'):
                need(sha(solo/name)==pins[job]['evidence/'+name],name)
            lines.append('PASS J32/Fix: 6 fresh reports and independent restart.csv identical')
        else:
            lines.append(subprocess.check_output([sys.executable,'-B','-X','utf8',folder/'verify.py'],cwd=case,encoding='utf8',timeout=55).strip())
        print(lines[-1],flush=True)
    put(case/'reports.txt','\n'.join(lines)+'\n')
    return solo

def boundary(case,units,solo):
    # Use only the original Limits + Handshake, and replace the old failure expectation.
    old = read(HERE.parent/'Boundary.cs').split('            // Exercise the ordinary UI claim')[0]
    put(case/'Limits.cs',old+'        }\n    }\n}\n')
    probe = read(BASE/'J30Probe.cs')
    need(probe.count('sealed class Loopback')==1,'probe shape')
    put(case/'Harness.cs',probe.replace('sealed class Loopback','sealed partial class Loopback'))
    files = [BASE/k for k in units if k!='J30Probe.cs']+[case/'Harness.cs',case/'Limits.cs',HERE/'Recovery.cs']
    sdk = Path(shutil.which('dotnet')).resolve().parent
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe',
            '/main:DnfPixel.Adventure.J33Probe','/out:Probe.dll']
    args += [f'/r:"{r}"' for r in sorted(refs.glob('*.dll'))]+[f'"{f}"' for f in files]
    put(case/'probe.rsp','\n'.join(args)+'\n')
    shutil.copyfile(BASE/'Probe.runtimeconfig.json',case/'Probe.runtimeconfig.json')
    shutil.copytree(solo/'Project',case/'Project')
    env = dict(os.environ,TMP=str(case),TEMP=str(case),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',DOTNET_CLI_HOME=str(case))
    for label,cmd in [('compile',[csc,'/noconfig','@probe.rsp']),('result',['Probe.dll','J30'])]:
        out = subprocess.run(['dotnet',*cmd],cwd=case,env=env,capture_output=True,encoding='utf8',timeout=55)
        put(case/(label+'.txt'),out.stdout+out.stderr)
        if out.returncode: print(out.stdout,out.stderr)
        out.check_returncode()
    need(out.stdout.count('RecoveredBackup ending=1 claims=1')==12 and out.stdout.count('paired-ready')==4,'coverage')
    need(read(HERE.parent/'evidence/J30/result.txt').count('backup=prewin recovered=1 ending=0 claims=0')==2,'old issue')
    print(out.stdout,flush=True)

def check_trace(path):
    data = list(csv.reader(read(path).splitlines()))
    need(len(data)==84 and len({r[5] for r in data})==12 and len({r[2] for r in data})==12,'pair count')
    for team in ('SS','SM','MM'):
        for host in (0,1):
            tag = f'{team}-host{host}'
            rows = [r for r in data if r[0]==tag]
            need(len(rows)==14 and rows[host][3]==rows[host][4] and rows[0][4]!=rows[1][4],tag+' host')
            need(len({r[15] for r in rows[4:10]})==1 and rows[4][15],tag+' resumed same run')
            for i in (0,1):
                stages = rows[i::2]
                need([r[1] for r in stages]==['lobby','pier','battle','resumed','won','saved','lobby'],tag+' travel')
                need(len({tuple(r[4:8]) for r in stages})==1 and stages[-1][2]!=stages[0][2],tag+' identity')
                need([r[17] for r in stages]==list('0000011') and stages[-1][16]=='0',tag+' first win')

def bridge():
    folder = JOBS['J31']/'evidence'
    log = list(csv.DictReader(read(folder/'recovery.csv').splitlines()))
    def profile(raw):
        env = json.loads(raw)
        need(env['version']==6 and hashlib.sha256(env['payload'].encode()).hexdigest()==env['checksum'].lower(),'snapshot')
        return json.loads(env['payload'])
    delayed = set()
    first = same = 0
    lines = ['case,round,client,first,liveRoute,restoredRoute,ending,claims,result']
    with zipfile.ZipFile(folder/'settlement.zip') as saved, zipfile.ZipFile(folder/'backups.zip') as backups:
        for r in log:
            name,n,i = r['case'],r['round'],r['client']
            a = saved.read(f'saves/{name}-{n}-home-{i}.json')
            b = backups.read(f'{name}-{n}-{i}-after.json')
            need(b==backups.read(f'{name}-{n}-{i}-restored.json'),name+' restored bytes')
            live,back = profile(a),profile(b)
            for p in (live,back):
                need(p['world']['worldFlags'].count('ending:ENDGAME_TRIAL')==1 and
                     p['world']['claimedWorldRewards']==[r['claim']],name+' first-win keys')
            first += r['first']=='True'
            same += a==b
            if a!=b:
                need(r['first']=='False' and name.endswith('-1') and i=='1' and
                     b==saved.read(f'saves/{name}-0-before-{i}.json'),name+' prior host snapshot')
                need({k for k in live if live[k]!=back[k]}=={'materials','processedRequests','world'} and
                     live['materials']==[] and back['materials']==[{'itemId':'bell_cord','quantity':1}],name+' cord')
                world,previous = live['world'],back['world']
                need(world['landmarkChoice']=='bridge' and previous['landmarkChoice']=='unselected' and
                     {k for k in world if world[k]!=previous[k]}=={'landmarkChoice','questStage','worldFlags','openedRoutes','teleports','facilities'},name+' world')
                delayed.add(name)
            lines.append(','.join([name,n,i,r['first'],live['world']['landmarkChoice'],back['world']['landmarkChoice'],'1','1',
                                   'identical' if a==b else 'pre-bridge']))
    need((len(log),first,same,len(delayed))==(84,30,63,15),'J31 classification')
    return '\n'.join(lines)+'\n'

def run(pins,units):
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,'redirected scratch')
    case = Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))
    print(case,flush=True)
    solo = reports(case,pins)
    boundary(case,units,solo)
    check_trace(case/'trace.csv')
    for name in ('reports.txt','result.txt'):
        need(read(case/name)==read(HERE/'evidence'/name),name+' replay changed')
    need((pins,units)==frozen(),'changed frozen files')

if __name__=='__main__':
    need(sys.argv[1:] in ([],['--records']),'python -B -X utf8 verify.py [--records]')
    files = verify(HERE,HERE/'evidence.sha256')
    need(files.keys()=={'inputs.sha256','verify.py','Recovery.cs','progress.md','evidence/reports.txt',
                        'evidence/result.txt','evidence/bridge.csv','evidence/trace.csv'},'evidence layout')
    pins,units = frozen()
    check_trace(HERE/'evidence/trace.csv')
    need(bridge()==read(HERE/'evidence/bridge.csv'),'J31 bridge classification')
    print('PASS records: 70 upstream files, 6 pairs, 84 fallbacks; 21 pre-bridge samples over 15 rooms; 0 lost first wins')
    if len(sys.argv)==1:
        run(pins,units)
        print('PASS J33/Fix local development only; 3/4 seats and resizing closed')
