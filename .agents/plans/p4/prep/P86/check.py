"""Offline only. Copy verified J30 for the strict full-tree P78 dependency."""
from pathlib import Path
from hashlib import sha256
import os, runpy, subprocess, tempfile, sys
sys.dont_write_bytecode = True
from join import HERE, PREP, RT, apply

TMP = HERE.parents[3]/'tmp'
BASE = TMP/'p4-j30'
WORK = TMP/'p4-prep-p86'
CSC = max((Path(os.environ['ProgramFiles'])/'dotnet/sdk').glob('8.*/Roslyn/bincore/csc.dll'))


def check(value, detail):
    if not value:
        raise ValueError(detail)


def pin(path, expected):
    data=path.read_bytes()
    check(sha256(data).hexdigest()==expected,path)
    return data


def manifest(root, files):
    entries={p.relative_to(root).as_posix():sha256(p.read_bytes()).hexdigest() for p in files}
    return ''.join(f'{digest}  {name}\n' for name,digest in sorted(entries.items())).encode()


def evidence(root):
    case=root.parent
    check(case.resolve()==case and case.is_relative_to(WORK),case)
    inputs=[BASE/n for n in ('candidate.sha256','compiled.sha256','compile.rsp','probe.rsp','Probe.runtimeconfig.json')]
    inputs.extend(PREP/n for n in ('P49/manifest.sha256','P78/join.py','P80/join.py','P85/join.py','P88/join.py'))
    inputs.extend([HERE/'join.py',HERE/'check.py',HERE/'Checks/PairProbe.cs',*(HERE/'Runtime').glob('*.cs')])
    (case/'inputs.sha256').write_bytes(manifest(TMP.parent,inputs))
    sources=sorted((root/RT).rglob('*.cs'))
    locked=manifest(root,sources)
    (case/'runtime.sha256').write_bytes(locked)
    frozen=case/'frozen'/'Project'
    (frozen/RT/'Adventure').mkdir(exist_ok=True,parents=True)
    (frozen.parent/'candidate.sha256').write_bytes(locked)
    for dest in (root,frozen):
        try:
            apply(dest)
        except (ValueError,FileExistsError) as error:
            print('PASS refused',dest.parent.name,type(error).__name__)
        else:
            raise RuntimeError('Unexpected install: '+str(dest))
    check(locked==manifest(root,sorted((root/RT).rglob('*.cs'))),'reapply mutated files')
    print('C# sources:',len(sources),'runtime:',sha256(locked).hexdigest())
    print('inputs:',sha256((case/'inputs.sha256').read_bytes()).hexdigest())


def copy_base():
    WORK.mkdir(exist_ok=True)
    check(WORK.resolve()==WORK,WORK)
    root = Path(tempfile.mkdtemp(dir=WORK, prefix='pair-'))/'Project'
    print(root,flush=True)
    rows=(BASE/'candidate.sha256').read_bytes()
    check(sha256(rows).hexdigest()=='ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c','J30')
    for line in rows.decode().splitlines():
        h,name=line.split('  ',1)
        src=BASE/'Project'/name
        check(src.resolve()==src and src.is_relative_to(BASE/'Project'),name)
        data=src.read_bytes()
        check(sha256(data).hexdigest()==h,name)
        path=root/name
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as out:
            out.write(data)
    for pack, key in [('P80','apply'),('P88','common'),('P85','install_mirror'),('P85','install_review')]:
        print(pack,key,len(runpy.run_path(str(PREP/pack/'join.py'))[key](root)),flush=True)
    return root


def compile_campaign(root):
    rsp=pin(BASE/'compile.rsp','9107d45210eb2be25707585963ce767fc0bfe8dc340d5ffbe78173d238577261')
    args=[s for s in rsp.decode('utf-8-sig').splitlines() if not s.endswith('.cs"')]
    args.extend('"'+p.as_posix()+'"' for p in sorted((root/RT).rglob('*.cs')))
    (root.parent/'compile.rsp').write_text('\n'.join(args)+'\n','utf-8-sig')
    subprocess.run(['dotnet',CSC,'/noconfig','@compile.rsp'],check=True,cwd=root.parent)


