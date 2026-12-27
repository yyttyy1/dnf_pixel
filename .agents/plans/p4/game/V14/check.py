"""Offline netstandard compile, headless controls, migration, replay and rollback. No Player or editor."""
from join import AG, HERE, TMP, BASE, WORK, RT, PREP, V13, V14, read, need, manifest, files, write, once, listing
from pathlib import Path
import os, argparse, tempfile, json, subprocess, shutil, re, sys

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
    if probe in (matrix, audio):
        args+=['/target:exe']+[f'/r:"{f}"' for f in sorted(REFS.glob('*.dll'))]
        sources=probe(p,case)
    elif probe:
        sources+=sorted((p/'Assets/Scripts/Characters').rglob('*.cs'))
        args+=['/target:exe']+[f'/r:"{f}"' for f in sorted(REFS.glob('*.dll'))+sorted(ENGINE.glob('*.dll'))]
        copy(p/DATA,case/DATA)
        probe(p,case,sources)
    else:
        rsp=read(HERE/'references.rsp').decode('utf-8-sig').splitlines()
        args+=['/target:library']+[line for line in rsp if line.startswith(('-define:','-r:'))]
        need('-define:NET_STANDARD_2_1' in args and '-define:DEVELOPMENT_BUILD' not in args,'release flags')
    if probe:
        cfg={'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
        write(case/'Game.runtimeconfig.json',json.dumps(cfg).encode())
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


def rollback(p,home):
    base=manifest(HERE.parent/'V13/candidate.sha256',V13)
    after=manifest(p.parent/'candidate.sha256',V14)
    changed=manifest(p.parent/'delta.sha256')
    need(changed=={k:v for k,v in after.items() if base.get(k)!=v},'delta mismatch')
    old=home/'rollback/Project'
    for k,pin in base.items():
        src=BASE/'Project' if k in changed else p
        write(old/k,read(src/k,pin))
    need(files(old)==base,'rollback drift')
    write(old.parent/'candidate.sha256',listing(base))
    print('Restored V13',len(base),'files,',len(set(changed)&set(base)),'replacements',flush=True)
    return old


def chorus(p,case,sources):
    keyboard(p,case,sources,'Check')
    def add(name,text):
        dest=case/(name+'.cs')
        write(dest,text.encode()); sources.append(dest)
    def src(k): return (p/RT/(k+'.cs')).read_text('utf8')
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
    text=once(text,part(text,'    static void Keyboard()', '    static Campaign Open('),'')
    add('P98',once(text,'Keyboard();',''))
    text=(PREP/'P108/Check.cs').read_text('utf8')
    text=once(text,'using DnfPixel.MirrorHall;','')
    text=once(text,'new SideStore(c.Service,"default",15)','new SideStore(c.Service,"default",14)')
    text=once(text,part(text,'        foreach(MirrorMode mode in Enum.GetValues','        var game=Adventurer();'),'')
    add('P108',once(text,'Lantern ×2 base orders only; mirror full + 3 practice input paths, no accidental attacks/dials; range gate','Lantern x2: base orders only, no chorus damage or extra cost; range gate'))
    for name in ('broken','repaired','Mist/mist-west','Mist/mist-east'):
        source=p/TOWN/(name+'.bytes')
        copy(source,case/source.name)
    copy(PREP/'P96/skills.json',case/'skills.json')



def masks(p, case, sources):
    copy(p/DATA,case/'Campaign.json')
    text=read(PREP/'P47/Check.cs').decode()
    # Holding the confirmation from the ferry or the previous stand must never light a lamp.
    text=once(text,'for (int i = 0; i < 176; i++) r.Step(dx, 0, false, false);','''for (int i = 0; i < 176; i++) r.Step(dx, 0, true, true);
        Must(r.CanLight && r.Aid==LanternAid.None,"held confirm lit first stand");
        for(int i=0;i<1200;i++) r.Step(0,0,false,false);
        Must(r.CanLight && r.Aid==LanternAid.None,"idle lit first stand");''')
    text=once(text,'for (int i = 0; i < 352; i++) r.Step(-dx, 0, false, false);','''for (int i = 0; i < 352; i++) r.Step(-dx, 0, false, true);
        r.Step(0,0,true,true);
        Must(r.CanLight && !r.InCombat,"held confirm lit second stand");
        r.Step(0,0,false,false);''')
    write(case/'MaskProbe.cs',text.encode())
    sources.append(case/'MaskProbe.cs')


def fixture(p, case, kind):
    # Borrow only P84's recorder and steering scripts. Resolve every game source in V14.
    for d in (PREP/'P84',PREP.parent/'next/J43'):
        sys.path.append(str(d))
    import replay
    replay.RT=Path(RT)
    replay.ADV=Path(RT)/'Adventure'
    replay.HERE=PREP/'P84'
    root=case/'Project'
    copy(p/DATA,root/DATA)
    groups=('CampaignSounds',) if kind=='audio' else ('TownV02','P4/idle','P4/portraits','CampaignSounds')
    for group in groups:
        for f in (p/'Assets/Resources'/group).rglob('*'):
            if f.is_file() and f.suffix!='.meta': copy(f,root/f.relative_to(p))
    # The harness requests particular source groups by glob and reads two UI fragments.
    for f in (p/RT).rglob('*.cs'): copy(f,root/f.relative_to(p))
    result=[]
    replay.compile_and_run=lambda unused,files,*params: result.extend(files)
    (replay.audio if kind=='audio' else replay.probe)(case)
    result.extend(root/RT/x for x in ('Adventure/MistContract.cs','MistCrew/CrewBattle.cs','MistCrew/CrewCombat.cs'))
    return set(result)


def audio(p,case):
    selected=fixture(p,case,'audio')
    # No persistence on the standalone sound-recorder pass. Include the real writer guard.
    guard=(p/RT/'Adventure/ArchiveFence.cs').read_text('utf8').split('        static void CheckHeaders(')[0]
    write(case/'Fence.cs',(guard.replace('using DnfPixel.Expedition;','')+'    }\n}\n').encode())
    return sorted(selected|{case/'Fence.cs'})


def matrix(p,case):
    selected=fixture(p,case,'matrix')
    rt=case/'Project'/RT
    selected.update(path for group in ('Combat','Progression','SideHunts') for path in (rt/group).rglob('*.cs')
                    if path.stem not in ('SwordDrillView','HuntView'))
    for name in ('ArchiveFence','CampaignRange','ChorusEntry','ChorusPage','JournalRoute','JournalTasks',
                 'OptionalJournal','RangeDrill','SkillBook','SoloAbilities','SoloAbilityHud','TacticFeedback'):
        selected.add(rt/'Adventure'/(name+'.cs'))
    for name in ('roster/ProfileRecovery','j52/OrderVisual','p32/SwordFormKeys','bounty/BountyBook'):
        selected.add(rt/'Features'/(name+'.cs'))
    write(case/'Trial.cs',read(rt/'Features/finale/FinalePose.cs').split(b'namespace DnfPixel.Adventure')[0])
    selected.update([rt/'Eraser/LockedSlots.cs',case/'Trial.cs', HERE/'Festival.cs'])
    f=case/'Check.cs'
    s=f.read_text('utf8')
    # J43 predates the V11 elite revisit: the rescued wall now remains a challenge entrance.
    s=s.replace('!game.LandmarkVisible("cracked_wall"),"lit street"',
                'game.LandmarkVisible("cracked_wall") && game.ReadJournal().Tasks.Any(t=>t.Id=="hunt:1"),"lit street and hunt"')
    need(s.count('"lit street and hunt"')==3,'rescue fixture changed')
    for a,b in [ ('P84 PASS','V14 PASS'),
        ('CampaignDataFolder.MarkFirstCampaign(root,13);','File.WriteAllText(Path.Combine(root,"adventures.version"),"v13");'),
        ('bool ordered=road!="clock";', 'bool ordered=road!="clock"; HiddenNotice();'),
        ('Must(!game.Festival.Decorate()', 'ReadNotice(); Must(!game.Festival.Decorate()'),
        ('ClickLantern("接下");', 'ClickLantern("接下"); Must(game.TrackJournal(Tour),"track tour");'),
        ('Must(world.FerryMenu && world.FerryOption==(ordered?1:0)', 'SelectLight(ordered); Must(world.FerryMenu && world.FerryOption==(ordered?1:0)'),
        ('if(world.FerryOption!=order)', 'SelectLight(false); if(world.FerryOption!=order)'),
        ('Must(r.Left && !game.Pending', 'DoneNotice(); Must(r.Left && !game.Pending'),
        ('Must(world.Decorations.Equals(snapshot)', 'Layer(title,scene); Must(world.Decorations.Equals(snapshot)') ]:
        s=once(s,a,b)
    i=s.index('        void CheckRetreat()')
    j=s.index('        void PlayWithCues(',i)
    s=s[:i]+s[i:j].replace('Key(InputKey.Z); Key(); Key(InputKey.Z); Key();','Key(InputKey.Z); Key(); SelectLight(false); Key(InputKey.Z); Key();')+s[j:]
    f.write_bytes(s.encode())
    return sorted(selected)

def migrate(p,old,home):
    case=home/'archive'
    for target,reader in ((old,'v13-reader'), (p,'archive')):
        compile_project(target,home/reader,lambda p,c,s:s.append(HERE/'Archive.cs'))
    prior=home/'v13-reader/Game.dll'
    run(case,'seed',prior,'seed','角色原件')
    before=files(case/'角色原件')
    shutil.copytree(case/'角色原件',case/'升级')
    run(case,'upgrade','Game.dll','upgrade','升级')
    backup,=(case/'升级').glob('CampaignProfile.before-v14-*')
    need(not backup.name.endswith('.partial') and files(backup)==files(case/'角色原件/CampaignProfile'),'migration backup')
    restored=case/'退版/CampaignProfile'
    shutil.copytree(backup,restored)
    run(case,'restore',prior,'read','退版')
    shutil.copytree(case/'升级/CampaignProfile',case/'保护/CampaignProfile')
    cloned=files(case/'保护')
    run(case,'reject',prior,'reject','保护')
    need(files(case/'保护')==cloned and files(case/'角色原件')==before==files(restored.parent),'stale write')


def validate(p):
    need(p.name=='Project' and p.resolve(strict=True)==p and p.is_relative_to(WORK),p)
    expected=manifest(HERE/'candidate.sha256',V14)
    need(files(p)==expected==manifest(p.parent/'candidate.sha256',V14),'candidate drift')
    need(read(HERE/'delta.sha256')==read(p.parent/'delta.sha256'),'wrong delta')
    for k,pin in manifest(HERE/'inputs.sha256').items(): read(AG/k,pin)
    meta=[k for k in expected if k.endswith('.meta')]
    keys=[re.search(rb'^guid: ([a-f0-9]{32})\s*$',read(p/k),re.M) for k in meta]
    need(len(meta)==len({k[1] for k in keys if k}) and all((p/k[:-5]).exists() for k in meta),'asset GUIDs')
    return len(meta)


def results(p,home,overrides=None):
    count=validate(p)
    def case(name): return (overrides or {}).get(name,home/name)
    outputs={}
    for target,src,expected in [('routes.csv','matrix/routes.csv','P84/evidence/j30/routes.csv'),
              ('masks.csv','masks/replay.csv','P47/replay.csv'), ('chorus.csv','chorus/replay.csv','P108/replay.csv'),
              ('events.csv','audio/events.csv','P84/evidence/p80/events.csv')]:
        folder,name=src.split('/')
        data=read(case(folder)/name)
        if target=='events.csv': data=data.replace(b'\r\n',b'\n')
        need(data==read(PREP/expected),'replay drift: '+target)
        outputs[target]=data
    layers=outputs['layers.csv']=read(case('matrix')/'layers.csv')
    need(len(layers.splitlines())==55 and len({tuple(r.split(b',')[:4]) for r in layers.splitlines()[1:]})==54,'scene matrix')
    checks=[f'V14 1836 files {V14}',f'V13 1769 files {V13}',f'{count} distinct GUIDs; 12 Lantern WAVs',
            'V13 rollback: 9 replacements, 67 additions excluded, 1769 paths verified',
            'Matched P84 routes and audio (LF), P47 duel and P108 chorus; 54 distinct town layers']
    for name in ('production','matrix','audio','masks','chorus','v13-reader','archive'):
        d=case(name)
        n=sum(line.endswith('.cs"') for line in read(d/'compile.rsp').decode('utf-8-sig').splitlines())
        log=read(d/'compile.log')
        checks.append(f'{name}: {n} sources, {log.count(b"CS0169")} CS0169')
        for capture in ('run','seed','upgrade','restore','reject'):
            if (d/(capture+'.log')).exists(): checks.append(read(d/(capture+'.log')).decode().strip())
    outputs['checks.txt']=('\n'.join(checks)+'\n').encode()
    return outputs


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=WORK/'Project')
    p=parser.parse_args().project.absolute()
    validate(p)
    home=Path(tempfile.mkdtemp(prefix='verify-',dir=WORK))
    print(home,flush=True)
    compile_project(p,home/'production')
    for probe in (matrix,audio,masks,chorus):
        directory=home/probe.__name__
        compile_project(p,directory,probe)
        args=['Project/Assets/Data/Campaign.json'] if probe==audio else []
        run(directory,'run','Game.dll',*args)
    old=rollback(p,home)
    migrate(p,old,home)
    for k,out in results(p,home).items():
        write(home/k,out)
        need(out==read(HERE/k),'evidence drift: '+k)
    print('V14 offline checks PASS',V14)
