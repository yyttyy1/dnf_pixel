"""Offline rules + draw-call recorder. Use --project and --pin to replay a subsequent isolated candidate."""
import argparse, json
from merge import *

def probe(case,dual=False,compile_only=False):
    # Read the same travel/battle suite and pilots used by J42. The compiled project copy stays immutable.
    base['fixtures'](case)
    old=text(PACKS/'J16/Checks/Check.cs')
    h=old[:old.index('        string[] operations;')]
    h=h.replace('using M4.SoloTrial;', 'using M4.SoloTrial;\nusing DnfPixel.World;\nusing UnityEngine;\nusing static DnfPixel.Adventure.CampaignTables;')
    h=h.replace('internal static InputKey Down;', 'internal static InputKey Down,Held;').replace('=> key == InputKey.LeftArrow','=> key == Held ? key != InputKey.None : key == InputKey.LeftArrow')
    h=h[:h.index('        enum AtlasPage')] + h[h.index('        int storyIndex'):]
    h=h.replace('        void SetAtlas(AtlasPage page) => throw new Exception("Unexpected journal");','')
    h=h.replace('void Fence() => world.Freeze();','// FENCE').replace('bool PreferencesFrame() => false;','// PREFERENCES')
    rt=case/'Project'/RT
    hud=text(rt/'Adventure/SettingsHud.cs')
    h=h.replace('// FENCE',hud[hud.index('void Fence()'):hud.index('        void FocusPreferences')])
    h=h.replace('// PREFERENCES',hud[hud.index('bool PreferencesFrame()'):hud.index('            var key=MenuKeys.Read(keys);')]+ '            return true;\n        }')
    h=h.replace('internal static InputActionId Read(InputRouter keys) => Key;', 'internal static bool Held() => UnityKeyboardAdapter.Held != InputKey.None;\n        internal static InputActionId Read(InputRouter keys) => Key;')
    g05=text(PACKS/'G05/Check.cs')
    suite=text(PACKS/'J42/Checks/Check.cs.in')
    suite=suite.replace('// INPUT',g05[g05.index('    static CombatCommand Input('):g05.index('    static CombatCommand Counter(')])
    suite=suite.replace('// QUALIFIED',g05[g05.index('        Must(game.Service.TryCommitAtomic'):g05.index('        Load();\n        Must(game.CanEcho')])
    suite=suite.replace('        public static void Verify()',text(HERE/'Cases.cs.in')+'\n        public static void Main()')
    suite=suite.replace('run.GateTests(); run.Battles();','run.GateTests(); run.Battles(); run.More(); DecorProbe.Verify();')
    suite=suite.replace('J42 PASS','J43 PASS')
    suite=suite.replace('Must(world.Prompt==gate && game.Walking,"prompt only");','Must(world.Prompt==gate && game.Walking,"prompt only"); Record("prompt-"+gate);')
    suite=replace(suite,'            Key(InputKey.Z);\n        }\n        void Crossing()', '            Key(InputKey.Z); Record("confirm-"+gate);\n        }\n        void Crossing()')
    suite=replace(suite,'Street(); Key(InputKey.Z); Key(InputKey.Z);','Street(); Record("before-transfer"); Key(InputKey.Z); Key(InputKey.Z); Record("arrival");')
    suite=replace(suite,'"door landing "+gate);','''"door landing "+gate);
            int face=gate<2 ? -1 : 1;
            Must(q.Heading==(gate<2?"west":gate<4?"east":"north") && world.Motion.Frame.Face==face && (world.SummonMotion?.Face ?? face)==face,"exit facing");
            Record("landing-"+gate);''')
    suite=replace(suite,'"echo paid once");','"echo paid once"); Record("paid-"+i);')
    suite=replace(suite,'"first handoff");','"first handoff"); Record("first-handoff");')
    if dual:
        require((rt/'SoloTrial/TrialCaster.cs').exists(),'--dual requires J25')
        suite=replace(suite,'        void More()',text(HERE/'Dual.cs.in')+'\n        void More()')
        suite=replace(suite,'run.More();','run.More(); run.DualDoors();')
        suite=replace(suite,'itemId = "gatebreaker_edge"','itemId = CharacterClassCatalog.ForClass(p.classId,"gatebreaker_edge")')
        shutil.copyfile(PACKS/'J25/Echo/EchoPilot.cs',case/'EchoPilot.cs')
    put(case/'Check.cs', h+suite)
    decor=text(PACKS/'J40/Checks/Probe.cs').replace('static class Probe','static class DecorProbe').replace('"Assets/Data/', '"Project/Assets/Data/').replace('static void Main()', 'internal static void Verify()')
    decor=replace(decor,'var d = new TownDecorations(game, WorldDriver.ProbeGate(game));','''var router = new DnfPixel.Input.InputRouter(new DnfPixel.Input.InputSettingsStore(path+".input"));
        var d = new CampaignControls(game,router).OpenWorld(File.ReadAllBytes("Project/Assets/Resources/TownV02/broken.bytes"),File.ReadAllBytes("Project/Assets/Resources/TownV02/repaired.bytes")).Decorations;''')
    put(case/'Decor.cs',decor)
    shutil.copyfile(HERE/'Recorder.cs.in',case/'Recorder.cs')
    files=[]
    for sub in ('Combat','World','Progression','Input','SoloTrial'):
        files.extend(f for f in sorted((rt/sub).glob('*.cs')) if f.stem not in ('UnityKeyboardAdapter','MenuKeys','KeyBindingOverlay'))
    files.extend(rt/'Adventure'/(f+'.cs') for f in '''Campaign CampaignControls CampaignTown CampaignTables WorldDriver TownMotion TownWalkV02
    CampaignSignals CampaignPreferences SettingsSession CampaignMixer SoundBank EchoEncounter EchoCampaign SummonControls SummonTownMotion
    TownCanvas TownDecorations QuayWalk QuayTravel QuayCanvas QuayHud TownAtlas'''.split())
    files.extend(rt/'Features'/(f+'.cs') for f in '''boss1/GateBellFight j01/WhiteStoneTrail j09/TownRumors story/StoryBook finale/SummitPass
    finale/Homecoming roster/CharacterRoster residents/ResidentStories residents/ResidentStreet guide/GuidePath forge/ForgeTrail forge/ForgeRoute forge/ForgeBook'''.split())
    landmark=text(rt/'Features/j09/LandmarkHud.cs')
    put(case/'Landmarks.cs',landmark[:landmark.index('    public sealed partial class M4Game')]+'}\n')
    files += [case/(s+'.cs') for s in 'Landmarks TrialInputs Check Decor Recorder'.split()]
    if dual: files.append(case/'EchoPilot.cs')
    if 'PaintWalker(world,rect)' in text(rt/'Adventure/TownCanvas.cs'):
        # J50 owns the layered renderer tests. Mark its boundary without requiring an engine context.
        put(case/'Walker.cs','''namespace DnfPixel.Adventure {
          public sealed partial class M4Game { void CloseWardrobe() { throw new System.Exception("Unexpected wardrobe transfer"); } }
          internal sealed partial class TownCanvas {
            void PaintWalker(WorldDriver world,UnityEngine.Rect rect) {
                var t=new UnityEngine.Texture2D(1,1){name=world.SummonMotion==null?"Hero/marker":"P4/J38/idle"};
                UnityEngine.GUI.DrawTexture(rect,t);
            }
        }}''')
        files.append(case/'Walker.cs')
        print('J50 PaintWalker recorder boundary only; no J50 art verdict',flush=True)
    (case/'compiled.sha256').write_bytes(manifest({p.relative_to(case).as_posix():sha(p) for p in files}))
    sdk=Path(os.environ['ProgramFiles'])/'dotnet'
    csc=max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs=max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    flags=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Probe.dll']
    flags += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll'))]+[f'"{f}"' for f in files]
    (case/'probe.rsp').write_bytes('\n'.join(flags).encode('utf-8-sig'))
    put(case/'Probe.runtimeconfig.json',json.dumps({'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}))
    for tag,args in [('build',[csc,'/noconfig','@probe.rsp']),('rules',['Probe.dll'])]:
        if compile_only and tag=='rules': return
        log=case/(tag+'.log')
        try:
            with log.open('wb') as output: run(case,'dotnet',*args,stdout=output,stderr=subprocess.STDOUT)
        finally: print(text(log)[:2300],flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=PROJECT)
    parser.add_argument('--pin')
    parser.add_argument('--draft',action='store_true')
    parser.add_argument('--dual',action='store_true',help='J26 only: require J25 and run both gate pilots')
    args=parser.parse_args()
    source=args.project.resolve(strict=True)
    require(source.is_relative_to(TMP) and source.name=='Project' and WORK.resolve()==WORK,'isolated project only')
    case=Path(tempfile.mkdtemp(prefix='verify-',dir=WORK))
    print(case,flush=True)
    project=case/'Project'
    if args.draft:
        require(source==PROJECT,'only local drafts')
        for sub in [RT,Path('Assets/Resources/TownV02'),Path('Assets/Resources/P4')]: shutil.copytree(source/sub,project/sub)
        (project/'Assets/Data').mkdir()
        shutil.copyfile(source/'Assets/Data/Campaign.json', project/'Assets/Data/Campaign.json')
    else:
        require(args.pin and sha(source.parent/'candidate.sha256')==args.pin,'supply frozen --pin')
        data=fingerprint(source,project)
        require(digest(data)==args.pin and data==fingerprint(project),'candidate drift')
        (case/'source.sha256').write_bytes(data)
        print('source',len(data.splitlines()),args.pin,flush=True)
        compile_campaign(project)
    probe(case,args.dual)
    if not args.draft:
        require(data==fingerprint(project)==fingerprint(source),'unexpected input change')
        (case/'after.sha256').write_bytes(data)
        print('PASS',case,flush=True)
if __name__=='__main__': main()
