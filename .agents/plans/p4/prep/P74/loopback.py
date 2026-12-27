"""Reproduce and verify joining E2 while the host and guest both have the settings overlay up."""
from pathlib import Path
import argparse
import os
import subprocess
import tempfile
import sys

sys.dont_write_bytecode = True
from verify import source, iso, tree, need, copy, digest, once, RT, HERE, WORK, ROOTS, PIN

J30 = WORK.parent/'p4-j30'
PROBE = '7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba'


def stage(run, project, files):
    replay = source['index'](J30/'compiled.sha256', PROBE)
    copy(J30,run,{k:v for k,v in replay.items() if not k.startswith('Project/')})
    keys = {k.removeprefix('Project/') for k in replay if k.startswith('Project/')}
    keys.update((RT / n).as_posix() for n in ('Adventure/JournalTasks.cs','Features/bounty/BountyBook.cs'))
    keys.update(k for k in files if k=='Assets/Data/Campaign.json' or k.startswith('Assets/Resources/TownV02/') and
                k.endswith(('.bytes','.png')))
    copy(project,run/'Project',{k:files[k] for k in keys})
    # Follow J30's renderer boundary, but take the lobby controls from this P74 project.
    lobby = (project/RT/'Features/lobby/LobbyPage.cs').read_text('utf8').split('        bool LobbyButton(')[0]
    lobby = once(lobby,'GUIStyle lobbyField, lobbyHead, lobbyText, lobbyHint, lobbyAction;', '')
    lobby = once(lobby,'lobbyAddress, lobbyPort);','lobbyAddress, lobbyPort,"127.0.0.1");')
    lobby = once(lobby,'string[] addresses = LanPeer.LocalAddresses();','string[] addresses = new[]{"127.0.0.1"};')
    (run/'LobbyLogic.cs').write_bytes((lobby+'''        void OpenPreferences() { settingsOpen=true; Fence(); }
    }
}
''').encode())
    path = run/'J30Probe.cs'
    test = once(path.read_text('utf8'),'                    Check(p.openingExpedition,"lobby connect "+p.expedition.Status);',
        '''                    Check(p.openingExpedition,"lobby connect "+p.expedition.Status);
                    p.Frame(); p.Frame(InputKey.F1);
                    Check(p.openingExpedition && p.settingsOpen,"F1 during connect");''')
    test = once(test,'                Stable(QuayPhase.Lobby);\n                var ids=',
        '''                for(int i=0;i<1400 && pair.Any(p=>p.world.Party==null);i++)
                {
                    Tick();
                    Check(pair.All(p=>p.openingExpedition || p.world.Party!=null),"connection dropped under F1");
                    if(i%32==0) Thread.Sleep(1);
                }
                Check(pair.All(p=>p.world.Party!=null),"join blocked by settings");
                foreach(var p in pair)
                {
                    UnityKeyboardAdapter.Down=InputKey.Enter;
                    Check(p.settingsOpen && !p.ExpeditionKeys() && !p.world.Party.View.Ready,"leaked menu confirmation");
                    UnityKeyboardAdapter.Down=InputKey.None;
                    p.settingsOpen=false; p.Fence(); p.Frame();
                }
                Stable(QuayPhase.Lobby);
                var ids=''')
    path.write_bytes(test.encode())
    (run/'Probe.runtimeconfig.json').write_bytes(iso.json_bytes({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}))


def exercise(run, expect_failure):
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe',
            '/main:DnfPixel.Adventure.J30Probe','/out:Probe.dll']
    args.extend(f'/r:"{f}"' for f in sorted(refs.glob('*.dll')))
    args.extend(f'"{f}"' for f in sorted(run.rglob('*.cs')))
    (run/'probe.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    env = dict(os.environ,TEMP=str(run),TMP=str(run),DOTNET_CLI_HOME=str(run),DOTNET_NOLOGO='1')
    for name, cmd in [('build',[csc,'/noconfig','@probe.rsp']),('run',['Probe.dll'])]:
        p = subprocess.run(['dotnet',*cmd],cwd=run,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=55)
        (run/(name+'.log')).write_bytes(p.stdout)
        log = p.stdout.decode('utf8','replace')
        print(log[:1350],flush=True)
        if name=='run' and expect_failure:
            need(p.returncode and 'connection dropped under F1' in log,'Did not reproduce expected disconnect')
            return
        p.check_returncode()
    need(log.count('host swap, 2 wins, 2 resumes, 2 first rewards')==3 and '127.0.0.1 TCP; E2; v6' in log,'Missing pair')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=WORK/'export/prepared/Project')
    args = parser.parse_args()
    project = iso.local(args.project)
    files = source['index'](project.parent/'candidate.sha256',PIN)
    need(tree(project,ROOTS) == files,'Source drift')
    run = Path(tempfile.mkdtemp(prefix='pair-',dir=iso.local(WORK)))
    print(run,flush=True)
    for mode in ('before','after'):
        dest = run/mode
        stage(dest,project,files)
        if mode=='after':
            source['base'].WORK = run
            source['base'].patch(dest/'Project',HERE/'Join.patch')
        exercise(dest,mode=='before')
    need(tree(project,ROOTS)==files and digest(project.parent/'candidate.sha256')==PIN,'Project drift')


if __name__=='__main__':
    main()
