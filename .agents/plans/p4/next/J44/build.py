"""J44: private fixed-seat replay against the signed J26 project. No Unity or live profile."""
import difflib, runpy, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PLAN = HERE.parents[1]
PRE = PLAN/'prep'
TMP = PLAN.parents[1]/'tmp'
WORK = TMP/'p4-j44'
SOURCE = TMP/'p4-j26/Project'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
SEATS = PRE/'P19/SeatCheck/Seats.patch'
sys.path[:0] = [str(HERE.parent/'J43'),str(PRE/'P17')]
import merge, wire
import run as j43
from merge import require, sha, text, put, edit, fingerprint, manifest, digest, index, RT, run, patch

def fixed(case):
    require(sha(SEATS)=='ba55542b0ff7aff672c25d64fa6bacabe2ae4c80486ed06608eb0a740be88394','Seats.patch drift')
    base=case/'prep'
    for n in range(13,20):
        name='P'+str(n)
        for f in (PRE/name).rglob('*.cs'):
            out=base/f.relative_to(PRE)
            out.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(f,out)
    shutil.copytree(PRE/'P17/J43',base/'P17/J43')
    patch(base,SEATS)
    signed=PRE/'P19/SeatCheck/evidence/inputs.sha256'
    require(sha(signed)=='147e1a0a61b54e2feac945dec2a386ededf57045bce6592941d5d3cc9edf5438','fixed seat manifest')
    for key,h in index(signed.read_bytes()).items():
        if key.startswith('P1') and key!='P19/Checks/Driver.cs': require(sha(base/key)==h,key)
    require('string seat0Id, string seat1Id' in text(base/'P17/Runtime/QuayParty.cs'),'seat names')
    wire.HERE=base/'P17'
    return base

def stage(case):
    target=case/'Project'
    data=(SOURCE.parent/'candidate.sha256').read_bytes()
    require(digest(data)==PIN and len(index(data))==2165,'candidate changed')
    require(data==fingerprint(SOURCE,target)==fingerprint(target),'project mismatch')
    print('J26',PIN, '2165 files',flush=True)
    fixed(case)
    parts=case/'prep'
    j29=HERE.parent/'J29'
    require(sha(j29/'P19.patch')=='c418d7d106d9f45279706aadbbb82f107e485521ce54cda72fb6ae84cacd8d0d','J29 delta')
    patch(parts,j29/'P19.patch')
    shutil.copyfile(j29/'Runtime/ExpeditionSettlement.cs',parts/'P15/Runtime/ExpeditionSettlement.cs')
    runpy.run_path(str(HERE.parent/'G10/apply.py'))['apply'](parts)
    wire.wire(target)
    return target

def add(target,src):
    out=target/RT/'Adventure'/src.name.removesuffix('.in')
    require(not out.exists(),out)
    shutil.copyfile(src,out)
    guid=digest(('dnf_pixel:J44:'+out.name).encode())[:32]
    put(out.with_name(out.name+'.meta'),'fileFormatVersion: 2\nguid: '+guid+'\n')

