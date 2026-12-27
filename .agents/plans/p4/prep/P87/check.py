"""Offline J30 -> P80 / V15 trace instrumentation and real P49 loopback."""
from pathlib import Path
from hashlib import sha256
from runpy import run_path
from importlib import util
import argparse, csv, sys, tempfile
sys.dont_write_bytecode = True
from wire import HERE, PREP, apply

TMP = HERE.parents[3]/'tmp'
WORK = TMP/'p4-prep-p87'
SOURCE = TMP/'p4-prep-p80/build-ad63cws_'
J30 = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
P80 = 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0'
FILE = 'Assets/Data/Campaign.json'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def checked(path,h):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==h,path)
    return data


def stage():
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve()==WORK,WORK)
    root=Path(tempfile.mkdtemp(prefix='review-',dir=WORK))/'Project'
    print(root,flush=True)
    checked(TMP/'p4-j30/candidate.sha256',J30)
    rows=checked(SOURCE/'candidate.sha256',P80)
    extras={FILE,'Assets/Resources/TownV02/Quay/bell_quay_walkmask.bytes',
            'Assets/Resources/CampaignSounds/UiConfirm.wav.meta','Assets/Resources/P4/beast4/court-verdict.png.meta'}
    for line in rows.decode().splitlines():
        h,name=line.split('  ',1)
        if name not in extras and not (name.endswith('.cs') and name.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/'))):
            continue
        path=root/name
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(checked(SOURCE/'Project'/name,h))
    for package,key in [('P88','common'),('P85','install_mirror'),('P85','install_review'),('P86','apply')]:
        print(package,key,len(run_path(str(PREP/package/'join.py'))[key](root)),flush=True)
    return root


def snapshot(root):
    return {p.relative_to(root).as_posix():sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*.cs'))}


def manifest(rows):
    return ''.join(f'{h}  {p}\n' for p,h in sorted(rows.items())).encode()


def install(root):
    before=snapshot(root)
    before.update({'J30/candidate.sha256':J30,'P80/candidate.sha256':P80})
    for item in ('P49/Checks/MirrorCheck.cs','P50/Check.cs','P50/results.csv','P50/events.csv','P14/Validation/ExpeditionLoop.cs',
                 'P15/Verify/ExpeditionFixture.cs','P16/Checks/RaidProfiles.cs','P19/run.py'):
        before[item]=sha256((PREP/item).read_bytes()).hexdigest()
    (root.parent/'inputs.sha256').write_bytes(manifest(before))
    print('P87 edits:',len(apply(root)),flush=True)
    after=snapshot(root)
    try:
        apply(root)
    except ValueError as e:
        require('P87 stale anchor' in str(e),e)
    else:
        raise ValueError('duplicate install')
    require(snapshot(root)==after,'duplicate changed project')
    (root.parent/'changes.sha256').write_bytes(manifest({k:h for k,h in after.items() if before.get(k)!=h}))


def build(root):
    spec=util.spec_from_file_location('p19',PREP/'P19/run.py')
    p=util.module_from_spec(spec)
    spec.loader.exec_module(p)
    p.WORK,p.folder=WORK,root
    p.put(root/'base.rsp',SOURCE/'compile.rsp')
    p.put(root/'run.py',HERE/'check.py')
    for n in ('P14/Validation/ExpeditionLoop.cs','P15/Verify/ExpeditionFixture.cs','P16/Checks/RaidProfiles.cs'):
        p.put(root/Path(n).name,PREP/n)
    p.put(root/'Check.cs',HERE/'Check.cs')
    baseline=(PREP/'P50/Check.cs').read_text('utf8')
    (root/'Check50.cs').write_bytes(baseline.replace('static void Main()', 'internal static void Verify50()').encode())
    harness=(PREP/'P49/Checks/MirrorCheck.cs').read_text('utf8')
    def edit(old,new):
        nonlocal harness
        require(harness.count(old)==1,old)
        harness=harness.replace(old,new)
    edit('sealed class MirrorCheck :','sealed partial class MirrorCheck :')
    edit('static void Main(string[] args)','internal static void Verify49(string[] args)')
    edit('ticks++;','ticks++;\n        Observe();')
    edit('Record(win?"won":"lost");','ReviewBattle(win);\n        Record(win?"won":"lost");')
    edit('H.ContinueAlone(1.0/120,input);','H.ContinueAlone(1.0/120,input);\n            Observe();')
    edit('Check(F.Won && H.Claim()', 'ReviewSoloSurvivor();\n        Check(F.Won && H.Claim()')
    (root/'Check49.cs').write_bytes(harness.encode())
    p.build(True)
    return p


def invariants(path):
    # Real TCP delivery times can change between launches. Check each actual input
    # and every frame in Check.cs, and compare the stable outcomes across launches.
    result=[]
    with path.open(encoding='utf8') as file:
        it=iter(csv.DictReader(file))
        for a in it:
            if a['mode'].startswith('solo-'):
                result.append(a)
                continue
            b=next(it)
            require(a['seat']=='0' and b['seat']=='1' and a['ticks']==b['ticks'],a)
            require(int(a['ticks'])>=780 and int(a['ticks'])<=1800,a)
            require(int(a['hits'])+int(b['hits'])==(4 if a['win']=='True' else 0),a)
            for row in (a,b):
                require(row['missing']=='0' and row['uiOpens']==row['uiCloses']=='2',row)
                result.append({k:v for k,v in row.items() if k not in ('ticks','hits')})
    require(len(result)==156,'missing matrix rows')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    root=stage()
    install(root)
    p=build(root)
    p.invoke('play',['dotnet','Pairs.dll'])
    for name in ('events.csv','results.csv'):
        require((root/name).read_bytes()==(PREP/'P50'/name).read_bytes(),'P50 comparison: '+name)
    listing={}
    for path in [HERE/'check.py',HERE/'wire.py',HERE/'Check.cs',*sorted((HERE/'Runtime').glob('*.cs'))]:
        listing[path.relative_to(HERE).as_posix()]=sha256(path.read_bytes()).hexdigest()
    for path in [root.parent/'inputs.sha256',root.parent/'changes.sha256',root/'review.csv']:
        listing[path.name]=sha256(path.read_bytes()).hexdigest()
        if args.record: (HERE/path.name).write_bytes(path.read_bytes())
        elif path.name=='review.csv':
            require(invariants(path)==invariants(HERE/path.name),'replay outcome drift')
            listing[path.name]=sha256((HERE/path.name).read_bytes()).hexdigest()
        else: checked(HERE/path.name,listing[path.name])
    report=manifest(listing)
    if args.record: (HERE/'evidence.sha256').write_bytes(report)
    else: require(report==(HERE/'evidence.sha256').read_bytes(),'P87 evidence drift')
    print('PASS',sha256(report).hexdigest())


if __name__=='__main__': main()
