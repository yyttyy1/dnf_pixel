"""Replay settings, migration, and journal against the pinned P74 isolated source."""
import argparse
from pathlib import Path
from runpy import run_path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
source = run_path(str(HERE/'prepare.py'))
from prepare import iso, RT, tree, ROOTS, digest, json_bytes, need, copy, replace_once as once
WORK = source['WORK']
PIN = '4bc4904a07df0f29fe99d92048d0040ada0b80965ccbf9e54763e15301bf1048'
FIXED = 'bcab5d75b997bbcf0cb12dccadd1b7bf1ab251834c728399897b637030a79f88'
legacy = run_path(str(PREP/'P36/Journal/journal.py'))


def events(run, project, files):
    p22 = run_path(str(PREP/'P22/check.py'))['replay']
    dst = run / 'events'
    copy(project,dst,{k:v for k,v in files.items() if k.startswith(RT.as_posix()+'/') and k.endswith('.cs')})
    shell = (PREP/'P22/Offline.cs').read_text('utf8')
    shell = once(shell, 'public object Practice=>null;', 'public object Party; public object Practice=>null;')
    (dst/'Offline.cs').write_bytes(shell.encode() + b'\n' + (HERE/'Menu.cs').read_bytes())
    test = (PREP/'P22/Events.cs').read_text('utf8')
    test = once(test, '            Room();', '''            Room();
            Must(checks==104,"missing P22 events");
            using (var m=new M4Game("远征设置")) m.ExpeditionMenu();''')
    test = once(test, '"PASS P22 "+checks', '"PASS P22 104 checks + P74 "+(checks-105)')
    (dst/'Events.cs').write_bytes(test.encode())
    p22.__globals__.update(WORK=run, HERE=dst)
    p22(dst)
    log = (dst/'replay.log').read_text('utf-8-sig')
    need('PASS P22 104 checks + P74 7 checks' in log, 'missing menu events')
    return 111


def migration(run, project, files):
    sys.path.insert(0,str(PREP.parent/'next/G09'))
    from run import compile_run, fingerprint
    dst = run/'migration'
    fingerprint(project,iso.sha(iso.manifest(files)),dst)
    seed = PREP/'P21/seed.v5.json'
    (dst/seed.name).write_bytes(seed.read_bytes())
    profiles = (PREP/'P30/Checks/Profiles.cs').read_text('utf8')
    profiles = once(profiles, 'closet.Save(0);', 'closet.Load(out _); closet.Save(default);')
    profiles = once(profiles, 'closet.Save(++look);', 'look++; closet.Save(new WardrobeLook(look,look+2));')
    profiles = once(profiles,
        'Check(new WardrobeStore(path).Load(out _) == (slot.Id == sword ? 1 : slot.Id == archived ? 2 : 3), "wardrobe");',
        '''var savedLook = new WardrobeStore(path).Load(out _);
                int expected = slot.Id == sword ? 1 : slot.Id == archived ? 2 : 3;
                Check(savedLook.Bits == expected && savedLook.Tone == expected + 2, "W2 bits and tone");''')
    scenarios = (PREP/'P30/Checks/Scenarios.cs').read_text('utf8')
    scenarios = once(scenarios, 'new DirectoryInfo(".").Parent.Name == "p4-prep-p30"',
        'new DirectoryInfo(".").FullName == @"'+str(dst)+'"')
    scenarios = once(scenarios, '        Recovery();', '        Recovery();\n        Integrated();\n        Outbox();')
    (dst/'Scenarios.cs').write_bytes(scenarios.encode())
    (dst/'Profiles.cs').write_bytes(b'using DnfPixel.Expedition;\n'+profiles.encode()+b'\n'+
        (PREP/'P36/Integrated.cs').read_bytes()+b'\n'+(HERE/'Outbox.cs').read_bytes())
    compile_run(dst,'p74')
    log = (dst/'run.log').read_text('utf-8-sig')
    need('PASS P36 ' in log and 'PASS P74 ' in log, 'missing migrations')
    return dict(checks=int(log.splitlines()[-1].split()[1]), migrated=legacy['migrated'](run,project,files))


def journal(run, project, files):
    return legacy['journal'](project,files,run/'journal-test')


def main():
    checks = {'events':events, 'migration':migration, 'journal':journal}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=WORK/'export/prepared/Project')
    parser.add_argument('--only',choices=checks)
    args = parser.parse_args()
    project = iso.local(args.project)
    pin = digest(iso.plain(project.parent/'candidate.sha256'))
    need(pin in (PIN,FIXED),'Unrecognized prepared source')
    files = source['index'](project.parent/'candidate.sha256',pin)
    need(project.name == 'Project' and tree(project,ROOTS)==files,'Prepared source drift')
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='verify-',dir=iso.local(WORK)))
    print('P74 verify:',run,flush=True)
    report = {'input': pin}
    for key,check in checks.items():
        if not args.only or key==args.only:
            report[key] = check(run,project,files)
    need(tree(project,ROOTS)==files and digest(project.parent/'candidate.sha256')==pin, 'Source mutated')
    source['inputs']()
    (run/'results.json').write_bytes(json_bytes(report))
    print('PASS P74',report,flush=True)


if __name__=='__main__':
    main()