def join(target):
    folder=target/RT/'Adventure'
    for f in sorted((HERE/'Hooks').glob('*.cs.in')): add(target,f)
    edit(folder/'QuayTicket.cs','PartnerConfirmed, FirstWin, Settled;', 'PartnerConfirmed, FirstWin, Settled, MustReturn;')
    edit(folder/'QuayParty.cs','Vote = mine.Vote, Settled = mine.Settled,','MustReturn = First, Vote = mine.Vote, Settled = mine.Settled,')
    party=folder/'QuayParty.cs'
    edit(party,'if (!inside) { ++epoch; member.Confirmed = false; }', '''if (!inside)
            {
                ++epoch;
                waiting = 0;
                foreach (var s in seats) { s.Confirmed = false; s.Vote = QuayExit.None; }
            }''')
    edit(party,'int remaining, landingY;', 'int remaining, landingY, waiting;')
    edit(party,'void Fence()\n        {','void Fence()\n        {\n            waiting = 0;')
    edit(party,'if (!seats[1-t.Seat].Confirmed) return true;', '''if (!seats[1-t.Seat].Confirmed)
            {
                // The guest reserves its build on Open, before the partner has voted.
                if (expected == QuayPhase.Quay && waiting == 0) waiting = LoadDeadlineMs;
                return true;
            }''')
    edit(party,'if (Phase == QuayPhase.Loading && (remaining -= milliseconds) <= 0) Abort();', '''if (Phase == QuayPhase.Loading && (remaining -= milliseconds) <= 0) Abort();
            else if (waiting > 0 && (waiting -= milliseconds) <= 0) Abort();''')
    edit(party,'if (other == QuayExit.None) return true;', '''if (other == QuayExit.None)
            {
                if (choice == QuayExit.Retry) waiting = LoadDeadlineMs;
                return true;
            }''')
    edit(party,'if (member.Vote != QuayExit.None) return false;', '''if (member.Vote != QuayExit.None) return false;
            if (Phase == QuayPhase.Quay && (seats[0].Confirmed || seats[1].Confirmed))
            { Cancel(t); return false; }''')
    client=folder/'QuayEndpoint.cs'
    edit(client,'bool closed, inside;', 'bool closed, inside, requestedOpen;')
    edit(client,'next.Revision < View.Revision)', '''next.Revision < View.Revision ||
                t.Epoch < View.Ticket.Epoch || t.Transfer < View.Ticket.Transfer || next.Landing < View.Landing)''')
    edit(client,'inside = next.InCircle;', 'inside = next.InCircle; requestedOpen = false;')
    edit(client,'else if (!next.Arrived) send(t,QuayCommand.Arrived);', '''else if (!next.Arrived) send(t,QuayCommand.Arrived);
            else if (requestedOpen && next.Phase == QuayPhase.Quay && next.InCircle)
            {
                requestedOpen = false;
                if (inside && world.Near == "summit" && world.PartyEligible && !next.Confirmed &&
                    next.PartnerArrived && next.PartnerConnected) send(t,QuayCommand.Open);
            }''')
    edit(client,'inside = at;', 'inside = at;\n            if (!at) requestedOpen = false;')
    edit(client,'if (inside) send(View.Ticket,gate == QuayMap.Summit ? QuayCommand.Open : QuayCommand.ConfirmRing);', '''if (!inside || !View.PartnerConnected || !View.PartnerArrived || View.Confirmed) return;
            // A fast double tap can precede the NearGate acknowledgement. G10 requires
            // the current, authoritative InCircle. Never upgrade this intent to a newer ticket.
            if (gate == QuayMap.Summit && !View.InCircle) { requestedOpen = true; return; }
            send(View.Ticket,gate == QuayMap.Summit ? QuayCommand.Open : QuayCommand.ConfirmRing);''')
    edit(client,'if (closed || !View.Connected) return;', '''if (closed || !View.Connected) return;
            if (action == QuayCommand.Cancel || action == QuayCommand.Leave || action == QuayCommand.Home) requestedOpen = false;
            if (action == QuayCommand.Retry && (View.MustReturn || View.Phase != QuayPhase.Results || View.Vote != QuayExit.None)) return;''')
    edit(folder/'M4Game.cs','if (TickHomecoming() || TickAtlas())',
         'PumpExpedition(Time.unscaledDeltaTime);\n            if (TickHomecoming() || TickAtlas() || ExpeditionKeys())')
    edit(folder/'M4Game.cs','world?.Party?.Dispose();','StopExpedition();')
    edit(folder/'CampaignHud.cs','if (atlas != AtlasPage.Closed) { DrawAtlas(); return; }',
         'if (atlas != AtlasPage.Closed) { DrawAtlas(); return; }\n                if (world.Party != null) { ExpeditionPanel(); return; }')
    edit(folder/'QuayHud.cs','Panel(276,194,728,320);', '''if (south && CanOfferExpedition && world.PartyEligible && Button(442,524,396,"双人远征 · 打开组队大厅"))
            { RingLobby(); return; }
            Panel(276,194,728,320);''')
    edit(folder/'QuayHud.cs','blocked |= world.AtQuay || world.TravelOpen;',
         'blocked |= world.AtQuay || world.TravelOpen || world.Party != null;')
    edit(folder/'TownAtlas.cs','(page == AtlasPage.Lobby || page == AtlasPage.Sword);',
         '(page == AtlasPage.Lobby && !HasExpedition || page == AtlasPage.Sword);')
    edit(folder/'TownAtlas.cs','if (atlas == AtlasPage.Lobby) CloseLobby();',
         'if (atlas == AtlasPage.Lobby) { if (openingExpedition) StopExpedition(); CloseLobby(); }')
    edit(folder/'TownAtlas.cs','atlas == AtlasPage.Lobby ? "Esc 逐级返回：',
         'atlas == AtlasPage.Lobby && HasExpedition ? "Enter 创建远征，Shift + Enter 加入，Esc 返回。练习不结算奖励。" : atlas == AtlasPage.Lobby ? "Esc 逐级返回：')
    lobby=target/RT/'Features/lobby/LobbyPage.cs'
    edit(lobby,'if (room.Fighting) { room.Return(); Fence(); }',
         'if (openingExpedition) { StopExpedition(); Fence(); }\n                else if (room.Fighting) { room.Return(); Fence(); }')
    edit(lobby,'LobbyBackground(room.Active);','LobbyBackground(room.Active || openingExpedition);')
    edit(lobby,'if (!room.Active) LobbyConnect(!shift);',
         'if (!room.Active && CanOfferExpedition) BeginExpedition(!shift);\n            else if (!room.Active) LobbyConnect(!shift);')
    edit(lobby,'if (LobbyButton(new Rect(40, 283',
         'if (CanOfferExpedition) { ExpeditionLobby(); return; }\n            if (LobbyButton(new Rect(40, 283')
    edit(lobby,'"局域网合作    /    抹平者 · 双钟回响"',
         'CanOfferExpedition ? "双钟远征   /   正式挑战" : "双钟练习   /   不发放奖励"')

