"""Offline, synthetic multi-process upgrade and rollback replay. No player or Unity editor."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

sys.dont_write_bytecode = True
from wire import HERE, PREP, RT, apply

AG = HERE.parents[3]
TMP = AG/'tmp'
WORK = TMP/'p4-prep-p89'
V11 = TMP/'p4-prep-p78/Project'
PIN = 'f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50'
J30 = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
DATA = 'Assets/Data/Campaign.json'


def need(ok,what):
    if not ok:
        raise ValueError(str(what))


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def listing(p):
    return {k:h for h,k in (row.split('  ',1) for row in p.read_text('utf8').splitlines())}


def encode(d):
    return ''.join(f'{d[k]}  {k}\n' for k in sorted(d)).encode()


def sources(run, project):
    pins = {TMP/'p4-j30/candidate.sha256':J30, project.parent/'candidate.sha256':PIN}
    for path,h in pins.items():
        need(sha(path)==h,path)
    if (HERE/'inputs.sha256').exists():
        for key,h in listing(HERE/'inputs.sha256').items():
            p=project.parent/'candidate.sha256' if key=='tmp/p4-prep-p78/candidate.sha256' else AG/key
            need(sha(p)==h,key)
    src = run/'seed'
    for key,h in listing(project.parent/'candidate.sha256').items():
        if not (key==DATA or key.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/')) and key.endswith('.cs') or
                key in ('Assets/Resources/P4/j52/summoner/index.json','Assets/Resources/P4/j52/summoner/page0.png.meta',
                         'Assets/Resources/P4/j56/lab/summoner/index.json')):
            continue
        p = project/key
        need(p.resolve()==p and sha(p)==h,key)
        (src/key).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(p,src/key)
    for rel in ('P15/Verify/ExpeditionFixture.cs','P30/Runtime/CampaignDataFolder.cs','P36/Integration.patch',
                'P74/Expedition.patch','P80/join.py','P88/join.py','P57/Integration/AdventureUpgrade.cs'):
        pins[PREP/rel] = sha(PREP/rel)
    for package in ('P39','P40','P41','P57','P60','P70','P73'):
        for p in [PREP/package/'wire.py',*sorted((PREP/package/'Runtime').glob('*.cs*'))]:
            pins[p] = sha(p)
    keys = {p.relative_to(AG).as_posix():h for p,h in pins.items() if p!=project.parent/'candidate.sha256'}
    keys['tmp/p4-prep-p78/candidate.sha256']=PIN
    (run/'inputs.sha256').write_bytes(encode(keys))
    return src


def stage(run,src,v):
    folder = run/f'v{v}/Project'
    shutil.copytree(src,folder)
    if v==12:
        run_path(str(PREP/'P80/join.py'))['apply'](folder)
        shutil.copytree(folder,run/'book')
    joint = run_path(str(PREP/'P88/join.py'))
    c = joint['Changes'](folder)
    joint['profiles'](c)
    if v>=13:
        joint['sides'](c,v)
    c.commit()
    stamp = lambda: {p.relative_to(folder).as_posix():sha(p) for p in (folder/'Assets').rglob('*.cs')}
    previous = stamp()
    if v==15:
        shutil.copytree(folder,run/'before/Project')
    changed = apply(folder,v)
    after = stamp()
    need(after!=previous,'no changes')
    try:
        apply(folder,v)
        raise RuntimeError('double install')
    except (ValueError,FileExistsError):
        need(after==stamp(),'double install changed sources')
    (folder.parent/'sources.sha256').write_bytes(encode(after))
    (folder.parent/'delta.sha256').write_bytes(encode({p.relative_to(folder).as_posix():sha(p) for p in changed}))
    return folder


def command(folder,*cmd):
    env = dict(os.environ,TEMP=str(folder),TMP=str(folder),DOTNET_CLI_HOME=str(folder),DOTNET_NOLOGO='1')
    result = subprocess.run(['dotnet',*cmd],cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    with (folder.parent/'check.log').open('ab') as f:
        f.write(result.stdout)
    if result.returncode:
        print(result.stdout.decode('utf8',errors='replace')[-2800:])
        result.check_returncode()
    return result.stdout.decode('utf8',errors='replace')


def build(folder,v,replay='Replay.cs'):
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
    args = ['/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Replay.dll']
    if v>=12: args.append('/define:BOOK')
    if v>=13: args.append('/define:SIDES')
    if folder.parent.name.endswith('before'): args.append('/define:BEFORE')
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    args += [f'"{p}"' for p in [*sorted((folder/'Assets').rglob('*.cs')),PREP/'P15/Verify/ExpeditionFixture.cs',HERE/replay]]
    (folder/'build.rsp').write_text('\n'.join(args),encoding='utf-8-sig')
    (folder/'Replay.runtimeconfig.json').write_text('{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}',encoding='utf8')
    command(folder,csc,'/noconfig','@build.rsp')
    print('Compiled',folder.parent.name,flush=True)


def tree(root):
    return {p.relative_to(root).as_posix():sha(p) if p.is_file() else 'dir' for p in sorted(root.rglob('*'))}


def execute(run,record):
    synthetic=run/'synthetic'
    lines=[]
    def step(v,op,name):
        tag='v'+str(v) if isinstance(v,int) else v
        out=command(run/tag/'Project','Replay.dll',op,name).strip()
        need(out.startswith('PASS\t'),out)
        lines.append(tag+'\t'+out)
        print(lines[-1],flush=True)
    def case(name): return synthetic/name
    def live(name): return case(name)/'用户/CampaignProfile'
    def clone(src,name):
        dest=live(name)
        shutil.copytree(src,dest)
        return dest
    def unchanged(v,op,name):
        target=case(name)/'用户'
        before=tree(target)
        step(v,op,name)
        need(before==tree(target),'unexpected mutation: '+name+' '+op)
    def migrate(v,name):
        dest=live(name)
        before=tree(dest)
        step(v,'migrate',name)
        backups=list(dest.parent.glob('CampaignProfile.before-v'+str(v)+'-*'))
        need(len(backups)==1 and tree(backups[0])==before,'backup did not preserve the complete tree')
        need(tree(dest)=={**before,'adventures.version':sha256(f'v{v}'.encode()).hexdigest()},'upgrade changed save contents')
        unchanged(v,'open',name)
        return backups[0]
    step(11,'seed','origin')
    old=case('origin')/'安装/CampaignProfile'
    original=tree(old)
    step(11,'import','origin')
    imported=next(live('origin').parent.glob('CampaignProfile.backup-*'))
    need(tree(imported)==tree(live('origin'))==original,'P30 import mismatch')
    unchanged(11,'open','origin')
    branch=clone(old,'step')
    samples={'V11':old}
    for v in range(12,16):
        unchanged(v,'block','step')
        previous=migrate(v,'step')
        samples['V'+str(v-1)]=previous
        copy='rollback'+str(v-1)
        clone(previous,copy)
        unchanged(v-1,'open',copy)
        unchanged(v-1,'reject','step')
        step(v,'study' if v==12 else 'event','step')
        if v==12:
            unchanged(11,'legacy','step')
            unchanged(11,'reject','step')
        if v==13:
            unchanged(13,'pending','step')
            unchanged(13,'pending','step')
        unchanged(v,'open','step')
    for v in (13,14,15):
        name='jump'+str(v)
        clone(old,name)
        migrate(v,name)
        if v==15:
            step(15,'jump',name)
            unchanged(15,'open',name)
    for v in (11,12,13,14): unchanged(v,'reject','step')
    for v in (11,12,14):
        name='stale'+str(v)
        dest=clone(samples['V'+str(v)],name)
        before=tree(dest)
        step(v,'stale',name)
        need(tree(dest)=={**before,'adventures.version':sha256(b'v15').hexdigest()},'stale write')
    for v in (11,12,15): step(v,'new','new'+str(v))
    def corrupt(src,name,select,data,op='reject',baseline=False):
        root=clone(src,name)
        f=next(root.glob(select))
        f.write_bytes(data(root) if callable(data) else data)
        if baseline: unchanged('before','open',name)
        unchanged(15,op,name)
    corrupt(branch,'futureSeat','save.json.bak',b'{"version":7}',baseline=True)
    corrupt(branch,'futureRoster','characters.json.bak',b'{"version":3}',baseline=True)
    corrupt(branch,'unknown','adventures.version',b'v16')
    corrupt(branch,'collision','expedition.id',lambda r:next(r.glob('Characters/*/expedition.id')).read_bytes(),baseline=False)
    corrupt(branch,'moved','expedition.id',b'1234567890abcdef1234567890abcdef',baseline=False)
    corrupt(branch,'badWin','Expedition/*.win',b'damaged')
    corrupt(branch,'badAck','Expedition/*.ack',b'damaged')
    corrupt(branch,'badMain','Characters/*/save.json',b'damaged','open')
    both=clone(branch,'both')
    for name in ('save.json','save.json.bak'): next(both.glob('Characters/*/'+name)).write_bytes(b'damaged')
    unchanged(15,'recover','both')
    missing=case('missing')
    shutil.copytree(old,missing/'安装/CampaignProfile')
    shutil.copytree(old,missing/'用户/CampaignProfile.before-v15-fixture')
    unchanged(15,'reject','missing')
    need(tree(old)==original==tree(imported),'original files changed')
    samples['V15']=branch
    samples['Jump15']=live('jump15')
    archive=HERE/'fixtures.zip'
    if record:
        with ZipFile(archive,'w',compression=ZIP_DEFLATED) as z:
            for name,src in samples.items():
                for key,h in tree(src).items():
                    if h!='dir': z.write(src/key,name+'/CampaignProfile/'+key)
        (HERE/'fixtures.sha256').write_bytes(encode({'fixtures.zip':sha(archive)}))
    need(sha(archive)==listing(HERE/'fixtures.sha256')['fixtures.zip'],'fixture archive changed')
    with ZipFile(archive) as z:
        for name in samples:
            root=live('fixture'+name)
            for key in z.namelist():
                if key.startswith(name+'/CampaignProfile/'):
                    target=root/key[len(name+'/CampaignProfile/'):]
                    need(target.resolve().is_relative_to(root),key)
                    target.parent.mkdir(exist_ok=True,parents=True)
                    with target.open('xb') as f: f.write(z.read(key))
            unchanged(int(name[-2:]),'open','fixture'+name)
    counts=sum(int(x.split('\t')[-1]) for x in lines)
    print('PASS',len(lines),'processes',counts,'assertions',flush=True)
    (run/'checks.tsv').write_bytes(('build\tresult\treader\tfixture\taction\tassertions\n'+'\n'.join(lines)+'\n').encode())
    outputs={}
    for v in range(11,16):
        for f in ('sources.sha256','delta.sha256'):
            outputs[f'v{v}/{f}']=sha(run/f'v{v}'/f)
    (run/'outputs.sha256').write_bytes(encode(outputs))
    for file in ('checks.tsv','inputs.sha256','outputs.sha256'):
        if record: shutil.copyfile(run/file,HERE/file)
        else: need(sha(run/file)==sha(HERE/file),'evidence drift '+file)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=V11,help='P78 source with adjacent pinned candidate.sha256')
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,WORK)
    run=Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(run,flush=True)
    src=sources(run,args.project.absolute())
    for v in range(11,16):
        folder=stage(run,src if v<=12 else run/'book',v)
        build(folder,v)
    build(run/'before/Project',15)
    execute(run,args.record)


if __name__ == '__main__':
    main()
