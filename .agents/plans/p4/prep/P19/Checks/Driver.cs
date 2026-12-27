using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;
using static DnfPixel.Expedition.QuayCommand;

// Two independent local profiles; the guest only reads its own accepted P14 snapshot. No direct
// writes to simulated state: movement/skills use the mask, all other intents go through Request.
sealed class Driver
{
    static CombatConfig config;
    static StreamWriter matrix, trace;
    const string Rules = "raid-v1", Version = "0.9-p19";
    readonly string id, condition;
    readonly string[] jobs = new string[2], loadouts = new string[2];
    readonly ExpeditionOwner[] owners = new ExpeditionOwner[2];
    readonly ProgressionService[] services = new ProgressionService[2];
    readonly ExpeditionLink[] links = new ExpeditionLink[2];
    readonly RaidHudCanvas canvas = new RaidHudCanvas();
    readonly RaidHudKeys labels = new RaidHudKeys();
    readonly ExpeditionLedger ledger;
    readonly int[] first = new int[2], phases = new int[2], previous = new int[2];
    readonly int rtt, jitter;
    ExpeditionLoop loop;
    ExpeditionSession room;
    ExpeditionView guest;
    RaidBuildLock guestGuard;
    ExpeditionLink H => links[0];
    ExpeditionLink G => links[1];
    ExpeditionView V(int seat) => seat == 0 ? room.Local : guest;
    int losses, wins, returns, hud, drops, replays, ticks;
    string Root(int seat) => Path.Combine(id, owners[seat].PlayerId);

    static int Main(string[] args)
    {
        CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        using var summary = matrix = new StreamWriter("matrix.csv") { AutoFlush = true };
        using var details = trace = new StreamWriter("trace.csv") { AutoFlush = true };
        matrix.WriteLine("case,host,guest,hostClass,guestClass,rtt,jitter,minTicks,maxTicks,meanTicks,bursts,starts,losses,wins,returns,reconnects,hostFirst,guestFirst,ackRetry,shared,hud,hostSeq,guestSeq,guestSeenHost,guestSeenSelf,result");
        trace.WriteLine("case,event,seat,owner,run,phase,map,x,y,transfer,epoch,tick,hostSeq,guestSeq,state,step,elapsed,boss,hp,mp,swaps,saves,damage,claim,receiptKey");
        int covered = 0, failed = 0;
        foreach (string team in new[] { "SS", "SM", "MM" })
        foreach (int host in new[] { 0, 1 })
        foreach (string mode in new[] { "normal", "rtt120", "jitter", "drop", "returns" })
        {
            if (args[1] != "all" && args[1] != mode || args[0] == "smoke" && (team != "SM" || host != 0)) continue;
            ++covered;
            string name = $"{team}-{host}-{mode}";
            try { new Driver(team, host, mode, name).Run(); }
            catch (Exception e)
            {
                Console.WriteLine($"FAIL {name}: {e.Message}");
                File.WriteAllText(name+".error.txt", e.ToString());
                matrix.WriteLine(name+new string(',',25)+"FAIL");
                ++failed;
            }
        }
        Console.WriteLine($"P19 passed={covered-failed}/{covered}");
        return covered > 0 && failed == 0 ? 0 : 1;
    }

    Driver(string team, int host, string mode, string name)
    {
        id = name;
        condition = mode;
        rtt = mode == "rtt120" || mode == "jitter" ? 120 : 0;
        jitter = mode == "jitter" ? 35 : 0;
        ledger = new ExpeditionLedger(Path.Combine(id,"journal"));
        for (int i = 0; i < 2; i++)
        {
            int person = i ^ host;
            jobs[i] = team[person] == 'S' ? "swordsman" : "summoner";
            owners[i] = new ExpeditionOwner("player"+person, new string((char)('1'+person),32));
            var p = RaidProfiles.Create(new ProgressionCatalog(config), jobs[i], person == 0 ? "A" : "B");
            p.materials.Add(new MaterialStack { itemId = WorldService.KeyMaterial, quantity = 1 });
            services[i] = ExpeditionFixture.Open(config, Root(i), owners[i], jobs[i], p);
            loadouts[i] = RaidBuildLock.Pack(services[i].Profile);
            links[i] = new ExpeditionLink(i == 0, Version, Rules, owners[i].PlayerId,
                loadouts[i], ExpeditionIntent.Mask, ExpeditionIntent.Taps);
        }
    }

