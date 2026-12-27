"""P93. Replay the J30 single-seat journeys against frozen V12 and a cumulative candidate."""
import argparse, csv, hashlib, os, runpy, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4, TMP = HERE.parents[1], HERE.parents[3]/'tmp'
SOLO, WORK = P4/'solo', TMP/'p4-prep-p93'
BASE, FULL = TMP/'p4-j30', TMP/'p4-prep-p88/close'
PILOT = P4/'next/J25/Replay'
TAPE = P4/'next/J26/Replay/evidence/full/frames.rle.csv'
RT = Path('Assets/Campaign/Runtime')
P80 = 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0'
MODES = '128530d25826ee34851883fe023acdbe205520bc1b7b3054c94f935c6606a807'
V15 = 'c5a7d38abc05712589a75c44f6685234f0d04b4949c2eae0f4f78d023f726446'

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def digest(raw): return hashlib.sha256(raw).hexdigest()
def read(f): return f.read_text(encoding='utf-8-sig')
def check(f, pin):
    data = f.read_bytes()
    need(digest(data) == pin, f'input drift: {f}')
    return data

def index(file, pin):
    rows = check(file,pin).decode().splitlines()
    result = {}
    for line in rows:
        value,key = line.split('  ',1)
        need('..' not in Path(key).parts and ':' not in key and not key.startswith('/') and '\\' not in key and key not in result, key)
        result[key] = value
    return result

def once(text, before, after):
    need(text.count(before)==1, before)
    return text.replace(before, after)

def cut(text, left, right):
    a = text.index(left)
    return text[a:text.index(right,a)]

def take(stage, folder, source=None, archive=None):
    if source:
        names = {p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}
        need(names == stage.keys(), 'candidate file set')
    for k,v in stage.items():
        if source:
            need((source/k).resolve() == source/k, k)
            data = check(source/k,v)
        if not source:
            data = archive.read(v)
            need(digest(data)==v,k)
        if not folder: continue
        if not (k.startswith(RT.as_posix()+'/') and k.endswith('.cs') or k=='Assets/Data/Campaign.json' or
                k.startswith('Assets/Resources/') and k.endswith(('.png','.bytes'))): continue
        out = folder/k
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)

EXTRA = '''BountyBook CampaignRange ExpeditionForms JournalTasks RangeDrill SkillBook SoloAbilities SoloAbilityHud SoloForms OrderVisual
TacticFeedback OrderBattle OrderEvent OrderState SwordForms ExpeditionOrders LockedSlots HuntBattle HuntCampaign
HuntFrame HuntRail Elite1 Elite2 Elite3 Elite4'''.split()
LATE = '''ArchiveFence CampaignDataFolder FerryContract FerryDriver FerryHud FerryRoutes OptionalJournal JournalRoute
KeepsakeReader AdventureUpgrade SideKeepsakes SideRequest SideStore ProfileRecovery LanternTown LanternBoard
MirrorDojo TraceRecorder MirrorFrame MirrorRun MirrorClaim MirrorSession MirrorMap MirrorPair MirrorHallDesk
MirrorSounds MirrorView MirrorHistory ReviewTrack ReviewPanel WardrobeStore LanternContract'''.split()

