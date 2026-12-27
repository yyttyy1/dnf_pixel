"""Build from the original J30; use an empty scratch subdirectory for every replay."""
import contextlib, io, runpy, tempfile, zipfile
from common import *


def apply(project,path,reverse=False):
    cmd=['git','apply','--no-index','--whitespace=error']+(['--reverse'] if reverse else [])
    run(project,*cmd,'--check',path)
    run(project,*cmd,path)


def compile_full(case,step):
    project=case/'Project'
    flags=[s for s in read(BASE/'compile.rsp').splitlines() if s.startswith('-')]
    sources=sorted((project/RT).rglob('*.cs'))
    need(len(sources)==216 and [s for s in flags if s.startswith('-out:')]==['-out:DnfPixel.Campaign.dll'],'compiler inputs')
    put(case/'compile.rsp','\n'.join(flags+[f'"{p.as_posix()}"' for p in sources]))
    sdk=Path('D:/Unity/2022.3.62f3/Editor/Data')
    out=run(case,sdk/'NetCoreRuntime/dotnet.exe',sdk/'DotNetSdkRoslyn/csc.dll','-noconfig','@compile.rsp',log=case/f'compile-{step}.log')
    need(len(out.splitlines())==3 and out.count('warning CS0169')==3,'changed warnings')


def stage(case):
    private(case)
    project=case/'Project'
    need(not project.exists() and not (case/'candidate.sha256').exists(),case)
    old,units,pins=inputs()
    (case/'inputs.sha256').write_bytes(manifest(pins))
    (case/'source.sha256').write_bytes(manifest(old))
    shutil.copytree(BASE/'Project',project,copy_function=shutil.copyfile)
    need(tree(project)==old,'J30 copy')
    for k in units:
        if k.startswith('Project/'): continue
        (case/k).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(BASE/k,case/k)
    shutil.copyfile(BASE/'Probe.runtimeconfig.json',case/'Probe.runtimeconfig.json')
    bundle=case/'Fix.patch'
    bundle.write_bytes(b''.join((P4/k).read_bytes() for k,*_ in STEPS))
    planned=old.copy()
    events=['stage\tmanifest\tfile\tbefore\tafter\tcompile\treverse']
    for i,(name,_,key,h) in enumerate(STEPS,1):
        path=P4/name
        apply(project,path)
        planned[key]=h
        need(tree(project)==planned,name)
        compile_full(case,i)
        apply(project,path,True)
        need(tree(project)=={**planned,key:old[key]},name+' rollback')
        apply(project,path)
        need(sha(project/key)==h,name+' reapply')
        events.append(f'{i}\t{rawsha(manifest(planned))}\t{key}\t{old[key]}\t{h}\t216/3 CS0169\tPASS')
        print(events[-1],flush=True)
    apply(project,bundle,True)
    need(tree(project)==old,'combined reverse')
    apply(project,bundle)
    need(tree(project)==planned,'combined apply')
    put(case/'stages.tsv','\n'.join(events)+'\n')
    with zipfile.ZipFile(case/'rollback.zip','x',compression=zipfile.ZIP_STORED) as z:
        for k in old: z.write(BASE/'Project'/k,k)
    with zipfile.ZipFile(case/'rollback.zip') as z: z.extractall(case/'restore/Project')
    need(tree(case/'restore/Project')==old,'restore')
    (case/'changes.sha256').write_bytes(manifest({k:h for k,h in planned.items() if old[k]!=h}))
    units['Project/'+STEPS[0][2]]=STEPS[0][3]
    check(case,units)
    (case/'compiled.sha256').write_bytes(manifest(units))
    (case/'planned.sha256').write_bytes(manifest(planned))
    shutil.copyfile(case/'compile-3.log',case/'compile.log')
    sys.path.insert(0,str(NEXT/'J26'))
    with contextlib.redirect_stdout(io.StringIO()) as trace:
        runpy.run_path(str(NEXT/'J26/freeze.py'))['verify'](project,True)
    logs=trace.getvalue()
    for opts in (['--verify'],['--tables','--verify']): logs+=run(project,'node','Tools/export-campaign.mjs',*opts)
    logs+=run(project,'node','Tools/export-config.mjs','--check')
    put(case/'tables.log',logs)
    print(logs,flush=True)
    need(tree(project)==planned and tree(BASE/'Project')==old,'post-check drift')


def seal(case):
    private(case)
    need(not (case/'candidate.sha256').exists(),'already sealed')
    from verify import verify
    verify(case,unsealed=True)
    (case/'candidate.sha256').write_bytes((case/'planned.sha256').read_bytes())
    print('Frozen J30 fix',sha(case/'candidate.sha256'),flush=True)


if __name__=='__main__':
    private(WORK)
    WORK.mkdir(exist_ok=True)
    case=Path(tempfile.mkdtemp(dir=WORK,prefix='rebuild-'))
    print(case,flush=True)
    stage(case)
    import replay
    replay.main_suite(case)
    replay.receipt(case)
    replay.recovery(case)
    replay.clock(case)
    seal(case)