    void Check(bool ok, string what)
    {
        if (!ok) throw new InvalidOperationException($"{what} tick={ticks} phase={room?.Party.Phase}/{guest?.Quay.Phase} " +
            $"step={room?.Frame?.Step} elapsed={room?.Frame?.Elapsed} {room?.Frame?.Failure} {H.Error}/{G.Error}");
    }

    void Log(string action, int i, string claim = "")
    {
        var v = V(i); var q = v.Quay; var f = v.Battle; var s = f?.Seats[i]; var l = links[i];
        trace.WriteLine(string.Join(",", id, action, i, owners[i].PlayerId, q.RunId, q.Phase, q.MapId,
            q.X, q.Y, q.Ticket.Transfer, q.Ticket.Epoch, l.Tick, l.HostSequence, l.GuestSequence,
            f?.State, f?.Step, f?.Elapsed, f?.BossHp, s?.Hp, s?.Mp, s?.Swaps, s?.Saves, s?.CoreDamage, claim,
            ExpeditionReceipt.Read(v.Receipt)?.ClaimKey));
    }

    void Observe(int i)
    {
        var v = V(i);
        var f = v?.Battle;
        if (f == null || v.Quay.Phase != QuayPhase.Battle || f.State != TrialState.Fighting) return;
        int bit = 1 << f.Step;
        if ((phases[i] & bit) != 0) return;
        Check(phases[i] == bit-1, "stage order");
        phases[i] |= bit;
        Log("stage",i);
        Draw(i);
    }

    void Draw(int i)
    {
        V(i).Draw(links[i], labels, i == 0 ? 1280 : 960, i == 0 ? 720 : 540, canvas);
        Check(canvas.Commands.Count > 0, "HUD");
        ++hud;
    }

    void Tick(int a = 0, int b = 0)
    {
        ++ticks;
        loop.Tick(a,b);
        Check(!H.Closed && !G.Closed && G.HostSequence <= H.HostSequence && G.GuestSequence <= H.GuestSequence,
            "peer state/sequence");
        Observe(0);
    }

    void Wait(Func<bool> until, string why, int budget = 400)
    {
        for (int i = 0; !until() && i < budget; i++) Tick();
        Check(until(), why);
    }

    void Sync(int count, string why)
    {
        int denied = room.Rejected;
        Wait(() => room.Accepted == count || room.Rejected > denied, why+" request");
        Check(room.Accepted == count, why+" rejected");
        long min = room.Party.Snapshot(1).Revision;
        Wait(() => guest?.Quay.Revision >= min && !G.WaitingRelease && !H.WaitingRelease, why+" snapshot");
        Check(guest.Quay.MapId == room.Party.MapId && guest.Quay.Phase == room.Party.Phase, why+" map");
        for (int i=0;i<2;i++) Log(why, i);
    }

    void Both(QuayCommand command)
    {
        int next = room.Accepted + 2;
        Check(room.Local.Send(H,command) && guest.Send(G,command), command+" queue");
        Sync(next, command.ToString());
    }

    void Gather()
    {
        Both(Ready); Both(NearRing); Both(ConfirmRing);
        Check(room.Party.TargetMap == QuayParty.Pier, "missing destination");
        Both(Loaded); Both(Arrived);
        Check(guest.Quay.MapId == QuayParty.Pier && guest.Quay.X == 344 && room.Local.Quay.X == 296,
            "pier landing");
        Both(NearGate); Both(Open);
    }

    void Drop(string when)
    {
        string run = H.RunId;
        int before = room.Frame.Elapsed, starts = room.Starts;
        loop.Drop();
        ++drops;
        for (int i=0;i<24;i++) Tick();
        Check(G.Reconnect(), "reconnect");
        Wait(() => G.Joined && H.Joined && !G.WaitingRelease && !H.WaitingRelease &&
            guest.Quay.Ticket.Epoch == room.Party.Ticket(1).Epoch, "new ticket");
        int next = room.Accepted + 1;
        Check(guest.Send(G,Arrived), "rejoin");
        Sync(next, when);
        Check(G.RunId == run && H.RunId == run && room.Frame.Elapsed >= before && room.Starts == starts &&
            room.Resumes == drops && guest.Quay.Arrived, "rejoin reset");
    }