def fixtures(home, late):
    proj = home/'Project'
    adv = proj/RT/'Adventure'
    compiled = index(BASE/'compiled.sha256','7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba')
    units = []
    for name,h in compiled.items():
        if name.startswith('Project/'):
            units.append(home/name)
        elif name not in ('Check.cs','Recorder.cs','J30Probe.cs','Decor.cs','TrialInputs.cs'):
            check(BASE/name,h)
            units.append(BASE/name)
    for name in EXTRA + (LATE if late else []):
        f, = list((proj/RT).rglob(name+'.cs'))
        units.append(f)
    def add(name,data):
        data=data.replace('"Project/Assets/', '"../Project/Assets/')
        f = home/name
        f.write_bytes(data.encode())
        units.append(f)

    add('Finale.cs',read(proj/RT/'Features/finale/FinalePose.cs').split('namespace DnfPixel.Adventure')[0])
    if late:
        # Keep each real menu registration, stop immediately at its visit factory.
        registration='namespace DnfPixel.Adventure { public sealed partial class M4Game {\n'
        for name,file in [('Mist','MistHud'),('Lantern','LanternVisit'),('Mirror','MirrorVisit')]:
            s=read(adv/(file+'.cs'))
            start='partial void Register'+name+'() => world.Ferries.Register(FerryBoard.'+name+', '
            need(s.count(start)==1,file+' not registered')
            registration+=cut(s,start,'trip =>')+'trip => UnexpectedBoarding(trip));\n'
        add('Sailings.cs',registration+'} }')
        add('MirrorFocus.cs',read(adv/'MirrorFocus.cs').split('    public sealed partial class M4Game')[0]+'}\n')
        add('Finish.cs','using DnfPixel.LanternWalk; namespace DnfPixel.Adventure { public sealed partial class M4Game {\n'+
            cut(read(adv/'LanternVisit.cs'),'        partial void FinishLantern(',');')+'); } }')
        for name in ['lanternTown/LanternView','keepsake_display/KeepsakeArt']:
            s=read(proj/RT/('Features/'+name+'.cs'))
            add(name.split('/')[1]+'.cs',s.split('    public sealed partial class M4Game')[0]+'}\n')
        host_pair=read(proj/RT/'MirrorPairEntry.cs')
        add('MirrorGate.cs',host_pair[:host_pair.index('        MirrorMap pairMap;')]+'''        bool BeginPair(bool host) => throw new Exception("Unexpected multiplayer");
        void LeavePair(ExpeditionDestination next) => throw new Exception("Unexpected party");
        void ClearPair() { if (PairDesk!=null || world?.MirrorParty==true) throw new Exception("Unexpected pair"); }
        void PumpPair(float seconds) => throw new Exception("Unexpected pair");
    }
}''')

    # The existing Summon driver extracts the J25 chapter logic, pilot and keyboard boundary.
    runpy.run_path(str(SOLO/'Summon/run.py'))['fixtures'](home)
    units += [home/'ReplayBase.cs', home/'Pilot.cs']
    host = read(home/'Check.cs')
    host = (host[:host.index('        void Qualify(')] + cut(host,'        void Key(', '        void Challenge(')
            + cut(host,'        void Record(', '        void RouteSites(') + '    }\n}\n')
    host = host[:host.index('    internal static class MenuKeys')] + host[host.index('\n}\n\nnamespace DnfPixel.Adventure'):]
    host = once(host,'partial void OpenEchoHunt() => throw new Exception("Unexpected echo");','Font font;')
    host = once(host,'game=new Campaign(config,path);','OpenSynthetic();')
    host = once(host,'string RosterId => throw new Exception("Unexpected roster transfer");','string RosterId => Directory.GetParent(path).Name;')
    add('Host.cs', host)
    rec = once(read(BASE/'Recorder.cs'),'void EchoBoardKeys(){}','')
    add('Recorder.cs',once(rec,'static class Input {','static class Input { public static bool GetMouseButton(int i)=>false;'))
    add('Menu.cs',read(proj/RT/'Input/MenuKeys.cs').split('    public sealed partial class KeyBindingOverlay')[0]+'}\n')
    add('EchoBoard.cs',read(adv/'EchoHuntHud.cs').split('        void DrawEchoHunt()')[0]+'    }\n}\n')
    pilot=read(PILOT/'Pilot.cs')
    add('Chapters.cs',pilot[:pilot.index('internal sealed partial class Replay')]+'''namespace DnfPixel.Adventure { public sealed partial class M4Game { internal sealed partial class Tour {
        const bool mage=false;
    '''+cut(pilot,'    bool linked,','        var s=B.Summon;')+'    } } } }\n')
    tour = read(SOLO/'Sword/Tour.cs')
    tour = once(tour,'r.CreateCampaign("试剑"', 'FirstSeat(r,cfg); r.CreateCampaign("试剑"')
    tour = once(tour,'!File.Exists(r.SavePath(CharacterRoster.Original))','File.Exists(r.SavePath(CharacterRoster.Original))')
    tour = once(tour, 'foreach(var choice in game.SkillChoices)', 'foreach(var choice in game.SkillChoices.Where(row=>!SwordForms.Includes(row.skill.id)))')
    tour = once(tour,'void Save(string action){','void Save(string action){ host.SoloOnly(action);')
    tour = once(tour,'        Open(); Chapters(); Grow(); Echoes(); Finale(false); Finale(true);', '''        Open(); Chapters(); Grow();
        if(Journey.Mixed) { host.SwapBook(); Open(); host.CheckBook("reopen"); }
        Echoes(); Finale(false); Finale(true); host.CheckBook("ending");''')
    tour = once(tour,'            Check(game.Echo?.Index==i,"echo entry");','''            Check(game.Echo?.Index==i,"echo entry");
            host.InEcho(i,k=>Frame(key:k));''')
    tour = once(tour,'        Save("solo-admitted");','        host.InSummit(); Save("solo-admitted");')
    tour = once(tour,'        int mask=0;', '        int mask=0; bool used=false;')
    tour = once(tour,'            Frame(c.Horizontal,c.Depth,UnityKeyboardAdapter.IsHeld(k)?None:k);','''            if (Journey.Mixed && !used && f.Step==5 && f.LocalTick>=f.OpenTick && t.Action==CombatAction.None &&
                Math.Abs(t.X-t.TargetX)<103 && Math.Abs(t.Y-t.TargetY)<=32) {
                var key=rematch?G:F;
                Frame(Math.Sign(t.TargetX-t.X),0,key);
                Check(t.FormId==(rematch?SwordForms.Arc:SwordForms.Lift),"core skill refused"); used=true;
            } else Frame(c.Horizontal,c.Depth,UnityKeyboardAdapter.IsHeld(k)?None:k);''')
    tour = once(tour,'        ++final;Row(','''        if(Journey.Mixed) Check(used && (rematch ? t.Sample.Seats[0].ArcContacts : t.Sample.Seats[0].LiftContacts)>0,"core contact");
        ++final;Row(''')
    add('Tour.cs',tour)
    summon = once(read(SOLO/'Summon/Summon.cs'),'static int Main(string[] args)','internal static int Main(string[] args)')
    summon = once(summon,'r.CreateCampaign("铃枝"','M4Game.FirstSeat(r,cfg); r.CreateCampaign("铃枝"')
    summon = once(summon,'!File.Exists(r.SavePath(CharacterRoster.Original))','File.Exists(r.SavePath(CharacterRoster.Original))')
    summon = once(summon,'void Save(string station) {','void Save(string station) { host.SoloOnly(station);')
    summon = once(summon,'        Grow(); host.Cross();','''        Grow(); if (global::Journey.Mixed) host.SwapBook(); host.Cross();''')
    summon = once(summon,'            Begin("echo");','            Begin("echo"); host.InEcho(i,k=>Frame(key:k));')
    summon = once(summon,'        Save("solo-entry");','        host.InSummit(); Save("solo-entry");')
    summon = once(summon,'            Save("restart");','            host.CheckBook("restart"); Save("restart");')
    add('Summon.cs',summon)
    resume = once(read(SOLO/'Resume/Resume.cs'),'static int Main(string[] args)','internal static int Main(string[] args)')
    resume = once(resume,'roster.CreateCampaign(Primary,','FirstSeat(roster,config); roster.CreateCampaign(Primary,')
    guide = cut(read(proj/RT/'Features/guide/GuideHud.cs'),'        string GuidePick(', '        string GuideSiteHint(')
    resume = once(resume,'        void CheckGuide(int index)','        int guideOption;\n'+guide+'        void CheckGuide(int index)')
    resume = once(resume,cut(resume,'            string old=OriginalPick', '        }\n        string Follow()'),'''            Line("guidance",phase,Count,P.world.landmarkChoice,site,game.Options[index].name,GuidePick(site));
''')
    resume = once(resume, 'original,private_patch','candidate')
    resume = once(resume,'string next=game.SkillChoices[i==0?3:i].skill.id;', 'string next=game.SkillChoices.Where(row=>!SwordForms.Includes(row.skill.id)).ElementAt(i==0?3:i).skill.id;')
    resume = once(resume,'            Verify(Count);','            Verify(Count); SoloOnly(label);')
    resume = once(resume,'            world.Close(); Key(F5);','            world.Close(); if (Journey.Mixed) SwapBook(); Key(F5);')
    resume = once(resume,'Slots=="swordsman_edge_storm/swordsman_parry/swordsman_skyfall"','Slots==string.Join("/",BuildIds(Journey.Mixed))')
    resume = once(resume,'            Crossing(); Enter(QuayMap.Summit);','            CheckBook("reopen"); Crossing(); Enter(QuayMap.Summit); InSummit();')
    add('Resume.cs',resume)
    return units + [HERE/'Journey.cs']

