"""Managed TwinJourney15 two-route replay; all generated files live below p4-twinsummon."""
from pathlib import Path
import os, sys, tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'Win15Ready'))
import ready
import admission
from ready import need, manifest, read, write, once, tools, P4, TMP

OUT = TMP/'p4-twinsummon'
BASE = TMP/'p4-win15walk/ready-ddr9mvch'
PIN = 'e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f'
RT = Path('Assets/Campaign/Runtime')
J25 = P4/'next/J25'
SUM = HERE.parent/'Summon'


def check():
    expected = manifest(HERE.parent/'Win15Walk/candidate.sha256', PIN)
    need(len(expected) == 2065 and expected == ready.checked(BASE, PIN), 'Win15Walk source changed')
    print('PASS source', len(expected), PIN, flush=True)


def fixture(p, case, sources):
    def emit(name, text):
        write(case/name, text.encode())
        sources.append(case/name)

    # Physical keyboard only. Route all world and combat input through the candidate's router.
    keyboard = p/RT/'Input/UnityKeyboardAdapter.cs'
    sources.remove(keyboard)
    keys = read(keyboard).decode()
    for method, field in [('GetKeyDown','Down'),('GetKey','Held')]:
        keys = once(keys, f'UnityEngine.Input.{method}(ToKeyCode(key))', f'Keys.{field}.Contains(key)')
    emit('UnityKeyboardAdapter.cs', keys)
    if case.name=='fixed':
        src = p/admission.KEY
        before=read(src)
        after=admission.adapt(before)
        need(admission.patch(before)==read(HERE/'admission.patch'),'patch drift')
        need(manifest(HERE/'delta.sha256')=={admission.KEY:ready.sha(after)},'wrong projection')
        sources.remove(src)
        emit(src.name,after.decode())
    home = read(p/RT/'Features/finale/Homecoming.cs').decode()
    emit('Homecoming.cs', once(home, 'public sealed partial class M4Game','internal sealed partial class Offline'))
    sources.append(HERE/'Host.cs')
    for src, pin in [(J25/'Echo/EchoPilot.cs', '6e68c2fac437fa966487918841439b175b222b75780c2150365c48853a74576f'),
                     (P4/'prep/P13/Checks/RaidPilot.cs', 'c6c33d4e65600a5f77dfd3493cce7cd7155c39b1a9d330343e9470ba0ad543c8')]:
        read(src, pin)
        sources.append(src)

    # Reuse Summon's exact J25 extraction, omitting the old Check.cs host and all J30 loaders.
    original = read(SUM/'run.py','e84e77d288c3e6b78f8b3f3dfa553c8ca96316d198d55a1386a6bb3c7f0ccd14').decode()
    replay = read(J25/'Replay/Replay.cs', '0091a9c3a76abdc2b94f380e1b86b6af8f4e416a35835c1286b89fa38baf840c').decode()
    def part(a,b): return tools['part'](replay,a,b)
    base = part('using System;', 'namespace DnfPixel.Input') + part('internal sealed partial class Replay','    static int Main')
    base += part('    readonly string job','    Replay(string job') + part('    void Check(bool','    void Load()')
    base += part('    void Milestone','    void Defeat()') + part('    void Run()','    void Fight()')
    base += '''    void Fight()
    {
        if (node=="C1-01") host.Trail();
        Begin("main"); Run();
'''+replay[replay.index('        Check(game.Cleared && !game.Pending && clears==1'):]
    need('retries==0 && locks==0' in original, 'unexpected Summon runner')
    for old,new in [('retries==4 && locks==1','retries==0 && locks==0'),
                    ('        game.Confirm();','        host.Tap(Z);'),
                    ('game.OpenSite(route)','host.Open(route)'),('game.OpenSite("gate")','host.Open("gate")'),
                    ('game.PickSiteRow(1);','LogMenu(game.Objective,1); host.Pick(1);'),
                    ('game.PickSiteRow(index);','LogMenu(title,index); host.Pick(index);'),
                    ('int c=next/9;', 'int c=next/9; Console.WriteLine($"C{c} lv={P.level} xp={XP} wins={battles} claims={next} ready={ready}");')]:
        base = once(base, old, new)
    emit('ReplayBase.cs', '#define FULL\n'+base.replace('UnityKeyboardAdapter.Set(', 'Keys.Set('))
    pilot = read(J25/'Replay/Pilot.cs','17b83d28ac123a1851aa315f91aa295d502b7ac68eb7dd9dcb7c261c0d709cb5').decode()
    emit('Pilot.cs', '#define FULL\n'+once(pilot,'mage && route=="clock"','mage'))

    s = read(SUM/'Summon.cs','bac19582a1d59140fab741566a08fa9fae994b78f0242d5c09b484156473028a').decode()
    s = s[:s.index('namespace DnfPixel.Adventure')] + s[s.index('internal sealed partial class Replay'):]
    s = s[:s.index('    readonly string root')] + s[s.index('    string Hash =>'):]
    s = s[:s.index('            if(!resume)')] + '            Journey();\n'+s[s.index('            Finish();'):]
    for old,new in [('UnityEngine.Time.unscaledDeltaTime=1f/120;', ''),('Project/Assets/Data','Assets/Data'),
                    ('stage="j30"','stage="win15walk"; scenario=args[2]'),('r.Play(args[1]=="continue");','r.Play();'),
                    ('void Play(bool resume)','void Play()'),('!File.Exists(r.SavePath(CharacterRoster.Original))','Sword(r,station)'),
                    ('host.Map.Party==null', 'host.Map.Party==null && !game.Sides.Pending'),
                    ('Grow(); host.Cross();','Grow(); Projection(); if(Direct) { EnterSummit(); return; } host.Cross();'),
                    ('host.ExitDoor(i);','host.ExitDoor(i); Projection();'),
                    ('host.Cross(); host.Door(QuayMap.Summit); Summit();','EnterSummit();'),
                    ('P.echo.Wins==4 && P.echo.Used(P.activePresetId)==2','P.echo.Wins==(Direct?0:4) && P.echo.Used(P.activePresetId)==(Direct?0:2)'),
                    ('WriteLine($"gate,{title}', 'WriteLine($"{game.ActiveSite},{title}'),
                    ('Console.WriteLine($"solo commands=', 'Check(count>0 && petHits>0,"solo summon"); Console.WriteLine($"solo commands=')]:
        s = once(s,old,new)
    emit('Summon.cs',s.replace('UnityKeyboardAdapter.Set(', 'Keys.Set('))


def main():
    check()
    need(OUT.resolve()==OUT,OUT)
    OUT.mkdir(exist_ok=True)
    dest=Path(tempfile.mkdtemp(prefix='replay-',dir=OUT))
    print(dest,flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
                      **{k:str(dest) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    for build_name, scenarios in [('original',('direct','repro')),('fixed',('fixed',))]:
        build=dest/'managed'/build_name
        tools['compile_project'](BASE/'Project',build,fixture)
        for scenario in scenarios:
            for route in ('bridge','clock'):
                print(scenario,route,flush=True)
                case=dest/scenario/route
                for key in ['Assets/Data/Campaign.json']+['Assets/Resources/TownV02/'+k+'.bytes' for k in (
                        'broken','repaired','Quay/bell_quay_objects','Quay/bell_quay_walkmask')]:
                    tools['copy'](BASE/'Project'/key,case/key)
                for mode in (('start',) if scenario=='repro' else ('start','restart')):
                    log=tools['run'](case,mode,build/'Game.dll',route,mode,scenario)
                    need(('PASS '+route+' '+mode+' System.Net=0').encode() in log,'missing completion')
    check()
    print('PASS',dest)


if __name__=='__main__': main()
