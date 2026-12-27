"""Managed, offline voyage replay. No editor, Player or existing user profile."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
TMP = P4.parents[1] / 'tmp'
SOURCE = TMP / 'p4-win15walk/ready-ddr9mvch/Project'
INDEX = HERE.parent / 'Win15Walk/candidate.sha256'
PIN = 'e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f'
WORK = TMP / 'p4-twinmist'

for k, pin in {
    'game/V13/check.py': '07d2601dddb67fd48a6cd51d6f62d2c51588cf353d3a347ac4bdbd2cce45cfbe',
    'game/V13/join.py': 'b69ad009d783a8789eb48fe72a6ce26fe42d14c3ef6c0726bc4bbbfeec9a1394',
    'game/V13/Voyage.cs': 'f4222385e198dafedc054bb6cde3959fc44fcaa0165af6f8b56aa8bfddd866e7',
    'prep/P15/Verify/ExpeditionFixture.cs': 'e6f79b613f3746b7e81f7140128ffcd8e07c2c009c21cba74f69bfd06013c062',
    'prep/P83/Verify/Replay.cs': '43c57f775bfd9ea88152504651d16a422450e06a84c4d2eb1f25d17a5c1c1447',
    'game/V13/matrix.csv': 'b4b92a0c380a8731c8e34b6676b255e3c80ffc97bcf8da175bca08e2443e7e88',
}.items():
    if hashlib.sha256((P4 / k).read_bytes()).hexdigest() != pin:
        raise ValueError('fixture changed: ' + k)

sys.path.insert(0, str(P4 / 'game/V13'))
import check as v13
from join import manifest, read, write, files, need, once, sha


def verify():
    expected = manifest(INDEX, PIN)
    need(len(expected) == 2065 and SOURCE.resolve(strict=True) == SOURCE and files(SOURCE) == expected,
         'Win15Walk candidate mismatch')
    print('Win15Walk', len(expected), PIN, flush=True)


def replay(t):
    t = once(t, 'root=Path.GetFullPath("trip-"+index);', '''
        string mock = Path.GetFullPath("trip-"+index);
        root=CampaignDataFolder.Open(Directory.CreateDirectory("install/Campaign_Data").FullName,
            Directory.CreateDirectory(mock+"/DuskBell/TwinJourney15").FullName,false);
        if (reopen)
        {
            Need(CampaignDataFolder.UpgradeAdventures(root,Config,15)==null,"duplicate upgrade");
            var saved=new CharacterRoster(root);
            seat=saved.Selected; path=saved.SavePath(seat);
            backup=Directory.GetDirectories(Path.GetDirectoryName(root),"CampaignProfile.before-v15-*").Single();
            Before=File.ReadAllText(root+".before.txt"); After=File.ReadAllText(root+".after.txt");
            Setup(); CheckJournal();
            Need(saved.Get(seat).ClassId==job && Profile==After && Page.FerryLamp && !game.Pending,"cold reopen");
            return;
        }''')
    hook = v13.part(t, '        void DrawMist(', '        mixer.Update(')
    t = once(t, hook, '''        M4Game.ReplayFerries(game,world,keys);
        Need(world.Ferries.Count==2 && world.Ferries[0].Id==FerryBoard.Mist &&
            world.Ferries[1].Id==FerryBoard.Lantern,"real solo routes");
''')
    t = once(t, v13.part(t, '        world.Nav.Move(', '        Need(world.Near=='), '        Go(846,602);\n')
    t = once(t, 'world.Ferries.Count==1', 'world.Ferries.Count==2')
    t = once(t, 'Frame(); Frame(button:Interact); Hold(4);', '''Frame(); Need(world.FerryRow==0,"mist preselection");
        Tap(MoveDown); Need(world.FerryRow==1,"alternate ferry");
        Tap(MoveUp); Need(world.FerryRow==0,"night ferry");
        Frame(button:Interact); Hold(4);''')
    t = once(t, 'restarted.Confirm();', 'PressRetry(restarted,root);')
    # New loadouts take the normal automatic award. Old ones exercise two writer-lock windows.
    t = once(t, 'using(var fence=first?', 'bool block=first && !fresh;\n        using(var fence=block?')
    t = once(t, 'if(first)\n            {\n                Tap(Pause);', 'if(block)\n            {\n                Tap(Pause);')
    t = once(t, 'if(first && sum) ResumeCopy();', 'if(block && sum) ResumeCopy();')
    t = once(t, 'if(first) Tap(Interact);', 'if(block) Tap(Interact);')
    t = once(t, 'Need(crew.Lost &&', 'crewLoss=crew.Tick;\n            Need(!game.Pending && !Page.MistSail && crew.Lost &&')
    t = once(t, 'Need(old.Result==PilotResult.Defeat', 'pilotLoss=old.Pilot.Tick;\n            Need(!Page.MistSail && old.Result==PilotResult.Defeat')
    t = once(t, '        string row=$"{job}', '''        string mode=!first?"dedup":!block?"normal":sum?"profile-lock":"receipt-lock";
        voyageFacts=$"{(cable?"cable":"reed")},{signal},{crewLoss},{pilotLoss},{voyage.Attempt},{p.Result},{shifted},{backs},{mode},{lamp},{world.Quay.X},{world.Quay.Y}";
        string row=$"{job}''')
    t = once(t, 'public static void Main()\n    {', 'public static void Main(string[] args)\n    {\n        Begin(args);')
    t = once(t, v13.part(t, '            run.CheckDiscovery();', '        Need(Closed=='), '''            if (!reopen) { run.CheckDiscovery(); run.Abort(); run.CheckTracking(); }
            run.RouteRun((index%2==0)!=reopen,!reopen);
            run.ReturnAndRead();
            run.Reload();
        }
''')
    t = once(t, 'Closed==index*4', 'Closed==index*(reopen?1:3)')
    t = once(t, 'File.WriteAllLines("matrix.csv",Rows);', '''File.WriteAllLines(args[0]+".csv",Rows);
        File.WriteAllLines(args[0]+"-trace.csv",Crossings);''')
    return t


def voyage(t):
    t = once(t, '&& world.LeaveQuay(),"cancel board and return");', ',"cancel board"); Home();')
    t = once(t, 'retry.Confirm();', 'PressRetry(retry,resumed);')
    need(t.count('Single(t=>t.Id.StartsWith("sail:"))') == 2, 'journal lookups')
    return t.replace('Single(t=>t.Id.StartsWith("sail:"))', 'Single(t=>t.Id==Night)')


def prepare(p, case, sources):
    v13.matrix(p, case, sources)
    sources.append(HERE / 'Crossing.cs')
    for src, count in [(case / 'Replay.cs', 4), (P4 / 'game/V13/Voyage.cs', 2)]:
        # Same six versioned calls as Merge14 + Join15/verify15.night, on the synthetic profiles only.
        text = read(src).decode()
        need(text.count(',13)') == count, src)
        text = text.replace(',13)', ',15)')
        text = once(text, 'q.Move(0,164-q.Y); q.Move(408-q.X,0);', 'Go(408,164);')
        text = (replay if count == 4 else voyage)(text)
        for direct in ('.Confirm(', '.FinishSolo(', '.ResolveCrew(', '.ResolvePilot(', '.Recorded(', '.TryOpen(', '.Move('):
            need(direct not in text, 'unexpected shortcut: ' + direct)
        dst = case / ('Night' + src.name)
        write(dst, text.encode())
        sources[sources.index(src)] = dst


def receipts(case):
    result = {}
    for i in range(1, 9):
        folder = case / f'trip-{i}/DuskBell/TwinJourney15/CampaignProfile'
        need(read(folder / 'adventures.version') == b'v15' and not list(folder.rglob('*.pending*')), folder)
        entries = [f for f in folder.rglob('save.json*') if f.is_file()]
        need(len(entries) == (2 if i <= 4 else 4), 'unexpected save count')
        for f in entries:
            result[f.relative_to(case).as_posix()] = sha(read(f))
    return result


def combine(case, suffix):
    a,b = [read(case / (phase + suffix + '.csv')).splitlines(keepends=True) for phase in ('first','reopen')]
    need(a[0] == b[0] and len(a) == len(b) == 9, 'missing rows')
    return a[0] + b''.join(x+y for x,y in zip(a[1:],b[1:]))


def main():
    verify()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve(strict=True) == WORK, WORK)
    out = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(out, flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1', REPLAY_REFS=str(v13.ENGINE),
                      **{k: str(out) for k in ('USERPROFILE', 'LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP', 'DOTNET_CLI_HOME')})
    case = out / 'matrix'
    v13.compile_project(SOURCE, case, prepare)
    before = v13.run(case, 'first', 'Game.dll', 'first')
    recorded = receipts(case)
    after = v13.run(case, 'reopen', 'Game.dll', 'reopen')
    need(recorded == receipts(case), 'main save or backup changed on replay')
    matrix = combine(case, '')
    write(out / 'matrix.csv', matrix)
    write(out / 'crossings.csv', combine(case, '-trace'))
    need(matrix == read(P4 / 'game/V13/matrix.csv'), 'combat regression versus V13')
    verify()
    compiled = read(case / 'compile.rsp').count(b'.cs"')
    warnings = read(case / 'compile.log').count(b'CS0169')
    checks = [f'Win15Walk 2065 {PIN} before + after',
              f'Managed compile: {compiled} sources incl. probes, {warnings} CS0169',
              f'First: {before.decode().strip().splitlines()[-1]}',
              f'Cold reopen: {after.decode().strip().splitlines()[-1]}',
              f'{len(recorded)} save.json / save.json.bak files unchanged on replay',
              f'V13 matrix exact match {sha(matrix)}']
    write(out / 'checks.txt', ('\n'.join(checks)+'\n').encode())
    for name in ('checks.txt','matrix.csv','crossings.csv'):
        if (HERE / name).is_file(): need(read(HERE / name)==read(out / name),name)
    print('PASS', out)


if __name__ == '__main__':
    main()
