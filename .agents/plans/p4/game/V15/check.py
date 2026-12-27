"""Offline netstandard compile, headless controls, migration, replay and rollback. No Player or editor."""
from join import AG, HERE, BASE, WORK, RT, PREP, V14, V15, read, need, manifest, files, write, once, listing
from fix import FIX, PIN
from pathlib import Path
import os, argparse, tempfile, json, subprocess, shutil, re, sys, importlib, zipfile, csv

SDK=Path(os.environ['ProgramFiles'])/'dotnet'
CSC=max((SDK/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
REFS=max((SDK/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
ENGINE=Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
TOWN=Path('Assets/Resources/TownV02')
DATA=Path('Assets/Data/Campaign.json')


def copy(src,dst): write(dst,read(src))


def run(case,name,*args):
    env=dict(os.environ,TEMP=str(case),TMP=str(case),APPDATA=str(case),LOCALAPPDATA=str(case),DOTNET_CLI_HOME=str(case),DOTNET_NOLOGO='1')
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
    else:
        rsp=read(HERE.parent/'V14/references.rsp').decode('utf-8-sig').splitlines()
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
    base=manifest(HERE.parent/'V14/candidate.sha256',V14)
    after=manifest(p.parent/'candidate.sha256',PIN)
    changed=manifest(p.parent/'delta.sha256')
    need(changed=={k:v for k,v in after.items() if base.get(k)!=v},'delta mismatch')
    old=home/'rollback/Project'
    for k,pin in base.items():
        src=BASE/'Project' if k in changed else p
        write(old/k,read(src/k,pin))
    need(files(old)==base,'rollback drift')
    write(old.parent/'candidate.sha256',listing(base))
    print('Restored V14',len(base),'files,',len(set(changed)&set(base)),'replacements',flush=True)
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
    visit = src('Adventure/MirrorVisit')
    method = part(visit,'interact|=keys.IsPressed(Interact);','                    var f=run.Step(input);')
    add('MirrorEdges','''using DnfPixel.Combat; using DnfPixel.Input; using DnfPixel.MirrorHall;
using static DnfPixel.Input.InputActionId;
static partial class Check {
    static MirrorInput MirrorRead(InputRouter keys, MirrorRun run) {
        var clock = new CombatFrameClock(); float ms = CombatFrameClock.TickMs;
        bool interact = false, attack = false;
        '''+method+'''if (i==0) return input; } throw new System.Exception("no tick");
    }
}''')
    text=(PREP/'P98/Check.cs').read_text('utf8')
    for old,new in [('static class Check','static partial class Check'),('章节 · 离轨','变招 · 离轨'),
                    ('章节 · 留隙','变招 · 留隙'),('仅单人章节','本场合奏与变招停用'),
                    ('Book(keys); HartRoom(keys); Variants(keys);','Book(keys); HartRoom(keys); Variants(keys); Extra(keys);')]:
        text=once(text,old,new)
    text=once(text,part(text,'    static void Keyboard()', '    static Campaign Open('),'')
    add('P98',once(text,'Keyboard();',''))
    text=(PREP/'P108/Check.cs').read_text('utf8')
    add('P108',text)
    for name in ('broken','repaired','Mist/mist-west','Mist/mist-east'):
        source=p/TOWN/(name+'.bytes')
        copy(source,case/source.name)
    copy(PREP/'P96/skills.json',case/'skills.json')



def migrate(p,old,home):
    case=home/'archive'
    for target,reader in ((old,'v14-reader'), (p,'archive')):
        compile_project(target,home/reader,lambda p,c,s:s.append(HERE/'Archive.cs'))
    prior=home/'v14-reader/Game.dll'
    run(case,'seed',prior,'seed','角色原件')
    before=files(case/'角色原件')
    shutil.copytree(case/'角色原件',case/'升级')
    run(case,'upgrade','Game.dll','upgrade','升级')
    backup,=(case/'升级').glob('CampaignProfile.before-v15-*')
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
    expected=manifest(FIX/'candidate.sha256',PIN)
    need(files(p)==expected==manifest(p.parent/'candidate.sha256',PIN),'candidate drift')
    need(read(FIX/'delta.sha256')==read(p.parent/'delta.sha256'),'wrong delta')
    meta=[k for k in expected if k.endswith('.meta')]
    keys=[re.search(rb'^guid: ([a-f0-9]{32})\s*$',read(p/k),re.M) for k in meta]
    need(len(meta)==len({k[1] for k in keys if k}) and all((p/k[:-5]).exists() for k in meta),'asset GUIDs')
    return len(meta)


def trace(p,case,sources):
    sources.extend(PREP/k for k in ('P14/Validation/ExpeditionLoop.cs','P15/Verify/ExpeditionFixture.cs',
                                   'P16/Checks/RaidProfiles.cs','P87/Check.cs'))
    copy(p/TOWN/'Quay/bell_quay_walkmask.bytes',case/TOWN/'Quay/bell_quay_walkmask.bytes')
    def emit(name, data):
        write(case/name,data)
        sources.append(case/name)
    baseline=(PREP/'P50/Check.cs').read_text('utf8')
    emit('Check50.cs',(baseline.replace('static void Main()', 'internal static void Verify50()').encode()))
    harness=(PREP/'P49/Checks/MirrorCheck.cs').read_text('utf8')
    def edit(old,new):
        nonlocal harness
        harness=once(harness,old,new)
    edit('sealed class MirrorCheck :','sealed partial class MirrorCheck :')
    edit('static void Main(string[] args)','internal static void Verify49(string[] args)')
    edit('ticks++;','ticks++;\n        Observe();')
    edit('Record(win?"won":"lost");','ReviewBattle(win);\n        Record(win?"won":"lost");')
    edit('H.ContinueAlone(1.0/120,input);','H.ContinueAlone(1.0/120,input);\n            Observe();')
    edit('Check(F.Won && H.Claim()', 'ReviewSoloSurvivor();\n        Check(F.Won && H.Claim()')
    emit('Check49.cs',(harness.encode()))


def play(p,case,probe):
    compile_project(p,case,probe)
    args=['smoke','drop'] if probe==raid else []
    run(case,'run','Game.dll',*args)


def raid(p,case,sources):
    sources.extend(PREP/name for name in ('P13/Checks/RaidPilot.cs','P14/Validation/ExpeditionLoop.cs',
                   'P15/Verify/ExpeditionFixture.cs','P16/Checks/RaidProfiles.cs'))
    # J28 moved guest build reservation before Open/Retry (the old P19 API was removed).
    test=(PREP/'P19/Checks/Driver.cs').read_text('utf8')
    test=once(test,'RaidBuildLock guestGuard;', 'GuestBuildGate guestGuard;')
    test=once(test,'guest.Send(G,command)',
              '(command==Open || command==Retry ? guestGuard.Send(guest,command,services[1]) : guest.Send(G,command))')
    test=once(test,'G.SnapshotReceived = _ => {','''using var held = guestGuard = new GuestBuildGate(G,Rules,new ProgressionCatalog(config),loadouts[1]);
        G.SnapshotReceived = _ => {''')
    test=once(test,part(test,'            if (guest.Quay.Phase == QuayPhase.Battle)','            Observe(1);'),
              '            Check(guestGuard.Sync(guest,services[1]),"guest lock");\n')
    write(case/'Driver.cs',test.encode()); sources.append(case/'Driver.cs')


def p88(name):
    paths=('build','join',name)
    saved={k:sys.modules.pop(k,None) for k in paths}
    sys.path.insert(0,str(PREP/'P88'))
    try: return importlib.import_module(name)
    finally:
        sys.path.pop(0)
        for k,obj in saved.items():
            sys.modules.pop(k,None)
            if obj is not None: sys.modules[k]=obj


def solo(p,case):
    lib=p88('linked')
    lib.copy_inputs(p,case,manifest(p.parent/'candidate.sha256',PIN),True)
    lib.driver('P85').playback(case)
    assertions=read(case/'play.tsv').decode('utf-8-sig').splitlines()[1:]
    need(len(assertions)==252 and all('\tPASS\t' in line for line in assertions),'incomplete solo playthrough')


def maps(p,case):
    case.mkdir(parents=True)
    check=p88('verify')
    check.resources(p,manifest(p.parent/'candidate.sha256',PIN))
    check.replay(p,case)


def journal(p,case):
    p88('linked').driver('P90').linked(case/'Project',p,PIN)
    need(read(case/'results.txt')==read(PREP/'P90/results.txt'),'journal regression')


def fixtures(p,case,sources):
    fixture=PREP/'P89/fixtures.zip'
    read(fixture,'a1be996b296b7f3e8f842b5f64e984de6d797d6edb5fdc3fc187cf91ca88d9d7')
    with zipfile.ZipFile(fixture) as archive:
        for key in archive.namelist():
            target=case/key
            need(target.resolve()==target and target.is_relative_to(case) and target.relative_to(case).parts[1]=='CampaignProfile',key)
            write(target,archive.read(key))
    check=(PREP/'P88/Archive.cs').read_text('utf8')
    test=part(check,'        Need(here.Name==','        Need(!MirrorPair.Available()')
    write(case/'Fixtures.cs',once(check,test,'        Need(here.Name=="fixtures" && here.Parent.Parent.Name=="p4-game-v15", "fixture root");\n').encode())
    sources.append(case/'Fixtures.cs')


def lobby(p,case,sources):
    # Preserve the normal runtime for gameplay. Record UI separately so only the
    # second host can explicitly opt into the loopback-only mirror fixture.
    sources.extend([HERE/'PairHost.cs',PREP/'P16/Checks/RaidProfiles.cs',PREP/'P15/Verify/ExpeditionFixture.cs'])
    copy(ENGINE/'UnityEngine.CoreModule.dll',case/'UnityEngine.CoreModule.dll')
    def emit(name,text):
        out=case/(name+'.cs')
        write(out,text.encode()); sources.append(out)
    def replace_source(name,text):
        src=p/RT/(name+'.cs')
        sources.remove(src); emit(src.stem,text)
    def src(name): return (p/RT/(name+'.cs')).read_text('utf8')
    for group in (TOWN,Path('Assets/Resources/P4/mirror')):
        for path in (p/group).rglob('*'):
            if path.suffix in ('.bytes','.png'): copy(path,case/path.relative_to(p))
    adapter=src('Input/UnityKeyboardAdapter')
    adapter=once(adapter,'public static bool IsDown(InputKey key)', '''internal static InputKey Down;
        internal static int X,Y;
        public static bool IsDown(InputKey key)''')
    adapter=once(adapter,'UnityEngine.Input.GetKeyDown(ToKeyCode(key))','key==Down')
    adapter=once(adapter,'UnityEngine.Input.GetKey(ToKeyCode(key))','''(key==InputKey.LeftArrow ? X<0 : key==InputKey.RightArrow ? X>0 :
                key==InputKey.UpArrow ? Y<0 : key==InputKey.DownArrow && Y>0)''')
    replace_source('Input/UnityKeyboardAdapter',adapter)
    replace_source('Input/MenuKeys',once(src('Input/MenuKeys'),'if (UnityEngine.Input.GetMouseButton(0)) return true;',''))
    # Use the actual J44 staging, preloads and masks. Only textures are unavailable.
    town=src('Adventure/TownCanvas')
    town=once(town,part(town,'        internal static byte[] Bytes(', '        internal TownCanvas()'),'''
        internal static byte[] Bytes(string path)=>System.IO.File.ReadAllBytes("Assets/Resources/TownV02/"+path+".bytes");
        static Texture2D Load(string path,int w,int h)
        {
            var b=Bytes(path);
            if (System.Buffers.Binary.BinaryPrimitives.ReadInt32BigEndian(b.AsSpan(16))!=w ||
                System.Buffers.Binary.BinaryPrimitives.ReadInt32BigEndian(b.AsSpan(20))!=h) throw new Exception(path);
            return null;
        }
''')
    replace_source('Adventure/TownCanvas',town)
    quay=src('Adventure/QuayCanvas')
    quay=once(quay,'JsonUtility.FromJson<QuayMap>(Encoding.UTF8.GetString(Bytes("Quay/bell_quay_objects")))',
             'System.Text.Json.JsonSerializer.Deserialize<QuayMap>(Bytes("Quay/bell_quay_objects"),new System.Text.Json.JsonSerializerOptions{IncludeFields=true})')
    quay=once(quay,'foreach (var image in images) if (image) UnityEngine.Object.Destroy(image);','Array.Clear(images,0,images.Length);')
    replace_source('Adventure/QuayCanvas',quay)
    rec=(PREP/'P85/Verify/Capture.cs').read_text('utf8')
    for typ in ('Campaign','WorldDriver','InputRouter','CampaignControls'):
        rec=once(rec,'readonly '+typ+' ',typ+' ')
    emit('Capture',once(rec,'internal static Color color;', 'internal static Color color; internal static string TextField(Rect rect,string value,int max)=>value;'))
    for name in ('FerryHud','MirrorStore','MirrorVisit','MirrorFocus','HallReviewHud'):
        text=src('Adventure/'+name).replace('internal interface IMirrorFence { void ClearEdges(); }','')
        emit('Recorded'+name,text.replace('M4Game','ViewGame').replace('UnityEngine','Stage').replace('TownCanvas','ViewCanvas').replace('WornBook','PoseLog'))
    entry=src('MirrorPairEntry')
    entry=entry[:entry.index('    internal sealed partial class WorldDriver')]+entry[entry.index('    public sealed partial class M4Game'):]
    entry=once(entry,'static bool PairEnabled => MirrorPair.Available();','static bool PairEnabled => MirrorPair.Available(true);')
    emit('RecordedPair',once(entry,'new MirrorMap(side,world,canvas)','new MirrorMap(side,world,pier)').replace('M4Game','ViewGame').replace('UnityEngine','Stage'))
    world=src('Adventure/QuayWorld')
    world=world[:world.index('    internal sealed partial class QuayWalk')]+world[world.index('    public sealed partial class M4Game'):]
    emit('RecordedWorld',once(world,'world.BindParty(canvas,','world.BindParty(pier,').replace('M4Game','ViewGame'))
    room=src('Adventure/QuayRoom')
    room=room[:room.index('namespace DnfPixel.Expedition')]+room[room.index('namespace DnfPixel.Adventure'):]
    emit('RecordedRoom',room.replace('M4Game','ViewGame').replace('UnityEngine','Stage'))
    panel=src('Adventure/QuayPanel')
    emit('RecordedLobby',panel[:panel.index('        void ExpeditionPanel(')].replace('M4Game','ViewGame')+'\n    }}')
    probe=(PREP/'P86/Checks/PairProbe.cs').read_text('utf8')
    probe=once(probe,part(probe,'        Font font;','        WardrobeLook WornLook'),'')
    probe=once(probe,part(probe,'        internal sealed class MirrorPairPanel','        internal sealed class PairProbe'),'')
    probe=once(probe,part(probe,'                        m.Frame(InputKey.F3);','                        m.lobbyNick='),'''
                        m.SetAtlas(AtlasPage.Lobby);
                        m.ExpeditionLobby();
                        if (!m.labels.Any(t=>t.Contains("创建演武")) || !m.labels.Any(t=>t.Contains("加入演武"))) throw new Exception("mirror menu");
''')
    probe=once(probe,'m.CloseLobby(); m.canvas.Dispose();','m.SetAtlas(AtlasPage.Closed);')
    probe=once(probe,'m.captions.Clear();','m.labels.Clear(); GUI.Draws.Clear();')
    probe=once(probe,'                Tick(H); Tick(H,InputKey.Z);','''                bool opened=H.labels.Any(t=>t.Contains("上拍"));
                Console.WriteLine($"Detached final X: {team} host={host} tick={F.Tick} ended={F.Ended} won={F.Won} review={opened} badge={H.game.Sides.State.MirrorBadge}");
                Tick(H); Tick(H,InputKey.Z);
                Console.WriteLine($"Detached next Z: {team} host={host} review={H.labels.Any(t=>t.Contains("上拍"))} badge={H.game.Sides.State.MirrorBadge}");
                Check(!opened,"final X also opened review");''')
    probe=once(probe,'                Play();\n                Both(InputKey.Z);','''                Play();
                var tickets=p.Select(m=>m.PairDesk.Pair.View.Ticket).ToArray();
                Both(InputKey.X); Both(InputKey.C); Both(InputKey.RightArrow); Both(InputKey.Z);
                Check(p.All(m=>m.labels.Any(t=>t.Contains("上拍")) && !m.game.Sides.State.MirrorBadge) &&
                    tickets.SequenceEqual(p.Select(m=>m.PairDesk.Pair.View.Ticket)),"read only playback");
                Both(InputKey.Escape); Both(); Both(InputKey.Z);''')
    emit('PairProbe',probe.replace('M4Game','ViewGame').replace('UnityEngine','Stage'))


def results(p,home,raid_case='raid'):
    count=validate(p)
    out={}
    for key,path in [('pairs.csv','trace/pairs.csv'),('review.csv','trace/review.csv'),
                     ('events.csv','trace/events.csv'),('origins.csv','trace/origins.csv'),
                     ('results.csv','trace/results.csv'),('solo.tsv','solo/play.tsv'),
                     ('chorus.csv','chorus/replay.csv'),('raid.csv',raid_case+'/matrix.csv'),
                     ('journal.txt','journal/results.txt'),('lobby.txt','lobby/run.log')]:
        out[key]=read(home/path).replace(b'\r',b'')
    for name in ('origins.csv','events.csv','results.csv'):
        need(out[name]==read(PREP/'P50'/name),name)
    need(out['chorus.csv']==read(PREP/'P108/replay.csv'),'chorus drift')
    need(out['journal.txt']==read(PREP/'P90/results.txt'),'journal drift')
    invariant=p88('linked').driver('P87').invariants
    need(invariant(home/'trace/review.csv')==invariant(PREP/'P87/review.csv'),'review drift')
    pairs=list(csv.DictReader(out['pairs.csv'].decode().splitlines()))
    expected={f'{team}-{host}-{mode}' for team in ('SS','SM','MM') for host in (0,1)
              for mode in ('normal','rtt120','jitter','drop','returns')}
    need(len(pairs)==30 and {x['case'] for x in pairs}==expected,'missing cases')
    for x in pairs:
        wins=3 if x['case'].endswith('returns') else 1
        need(x['result']=='PASS' and int(x['wins'])==wins and int(x['losses'])==1 and
             int(x['breaks'])==int(x['turns'])==wins*2 and int(x['drops'])==(3 if x['case'].endswith('drop') else 0),x)
    need(out['lobby.txt'].count(b'PASS ')==11 and out['lobby.txt'].count(b'won=True review=False badge=False')==2
         and out['lobby.txt'].count(b'review=False badge=True')==2,'lobby or final X')
    need(out['solo.tsv'].count(b'\tPASS\t')==252,'solo')
    need(b'PASS SM-0-drop battles=2 returns=1 drops=3' in read(home/raid_case/'run.log'),'raid')
    need(manifest(home/'rollback/candidate.sha256',V14)==files(home/'rollback/Project'),'rollback')
    notes=[f'V15 Fix 1915 files {PIN}',f'V14 1836 files {V14}',f'{count} unique GUIDs; 15 mirror WAVs',
           'V14 rollback: 22 replacements and 79 additions excluded; 1836 original file digests verified.',
           'Loopback: same machine, real TCP, no physical two-device test. Release gate closed.',
           'P50 origins, events, results; P87 track invariants; P90 journal; P108 chorus: all matched.']
    for name in ('production','trace','lobby',raid_case,'chorus','fixtures','v14-reader','archive'):
        d=home/name
        n=sum(line.endswith('.cs"') for line in read(d/'compile.rsp').decode('utf-8-sig').splitlines())
        log=read(d/'compile.log')
        need(b'error CS' not in log and (d/'Game.dll').is_file(),d)
        notes.append(f'{"raid" if name==raid_case else name}: {n} sources, {log.count(b"CS0169")} CS0169')
    for path in ['solo/play.log','maps/replay.log','lobby/run.log','trace/run.log',raid_case+'/run.log',
                 'chorus/run.log','fixtures/run.log','archive/seed.log','archive/upgrade.log',
                 'archive/restore.log','archive/reject.log']:
        notes.append(read(home/path).decode('utf8').replace('\r','').strip())
    out['checks.txt']=('\n'.join(notes)+'\n').encode()
    return out


def counterexample(p,home):
    need(p.resolve(strict=True)==p and p.name=='Project' and p.is_relative_to(WORK),p)
    need(files(p)==manifest(HERE/'candidate.sha256',V15),'expected original V15')
    case=home/'counterexample'
    compile_project(p,case,lobby)
    try: run(case,'run','Game.dll')
    except subprocess.CalledProcessError:
        raw=read(case/'run.log')
        need(b'won=True review=True badge=False' in raw and b'final X also opened review' in raw,
             'unexpected failure')
        print('Reproduced original final X issue on pre-fix V15')
        return
    raise ValueError('missing reproducer')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path)
    parser.add_argument('--counterexample',action='store_true')
    args=parser.parse_args()
    for key,pin in manifest(HERE/'inputs.sha256').items(): read(AG/key,pin)
    home=Path(tempfile.mkdtemp(prefix='verify-',dir=WORK))
    print(home,flush=True)
    if args.counterexample:
        counterexample((args.project or WORK/'Project').absolute(),home)
    else:
        project=(args.project or WORK/'Fix/Project').absolute()
        validate(project)
        compile_project(project,home/'production')
        solo(project,home/'solo')
        maps(project,home/'maps')
        for probe in (lobby,trace,raid,chorus,fixtures): play(project,home/probe.__name__,probe)
        journal(project,home/'journal')
        migrate(project,rollback(project,home),home)
        for key,data in results(project,home).items(): write(home/key,data)
        print('V15 Fix offline checks PASS',PIN)