def package(target):
    case=target.parent
    old=index((SOURCE.parent/'candidate.sha256').read_bytes())
    final=index(fingerprint(target))
    delta={n:h for n,h in final.items() if old.get(n)!=h}
    require(old.keys()<=final.keys(),'lost file')
    chunks=[]
    for key in sorted(delta):
        a=SOURCE/key
        b=target/key
        if a.exists(): require(key.endswith('.cs'),key)
        # Two J26 map files end in a single CRLF among LF lines. Preserve the exact reverse hunk.
        chunks.extend(difflib.unified_diff(a.read_bytes().decode().splitlines(True) if a.exists() else [],b.read_bytes().decode().splitlines(True),
            fromfile='a/'+key if a.exists() else '/dev/null',tofile='b/'+key))
    put(case/'J44.patch',''.join(chunks))
    (case/'changes.sha256').write_bytes(manifest(delta))
    (case/'map.sha256').write_bytes(manifest(final))
    print('J44 changes',len(delta),len(final),'map',digest(manifest(final)),flush=True)

def link(target):
    case=target.parent
    parts=case/'prep'
    runpy.run_path(str(HERE.parent/'J28/apply.py'))['install'](target,parts)
    j27=HERE.parent/'J27'
    require(sha(j27/'J27.patch')=='98435d3bf4eae8c1600d4b6d0fe16bf173b01ade07cffcee9ec22209c60fb03e','J27 delta')
    patch(target,j27/'J27.patch')
    for k,h in index((j27/'changes.sha256').read_bytes()).items(): require(sha(target/k)==h,k)
    for n in (15,16,19):
        for src in sorted((parts/f'P{n}/Runtime').glob('*.cs')): add(target,src)
    candidate=fingerprint(target)
    (case/'linked.sha256').write_bytes(candidate)
    require(sha(SOURCE.parent/'compile.rsp')=='165a746700c33dafc340152aa37941c80c7605ec8430e55ee465b40a193fbafc','J26 compile options')
    merge.SRC=SOURCE
    merge.compile_campaign(target)
    return candidate

def probe(case):
    # Reuse J43's real WorldDriver, masks, map assets, keyboard boundary and texture recorder.
    def compile_pair(folder,*args,**kwargs):
        require(folder==case and args[-1]=='@probe.rsp','unexpected compiler invocation')
        files=[]
        for file in sorted((HERE/'Checks').glob('*.cs')):
            shutil.copyfile(file,case/file.name)
            files.append(case/file.name)
        parts=case/'prep'
        rt=case/'Project'/RT
        baseline=index((case/'compiled.sha256').read_bytes())
        for f in sorted((rt/'Adventure').glob('*.cs')):
            if not (SOURCE/RT/'Adventure'/f.name).exists() and f.name!='RaidHudUnity.cs': files.append(f)
        files.extend(sorted((rt/'Features/j28').glob('*.cs')))
        files.extend(sorted((rt/'Eraser').glob('*.cs')))
        # Include the real battle observer, excluding only the Unity pose-selection renderer.
        observer=text(rt/'Features/j52/SummonPose.cs').split('namespace DnfPixel.Adventure')[0]
        put(case/'Observer.cs',observer)
        files.extend([rt/'Features/duel/BellRaid.cs',case/'Observer.cs'])
        files.extend([rt/'Features/lan/LanPeer.cs',parts/'P13/Checks/RaidPilot.cs',parts/'P15/Verify/ExpeditionFixture.cs',parts/'P16/Checks/RaidProfiles.cs'])
        with (case/'probe.rsp').open('a',encoding='utf-8') as out:
            out.write('\n/main:DnfPixel.Adventure.J44Probe\n')
            for f in files: out.write('"'+str(f)+'"\n')
        (case/'compiled.sha256').write_bytes(manifest({**baseline,**{p.relative_to(case).as_posix():sha(p) for p in files}}))
        run(folder,*args,**kwargs)
    j43.run=compile_pair
    j43.probe(case,dual=True,compile_only=True)
    with (case/'results.txt').open('wb') as out:
        run(case,'dotnet','Probe.dll',stdout=out,timeout=90)
    print(text(case/'results.txt'),flush=True)

def main():
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve()==WORK,'redirected scratch')
    merge.WORK=WORK
    case=Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(case,flush=True)
    target=stage(case)
    join(target)
    package(target)
    signed=link(target)
    probe(case)
    require(signed==fingerprint(target) and digest(fingerprint(SOURCE))==PIN,'input changed')

if __name__=='__main__': main()
