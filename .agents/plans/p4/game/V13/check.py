"""Offline netstandard compile, headless controls, migration, replay and rollback. No Player or editor."""
from join import AG, HERE, TMP, BASE, WORK, RT, PREP, V12, V13, read, need, manifest, files, write, once, listing
from pathlib import Path
import os, argparse, tempfile, json, subprocess, shutil, re

SDK=Path(os.environ['ProgramFiles'])/'dotnet'
CSC=max((SDK/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
REFS=max((SDK/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
ENGINE=Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
TOWN=Path('Assets/Resources/TownV02')
DATA=Path('Assets/Data/Campaign.json')


def copy(src,dst): write(dst,read(src))


def run(case,name,*args):
    env=dict(os.environ,TEMP=str(case),TMP=str(case),DOTNET_CLI_HOME=str(case),DOTNET_NOLOGO='1')
    proc=subprocess.run([SDK/'dotnet.exe',*args],cwd=case,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,timeout=480)
    out=proc.stdout.replace(b'\r',b'')
    write(case/(name+'.log'),out)
    print(out.decode('utf8','replace'),flush=True)
    proc.check_returncode()
    return out


def compile_project(p,case,probe=None):
    case.mkdir(parents=True)
    sources=sorted((p/RT).rglob('*.cs'))
    args=['/nologo','/nostdlib+','/utf8output','/langversion:9','/out:Game.dll','/nowarn:0649,0414']
    if probe:
        sources+=sorted((p/'Assets/Scripts/Characters').rglob('*.cs'))
        args+=['/target:exe']+[f'/r:"{f}"' for f in sorted(REFS.glob('*.dll'))+sorted(ENGINE.glob('*.dll'))]
        copy(p/DATA,case/DATA)
        probe(p,case,sources)
        cfg={'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
        write(case/'Game.runtimeconfig.json',json.dumps(cfg).encode())
    else:
        rsp=read(TMP/'p4-game-v11/compile.rsp').decode('utf-8-sig').splitlines()
        args+=['/target:library']+[line for line in rsp if line.startswith(('-define:','-r:'))]
        need('-define:NET_STANDARD_2_1' in args and '-define:DEVELOPMENT_BUILD' not in args,'release flags')
    args+=[f'"{f}"' for f in sources]
    print(case.name,len(sources),'sources',flush=True)
    write(case/'compile.rsp','\n'.join(args).encode('utf-8-sig'))
    run(case,'compile',CSC,'/noconfig','@compile.rsp')


def part(text,first,last):
    i=text.index(first)
    return text[i:text.index(last,i)]


def keyboard(p,case,sources,owner):
    sources.append(PREP/'P15/Verify/ExpeditionFixture.cs')
    src=p/RT/'Input/UnityKeyboardAdapter.cs'
    text=src.read_text('utf8')
    for method,attr in [('GetKeyDown','Down'),('GetKey','Held')]:
        text=once(text,f'UnityEngine.Input.{method}(ToKeyCode(key))',f'{owner}.{attr}.Contains(key)')
    sources.remove(src)
    write(case/src.name,text.encode())
    sources.append(case/src.name)


def matrix(p,case,sources):
    keyboard(p,case,sources,'VoyageProbe')
    for name in ('broken','repaired','Mist/mist-east','Mist/mist-west','Mist/mist-atlas','Quay/bell_quay_objects','Quay/bell_quay_walkmask'):
        k=TOWN/(name+'.bytes')
        copy(p/k,case/k)
    adv=p/RT/'Adventure'
    src=adv/'MistVisit.cs'
    text=src.read_text('utf8')
    for old,new in [('readonly Texture2D atlas;', 'readonly bool atlas;'),('TownCanvas.LoadMistAtlas();','VoyageProbe.Atlas();'),
                    ('west,east,atlas != null','west,east,atlas'),('if (atlas) UnityEngine.Object.Destroy(atlas);','if (atlas) VoyageProbe.Closed++;')]:
        text=once(text,old,new)
    for side in ('west','east'):
        text=once(text,f'TownCanvas.Bytes("Mist/mist-{side}")',f'VoyageProbe.Map("Mist/mist-{side}")')
    text=once(text,part(text,'        internal void Paint(','        public void Draw()'),
              '        internal void Paint(TownCanvas canvas) => throw new NotSupportedException();\n')
    sources.remove(src)
    write(case/src.name,text.encode()); sources.append(case/src.name)
    register=part((adv/'MistHud.cs').read_text('utf8'),'world.Ferries.Register(','        bool DrawMistStage()').strip()
    driver=(PREP/'P83/Verify/Replay.cs').read_text('utf8')
    driver=once(driver,'// REGISTER',register)
    driver=once(driver,'internal sealed class VoyageProbe','internal sealed partial class VoyageProbe')
    driver=once(driver,'run.Abort();','run.CheckDiscovery(); run.Abort(); run.CheckTracking();')
    driver=once(driver,'var insert=new KeepsakeReader();','CheckJournal();\n        var insert=new KeepsakeReader();')
    driver=once(driver,'if(first) Tap(Interact);','if(first && sum) ResumeCopy();\n        if(first) Tap(Interact);')
    write(case/'Replay.cs',driver.encode()); sources.extend([case/'Replay.cs',HERE/'Voyage.cs'])


def rollback(p,home):
    base=manifest(BASE/'candidate.sha256',V12)
    after=manifest(p.parent/'candidate.sha256',V13)
    changed=manifest(p.parent/'delta.sha256')
    need(changed=={k:v for k,v in after.items() if base.get(k)!=v},'delta mismatch')
    old=home/'rollback/Project'
    for k,pin in base.items():
        src=BASE/'Project' if k in changed else p
        write(old/k,read(src/k,pin))
    need(files(old)==base,'rollback drift')
    write(old.parent/'candidate.sha256',listing(base))
    print('Restored V12',len(base),'files,',len(set(changed)&set(base)),'replacements',flush=True)
    return old


def old_profiles(old,home):
    case=home/'old-reader'
    compile_project(old,case,lambda p,c,s:s.append(PREP/'P83/Verify/Rollback.cs'))
    before=files(home/'matrix')
    for n in range(1,9):
        name='trip-'+str(n)
        src,=(home/'matrix').glob(name+'.before-v13-*')
        dest=case/'copies'/name
        shutil.copytree(src,dest)
        need(files(dest)==files(src),'backup mismatch')
        copy(home/'matrix'/(name+'.before.txt'),dest.with_suffix('.txt'))
    run(case,'run','Game.dll')
    need(before==files(home/'matrix'),'new saves changed during rollback')


def chorus(p,case,sources):
    keyboard(p,case,sources,'Check')
    def add(name,text):
        dest=case/(name+'.cs')
        write(dest,text.encode()); sources.append(dest)
    def src(k): return (p/RT/(k+'.cs')).read_text('utf8')
    for name in ('InputActionCatalog','InputSettingsCodec','InputProfile','InputKey'):
        k=RT+'Input/'+name+'.cs'
        base=TMP/'p4-game-v11'
        v=manifest(base/'candidate.sha256','1fa153fe78d33879b6a81067c9112a236ccc5f1786de32dea39738764b2c11bf')[k]
        old=read(base/'Project'/k,v).decode()
        add('Old'+name,old.replace('namespace DnfPixel.Input','namespace Old'))
    sources.append(PREP/'P40/RecordedBook.cs')
    for name in ('SkillBookHud','SummonBar','ChorusHud','SoloAbilityHud'):
        add('Recorded'+name,src('Adventure/'+name).replace('public sealed partial class M4Game',
                                                           'internal sealed partial class RecordedBook'))
    overlay=src('Input/KeyBindingOverlay')
    methods=part(overlay,'private InputActionId captureAction','public void Initialize(')
    methods+=part(overlay,'public void OpenSettings()', 'private void OnGUI()')
    methods+=part(overlay,'private void BeginCapture(', 'private void DrawConflict()')
    methods+=part(overlay,'private void ResolveConflict(', 'private GUIStyle Style(')
    methods+=part(src('Input/MenuKeys'),'readonly InputActionDefinition[] rows=', 'internal void Navigate()')
    add('RecordedBindings','using System; using System.Linq; namespace DnfPixel.Input { internal sealed partial class RecordedBindings {\n'+methods+'\n}}')
    journal=part(src('Adventure/JournalHud'),'static readonly string[] journalGroups','string JournalInteract')
    journal+=part(src('Adventure/CampaignHud'),'JournalBook journal;', 'void ShowJournal()')
    journal+=part(src('Adventure/M4Game'),'void SyncPanel()', 'void DrawStage()')
    add('Journal','using System; using System.Linq; using static DnfPixel.Input.InputActionId; namespace DnfPixel.Adventure { internal sealed partial class RecordedBook {\n'+journal+'\n}}')
    text=(PREP/'P98/Check.cs').read_text('utf8')
    for old,new in [('static class Check','static partial class Check'),('章节 · 离轨','变招 · 离轨'),
                    ('章节 · 留隙','变招 · 留隙'),('仅单人章节','本场合奏与变招停用'),
                    ('Book(keys); HartRoom(keys); Variants(keys);','Book(keys); HartRoom(keys); Variants(keys); Extra(keys);')]:
        text=once(text,old,new)
    add('P98',text)
    text=(PREP/'P108/Check.cs').read_text('utf8')
    for name in ('LanternWalk','MirrorHall'): text=once(text,'using DnfPixel.'+name+';','')
    text=once(text,'new SideStore(c.Service,"default",15)','new SideStore(c.Service,"default",13)')
    text=once(text,part(text,'        foreach(var order in new[]{LanternOrder.CopperFirst','        var game=Adventurer();'),'')
    add('P108',once(text,'Lantern ×2 base orders only; mirror full + 3 practice input paths, no accidental attacks/dials; range gate','Range gate'))
    for name in ('broken','repaired','Mist/mist-west','Mist/mist-east'):
        source=p/TOWN/(name+'.bytes')
        copy(source,case/source.name)
    copy(PREP/'P96/skills.json',case/'skills.json')


def migrate(p,old,home):
    case=home/'import'
    compile_project(old,home/'v12-seed',lambda p,c,s:s.append(HERE.parent/'V12/Upgrade.cs'))
    compile_project(p,case,lambda p,c,s:s.append(HERE/'Import.cs'))
    need(read(p/DATA)==read(old/DATA),'campaign data changed')
    run(case,'seed',home/'v12-seed/Game.dll','seed')
    before=files(case/'旧安装/CampaignProfile')
    run(case,'run','Game.dll')
    backup,=(case/'中文用户目录').glob('CampaignProfile.before-v13-*')
    need(files(case/'旧安装/CampaignProfile')==before==files(backup),'input or backup drift')


def results(p,home):
    expected=manifest(HERE/'candidate.sha256',V13)
    need(manifest(p.parent/'candidate.sha256',V13)==expected and files(p)==expected,'candidate drift')
    meta=[k for k in expected if k.endswith('.meta')]
    keys=[re.search(rb'^guid: ([a-f0-9]{32})\s*$',(p/k).read_bytes(),re.M) for k in meta]
    need(len(meta)==len({k[1] for k in keys if k}) and all((p/k[:-5]).exists() for k in meta),'asset GUIDs')
    for k,v in manifest(HERE/'inputs.sha256').items(): read(AG/k,v)
    matrix_csv=read(home/'matrix/matrix.csv')
    replay=read(home/'chorus/replay.csv')
    need(matrix_csv==read(PREP/'P83/matrix.csv') and replay==read(PREP/'P108/replay.csv'),'replay regression')
    checks=[f'V13 {len(expected)} files {V13}',f'V12 {len(manifest(BASE/"candidate.sha256",V12))} files {V12}',
            f'{len(meta)} unique GUIDs, P83 matrix and P108 chorus CSV identical',
            'Rollback: 25 replacements, 118 additions excluded; 1651 V12 files verified']
    for name in ['production','matrix','chorus','old-reader','v12-seed','import']:
        folder=home/name
        sources=sum(1 for line in read(folder/'compile.rsp').decode('utf-8-sig').splitlines() if line.endswith('.cs"'))
        log=read(folder/'compile.log')
        checks.append(f'{name}: {sources} sources, {log.count(b"CS0169")} CS0169')
        if (folder/'run.log').exists(): checks.append(read(folder/'run.log').decode().strip())
    return {'matrix.csv':matrix_csv,'chorus.csv':replay,'checks.txt':('\n'.join(checks)+'\n').encode()}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=WORK/'Project')
    p=parser.parse_args().project.absolute()
    need(p.name=='Project' and p.resolve(strict=True)==p and p.is_relative_to(WORK),p)
    need(files(p)==manifest(p.parent/'candidate.sha256',V13),'invalid source')
    for k,v in manifest(HERE/'inputs.sha256').items(): read(AG/k,v)
    home=Path(tempfile.mkdtemp(prefix='verify-',dir=WORK))
    print(home,flush=True)
    compile_project(p,home/'production')
    for name,probe in [('matrix',matrix),('chorus',chorus)]:
        compile_project(p,home/name,probe)
        run(home/name,'run','Game.dll')
    old=rollback(p,home)
    old_profiles(old,home)
    migrate(p,old,home)
    for k,out in results(p,home).items():
        write(home/k,out)
        need(out==read(HERE/k),'evidence drift: '+k)
    print('V13 offline checks PASS',V13)
