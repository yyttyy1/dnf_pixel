"""Run each test on disposable inputs. No old saves or current user profiles are used."""
from join import *
import importlib.util

J26 = NEXT/'J26'


def load(path):
    spec = importlib.util.spec_from_file_location('fixture',path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stage(project, folder):
    for name, digest in listing(project.parent/'candidate.sha256').items():
        if name in ('Assets/Data/Campaign.json', 'Assets/Resources/TownV02/broken.bytes',
                    'Assets/Resources/TownV02/repaired.bytes') or (name.endswith('.cs') and
                    name.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/'))):
            dest = folder/name
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(project/name,dest)
            need(sha(dest)==digest,name)


def growth(project, folder):
    sys.path.insert(0,str(NEXT/'G09'))
    old = load(J26/'Growth/verify.py')
    old.baseline()
    g09 = load(NEXT/'G09/run.py')
    import oracle
    g09.fingerprint(project,P38,folder)
    for f in [*(g09.HERE/s for s in g09.SCRIPTS),NEXT/'J25/Echo/EchoPilot.cs']:
        shutil.copyfile(f,folder/f.name)
    g09.compile_run(folder,'full')
    oracle.audit(folder,'full',P38)
    old.audit_slots(folder,oracle)
    for name in old.TABLES+['slots.csv']:
        need(sha(folder/name)==sha(old.HERE/name),name)
    print('PASS growth 7 tables identical to J26',flush=True)


def routes(project, folder):
    suite = load(J26/'Routes/run.py')
    suite.ROOT = project
    suite.INDEX = project.parent/'candidate.sha256'
    suite.OUT = folder
    suite.main(P38)
    out, = folder.glob('run-*')
    need(sha(out/'outputs.sha256')==sha(suite.HERE/'evidence/outputs.sha256'),'J26 replay difference')


def poses(project,folder):
    sys.path.insert(0,str(P32))
    suite = load(P32/'replay.py')
    shutil.copytree(project,folder/'Project')
    suite.probe(folder/'Project','development')
    need(sha(folder/'form-ticks.csv')==sha(P32/'ticks.csv'),'P32 ticks changed')


def dual(project,folder):
    replay = load(J26/'Replay/run.py')
    suite = replay.baseline('J25')
    # The old driver resolves TMP/p4-j26/Project specifically. Use a local
    # snapshot and its matching manifest; require the archived keyboard tape.
    snapshot = folder/'p4-j26'
    shutil.copytree(project,snapshot/'Project')
    shutil.copyfile(project.parent/'candidate.sha256',snapshot/'candidate.sha256')
    suite.TMP = folder
    case = replay.execute(suite,folder/'recording','--stage','j26','--j25-input','--pin',P38)
    need(sha(case/'outputs.sha256')==sha(J26/'Replay/evidence/full/outputs.sha256'),'dual baseline')


def town(project, folder):
    # J26's two-profession J43 probe selects its own source subset. Add the new
    # partials and expect the *revisit* marker, while the rescued clue stays hidden.
    suite = load(J26/'Town/replay.py')
    runner = suite.text(suite.J43/'run.py')
    extra = ' j52/SummonPose j52/SignalTable hero/BattleHeroPose sword/SwordYard'
    runner = suite.replace(runner,'forge/ForgeBook','forge/ForgeBook'+extra)
    runner = suite.replace(runner,"put(case/'Check.cs', h+suite)",
                           "put(case/'Check.cs', h.replace('int storyIndex,', 'SwordDrillView drill; int storyIndex,')+suite)")
    runner = suite.replace(runner,"    landmark=text(", "    files.extend(f for f in sorted((rt/'SideHunts').rglob('*.cs')) if f.name!='HuntView.cs')\n    landmark=text(")
    suite.put(folder/'runner.py',runner)
    suite.work = folder
    suite.suite = load(folder/'runner.py')
    suite.suite.HERE = suite.J43
    suite.original = suite.suite.probe
    old = suite.original
    def revisit(case,dual):
        suite.merge.edit(case/'Cases.cs.in','!game.LandmarkVisible("cracked_wall")',
                         'world.Visual.ClueHidden && game.LandmarkVisible("cracked_wall")')
        old(case,dual)
    suite.original = revisit
    case = folder/'probe'
    shutil.copytree(project,case/'Project')
    suite.probe(case,True)
    need(sha(case/'events.csv')==sha(J26/'Town/evidence/events.csv'),'town events changed')
    print('PASS Town J43: five gates, two classes, rescue + revisit')


def rules(project, folder, name):
    stage(project,folder)
    if name=='sword':
        shutil.copyfile(P23/'Check.cs',folder/'Check.cs')
    elif name=='solo':
        m4 = NEXT.parents[1]/'m4'
        source = (m4/'solo-trial/TrialChecks.cs').read_text('utf-8-sig')
        code = source[source.index('        static CombatCommand X()'):source.index('        static string Replay(')]
        pilot = (m4/'trial-gate/TrialInputs.cs.in').read_text('utf-8-sig').replace('// INPUTS',code)
        (folder/'Assets/TrialInputs.cs').write_text(pilot,encoding='utf8')
        shutil.copyfile(P23/'SoloCheck.cs',folder/'Check.cs')
    else:
        shutil.copyfile(P28/'Verify/Fixture.cs',folder/'Check.cs')
        shutil.copyfile(P28/'Verify/SideHuntCheck.cs',folder/'Assets/SideHuntCheck.cs')
        (folder/'preview').touch()
        if name=='cross':
            driver = folder/'Assets/SideHuntCheck.cs'
            src = driver.read_text('utf8').replace('static class SideHuntCheck','static partial class SideHuntCheck')
            driver.write_bytes(src.replace('static void Main()', 'static void Smoke()').encode())
            shutil.copyfile(HERE/'Verify/FormHunts.cs',folder/'Assets/FormHunts.cs')
        if name=='hunts':
            (folder/'keyboard').touch()
            adapter = folder/RT/'Input/UnityKeyboardAdapter.cs'
            src = adapter.read_text('utf8')
            for method,field in [('GetKeyDown','Pressed'),('GetKey','Held')]:
                anchor = 'UnityEngine.Input.'+method+'(ToKeyCode(key))'
                need(src.count(anchor)==1,anchor)
                src = src.replace(anchor,'SideHuntCheck.'+field+'.Contains(key)')
            adapter.write_bytes(src.encode())
    load(NEXT/'G08/check.py').compile_and_run(folder)
    if name in ('sword','solo'):
        need(sha(folder/'run.log')==sha(P23/(name+'.txt')),name+' evidence changed')


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('suite',choices=['town','routes','growth','poses','dual','cut','hunts','sword','solo','cross'])
    cli.add_argument('--home',type=Path,default=WORK)
    args = cli.parse_args()
    home = args.home.resolve(strict=True)
    need(home.is_relative_to(WORK) and sha(home/'candidate.sha256')==P38,home)
    case = Path(tempfile.mkdtemp(prefix=args.suite+'-',dir=home))
    print(case,flush=True)
    verify_inputs()
    if args.suite in ('town','routes','growth','poses','dual'):
        globals()[args.suite](home/'Project',case)
    else:
        rules(home/'Project',case,args.suite)
    if args.suite not in ('routes','dual'):
        log = case/('probe/rules.log' if args.suite=='town' else 'run.log')
        need(log.read_bytes().replace(b'\r\n',b'\n')==(HERE/'evidence'/(args.suite+'.txt')).read_bytes(),
             'run output changed: '+args.suite)
