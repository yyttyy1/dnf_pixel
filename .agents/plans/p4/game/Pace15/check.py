"""Run offline compilation, recorded journal controls and synthetic campaigns in fresh private directories."""
from pathlib import Path
import argparse, json, os, subprocess, tempfile
from join import HERE, WORK, ADV, PACE, need, read, write, files, listing, sha, stage, parent, build, changes

PREP = HERE.parents[1]/'prep'
RT = Path('Assets/Campaign/Runtime')
SDK = Path(os.environ['ProgramFiles'])/'dotnet'
CSC = max((SDK/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
REF = max((SDK/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
ENGINE = Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'


def run(case,name,*args):
    env=dict(os.environ, TEMP=str(case), TMP=str(case), APPDATA=str(case), LOCALAPPDATA=str(case),
             DOTNET_CLI_HOME=str(case), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    r=subprocess.run([SDK/'dotnet.exe',*args],cwd=case,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
    output=r.stdout.replace(b'\r',b'')
    write(case/(name+'.log'),output)
    print(output.decode('utf8','replace'),flush=True)
    r.check_returncode()
    return output


def compile_project(p,case,probe=False):
    case.mkdir(parents=True)
    sources=sorted((p/RT).rglob('*.cs'))
    args=['/nologo','/nostdlib+','/utf8output','/langversion:9','/out:Game.dll','/nowarn:0649,0414']
    if not probe:
        lines=read(HERE.parent/'V14/references.rsp').decode('utf-8-sig').splitlines()
        args+=['/target:library']+[s for s in lines if s.startswith(('-define:','-r:'))]
        need('-define:NET_STANDARD_2_1' in args and '-define:DEVELOPMENT_BUILD' not in args,'release flags')
    else:
        args+=['/target:exe']+[f'/r:"{f}"' for f in sorted(REF.glob('*.dll'))+sorted(ENGINE.glob('*.dll'))]
        sources.extend(sorted((p/'Assets/Scripts/Characters').rglob('*.cs')))
        fixture(p,case,sources)
        cfg={'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
        write(case/'Game.runtimeconfig.json',json.dumps(cfg).encode())
    args+=[f'"{f}"' for f in sources]
    print(case.name,len(sources),'sources',flush=True)
    write(case/'compile.rsp','\n'.join(args).encode('utf-8-sig'))
    run(case,'compile',CSC,'/noconfig','@compile.rsp')
    return len(sources)


def fixture(p,case,sources):
    def once(text,a,b):
        need(text.count(a)==1,'ambiguous hook: '+a)
        return text.replace(a,b)
    def part(text,a,b):
        i=text.index(a)
        return text[i:text.index(b,i)]
    def add(name,text):
        write(case/name,text.encode())
        sources.append(case/name)
    def src(name): return read(p/ADV/name).decode()
    for k in ('Assets/Data/Campaign.json', 'Assets/Resources/TownV02/broken.bytes', 'Assets/Resources/TownV02/repaired.bytes',
              'Assets/Resources/TownV02/Quay/bell_quay_objects.bytes','Assets/Resources/TownV02/Quay/bell_quay_walkmask.bytes'):
        write(case/k,read(p/k))

    path=p/RT/'Input/UnityKeyboardAdapter.cs'
    adapter=read(path).decode()
    for method,attr in [('GetKeyDown','Down'),('GetKey','Held')]:
        adapter=once(adapter,'UnityEngine.Input.'+method+'(ToKeyCode(key))','key == Check.'+attr)
    sources.remove(path)
    add(path.name,adapter)

    # Run the same journal methods a second time against a text/button recorder; use
    # the actual SetAtlas and its closing checks, without creating a MonoBehaviour.
    hud=once(src('JournalHud.cs'),'public sealed partial class M4Game','internal sealed partial class RecordedJournal')
    hooks=part(src('CampaignHud.cs'),'        JournalBook journal;','\n    }')
    sync=part(src('M4Game.cs'),'        void SyncPanel()','        void DrawStage()')
    anchor='        static readonly string[] journalGroups'
    add('Recorded.cs',once(hud,anchor,hooks+'\n'+sync+anchor))
    capture=read(PREP/'P73/Capture.cs').decode()
    atlas=src('TownAtlas.cs')
    capture=once(capture,'        enum AtlasPage { Bounty }',part(atlas,'        enum AtlasPage','        static readonly string[] AtlasNames'))
    capture=once(capture,'        bool atlas;', '        AtlasPage atlas;')
    capture=once(capture,' && atlas && bountyRegion==0',' && atlas == AtlasPage.Bounty && bountyRegion==0')
    capture=once(capture,part(capture,'        void SyncPanel()', '        static void Panel('),
        part(atlas,'        bool TestSeatLocked(', '        bool TickAtlas('))
    add('Capture.cs',capture)

    check=read(PREP/'P73/Check.cs').decode()
    check=once(check,'internal static class Check','internal static partial class Check')
    check=once(check,'        PartialSurvey();','        OptionalCases(); Navigate(); PaceCases();\n        PartialSurvey();')
    check=once(check,'        var book = game.ReadJournal();','        var book = game.ReadJournal();\n        AuditPace(book, where);')
    add('Check.cs',check)
    moves=part(read(PREP/'P28/Verify/SideHuntCheck.cs').decode(),'    static int Axis(','    static void Journey(')
    add('Cases.cs',once(read(PREP/'P90/Cases.cs').decode(),'    // HUNT_INPUT',moves))
    sources.append(HERE/'Probe.cs')


def verify(out, p, pin=PACE):
    manifest=read(p.parent/'candidate.sha256',pin)
    need(listing(files(p))==manifest,'candidate mismatch')
    changes(p,reverse=True)  # preflight both current files before executing the fixture
    try: changes(p)
    except ValueError: pass
    else: raise ValueError('duplicate install accepted')
    release=compile_project(p,out/'release')
    probe=compile_project(p,out/'probe',True)
    result=run(out/'probe','run','Game.dll')
    need(result==read(HERE/'results.txt'),'unexpected replay log')
    after=files(p)
    need(listing(after)==manifest,'probe touched project')
    if pin==PACE:
        path=out/'rollback/Project'
        old=build(after,changes(p,True),path,p)
        need(old==parent(),'wrong rollback')
        need((old|{k:sha(v) for k,v in changes(path).items()})==after,'wrong re-apply')
        print('PASS exact rollback and re-apply plan:',len(old))
    print('PASS',pin,'release',release,'probe',probe,'result',sha(result))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--linked',type=Path,help='optional already merged read-only Project in .agents/tmp')
    ap.add_argument('--pin',help='required hash of the linked parent candidate.sha256')
    args=ap.parse_args()
    if args.linked:
        p=args.linked.absolute()
        need(args.pin and p.resolve()==p and p.is_relative_to(WORK.parent) and p.name=='Project',p)
        WORK.mkdir(exist_ok=True)
        need(WORK.resolve()==WORK,WORK)
        out=Path(tempfile.mkdtemp(prefix='linked-',dir=WORK))
        print(out,flush=True)
        verify(out,p,args.pin)
    else:
        out=stage()
        need(read(out/'changes.patch')==read(HERE/'changes.patch'),'delta patch mismatch')
        need(read(out/'delta.sha256')==read(HERE/'delta.sha256'),'delta hash mismatch')
        verify(out,out/'Project')
