"""Run the original J30 TCP suite and focused regressions against one private project."""
from common import *


def compile_probe(case,name,entry,extra=(),partial=False):
    private(case)
    need(not (case/'candidate.sha256').exists(),'sealed project')
    units=listing(case/'compiled.sha256')
    check(case,units)
    files=[case/k for k in units]
    if partial:
        src=case/'J30Probe.cs'
        need(read(src).count('sealed class Loopback')==1,src)
        put(case/'Partial.cs',read(src).replace('sealed class Loopback','sealed partial class Loopback'))
        files[files.index(src)]=case/'Partial.cs'
    sdk=Path(shutil.which('dotnet')).resolve().parent
    compiler=max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs=max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe',
          '/out:'+name+'.dll','/main:'+entry]
    args+=[f'/r:"{f}"' for f in sorted(refs.glob('*.dll'))]+[f'"{s}"' for s in files+list(extra)]
    rsp=name.lower()+'.rsp'
    put(case/rsp,'\n'.join(args)+'\n')
    if name!='Probe': shutil.copyfile(case/'Probe.runtimeconfig.json',case/(name+'.runtimeconfig.json'))
    run(case,'dotnet',compiler,'/noconfig','@'+rsp,log=case/(name+'-compile.log'))


def main_suite(case):
    compile_probe(case,'Probe','DnfPixel.Adventure.J30Probe')
    print(run(case,'dotnet','Probe.dll',log=case/'results.txt'),flush=True)
    trace(case)


def receipt(case):
    # Keep every P89 assertion, redirect only its guarded workspace and data path.
    src=read(P4/'prep/P89/Receipt.cs')
    a=src.index('        if(folder.Name!=')
    b=src.index('            throw new Exception("synthetic path required")')
    src=src[:a]+'        if(folder.FullName!=@"'+str(case)+'")\n'+src[b:]
    put(case/'Receipt.cs',src.replace('"Assets/Data/Campaign.json"','"Project/Assets/Data/Campaign.json"'))
    compile_probe(case,'Receipt','ReceiptReplay',[case/'Receipt.cs'])
    out=run(case,'dotnet','Receipt.dll',log=case/'receipt.txt')
    need('34 receipt assertions' in out,out)
    print(out,flush=True)


def resources(case,suite):
    # The shared map harness appends events.csv. Each suite needs a separate working directory.
    work=case/suite
    private(work)
    work.mkdir()
    for name,h in listing(case/'planned.sha256').items():
        if name=='Assets/Data/Campaign.json' or name.startswith('Assets/Resources/') and name.endswith(('.png','.bytes')):
            target=work/'Project'/name
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(case/'Project'/name,target)
            need(sha(target)==h,name)
    return work


def clock(case):
    def helper(src):
        s=read(src/STEPS[2][2])
        return s[s.index('        string GuidePick('):s.index('        string GuideSiteHint(')]
    both=helper(BASE/'Project').replace('GuidePick(', 'OriginalPick(')+helper(case/'Project')
    put(case/'GuideMethods.cs','namespace DnfPixel.Adventure { public sealed partial class M4Game { int guideOption;\n'+both+'} }\n')
    source=P4/'solo/Resume'
    compile_probe(case,'Resume','DnfPixel.Adventure.Resume',[source/'Resume.cs',case/'GuideMethods.cs'])
    work=resources(case,'clock')
    shutil.copyfile(NEXT/'J26/Replay/evidence/full/frames.rle.csv',work/'input.csv')
    out=''
    for phase in 'create trail interrupted withdraw won repair chapter1 other chapter2 chapter3 chapter4 build boss ending reload'.split():
        out+=run(work,'dotnet',case/'Resume.dll',phase)
    put(work/'run.log',out)
    logs=['run.log','checkpoints.csv','route.csv','combat.csv','raid.csv','events.csv','guidance.csv']
    for k in logs: need(read(work/k)==read(source/'evidence'/k),k)
    (case/'clock.sha256').write_bytes(manifest({k:sha(work/k) for k in logs}))
    print('PASS 15 fresh processes, seven clock-route reports matched (LF-normalized)',flush=True)


def recovery(case):
    # Unchanged J33 seat limits, F1 handshake checks, normal travel/settlement and pre-ACK tests.
    s=read(NEXT/'J33/Boundary.cs')
    start=s.index('                for(int i=0;i<2;i++)',s.index('                Finish(true);'))
    stop=s.index('            internal static void Test(string mode)',start)
    s=s[:start]+'                VerifyBackup(ids,before,tickets,run,ledger);\n            }\n'+s[stop:]
    s=s.replace('REPRODUCED {mode} {checks} checks incl. outstanding first-win recovery blocker','PASS J30-fix {checks} checks including ACK recovery')
    put(case/'Boundary.cs',s)
    compile_probe(case,'Boundary','DnfPixel.Adventure.J33Probe',[case/'Boundary.cs',HERE/'Recovery.cs'],True)
    work=resources(case,'boundary')
    out=run(work,'dotnet',case/'Boundary.dll','J30',log=work/'result.txt')
    need(out.count('paired-ready')==4 and out.count('ACK then corrupt')==2 and 'PASS J30-fix' in out,out)
    print(out[-850:],flush=True)
