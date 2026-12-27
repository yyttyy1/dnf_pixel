"""Reuse J30's exact offline fixture, P45's town cases and P46's real duel inputs."""
import os
from pathlib import Path
import re
import subprocess
from join import HERE, PREP, TMP, RT, ADV
from merge import require, index, sha, text, put, manifest, replace, run

J30 = TMP/'p4-j30'


def pilot():
    p = text(PREP/'P46/Checks/LinkedProbe.cs')
    p = p[p.index('    static LanternRoute R'):p.index('        int writes=0;')]
    p = p[:p.index('    static void Start(')] + p[p.index('    static void Guide()'):]
    p = replace(p,'static void Guide()', '''internal static void Play(LanternRun instance, LanternEnding result, Action poll)
    { run = instance; onFrame = poll; Guide(); Battle(result); }
    static Action onFrame;
    static void Guide()''')
    p = replace(p,'run.Frame(CombatFrameClock.TickMs,x,y,a=>a==key,false);',
                '{ run.Frame(CombatFrameClock.TickMs,x,y,a=>a==key,false); onFrame(); }')
    p = 'static class Pilot { static LanternRun run;\n'+p+'    }\n}\n'
    return re.sub(r'(?<!\.)\b(None|Interact|BasicAttack)\b',r'InputActionId.\1',p)


def recorder(case):
    # Both texture reads and effect requests look up the installed asset, not the package.
    rec = text(case/'Recorder.cs')
    rec = replace(rec,'bool Button(int x,int y,int w,string s,bool on=false){captions.Add(s); return false;}',
                  'string click; bool Button(int x,int y,int w,string s,bool on=false){captions.Add(s); return click!=null && s.Contains(click);}')
    stub = text(PREP/'P68/Checks/Output.cs')
    classes = (stub[stub.index('    internal class GameObject'):stub.index('    internal static class Time')]
               +stub[stub.index('    internal static class AudioSettings'):stub.index('    internal static class Resources')]
               +stub[stub.index('    internal sealed class AudioClip'):stub.index('\n}\n\nnamespace DnfPixel.Adventure')])
    rec = replace(rec,'static class Time {',classes+'\n    static class Time { internal static double realtimeSinceStartupAsDouble;')
    rec = replace(rec,'string file="Project/Assets/Resources/"+name', '''if(typeof(T)==typeof(AudioClip))
            {
                if(!File.Exists("Project/Assets/Resources/"+name+".wav")) return null;
                return new AudioClip { key=Path.GetFileName(name) } as T;
            }
            string file="Project/Assets/Resources/"+name''')
    put(case/'Recorder.cs',rec)


def suite(case):
    h = text(case/'Check.cs')
    h = replace(h,'void SyncPanel() => throw new Exception("Unexpected panel");','void SyncPanel() => tab=world.Panel;')
    h = replace(h,'string RosterId => throw new Exception("Unexpected roster transfer");','string RosterId => seat;')
    h = replace(h,'run.GateTests(); run.Battles(); run.More(); run.DualDoors(); DecorProbe.Verify();',
                'run.CheckLantern(); run.DoneFestival();')
    h = replace(h,'J43 PASS','P84 PASS')
    late = text(PREP.parent/'next/J43/Cases.cs.in')
    late = late[late.index('        void LateRumors()'):late.index('        void More()')]
    late = late.replace('void LateRumors()', 'void LateFestival()').replace('Host();','LanternHost();')
    early = late.replace('void LateFestival()', 'void EarlyFestival()').replace('P.echo.Wins==4 && game.Ended','P.echo.Wins==0 && game.Ended && !game.Festival.Unlocked')
    late = replace(late,'P.echo.Wins==4 && game.Ended','P.echo.Wins==0 && game.Ended && world.GuardInFestivalDress && world.StreetLamps==LanternScene.CopperLeaf')
    cases = text(PREP/'P45/Cases.cs.in')
    cases = replace(cases,'path=Path.Combine(Directory.CreateDirectory(job+road).FullName,"save.json");\n                new Campaign(config,path,job);',
                    'StartSeat(job,road);')
    cases = replace(cases,'game.Sides = new SideStore(game.Service,"default",14);',
                    'game.Sides = new SideStore(game.Service,seat,14); canvas.ReadKeepsakes = CurrentKeepsakes;')
    cases = replace(cases,'var before=File.ReadAllBytes(path); var original=world.Decorations;',
                    'PrepareVersion(road); var before=File.ReadAllBytes(path); var original=world.Decorations;')
    cases = replace(cases,'Pilot.Play(sim,(LanternEnding)(ending+1));','PlayWithCues(visit,sim,(LanternEnding)(ending+1));')
    cases = replace(cases,'var story=WithoutSide();','var story=WithoutSide(); CheckRetreat();')
    cases = replace(cases,'"write lock");}', '"write lock"); RestartLocked();}')
    cases = replace(cases,'Wardrobe();','Wardrobe(); CheckLamp(); CheckBackup();')
    cases = replace(cases,'GUI.draws.Clear(); canvas.Overview(world);','CheckLamp(); GUI.draws.Clear(); canvas.Overview(world);')
    cases = replace(cases,'var disk=File.ReadAllBytes(path);','SyncAudio(); Must(AudioSource.Active.Count==0,"voices stopped"); var disk=File.ReadAllBytes(path);')
    h = replace(h, '        public static void Main()',pilot()+late+early+cases+text(HERE/'Combined.cs.in')+'\n        public static void Main()')
    put(case/'Check.cs','using DnfPixel.SideAdventures;\nusing DnfPixel.LanternWalk;\n'+h)


