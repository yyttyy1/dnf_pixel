"""Compile J30's map, town, lobby and live E2 sources at the J43 offline rendering boundary."""
from build import *
import shutil

def probe(case):
    require(case.resolve()==case and case.is_relative_to(WORK) and not (case/'candidate.sha256').exists(),'use a fresh private rebuild')
    j43=j44['j43']
    def compile_pair(folder,*args,**kwargs):
        require(folder==case and args[-1]=='@probe.rsp','unexpected compiler invocation')
        parts=case/'prep'
        rt=case/'Project'/RT
        files=[f for f in sorted((rt/'Adventure').glob('*.cs')) if not (SOURCE/RT/'Adventure'/f.name).exists()]
        files+=sorted((rt/'Features/j28').glob('*.cs'))+sorted((rt/'Eraser').glob('*.cs'))
        files+=[rt/'Features'/f for f in ('lobby/LobbySession.cs','duel/BellRaid.cs','duel/BellLink.cs','lan/LanPeer.cs')]
        files+=[parts/'P13/Checks/RaidPilot.cs',parts/'P15/Verify/ExpeditionFixture.cs',parts/'P16/Checks/RaidProfiles.cs']
        put(case/'Observer.cs',text(rt/'Features/j52/SummonPose.cs').split('namespace DnfPixel.Adventure')[0])
        # Cut only IMGUI drawing methods. Connect/leave, lobby input, combat and activity flags are real.
        m=text(rt/'Features/lobby/LobbyPage.cs').split('        bool LobbyButton(')[0]
        m=m.replace('GUIStyle lobbyField, lobbyHead, lobbyText, lobbyHint, lobbyAction;', '')
        m=m.replace('lobbyAddress, lobbyPort);','lobbyAddress, lobbyPort,"127.0.0.1");')
        m=m.replace('string[] addresses = LanPeer.LocalAddresses();','string[] addresses = new[]{"127.0.0.1"};')
        put(case/'LobbyLogic.cs',m+'    }\n}\n')
        m=text(rt/'Features/duel/CoopDuel.cs').split('        void Block(')[0].replace('GUIStyle text, button;','')
        put(case/'Duel.cs',m+'    }\n}\n')
        edit(case/'Recorder.cs','void CloseLobby(){} void TickLobby(bool allow){}','')
        edit(case/'Recorder.cs','static class Input {','class Font {} static class Application { public static bool runInBackground,isFocused=true; } static class Input {')
        edit(case/'Check.cs','void ToggleSfx() => throw new Exception("Unexpected mute");','int mutes; void ToggleSfx() => ++mutes;')
        shutil.copyfile(HERE/'Probe.cs',case/'J30Probe.cs')
        files+=[case/f for f in ('Duel.cs','LobbyLogic.cs','Observer.cs','J30Probe.cs')]
        with (case/'probe.rsp').open('a',encoding='utf8') as out:
            out.write('\n/main:DnfPixel.Adventure.J30Probe\n')
            for f in files: out.write('"'+str(f)+'"\n')
        paths=[case/k for k in index((case/'compiled.sha256').read_bytes())]+files
        (case/'compiled.sha256').write_bytes(manifest({p.relative_to(case).as_posix():sha(p) for p in paths}))
        run(folder,*args,**kwargs)
    j43.run=compile_pair
    j43.probe(case,dual=True,compile_only=True)
    with (case/'results.txt').open('wb') as out:
        try: run(case,'dotnet','Probe.dll',stdout=out,stderr=-2,timeout=100)
        finally: print(text(case/'results.txt')[-2300:],flush=True)

if __name__=='__main__': raise SystemExit('run build.py for a fresh private rebuild')
