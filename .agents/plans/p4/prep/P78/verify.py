"""Read-only P78 snapshot verification with offline synthetic profiles."""
from join import *
import importlib.util

EXPECTED = DEV

def load(path):
    spec = importlib.util.spec_from_file_location('p78_'+path.stem,path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def checks(project,folder,lab):
    sys.path[:0] = [str(NEXT/'J26'),str(NEXT/'J56')]
    freeze = load(NEXT/'J26/freeze.py')
    freeze.verify(project,lab)
    for flags in [['export-campaign.mjs','--verify'],['export-campaign.mjs','--tables','--verify'],['export-config.mjs','--check']]:
        output = subprocess.check_output(['node','Tools/'+flags[0],*flags[1:]],cwd=project)
        print(output.decode().strip())
    sys.path.insert(0,str(NEXT/'J56'))
    freeze.module(NEXT/'J56/check.py').compile_campaign(project,lab)
    need(files(project)==read(project.parent/'candidate.sha256'),'changed by build')

def journal(project,folder):
    shutil.copyfile(P73/'Check.cs',folder/'Check.cs')
    shell = (folder/RT/'Adventure/CampaignHud.cs').read_text('utf8')
    start = shell.index('        JournalBook journal;')
    hooks = shell[start:shell.index('\n    }',start)]
    hud = (folder/RT/'Adventure/JournalHud.cs').read_text('utf8')
    hud = hud.replace('public sealed partial class M4Game','internal sealed partial class RecordedJournal')
    hud = hud.replace('        static readonly string[] journalGroups',hooks+'\n        static readonly string[] journalGroups')
    (folder/'Assets/RecordedJournal.cs').write_bytes(hud.encode())
    shutil.copyfile(P73/'Capture.cs',folder/'Assets/Capture.cs')
    load(NEXT/'G08/check.py').compile_and_run(folder)

def routes(project,folder):
    # J30 replaced the J26 trial with EraserRaid. Only swap the pilot in the
    # fixture. Both the recorder and replay still pass through mapped buttons.
    suite = load(NEXT/'J26/Routes/run.py')
    suite.ROOT = project
    suite.INDEX = project.parent/'candidate.sha256'
    suite.OUT = folder
    old = suite.stage
    def stage(case):
        old(case)
        path = case/'Routes.cs'
        src = path.read_text('utf8')
        need(src.count('pilot.Next(t)')==1,path)
        path.write_bytes(src.replace('pilot.Next(t)','DnfPixel.Expedition.RaidPilot.Next(t.Sample,0).Combat').encode())
        shutil.copyfile(PREP/'P13/Checks/RaidPilot.cs',case/'RaidPilot.cs')
    suite.stage = stage
    suite.main(EXPECTED)
    case, = folder.glob('run-*')
    result = read(case/'outputs.sha256')
    before = read(NEXT/'J26/Routes/evidence/outputs.sha256')
    for name in ('ledger.csv','fights.csv'):
        need(result[name]==before[name],name)
    need(len(suite.rows(case/'record/results.csv'))==72,'72 routes')

def map_replay(project,folder):
    # J32's tenured engine doubles are input data; every selected runtime
    # source comes from this candidate, including new partial classes.
    j32 = load(NEXT/'J32/verify.py')
    old = j32.check(j32.BASE,j32.BASE/'compiled.sha256',j32.COMPILED,149)
    rows = read(project.parent/'candidate.sha256')
    selected = [k[8:] for k in old if k.startswith('Project/')]
    selected.extend(k for k in rows if k.endswith('.cs') and '/SideHunts/' in k and not k.endswith('HuntView.cs'))
    selected.extend((RT/k).as_posix() for k in ('Adventure/JournalTasks.cs','Features/bounty/BountyBook.cs',
        'Combat/SwordForms.cs','Features/sword/SwordYard.cs','Features/summon/FamiliarTrial.cs','Eraser/LockedSlots.cs'))
    for k,h in rows.items():
        if k in selected or k=='Assets/Data/Campaign.json' or k.startswith('Assets/Resources/') and k.endswith(('.png','.bytes')):
            path = folder/'Project'/k
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(checked(project/k,h))
    sources = [folder/'Project'/k for k in selected] + [j32.BASE/k for k in old if not k.startswith('Project/')]
    sources += [j32.HERE/'Solo.cs']
    (folder/'map.inputs.sha256').write_bytes(encode({f.relative_to(TMP.parent).as_posix():sha(f.read_bytes()) for f in sources}))
    net = Path(shutil.which('dotnet')).resolve().parent
    compiler = max((net/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((net/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe',
            '/out:Probe.dll','/main:DnfPixel.Adventure.J32Probe']
    args += [f'/r:"{p}"' for p in refs.glob('*.dll')] + [f'"{f}"' for f in sources]
    (folder/'map.rsp').write_text('\n'.join(args),'utf8')
    shutil.copyfile(j32.BASE/'Probe.runtimeconfig.json',folder/'Probe.runtimeconfig.json')
    for tag,cmd in [('build',[compiler,'@map.rsp']),('run',['Probe.dll'])]:
        result = subprocess.run(['dotnet',*cmd],cwd=folder,env=dict(os.environ,TMP=str(folder),TEMP=str(folder)),
                                stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (folder/(tag+'.log')).write_bytes(result.stdout)
        print(result.stdout.decode('utf8',errors='replace'))
        result.check_returncode()

def poses(project,folder):
    sys.path.insert(0,str(PREP/'P32'))
    replay = load(PREP/'P32/replay.py')
    engine = replay.stage.module(replay.SOURCE/'check.py')
    compile_run = engine.run
    def pilot(case):
        # P32's J26 trial driver predates the dual bell pads. Exercise the
        # same draw callback on P78's new input tape, keeping all art assertions.
        probe = case/'Assets/Probe'
        path = probe/'Solo.cs'
        code = (HERE/'Verify/Solo.cs').read_text('utf8')
        code = code[:code.index('    static void Main()')] + code[code.index('    static void Fight('):]
        code = code.replace('static class Solo','static class SoloCheck')
        code = code.replace('static void Fight(CombatConfig cfg,string id,int slot)',
            'public static void Play(CombatConfig cfg,string id,Action<M4.SoloTrial.TrialGate,bool> draw, int slot=2)')
        code = code.replace('            game.Tick(input);','            game.Tick(input);\n            draw(t, t.FormId!=null && f.BossHp>t.BossHp);')
        path.write_bytes(code.encode())
        for key in ('P13/Checks/RaidPilot.cs','P16/Checks/RaidProfiles.cs'):
            shutil.copyfile(PREP/key,probe/Path(key).name)
        compile_run(case)
    engine.run = pilot
    replay.stage.module = lambda f: engine
    shutil.copytree(project,folder/'Project')
    replay.probe(folder/'Project','development')
    need((folder/'form-ticks.csv').read_bytes()==(PREP/'P32/ticks.csv').read_bytes(),'P32 pose drift')

def rejoin(folder):
    project = folder/'Project'
    shutil.copytree(J30,project)
    run_path(str(P73/'wire.py'))['apply'](project)
    conflict = project/RT/'Adventure/CampaignHud.cs'
    original = conflict.read_bytes()
    conflict.write_bytes(original+b'\n// unrelated change\n')
    before = files(project)
    try: apply(project)
    except ValueError as e: need('Expected J30' in str(e),e)
    else: raise ValueError('accepted drift')
    need(files(project)==before,'unexpected write')
    conflict.write_bytes(original)
    changes = apply(project)
    need(sha(encode(files(project)))==DEV,'preinstalled P73 mismatch')
    print('PASS conflict rejected without changing any files; J30 + P73 restored → P78',len(changes),DEV)

def run(project,suite):
    home = project.parent
    folder = Path(tempfile.mkdtemp(prefix=suite+'-',dir=WORK))
    print(folder,flush=True)
    checked(home/'candidate.sha256',NONDEV if suite=='nondev' else EXPECTED)
    for name,h in read(HERE/'inputs.sha256').items(): checked(TMP.parent/name,h)
    inputs()
    if suite=='rejoin': return rejoin(folder)
    if suite in ('checks','nondev'): return checks(project,folder,suite=='checks')
    if suite=='map': return map_replay(project,folder)
    if suite=='poses': return poses(project,folder)
    sys.path.insert(0,str(PREP/'P38'))
    sys.modules['join'] = load(PREP/'P38/join.py')
    p38 = load(PREP/'P38/verify.py')
    p38.P38 = EXPECTED
    if suite in ('cross','sword','hunts','cut'):
        p38.rules(project,folder,suite)
        need((folder/'run.log').read_text('utf8')==(PREP/'P38/evidence'/(suite+'.txt')).read_text('utf8'),'P38 drift')
    elif suite=='growth': p38.growth(project,folder)
    elif suite=='dual': p38.dual(project,folder)
    elif suite=='routes': routes(project,folder)
    elif suite=='journal':
        p38.stage(project,folder)
        journal(project,folder)
    elif suite=='solo':
        p38.stage(project,folder)
        shutil.copyfile(PREP/'P13/Checks/RaidPilot.cs',folder/'Assets/RaidPilot.cs')
        shutil.copyfile(PREP/'P16/Checks/RaidProfiles.cs',folder/'Assets/RaidProfiles.cs')
        shutil.copyfile(HERE/'Verify/Solo.cs',folder/'Check.cs')
        load(NEXT/'G08/check.py').compile_and_run(folder)
    else: raise ValueError(suite)

if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('suite')
    cli.add_argument('--home',type=Path,default=WORK)
    args = cli.parse_args()
    home = args.home.resolve(strict=True)
    need(home.is_relative_to(WORK) and WORK.resolve()==WORK,home)
    run(home/'Project',args.suite)
