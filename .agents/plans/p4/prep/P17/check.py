"""J23 + J43 + P17: fresh private replay, C# 9 campaign build, two headless worlds and fault injection."""
from wire import HERE, TMP, RT, wire, need
from pathlib import Path
import shutil, subprocess, sys, tempfile

P = HERE.parents[1]/'next'
sys.path.insert(0,str(P/'J43'))
import merge
import run as j43

work=TMP/'p4-prep-p17'
work.mkdir(exist_ok=True)
need(work.resolve()==work,work)
case=Path(tempfile.mkdtemp(prefix='run-', dir=work))
project=case/'Project'
print(case,flush=True)
merge.WORK=work
src=merge.SRC
delta=P/'J43/changes.sha256'
patch=P/'J43/J43.patch'
need(merge.sha(src.parent/'candidate.sha256')==merge.PIN,'J23 drift')
need(merge.sha(delta)=='4026b883b969c4a106d373170f103eb0f3b74d7d9c32cf71295391b5884e3e8c','J43 delta changed, recheck')
need(merge.sha(patch)=='1d300c65727ee3d49af16410a484a52f193a305b2986f05283b5ac7be8635177','J43 patch changed')
sources=[src.parent/'candidate.sha256',src.parent/'compile.rsp',delta,patch,P/'J43/merge.py',P/'J43/run.py',
         P/'J43/Recorder.cs.in',P/'J43/Cases.cs.in',P/'J42/Checks/Check.cs.in',P/'J22/J22.patch',
         P/'G05/Check.cs',P/'J16/Checks/Check.cs',P/'J16/Checks/run.py',P/'J40/Checks/Probe.cs',
         merge.base['REPLAY']/'inputs.sha256']
sources.extend(f for f in HERE.rglob('*') if f.is_file() and f.suffix in ('.py','.in','.cs'))
def provenance():
    return merge.manifest({p.relative_to(HERE.parents[3]).as_posix():merge.sha(p) for p in sources})
pins=provenance()
(case/'inputs.sha256').write_bytes(pins)
original=merge.index((src.parent/'candidate.sha256').read_bytes())
changes=merge.index(delta.read_bytes())
for folder in [RT,Path('Assets/Resources/TownV02'),Path('Assets/Resources/P4')]:
    shutil.copytree(src/folder,project/folder)
(project/'Assets/Data').mkdir()
shutil.copyfile(src/'Assets/Data/Campaign.json',project/'Assets/Data/Campaign.json')
def hashes():
    return {f.relative_to(project).as_posix():merge.sha(f) for f in project.rglob('*') if f.is_file()}
inputs=hashes()
need(all(original[k]==v for k,v in inputs.items()),'J23 source mismatch')
merge.patch(project,patch)
for k,v in changes.items():
    if k not in original:
        (project/k).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(P/'J43/overlay'/k,project/k)
need(hashes()=={**inputs,**changes},'J43 mismatch')
print('J23 + J43 replay:',len(inputs),'+',len(changes),flush=True)
edited=wire(project)
(case/'wired.sha256').write_bytes(merge.manifest({p.relative_to(project).as_posix():merge.sha(p) for p in edited}))
try:
    merge.compile_campaign(project)
except subprocess.CalledProcessError:
    print(merge.text(case/'compile.log')[:1800]); raise

# Reuse J43's keyboard, Unity draw recorder and synthetic qualification exactly. Its headless
# target excludes LobbyPage; expose only the practice connection flag to the host simulator.
def compile_pair(folder,*args,**kwargs):
    need(folder==case and args[-1]=='@probe.rsp','unexpected compiler invocation')
    for file in sorted((HERE/'Checks').glob('*.cs')):
        shutil.copyfile(file,case/file.name)
    with (case/'probe.rsp').open('a',encoding='utf-8') as out:
        out.write('\n/main:DnfPixel.Adventure.P17Probe\n')
        for f in [*sorted((case/'Project'/RT/'Adventure').glob('Quay*.cs')),*sorted(case.glob('P17*.cs'))]:
            if f.name in ['QuayWalk.cs','QuayTravel.cs','QuayCanvas.cs','QuayHud.cs']: continue
            out.write('"'+str(f)+'"\n')
    merge.run(folder,*args,**kwargs)
j43.run=compile_pair
j43.probe(case,compile_only=True)
with (case/'results.txt').open('wb') as output:
    merge.run(case,'dotnet','Probe.dll',stdout=output)
need(pins==provenance(),'changed dependencies during replay')
print(merge.text(case/'results.txt'))