def invoke(home, cwd, *args):
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',TEMP=str(home),TMP=str(home),DOTNET_CLI_HOME=str(home))
    p = subprocess.run(['dotnet',*args],cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=50)
    with (cwd/'run.log').open('ab') as log: log.write(p.stdout)
    if p.returncode: print(p.stdout.decode('utf8', errors='replace'),end='',flush=True)
    p.check_returncode()

def build(home, late):
    units = fixtures(home,late)
    net=Path(shutil.which('dotnet')).resolve().parent
    csc=max((net/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs=max((net/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414,0162,0169','/langversion:9','/target:exe','/out:Journey.dll','/main:Journey','/define:FULL'+(';LATE' if late else '')]
    args.extend(f'/r:"{f}"' for f in refs.glob('*.dll'))
    args.extend(f'"{f}"' for f in units)
    (home/'build.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    shutil.copyfile(BASE/'Probe.runtimeconfig.json',home/'Journey.runtimeconfig.json')
    invoke(home, home, csc, '/noconfig','@build.rsp')

def exercise(home,route,mix=False):
    case=home/(route+('-mix' if mix else ''))
    case.mkdir()
    if route=='resume':
        (case/'input.csv').write_bytes(check(TAPE,'90cb177a05d92483c4925a60b258b5f0ec9c270803f46c83fdb5befab785ad4e'))
        phases='create trail interrupted withdraw won repair chapter1 other chapter2 chapter3 chapter4 build boss ending reload'.split()
    else: phases=['start'] if route=='sword' else ['start','restart']
    for phase in phases:
        invoke(home,case,home/'Journey.dll',route,phase,'mix' if mix else 'old')
    print('PASS',home.name,case.name,len(phases),'processes',flush=True)

def tree(folder):
    return {p.relative_to(folder).as_posix():digest(p.read_bytes()) for p in folder.rglob('*') if p.is_file()}

def migrate(out,route,mix):
    name=route+('-mix' if mix else '')
    source=out/'v12'/name
    folder='roster' if route in ('bridge','clock') else 'new-roster'
    old=tree(source/folder)
    def open_book(home,path):
        target=home/('cross-'+name)
        target.mkdir()
        shutil.copyfile(source/'original.snapshot',target/'original.snapshot')
        shutil.copytree(path,target/folder)
        invoke(home,target,home/'Journey.dll','reopen',route,'mix' if mix else 'old')
        return target
    new=open_book(out/'v15',source/folder)
    backup,=new.glob(folder+'.before-v15-*')
    expected={**old,'adventures.version':digest(b'v15')}
    need(tree(new/folder)==expected and tree(backup)==old,'upgrade or backup drift '+name)
    invoke(out/'v15',new,out/'v15/Journey.dll','reopen',route,'mix' if mix else 'old')
    need(tree(new/folder)==expected and list(new.glob(folder+'.before-v15-*'))==[backup], 'duplicate upgrade')
    rolled=open_book(out/'v12',backup)
    need(tree(rolled/folder)==tree(backup)==tree(source/folder)==old,'rollback drift '+name)
    print('PASS upgrade, repeat, restore',name,flush=True)

CASES=[(r,m) for r in ('sword','bridge','clock','resume') for m in (False,True)]

def inputs():
    deps=[SOLO/p for p in ('Sword/Tour.cs','Resume/Resume.cs','Summon/Summon.cs','Summon/run.py')]
    deps += [PILOT/'Pilot.cs',PILOT/'Replay.cs', TAPE, BASE/'Probe.runtimeconfig.json', BASE/'compiled.sha256',
             HERE.parent/'P80/modes.sha256',HERE/'Journey.cs',HERE/'run.py',HERE/'compare.py']
    for folder in ['Sword','Resume/evidence','Summon/evidence/bridge','Summon/evidence/clock']:
        deps.extend((SOLO/folder).glob('*.csv'))
    deps += [BASE/n for n in ('Check.cs','Recorder.cs')]
    return {p.relative_to(TMP.parent).as_posix():digest(p.read_bytes()) for p in deps}

def manifest(rows): return ''.join(f'{v}  {k}\n' for k,v in sorted(rows.items())).encode()

def run_cases(home,late):
    build(home,late)
    for route,mix in CASES: exercise(home,route,mix)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--project', type=Path, default=FULL/'Project')
    cli.add_argument('--pin',default=V15,help='SHA256 of the supplied candidate manifest')
    cmd=cli.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,WORK)
    out=Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))
    print(out,flush=True)
    project=cmd.project.absolute()
    need(project.resolve()==project and project.is_relative_to(TMP) and project.name=='Project',project)
    fingerprints=manifest(inputs())
    need(fingerprints==(HERE/'inputs.sha256').read_bytes(),'fixture drift')
    pack=project.parent
    base=index(pack/'P80.sha256',P80)
    old=index(pack/'V12-Modes.sha256',MODES)
    delta={k:v for k,v in old.items() if base.get(k)!=v}
    need((base|delta)==old and manifest(delta)==(HERE.parent/'P80/modes.sha256').read_bytes(),'P80 modes drift')
    current=index(pack/'candidate.sha256',cmd.pin)
    with zipfile.ZipFile(pack/'objects.zip') as archive:
        take(old,out/'v12/Project',archive=archive)
    take(current,out/'v15/Project',project)
    print('P80',len(base),P80,'modes',len(delta),MODES,'candidate',len(current),cmd.pin,flush=True)
    with ThreadPoolExecutor(2) as pool:
        jobs=[pool.submit(run_cases,out/stage,stage=='v15') for stage in ('v12','v15')]
        for job in jobs: job.result()
        jobs=[pool.submit(migrate,out,r,m) for r,m in CASES]
        for job in jobs: job.result()
    take(current,None,project)
    check(pack/'candidate.sha256',cmd.pin)
    need(manifest(inputs())==fingerprints,'changed fixtures')
    runpy.run_path(str(HERE/'compare.py'))['compare'](out,CASES)
