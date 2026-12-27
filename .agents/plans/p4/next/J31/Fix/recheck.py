"""Re-use the original J31 matrix and verifier with the corrected J30/Fix snapshot."""
from pathlib import Path
import sys, subprocess, tempfile, zipfile, shutil, json
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent
sys.path.insert(0,str(OLD))
import run as base
import verify as prior
from run import need, sha, text, write

WORK=HERE.parents[4]/'tmp/p4-j31-fix'
SRC=WORK.parent/'p4-j30-fix'
RECORD=HERE/'evidence'
ARTIFACTS=prior.ARTIFACTS+('recovery.csv','backups.zip')
base.WORK=prior.WORK=WORK
base.SRC=SRC
base.PIN='69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389'
base.COMPILED='47e37a27b23444d5d875a228ab4485ce53e12c11a087322dbf193d2666647047'

def frozen():
    need(sha(OLD/'evidence.sha256')=='cf2a71743c1db45fd47ab44fc107546d2d0419fd3121e6060316fcf29308c293' and
         text(OLD/'evidence.sha256')==prior.manifest(),'original J31 drift')
    inputs=OLD.parent/'J30/Fix/evidence'
    need(sha(inputs/'candidate.sha256')==base.PIN and sha(inputs/'compiled.sha256')==base.COMPILED,
         'J30/Fix evidence mismatch')
    return base.frozen()

def extended():
    driver=text(OLD/'Matrix.cs')
    for point,hook in [('Save("written");','BeforeAck(first);'),('Save("home");','AfterAck(first);')]:
        need(driver.count(point)==1,'matrix hook '+point)
        driver=driver.replace(point,point+' '+hook)
    return driver+'\n'+text(HERE/'Recovery.cs')

def run(args):
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK and SRC.resolve()==SRC,'redirected path')
    case=Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(case,flush=True)
    rows=frozen()
    write(case/'Matrix.cs',extended())
    shutil.copyfile(OLD/'Delay.cs',case/'Delay.cs')
    base.HERE=case
    base.compile_probe(case,rows)
    subprocess.run(['dotnet','Probe.dll',*args],cwd=case,timeout=300,check=True)
    frozen()
    if not args: validate(case)

def validate(out):
    if out!=RECORD:
        need(out.parent==WORK and text(out/'Matrix.cs')==extended() and sha(out/'Delay.cs')==sha(OLD/'Delay.cs') and
             text(out/'Lobby.cs')==base.lobby(), 'driver mismatch')
        if not (out/'backups.zip').exists():
            with zipfile.ZipFile(out/'backups.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
                for p in sorted((out/'backups').glob('*.json')): z.write(p,p.name)
    prior.validate(out)
    recovery(out)

def recovery(out):
    log=prior.rows(out/'recovery.csv')
    events={(r['case'],r['round'],r['event'],r['client']):r for r in prior.rows(out/'events-j31.csv')}
    keys={(r['case'],r['round'],r['client']) for r in log}
    need(len(log)==len(keys)==84,'seat coverage')
    firsts=stale=0
    with zipfile.ZipFile(out/'backups.zip') as copies, zipfile.ZipFile(out/'settlement.zip') as originals:
        need(len(copies.namelist())==252,'missing backups')
        for r in log:
            name,roundno,i=r['case'],r['round'],r['client']
            def ev(k): return events[name,roundno,k,i]
            written,home=ev('written'),ev('home')
            first=written['payout']=='FirstWin'
            firsts+=first
            need(all(written[k]==r[k] for k in ('player','character','seat','run','receipt')) and
                 r['first']==r['firstRun']==str(first) and r['lockedAck']==('blocked' if first else 'na') and
                 r['main']==home['disk']==written['disk'] and r['claim']==home['key'],name+' ACK')
            need([r[k] for k in ('status','damagedClaim','replay','pending')]==
                 ['RecoveredBackup','Retry','AlreadyCompleted','0'],name+' replay')
            def raw(stage,field):
                b=copies.read(f'{name}-{roundno}-{i}-{stage}.json')
                e=json.loads(b)
                need(e['version']==6 and prior.digest(b)==r[field] and
                     prior.digest(e['payload'].encode())==e['checksum'].upper(),name+stage)
                return json.loads(e['payload'])
            raw('before','before')
            backup=raw('after','backup')
            need(r['backup']==r['recovered'] and backup==raw('restored','recovered') and
                 backup['world']['claimedWorldRewards']==[r['claim']] and
                 backup['world']['worldFlags'].count(prior.END)==1,name+' fallback')
            live=prior.payload(originals,home)
            need(r['liveBridge']==live['world']['landmarkChoice'] and r['restoredBridge']==backup['world']['landmarkChoice'],name+' bridge')
            if first: need(r['before']==ev('win')['disk'] and r['main']==r['backup'],name+' first backup not refreshed')
            if live!=backup:
                # Distinguish lost first wins from the world reverting one save after a host swap.
                before=events[name,'0','before',i]
                need(not first and i=='1' and name.endswith('-1') and backup==prior.payload(originals,before) and
                     r['liveBridge']=='bridge' and r['restoredBridge']=='unselected' and live['materials']==[] and
                     backup['materials']==[{'itemId':'bell_cord','quantity':1}],name+' unclassified rollback')
                stale+=1
    need(firsts==30,'first-win count')
    print(f'PASS J31/Fix first-win recovery: {firsts} blocked premature ACK; {len(log)} restored and no extra payout; '
          f'world backup one save behind in {stale} seat samples')

def manifest():
    sources=['recheck.py','Recovery.cs','run.py','verify.py','progress.md']
    return ''.join(f'{sha(HERE/p)}  {p}\n' for p in sources+['evidence/'+x for x in ARTIFACTS])