def probe(root):
    """Reuse J30's engine-free harness and keyboard boundary, with the installed P86 files."""
    case=root.parent
    check(case.is_relative_to(WORK) and case.resolve()==case,case)
    pins=(BASE/'compiled.sha256').read_bytes()
    check(sha256(pins).hexdigest()=='7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba','J30 probe')
    rsp=pin(BASE/'probe.rsp','20c09491b3e4ff118a1426803f4e67390ab33924e053d9fb270bbf7ce7cfcdc0')
    args=[s for s in rsp.decode('utf-8-sig').splitlines() if s.startswith('/') and not s.startswith('/main:')]
    args.append('/main:DnfPixel.Adventure.M4Game.PairProbe')
    sources=[]
    for row in pins.decode().splitlines():
        h,name=row.split('  ',1)
        src=BASE/name
        check(sha256(src.read_bytes()).hexdigest()==h,src)
        if src.name=='J30Probe.cs':
            continue
        if src.name in ('ExpeditionSession.cs','ExpeditionSeat.cs','ExpeditionOwner.cs','ExpeditionLedger.cs',
                        'GuestBuildGate.cs','ExpeditionHall.cs','QuayRoom.cs','QuayPanel.cs','QuayTravel.cs',
                        'QuayHud.cs','QuayCanvas.cs','QuayWalk.cs'):
            src=case/name
        if src.name in ('Campaign.cs','Recorder.cs'):
            text=src.read_text('utf8')
            if src.name=='Campaign.cs':
                text=text.replace('internal bool Pending => EndingRetry', 'internal DnfPixel.SideAdventures.SideStore Sides;\n        internal bool Pending => Sides?.Pending == true || EndingRetry')
            else:
                text=text.replace('public static Color color;', 'public static Color color; public static string TextField(Rect r,string t,int n)=>t;')
            src=case/src.name
            src.write_bytes(text.encode())
        sources.append(src)
    rt=root/RT
    sources.extend(sorted((rt/'Adventure').glob('Ferry*.cs')))
    sources.extend(sorted(rt.glob('Mirror*.cs')))
    sources.extend(rt/'Adventure'/p.name for p in sorted((PREP/'P48/Runtime').glob('*.cs')))
    sources.extend(rt/'Features/side_adventures'/p.name for p in sorted((PREP/'P57/Runtime').glob('*.cs')))
    sources.extend(rt/'Features'/k for k in ('wardrobe/WardrobeStore.cs','j50/WornAppearance.cs','j50/HandProjection.cs'))
    sources.append(HERE/'Checks/PairProbe.cs')
    entry=rt/'MirrorPairEntry.cs'
    sources.remove(entry)
    data=entry.read_bytes()
    key=b'static bool PairEnabled => MirrorPair.Available();'
    check(data.count(key)==1,'release switch')
    (case/'EnabledFixture.cs').write_bytes(data.replace(key,b'static bool PairEnabled => MirrorPair.Available(true);'))
    sources.append(case/'EnabledFixture.cs')
    names=set()
    for src in sources:
        check(src.name not in names,src)
        names.add(src.name)
        args.append('"'+src.as_posix()+'"')
    (case/'probe.rsp').write_text('\n'.join(args)+'\n','utf-8-sig')
    (case/'Probe.runtimeconfig.json').write_bytes(pin(BASE/'Probe.runtimeconfig.json','80e8c7b58970e8d88f9e435007d90f28f707c9012eeb1dc4d5ad57800d7476be'))
    subprocess.run(['dotnet',CSC,'/noconfig','@probe.rsp'],check=True,cwd=case)
    result=subprocess.run(['dotnet','Probe.dll'],cwd=case,check=True,timeout=60,stdout=subprocess.PIPE)
    (case/'play.txt').write_bytes(result.stdout)
    print(result.stdout.decode())


if __name__ == '__main__':
    root=copy_base()
    if '--base' not in sys.argv:
        print('P86',len(apply(root)),flush=True)
        compile_campaign(root)
        probe(root)
        evidence(root)
