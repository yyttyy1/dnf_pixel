"""Run the WalkJoin pixel test and the Extend15 journal recorder against the solo copy."""
import argparse, os, runpy, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
GAME = HERE.parents[1]/'game'
WALK = GAME/'WalkJoin'
sys.path.insert(0, str(WALK))
import layer
from layer import TMP, need, read, write, manifest, index
from extend import once, ADV

WORK = TMP/'p4-win15walk'
PIN = 'e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f'


def pixels(project, qa):
    refs = manifest(WALK/'evidence.sha256','db5ab5405f8b2ae23c570b6b89c73e82ca14f44f2b9527f4f61b7c2415b9236e')
    for name in ('atlas.py','layer.py','pixels.txt','proportions.png'):
        read(WALK/name, refs[name])
    layer.WORK = WORK
    import atlas
    out = qa/'pixels'
    out.mkdir()
    atlas.scratch = lambda prefix: out
    atlas.inspect(project)
    for name in ('pixels.txt','proportions.png'):
        read(out/name, refs[name])


def adapt(case, sources):
    # Only generated test sources and a private copy of the pace probe are changed.
    cases = case/'Cases.cs'
    text = read(cases).decode()
    text = once(text, 'FerryBoard.Lantern, FerryBoard.Mirror };', 'FerryBoard.Lantern };')
    text = once(text, 'Optional.Length==7', 'Optional.Length==6')
    text = once(text, 'game.TrackJournal(Sail(maps[2])) && world.MarkDoor(4)',
                'game.TrackJournal(Sail(maps[1])) && world.MarkDoor(4)')
    text = once(text, 'foreach (int i in new[]{2,1,0})', 'foreach (int i in new[]{1,0})')
    begin = text.index('                if (i==2)')
    end = text.index('                Key(InputKey.Z);\n                Need(world.FerryAway',begin)
    text = text[:begin]+text[end:]
    text = once(text, 'Optional.Count(t=>t.Done)==3', 'Optional.Count(t=>t.Done)==2 && !game.Sides.State.MirrorBadge')
    text = once(text, 'practice, lock recovery and three keepsakes','lock recovery and two keepsakes')
    text = once(text, 'Load(job,FerryBoard.Mirror);','Load(job,FerryBoard.Mist);')
    text = once(text, 'Task(Sail(maps[2])).CanTrack','Task(Sail(maps[0])).CanTrack && !game.TrackJournal(Sail(FerryBoard.Mirror))')
    cases.write_bytes(text.encode())

    src = GAME/'Pace15/Probe.cs'
    probe = read(src).decode()
    begin = probe.index('            Need(game.Outings(book,JournalGroup.Challenge).Count(')
    end = probe.index('            Need(Snapshot==before && Tree()==tree',begin)
    probe = probe[:begin]+'''            var boats = game.Outings(book,JournalGroup.Challenge)
                .Where(o=>o.Task?.Id.StartsWith("sail:")==true).Select(o=>o.Task.Id).ToArray();
            Need(boats.SequenceEqual(maps.Select(Sail)),"mist and lantern only");
            Need(!world.Ferries.Register(FerryBoard.Mirror,t=>new Boat {trip=t}) && world.Ferries.Count==2,"mirror registered");
            game.DiscoverSailings(false);
            Need(!Optional.Any(t=>t.Id==Sail(FerryBoard.Mirror)) && !game.TrackJournal(Sail(FerryBoard.Mirror)) &&
                !game.HasJournalPin,"mirror listed or pinned");
            for (int i=0;i<maps.Length;i++)
            {
                string target=Sail(maps[i]);
                ui.Start(); ui.Choose(true,o=>o.Task?.Id==target); ui.Act(i==1);
                Need(game.OptionalLead?.Id==target && !game.TrackJournal(Sail(FerryBoard.Mirror)) &&
                    game.OptionalLead?.Id==target,"mirror displaced "+target);
                South(); Sign(true,i); Key(InputKey.Escape); Key(); world.CancelQuayLead(); Home();
            }
''' + probe[end:]
    probe = once(probe, 'mirror preselect','mist + lantern preselect / mirror registration and pin rejected')
    write(case/src.name,probe.encode())
    sources[sources.index(src)] = case/src.name


def journal(project, qa):
    driver = GAME/'Extend15/check.py'
    read(driver,'df9d71691fbdf20a634c4029053276a0bff4f7845115eaddd8e945409e1c3c2b')
    check = runpy.run_path(str(driver))['pace_check']
    env = check.__globals__
    load = env['v'].load
    def solo_probe(path, file):
        tool = load(path,file)
        compile_project = tool['compile_project']
        def compile_solo(p,case,probe):
            # The solo atlas has no TestSeatLocked method. Extract from SetAtlas itself.
            space = compile_project.__globals__
            fixture = space['fixture']
            original = space['read']
            def reader(key):
                raw = original(key)
                if key==p/ADV/'TownAtlas.cs':
                    raw = once(raw.decode(),'        void SetAtlas(',
                        '        bool TestSeatLocked(AtlasPage _) => throw new System.Exception();\n        void SetAtlas(').encode()
                return raw
            space['read'] = reader
            def prepare(p,case,sources):
                fixture(p,case,sources)
                adapt(case,sources)
            space['fixture'] = prepare
            compile_project(p,case,probe)
        tool['compile_project'] = compile_solo
        return tool
    env['v'].load = solo_probe
    # The three-boat baseline contains practice and mirror expectations; use solo results.
    env['read'] = lambda file: read(HERE/'journal.txt' if file==GAME/'Pace15/results.txt' else file)
    check(project,qa)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',choices=('pixels','journal'))
    parser.add_argument('qa',type=Path)
    args=parser.parse_args()
    qa=args.qa.absolute()
    need(qa.resolve(strict=True)==qa and qa.parent.parent==WORK and qa.name.startswith('qa-') and
         qa.parent.name.startswith('ready-'),qa)
    project=qa.parent/'Project'
    need(manifest(qa.parent/'candidate.sha256',PIN)==index(project),'candidate drift')
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
                      **{k:str(qa) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    (pixels if args.task=='pixels' else journal)(project,qa)