    int Keys(int i)
    {
        var v = V(i);
        if (v.Quay.Phase != QuayPhase.Battle) return 0;
        int bits = ExpeditionIntent.Encode(RaidPilot.Next(v.Battle, i), v.Slots);
        int edges = bits & ~(previous[i] & ExpeditionIntent.Taps);
        previous[i] = bits;
        return edges;
    }

    void ResetTape()
    {
        phases[0] = phases[1] = previous[0] = previous[1] = 0;
    }

    void Battle(bool win)
    {
        Check(room.Party.Phase == QuayPhase.Battle && G.RunId == H.RunId && H.RunId == room.Party.RunId,
            "battle did not start");
        Check(services.All(s => s.ActiveAdventures == 1), "both local rosters must be locked");
        // A file at the journal directory prevents any durable win. The authority must expose
        // neither receipt until this lock is released, and must not create another encounter.
        using var blocker = condition == "drop" && win ? new FileStream(Path.Combine(id,"journal"),
            FileMode.CreateNew, FileAccess.Write, FileShare.None, 1, FileOptions.DeleteOnClose) : null;
        bool blocked = false;
        for (int i = 0; i < 6000 && room.Party.Phase == QuayPhase.Battle; ++i)
        {
            if (condition == "drop" && win && drops == 0 && room.Frame.Step == 1)
            {
                Drop("fight-reconnect");
                previous[1] = 0;
            }
            Tick(win ? Keys(0) : 0, win ? Keys(1) : 0);
            if (room.JournalBlocked && !blocked)
            {
                Wait(() => guest.Battle?.State == TrialState.Cleared, "await blocked result");
                Check(blocker != null && guest.Receipt == null && room.Local.Receipt == null &&
                    guest.Quay.Phase == QuayPhase.Battle && room.Party.Phase == QuayPhase.Battle, "premature award");
                for (int seat=0;seat<2;seat++) Log("journal-blocked",seat);
                blocked = true;
                blocker.Dispose();
            }
        }
        Check(blocked == (blocker != null), "journal fault not exercised");
        Wait(() => guest.Quay.Phase == room.Party.Phase && guest.Battle?.State == room.Frame.State,
            "terminal frame");
        for (int i=0;i<2;i++) { Log("terminal",i); Draw(i); }
        Check(room.Frame.State == (win ? TrialState.Cleared : TrialState.Failed) &&
            ExpeditionJson<RaidFrame>.Write(room.Frame) == ExpeditionJson<RaidFrame>.Write(guest.Battle),
            "terminal mismatch");
        if (!win)
        {
            losses++;
            Check(room.Party.Phase == QuayPhase.Results && owners.All(o => !ledger.Undelivered(o).Any()) &&
                services.All(s => !s.Profile.world.worldFlags.Contains(TrialGate.CompletionFlag)), "failed run paid");
            return;
        }
        wins++;
        Check(phases[0] == 63 && phases[1] == 63 && guest.Battle.Seats.All(s => s.Swaps == 2 && s.CoreDamage > 0),
            "missing stage/contribution");
        Check(room.Party.Phase == QuayPhase.Settlement && owners.All(o => ledger.Undelivered(o).Count()==1),
            "missing durable ticket");
    }

    ProgressionService Reload(int i) => ExpeditionFixture.Reload(config, Root(i), owners[i], jobs[i]);

