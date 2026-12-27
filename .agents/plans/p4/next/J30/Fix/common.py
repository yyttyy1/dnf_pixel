"""J30 fix: private copies only. All manifests use J30's sorted LF / SHA-256 convention."""
import csv, hashlib, os, shutil, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
NEXT, P4, AG = HERE.parents[1], HERE.parents[2], HERE.parents[4]
BASE = AG/'tmp/p4-j30'
WORK = AG/'tmp/p4-j30-fix'
RT = 'Assets/Campaign/Runtime/'
ORIGINAL = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
UNITS = '7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba'
FINAL = '69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389'
COMPILED = '47e37a27b23444d5d875a228ab4485ce53e12c11a087322dbf193d2666647047'
PATCH = '8972368021867afd3165ec696bb260df624103d4040b883118e6511a454e5d30'
STEPS = [
    ('prep/P89/Receipt.patch', '6622be60f346aeb94a6be79c4b273794d5107c56747d49ac7ebfba13077e0d4b',
     RT+'Adventure/ExpeditionSettlement.cs', '78763188d3a0b7b3d632baed345dc26533638a22c19580b0361dab440de17793'),
    ('solo/Player/close/CombatSliceView.Dispose.patch', '8adb7c32d10d91da3f82a68af3cd17fd2aa01106b463c852d3bc5346859cea52',
     RT+'Adventure/CombatSliceView.cs', 'a2c3e2f45c7644ee939dbc171666d5603c26924caafd055a9802e6f68da890f3'),
    ('solo/Resume/Guide.patch', '0bdda05c16ce43123814c6d7ef7023d0729e1da4ae0d39b31862789bd28161ad',
     RT+'Features/guide/GuideHud.cs', '6e25ed5f37281f7c5791e36ad3c751ca596f17b1f1c862508595a28d7beb18e3'),
]
PINS = {
    BASE/'candidate.sha256': ORIGINAL, BASE/'compiled.sha256': UNITS,
    BASE/'compile.rsp':'9107d45210eb2be25707585963ce767fc0bfe8dc340d5ffbe78173d238577261',
    BASE/'Probe.runtimeconfig.json':'80e8c7b58970e8d88f9e435007d90f28f707c9012eeb1dc4d5ad57800d7476be',
    NEXT/'J26/freeze.py':'9fd6a5971b99f7d19c86683a0714d9773c4e555c754380b99861d19b14cff5e6',
    NEXT/'J26/compose.py':'181706314da443277a6304bc5418cec468b86c81b2a490f181e491c6f18bf55e',
    NEXT/'J26/Replay/evidence/full/frames.rle.csv':'90cb177a05d92483c4925a60b258b5f0ec9c270803f46c83fdb5befab785ad4e',
    NEXT/'J33/Boundary.cs':'a2bbcae3a449ffe3e3fba2222c53922b5ffbb684aa29f9ce854145c93c8eff1a',
    P4/'prep/P89/Receipt.cs':'648545a3afeccecdb241f3fd4326c2428e858971d0c4ae77ee25a554f42f4733',
    P4/'solo/Resume/Resume.cs':'cb4641ba442d01d4ff1b45e94e8939ab44c2a2c4e1187941684ef6145a0935b9',
    **{P4/name:h for name,h,_,_ in STEPS},
}

def need(condition, label):
    if not condition: raise ValueError(str(label))

def rawsha(data): return hashlib.sha256(data).hexdigest()
def sha(p): return rawsha(p.read_bytes())
def read(p): return p.read_text('utf-8-sig')
def put(p,s): p.write_bytes(s.encode('utf-8'))
def manifest(rows): return ''.join(h+'  '+k+'\n' for k,h in sorted(rows.items())).encode()

def listing(p):
    rows = {k:h for h,k in (s.split('  ',1) for s in read(p).splitlines())}
    need(manifest(rows)==p.read_bytes(),p)
    return rows

def check(root, rows):
    for k,h in rows.items():
        p=root/k
        need(p.is_relative_to(root) and p==p.resolve() and sha(p)==h,p)

def tree(root):
    need(root.resolve()==root and {f.name for f in root.iterdir()}=={'Assets','Packages','ProjectSettings','Tools','Config'},root)
    rows={}
    for f in root.rglob('*'):
        need(not f.is_symlink() and not f.is_junction(),f)
        if f.is_file(): rows[f.relative_to(root).as_posix()]=sha(f)
    return rows

def inputs():
    pins={p.relative_to(AG).as_posix():h for p,h in PINS.items()}
    check(AG,pins)
    old=listing(BASE/'candidate.sha256')
    units=listing(BASE/'compiled.sha256')
    need(len(old)==2235 and len(units)==149 and tree(BASE/'Project')==old,'J30 drift')
    check(BASE,units)
    return old,units,pins

def private(folder):
    need(folder.resolve()==folder and folder.is_relative_to(WORK) and WORK.resolve()==WORK,folder)

def run(folder,*args,log=None,timeout=90):
    private(folder)
    env=dict(os.environ, TEMP=str(folder), TMP=str(folder), GIT_CEILING_DIRECTORIES=str(WORK),
             DOTNET_CLI_HOME=str(folder), DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1')
    p=subprocess.run(args,cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    out=p.stdout.decode('utf-8','replace').replace('\r\n','\n')
    if log: put(log,out)
    if p.returncode: print(out[-2500:],flush=True)
    p.check_returncode()
    return out

def trace(case):
    rows=list(csv.DictReader(read(case/'trace.csv').splitlines()))
    need(len(rows)==74 and len({r['room'] for r in rows})==7,'trace')
    for team in ('SS','SM','MM'):
        group=[r for r in rows if r['team']==team]
        need(len({(r['id'],r['seat']) for r in group})==2,team+' seat identity')
        for name in ('battle','resumed','won','saved'):
            events=[r for r in group if r['event']==name]
            need(len(events)==4 and {r['seat'] for r in events}=={'0','1'},team+' '+name)
            if name=='saved':
                need(all(r['claims']=='1' and r['locks']=='0' and r['map']=='dusk_town' for r in events),team+' save')
            if name=='won':
                need(len({r['run'] for r in events})==2 and {r['hostSeat'] for r in events}=={'0','1'},team+' host swap')
    need('PASS 252 checks; 127.0.0.1 TCP;' in read(case/'results.txt'),'J30 replay')
