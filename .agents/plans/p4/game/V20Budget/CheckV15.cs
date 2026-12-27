using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Expedition;
using DnfPixel.P101;
using DnfPixel.P54;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using M4.SoloTrial;

static partial class Check
{
    static readonly List<string> live = new List<string>{"team\tseat\tjob\tevent\tpaid\tprogress\tmockCount"};
    sealed class LiveSeat
    {
        internal readonly int Index;
        internal readonly string Team, Root, Job, Path;
        internal readonly ExpeditionOwner Owner;
        internal Campaign Game;
        internal Projection Book;
        internal ProgressionService Local => Game.Service;
        internal int Wins => Book.Budget.Receipts;

        internal LiveSeat(string team, int index)
        {
            Team = team;
            Index = index;
            Job = team[index] == 'S' ? "swordsman" : "summoner";
            Root = "live/"+team+"/seat"+index;
            Owner = new ExpeditionOwner(team+index, index==0 ? "default" : Id(55,1,index).ToString("N"));
            var profile = RaidProfiles.Create(new ProgressionCatalog(config), Job, "C");
            profile.seed = 103;
            Path = ExpeditionFixture.Open(config, Root, Owner, Job, profile).StorageDescription;
            Book = new Projection(Root+"/shadow", Owner, Job, false);
            Reload();
            Need(Game.P.echo.Wins==0 && !Game.Ended && Wins==0, "new synthetic profile");
        }

        internal void Reload()
        {
            Game = new Campaign(config, Path, Job);
            Game.Sides = new SideStore(Local, Owner.CharacterId);
            Book = Book.Restart();
            Need(WinStamp.Current(Local,Owner), "reopen profile");
        }

        internal void Row(string action, int expected)
        {
            var b=Book.Budget;
            Need(Wins==expected && b.Progress==expected%6 && b.Inventory.Length==expected/6, Team+"/"+Index+"/"+action);
            live.Add($"{Team}\t{Index}\t{Job}\t{action}\t{Wins}\t{b.Progress}\t{b.Inventory.Length}");
        }
    }

    static void FreshEcho(LiveSeat s, int n)
    {
        var game=s.Game;
        var run=SoloRun.Enter(game,s.Owner,0,true);
        Need(run!=null,"fresh echo entry");
        var pilot=new EchoPilot();
        using(var hold=n==3 ? Projection.Block(s.Path) : null)
        {
            for(int t=0;t<30000 && game.Running;t++) game.Tick(pilot.Read(game,t));
        }
        var receipt=game.Echo.Victory;
        Need(receipt?.Number==n-2,"new echo count");
        WinStamp? stamp;
        if (n==3)
        {
            var recovery=EchoRecovery.Capture(game,s.Owner,true);
            Need(recovery!=null && EchoRecovery.Capture(game,s.Owner)==null && !run.Confirm().HasValue,"blocked echo");
            // Fault injection: stop after the same Record write used by PayEcho.
            Need(s.Local.TryCommitAtomic(p=>p.echo.Record(receipt),out _),"persist original pending");
            s.Reload();
            Need(s.Game.EchoPending && EchoRecovery.Capture(s.Game,s.Owner,true)==null,"no history replay");
            using (Projection.Block(s.Path)) Need(!recovery.Grant(s.Game).HasValue,"retry same receipt");
            s.Row("echo:pending",n-1);
            stamp=recovery.Grant(s.Game);
            Need(!recovery.Grant(s.Game).HasValue,"no second grant");
        }
        else
        {
            stamp=run.Confirm();
            game.Confirm();
        }
        Need(stamp.HasValue && stamp.Value.BattleSeed==receipt.Seed && s.Game.P.echo.Wins==n-2 &&
            s.Game.P.echo.Pieces==n-2 && s.Game.Walking,"paid echo");
        ApplySolo(s,stamp.Value,n==3 ? "echo:first" : "echo:again",n);
    }

    static void ApplySolo(LiveSeat s, WinStamp stamp, string activity, int n)
    {
        var before=File.ReadAllBytes(s.Path);
        Need(s.Book.Retain(stamp),"bind solo");
        using(s.Book.Hold()) Need(s.Book.Apply(stamp)=="write_locked","solo budget lock");
        s.Reload();
        Need(s.Book.Apply(s.Book.Restore(stamp.Share.Id))=="ok" && s.Book.Apply(stamp)=="replay" &&
            before.SequenceEqual(File.ReadAllBytes(s.Path)),"solo replay");
        s.Row(activity,n);
    }

    static void AfterSides(LiveSeat s)
    {
        var g=s.Game;
        var before=File.ReadAllBytes(s.Path);
        var run=SoloRun.Enter(g,s.Owner,null,true);
        Need(run!=null && g.Ended,"rematch after pair");
        for(int t=0;t<8000 && g.Running;t++) g.Tick(RaidPilot.Next(g.Trial.Sample,0).Combat);
        Need(g.Trial.State==TrialState.Cleared && g.Trial.PendingEndingId==null,"no new ending");
        var stamp=run.Confirm();
        Need(stamp.HasValue && before.SequenceEqual(File.ReadAllBytes(s.Path)),"no first-win rewrite");
        ApplySolo(s,stamp.Value,"trial:again",6);
    }
    static void V15Checks()
    {
        var frequencies = new int[7];
        for (int fourth=0; fourth<100; fourth++)
        for (int fifth=0; fifth<100; fifth++)
        {
            int progress = 0;
            for (int n=1;n<=6;n++)
            {
                progress=Budget.Step(progress,n==4 ? fourth : n==5 ? fifth : (int?)null);
                if (progress==0) { frequencies[n]++; break; }
            }
        }
        Need(frequencies[4]==2500 && frequencies[5]==1875 && frequencies[6]==5625,"4/5/6 distribution");
        Console.WriteLine("PASS P54: 4/5/6 = 2500/1875/5625 of 10000");
        foreach (string team in new[]{"SS", "SM", "MM"})
        {
            var pair = new[]{new LiveSeat(team,0),new LiveSeat(team,1)};
            Network(pair,0);
            Network(pair,1);
            Console.WriteLine($"PASS {team} V15 host swap, 2 losses, 2 wins, 6 short disconnects");
            foreach (var seat in pair)
            {
                for (int n=3;n<=5;n++) FreshEcho(seat,n);
                Sides(seat);
            }
            MirrorPairCheck(pair);
            foreach (var seat in pair) AfterSides(seat);
            Console.WriteLine($"PASS {team} each: echo x3, 8 side clears at 5, rematch at 6");
        }
        File.WriteAllText("live.tsv", string.Join("\n",live)+"\n");
    }
}