    void Settle()
    {
        if (condition == "drop") Drop("unwritten-reconnect");
        string run = H.RunId;
        int next = room.Accepted + 2;
        for (int i=0;i<2;i++)
        {
            string ticket = V(i).Receipt;
            Check(ticket == ledger.Pending(run,owners[i]) && ledger.Confirms(owners[i],ticket), "ticket");
            var result = V(i).Claim(links[i],services[i],owners[i], i == 0 ? room : null);
            Check(result == (wins == 1 ? ExpeditionClaim.FirstWin : ExpeditionClaim.AlreadyCompleted), "claim: "+result);
            if (result == ExpeditionClaim.FirstWin) ++first[i];
            Log("claim",i, result.ToString());
            if (i == 1 && condition == "drop")
            {
                Drop("unconfirmed-reconnect");
                services[i] = Reload(i);
                Check(guest.Receipt == ticket && guest.Claim(G,services[i],owners[i]) == ExpeditionClaim.AlreadyCompleted,
                    "replayed payout");
                next++;
                replays++;
            }
            Check(V(i).Confirm(links[i],services[i],result), "ACK queue");
        }
        Sync(next, "ACK");
        Check(owners.All(o => ledger.Pending(run,o)==null && !ledger.Undelivered(o).Any()), "ACK outstanding");
        if (wins > 1) Both(Home);
        Check(room.Party.TargetMap == QuayParty.Town, "no return");
        Both(Loaded); Both(Arrived);
        Check(room.Party.Phase == QuayPhase.Lobby && guest.Quay.MapId == QuayParty.Town &&
            guest.Quay.RunId == null && guest.Battle == null && room.Local.Battle == null, "return");
        ++returns;
        for (int i=0;i<2;i++)
        {
            var s = Reload(i);
            Check(V(i).Quay.FirstWin == (wins == 1) && V(i).Quay.X == (wins == 1 ? 720 : 782) &&
                V(i).Quay.Y == (wins == 1 ? 728 : 602), "landing");
            Check(s.Profile.classId == jobs[i] && s.Profile.level == 50 && s.Profile.world.worldFlags.Count(x =>
                x == TrialGate.CompletionFlag) == 1 && s.Profile.world.claimedWorldRewards.Count(x =>
                x.StartsWith("expedition.v1.",StringComparison.Ordinal)) == 1 && s.MaterialCount(WorldService.KeyMaterial) == i &&
                s.Profile.world.landmarkChoice == (i == 0 ? "bridge" : "unselected") && services[i].ActiveAdventures == 0 &&
                RaidBuildLock.Pack(s.Profile) == loadouts[i], "disk ledger/gear");
            Log("reload",i,"once");
        }
    }

    void Run()
    {
        using var session = room = new ExpeditionSession(H,id,Rules,1,config,services[0],owners[0],owners[1],ledger);
        using var network = loop = new ExpeditionLoop(H,G,rtt,jitter);
        G.SnapshotReceived = _ => {
            guest = ExpeditionView.FromGuest(G);
            Check(guest != null, "guest snapshot decode");
            if (guest.Quay.Phase == QuayPhase.Battle)
            {
                guestGuard ??= guest.BindGuest(G,Rules,new ProgressionCatalog(config),services[1],loadouts[1]);
                Check(guestGuard != null, "guest lock");
            }
            else { guestGuard?.Dispose(); guestGuard = null; }
            Observe(1);
        };
        Check(loop.Open(id), "handshake");
        Check(H.PeerId == owners[1].PlayerId && G.PeerId == owners[0].PlayerId, "roster");
        Check(room.Local.RepairBridge(H) && guest.RepairBridge(G), "shared request");
        Sync(2,"bridge");
        Wait(() => guest.Deliveries == 1, "shared update");
        Check(room.SharedRequests == 2 && services[0].MaterialCount(WorldService.KeyMaterial) == 0 &&
            services[1].MaterialCount(WorldService.KeyMaterial) == 1, "shared cost");
        Gather();
        Battle(false);
        string failed = H.RunId;
        ResetTape();
        Both(Retry);
        Check(H.RunId != failed, "retry must create a fresh run");
        int rounds = condition == "returns" ? 3 : 1;
        for (int i=0;i<rounds;i++)
        {
            if (i != 0) { ResetTape(); Gather(); }
            Battle(true);
            Settle();
        }
        Check(wins == rounds && losses == 1 && room.Starts == rounds+1 && returns == rounds &&
            first.All(v => v == 1) && drops == (condition == "drop" ? 3 : 0) && room.Rejected == 0 &&
            (!room.JournalBlocked && G.GuestSequence > 0 && G.HostSequence > 0), "round count");
        double mean = loop.Bursts == 0 ? 0 : (double)loop.DelaySum / loop.Bursts;
        Check(rtt == 0 ? loop.Bursts == 0 : loop.Bursts > 0 && (jitter > 0 ? loop.MaxDelayTicks > 8 &&
            loop.MinDelayTicks < 7 : Math.Abs(mean-7.2) < 0.1), "latency");
        matrix.WriteLine(string.Join(",",id,H.PlayerId,G.PlayerId,jobs[0],jobs[1],rtt,jitter,
            loop.Bursts==0?0:loop.MinDelayTicks,loop.MaxDelayTicks,mean.ToString("F3"),loop.Bursts,room.Starts,
            losses,wins,returns,drops,first[0],first[1],replays,guest.Deliveries,hud,H.HostSequence,H.GuestSequence,
            G.HostSequence,G.GuestSequence,"PASS"));
        Console.WriteLine($"PASS {id} battles={room.Starts} returns={returns} drops={drops}");
    }
}