def probe(case):
    files = []
    locked = J30/'compiled.sha256'
    require(sha(locked)=='7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba', 'J30 fixture drift')
    for name,pin in index(locked.read_bytes()).items():
        if name in ('Observer.cs','J30Probe.cs','Landmarks.cs') or name.startswith('prep/'):
            continue
        dst = case/name
        if not name.startswith('Project/'):
            require(sha(J30/name)==pin,name)
            dst.write_bytes((J30/name).read_bytes())
        files.append(dst)
    recorder(case)
    suite(case)
    adv = case/'Project'/ADV
    features = case/'Project'/RT/'Features'
    files.extend(f for f in sorted(adv.glob('*.cs')) if f.stem.startswith(('Lantern','Ferry')) and f.stem!='LanternAppearance')
    files += [adv/'CampaignSounds.cs',adv/'CampaignDataFolder.cs']
    for folder in ('side_adventures','lanternTown'):
        files += sorted((features/folder).glob('*.cs'))
    files.extend(features/n for n in ('keepsake_display/KeepsakeReader.cs','j52/SummonPose.cs','j52/SignalTable.cs','hero/BattleHeroPose.cs'))
    # Keep the real renderer and its current-seat selector. The journal and badge are outside this replay.
    art = text(features/'keepsake_display/KeepsakeArt.cs')
    art = art[:art.index('        readonly KeepsakeReader insert')] + art[art.index('        SideState CurrentKeepsakes()'):art.index('        void DrawInsertButton(')]+'    }\n}\n'
    put(case/'Lamp.cs',art)
    landmarks = text(features/'j09/LandmarkHud.cs').split('    public sealed partial class M4Game')[0]
    put(case/'Landmarks.cs',landmarks+'}\n')
    files += [case/'Lamp.cs', case/'Landmarks.cs']
    compile_and_run(case,files)


def audio(case):
    rt = case/'Project'/RT
    files = [f for group in ('Combat','Progression','World') for f in sorted((rt/group).glob('*.cs')) if f.stem!='SwordDrillView']
    put(case/'Study.cs', text(rt/'Adventure/SkillBook.cs').split('namespace DnfPixel.Adventure')[0])
    files += [case/'Study.cs',rt/'Adventure/RangeDrill.cs',rt/'SideHunts/HuntRail.cs',rt/'Features/j52/OrderVisual.cs']
    files += [rt/file for file in ('Features/j52/SummonPose.cs','Features/j52/SignalTable.cs',
        'Features/boss1/GateBellFight.cs','Features/hero/BattleHeroPose.cs','Input/InputKey.cs',
        'Input/InputActionCatalog.cs','Input/ActionInputBuffer.cs')]
    files += [rt/'Adventure'/(name+'.cs') for name in ('CampaignPreferences','CampaignMixer','SoundBank','CampaignSounds',
        'LanternContract','LanternRoute','LanternRun','LanternDuel','LanternActions','LanternMasks',
        'LanternCues','LanternGuide','LanternAudio')]
    for p in sorted((PREP/'P68/Checks').glob('*.cs')):
        put(case/p.name,text(p))
        files.append(case/p.name)
    compile_and_run(case,files,['Project/Assets/Data/Campaign.json'])


def compile_and_run(case, files, params=()):
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Probe.dll']
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll'))] + [f'"{f}"' for f in files]
    put(case/'probe.rsp','\n'.join(args))
    (case/'compiled.sha256').write_bytes(manifest({f.relative_to(case).as_posix():sha(f) for f in files}))
    put(case/'Probe.runtimeconfig.json','{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}')
    for name,args in [('build',[csc,'/noconfig','@probe.rsp']),('rules',['Probe.dll',*params])]:
        log=case/(name+'.log')
        try:
            with log.open('wb') as output: run(case,'dotnet',*args,stdout=output,stderr=subprocess.STDOUT)
        finally: print(text(log)[-3200:],flush=True)
