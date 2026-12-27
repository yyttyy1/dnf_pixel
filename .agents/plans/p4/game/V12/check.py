"""Run unmodified V12 production compile and separate offline instrumented integration replay."""
import argparse, json, os, shutil, subprocess, tempfile
from pathlib import Path
from join import HERE, PREP, BASE, WORK, RT, build, listing, need, manifest, snapshot, sha, once, overlay
TOWN = Path('Assets/Resources/TownV02')


def compile_sources(p, case, probe=False, upgrade=None, release=False, fence=False):
    case.mkdir(parents=True)
    tools = Path(os.environ.get('ProgramFiles','C:/Program Files'))/'dotnet'
    csc = max((tools/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((tools/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
    scripts = sorted((p/RT).rglob('*.cs')) + sorted((p/'Assets/Scripts/Characters').rglob('*.cs'))
    print(case.name,len(scripts),'production sources',flush=True)
    args = ['/nologo','/nostdlib+','/utf8output','/langversion:9','/out:V12.dll','/nowarn:0649,0414',
            '/target:exe' if probe or upgrade else '/target:library']
    if probe: instrument(p, case, scripts,fence)
    if upgrade:
        scripts.append(HERE/'Upgrade.cs')
        if upgrade=='v12': args.append('/define:V12_UPGRADE')
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll'))+sorted(engine.glob('*.dll'))]
    if release:
        rsp=(BASE/'compile.rsp').read_text('utf-8-sig').splitlines()
        args=[line for line in rsp if line.startswith(('-define:', '-r:'))] + [
              '/nologo','/nostdlib+','/utf8output','/langversion:9','/out:V12.dll','/target:library','/nowarn:0649,0414']
        need('-define:NET_STANDARD_2_1' in args and '-define:DEVELOPMENT_BUILD' not in args,'release flags')
        scripts=sorted((p/RT).rglob('*.cs'))
        print('Release NetStandard 2.1',len(scripts),'campaign sources',flush=True)
    args += [f'"{f}"' for f in scripts]
    (case/'compile.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    env = dict(os.environ,TEMP=str(case),TMP=str(case),DOTNET_CLI_HOME=str(case),DOTNET_NOLOGO='1')
    def run(name,*cmd):
        log=case/(name+'.log')
        with log.open('xb') as out:
            result=subprocess.run([tools/'dotnet.exe',*cmd],cwd=case,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=1200)
        output=log.read_bytes().replace(b'\r',b'')
        print(decode(output).decode('utf8'),flush=True)
        result.check_returncode()
        return output
    run('compile',csc,'/noconfig','@compile.rsp')
    if not probe and not upgrade: return
    cfg = {'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (case/'V12.runtimeconfig.json').write_text(json.dumps(cfg),encoding='utf8')
    if upgrade: return case/'V12.dll'
    (case/'Assets/Data').mkdir(parents=True)
    shutil.copyfile(p/'Assets/Data/Campaign.json',case/'Assets/Data/Campaign.json')
    shutil.copyfile(PREP/'P96/skills.json',case/'skills.json')
    return run('run','V12.dll')


def instrument(p, case, scripts,fence):
    scripts.append(PREP/'P15/Verify/ExpeditionFixture.cs')
    # Compile the real methods a second time in an ordinary class to record GUI calls and inputs.
    def add(name, text):
        dest = case/(name + '.cs')
        dest.write_bytes(text.encode())
        scripts.append(dest)
    def part(src, a, b):
        start = src.index(a)
        return src[start:src.index(b, start)]
    def read(path): return (p/RT/(path + '.cs')).read_text('utf8')
    for name in ('InputActionCatalog','InputSettingsCodec','InputProfile','InputKey'):
        src = (BASE/'Project'/RT/'Input'/(name + '.cs')).read_text('utf8')
        add('Old'+name, src.replace('namespace DnfPixel.Input','namespace Old'))
    adapter = p/RT/'Input/UnityKeyboardAdapter.cs'
    src = adapter.read_text('utf8')
    for edge,method in [('Down','GetKeyDown'),('Held','GetKey')]:
        before = f'UnityEngine.Input.{method}(ToKeyCode(key))'
        if src.count(before)!=1: raise ValueError('Keyboard source changed')
        src = src.replace(before,f'Check.{edge}.Contains(key)')
    scripts.remove(adapter)
    add('Adapter',src)
    add('RecordedBook',(PREP/'P40/RecordedBook.cs').read_text('utf8'))
    for name in ('SkillBookHud','SummonBar','ChorusHud','SoloAbilityHud'):
        add('Recorded'+name,read('Adventure/'+name).replace('public sealed partial class M4Game',
                                                           'internal sealed partial class RecordedBook'))
    overlay = read('Input/KeyBindingOverlay')
    menu = read('Input/MenuKeys')
    methods = part(overlay,'private InputActionId captureAction','public void Initialize(')
    methods += part(overlay,'public void OpenSettings()', 'private void OnGUI()')
    methods += part(overlay,'private void BeginCapture(', 'private void DrawConflict()')
    methods += part(overlay,'private void ResolveConflict(', 'private GUIStyle Style(')
    methods += part(menu,'readonly InputActionDefinition[] rows=', 'internal void Navigate()')
    if fence:
        scripts.remove(p/RT/'Input/MenuKeys.cs')
        add('MenuKeys',once(menu,'UnityEngine.Input.GetMouseButton(0)','Check.MouseDown'))
        methods+=part(menu,'        internal void Navigate()', '        string Mark(')
        hook=next(s.strip() for s in read('Adventure/M4Game').splitlines() if 'game.Chorus.Bind =' in s)
        gate=part(read('Adventure/SettingsHud'),'if (release) { release=MenuKeys.Held();', 'if (!settingsOpen && !controls.Paused)')
        test=(HERE/'Fence.cs').read_text('utf8')
        add('Fence',once(once(test,'// BIND_HOOK',hook),'// KEY_LAYER',gate))
    add('RecordedBindings','using System; using System.Linq; using static DnfPixel.Input.InputActionId; namespace DnfPixel.Input { internal sealed partial class RecordedBindings {\n' + methods + '\n}}')
    journal = part(read('Adventure/JournalHud'),'static readonly string[] journalGroups','string JournalInteract')
    journal += part(read('Adventure/CampaignHud'),'JournalBook journal;', 'void ShowJournal()')
    journal += part(read('Adventure/M4Game'),'void SyncPanel()', 'void DrawStage()')
    add('Journal','using System; using System.Linq; using static DnfPixel.Input.InputActionId; namespace DnfPixel.Adventure { internal sealed partial class RecordedBook {\n' + journal + '\n}}')

    # Keep P82's original bounds checks alongside the P98 battle-bar capture.
    add('RecordedSolo',read('Adventure/SoloAbilityHud').replace('public sealed partial class M4Game',
                                                               'internal sealed partial class Recorded'))
    scripts += [PREP/'P13/Checks/RaidPilot.cs',PREP/'P16/Checks/RaidProfiles.cs',HERE/'Stack.cs']
    for n in ('39','40','82','95'):
        source=(PREP/('P'+n)/'Check.cs').read_text('utf8')
        source=once(source,'static class Check','static class Check'+n)
        source=once(source,'static void Main()', ('static void Run()' if n=='82' else 'internal static void Run()'))
        if n in ('39','95'): source=source.replace('"replay.csv"','"p'+n+'.csv"')
        add('Probe'+n,source)
    source=(PREP/'P98/Check.cs').read_text('utf8')
    for old,new in [('static class Check','static partial class Check'),('章节 · 离轨','变招 · 离轨'),
                    ('章节 · 留隙','变招 · 留隙'),('仅单人章节','本场合奏与变招停用'),
                    ('Book(keys); HartRoom(keys); Variants(keys);','Book(keys); HartRoom(keys); Variants(keys); Stack(keys);')]:
        source=once(source,old,new)
    if fence:
        source=once(source,'static int serial;', 'static int serial; internal static bool MouseDown;')
        source=once(source,'AgreedParams(); Keyboard();','if(args.Length==0) { Fences(); return; } AgreedParams(); Keyboard();')
    add('Probe98',source)
    key=(PREP/'P80/KeyboardRun.cs').read_text('utf8')
    key=once(key,'UnityKeyboardAdapter.Down = new[]{key};','Check.Down.Clear(); Check.Held.Clear(); Check.Down.Add(key);')
    key=once(key,'UnityKeyboardAdapter.Down = Array.Empty<InputKey>();','Check.Down.Clear();')
    add('RangeKeys',key)
    for name in ('broken.bytes','repaired.bytes'):
        src=p/TOWN/name
        (case/TOWN).mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,case/TOWN/name)
        shutil.copyfile(src,case/name)


def cross(p, home):
    tools=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'dotnet'
    latest=compile_sources(p,home/'v12',upgrade='v12')
    output=b''
    for name,old in [('j34',BASE.parent/'p4-j34'),('v11',BASE)]:
        src=old/'Project'
        inputs=manifest(old/'candidate.sha256')
        for path in [*(src/RT).rglob('*.cs'),*(src/'Assets/Scripts/Characters').rglob('*.cs'),src/'Assets/Data/Campaign.json']:
            need(sha(path.read_bytes())==inputs[path.relative_to(src).as_posix()],path)
        legacy=compile_sources(src,home/name,upgrade=name)
        case=home/name/'run'
        (case/'Assets/Data').mkdir(parents=True)
        def run(dll,project,mode):
            shutil.copyfile(project/'Assets/Data/Campaign.json',case/'Assets/Data/Campaign.json')
            result=subprocess.run([tools/'dotnet.exe',dll,mode],cwd=case,stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT,timeout=240,env=dict(os.environ,TEMP=str(case),TMP=str(case)))
            print(decode(result.stdout).decode('utf8'),flush=True)
            result.check_returncode()
            return result.stdout.replace(b'\r',b'')
        output+=run(legacy,src,'seed')
        originals=snapshot(case/'旧安装')
        output+=run(latest,p,'from-'+name)
        need(snapshot(case/'旧安装')==originals,'legacy directory changed')
        output+=run(legacy,src,'rollback')
        need(snapshot(case/'旧安装')==originals,'rollback changed originals')
        output+=(name+' source originals unchanged: '+str(len(originals))+' files\n').encode()
    (home/'upgrade.txt').write_bytes(output)
    return output


def validate(p):
    # Confirm every retained file, not just the matching isolated input manifest.
    base,changes=overlay()
    tree=snapshot(p)
    need(tree==manifest(HERE/'candidate.sha256')==base|{k:sha(raw) for k,raw in changes.items()},'candidate drift')
    metas=[p/k for k in tree if k.endswith('.meta')]
    guids=[next(s.split()[1] for s in path.read_text('utf8').splitlines() if s.startswith('guid:')) for path in metas]
    need(len(set(guids))==len(metas),'duplicate asset guid')
    # Reconstruct the prior manifest in memory; the legacy executable test separately reads the original profiles.
    prior={k:v for k,v in tree.items() if k not in changes}
    for k in set(changes)&set(base): prior[k]=sha((BASE/'Project'/k).read_bytes())
    need(prior==base,'rollback mismatch')
    note=f'V12 {len(tree)} files / {len(metas)} unique GUIDs / rollback {len(prior)} items / {len(changes)} changes (restore {len(set(base)&set(changes))}, omit {len(set(changes)-set(base))})\n'
    print(note,flush=True)
    return note


def decode(data):
    try: text=data.decode('utf8')
    except UnicodeDecodeError: text=data.decode('gb18030')
    return text.replace('\r','').encode()


def evidence(case,upgrade,gate,output,verified):
    checks=verified.encode()
    results=decode((case/'run.log').read_bytes())
    for expected in ('PASS 159','PASS 299','PASS P80 keyboard','PASS double-class skill book','PASS P98 chorus page and controls'):
        need(expected.encode() in results,expected)
    need(results.count(b'229 saved/reopened')==2 and results.count(b'18 echo retries')==2,'incomplete replay')
    restored=decode((upgrade/'upgrade.txt').read_bytes())
    fence=decode((gate/'run.log').read_bytes())
    need(restored.count(b'source originals unchanged')==2 and b'PASS J34 panel chain' in fence,'missing real upgrade or gate')
    files={}
    for filename,original in [('p39.csv','P39/replay.csv'),('p95.csv','P95/replay.csv'),('layouts.csv','P40/layouts.csv'),
                              ('matrix.csv','P82/matrix.csv'),('hud.txt','P82/hud.txt')]:
        data=(case/filename).read_bytes()
        need(data==(PREP/original).read_bytes(),'replay drift: '+filename)
        files[filename]=sha(data)
    files['panels.jsonl']=sha((case/'panels.jsonl').read_bytes())
    for key,data in [('replay.sha256',listing(files)),('checks.txt',checks+restored+fence+results)]:
        (output/key).write_bytes(data)
        if (HERE/key).exists(): need(data==(HERE/key).read_bytes(),'unexpected results: '+key)
    print('Replay originals identical; evidence:',output)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--existing',action='store_true',help='verify the pinned V12 copy instead of staging a fresh one')
    cli.add_argument('--verify-only',action='store_true',help='only check frozen assets and source layers')
    args=cli.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,'expected private V12 folder')
    dest=Path(tempfile.mkdtemp(prefix='verify-',dir=WORK))
    p=WORK/'Project' if args.existing else build(dest,from_prep=True)
    if args.existing: validate(p)
    if args.verify_only:
        if not args.existing: validate(p)
        return
    compile_sources(p,dest/'runtime')
    compile_sources(p,dest/'release',release=True)
    cross(p,dest/'upgrade')
    compile_sources(p,dest/'fence',probe=True,fence=True)
    compile_sources(p,dest/'probe',probe=True)
    evidence(dest/'probe',dest/'upgrade',dest/'fence',dest,validate(p))


if __name__=='__main__': main()
