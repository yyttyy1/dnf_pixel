using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.World;
using DnfPixel.Progression;
using M4.SoloTrial;
using static DnfPixel.Adventure.TownDecor;
using static DnfPixel.Adventure.CampaignTables;

static class Probe
{
    static readonly CombatConfig config = JsonSerializer.Deserialize<CombatConfig>(
        File.ReadAllText("Assets/Data/Campaign.json"), new JsonSerializerOptions { IncludeFields = true });
    static int seq;
    static void Check(bool value,string error) { if (!value) throw new Exception(error); }
    static void Commit(Campaign game, Action<GameProfile> write)
    {
        bool ok = game.Service.TryCommitAtomic(p => { write(p); return null; },out string problem);
        Check(ok,problem);
    }
    static Campaign Make(string until, int route=0, int branches=0)
    {
        var game = new Campaign(config, "case-" + seq++ + ".json");
        Commit(game,p=> {
            p.materials.Add(new MaterialStack { itemId=WorldService.KeyMaterial, quantity=1 });
            foreach (var row in Ledger.Where(r => r.Required==1))
            {
                p.claimedRewards.Add(row.RewardId);
                if (row.Trigger.StartsWith("clear:")) p.world.worldFlags.Add(row.Trigger);
                if (row.RewardId.Contains("_q03_") && !row.RewardId.StartsWith("c1"))
                {
                    int i=row.RewardId[1]-'2';
                    p.world.worldFlags.Add("choice:C"+(2+i)+(((branches>>i)&1)==1 ? "-B" : "-A"));
                }
                game.Service.AddExperience(p,row.XP);
                if (row.RewardId==until) break;
            }
        });
        var world=new WorldService(game.Service);
        if (route!=0)
        {
            var row=world.Interactables.Single(it=>it.kind=="repair" && it.outcomeValue==(route==1 ? "bridge":"clock"));
            Check(world.Repair(row.id,"first").Ok,"repair");
            Check(world.Repair(row.id,"again").Code==WorldCode.ChoiceLocked,"locked after repair");
        }
        Check(world.MaterialCount(WorldService.KeyMaterial)==(route==0 ? 1:0),"repair cost");
        return game;
    }
    static TownDecorations Read(Campaign game)
    {
        var p = game.P;
        string encoded = ProfileCodec.Encode(p), path = game.Service.StorageDescription;
        var bytes = File.ReadAllBytes(path);
        var d = new TownDecorations(game, WorldDriver.ProbeGate(game));
        Check(p==game.P && ProfileCodec.Encode(p)==encoded && File.ReadAllBytes(path).SequenceEqual(bytes),"projection wrote profile");
        return d;
    }
    static void Main()
    {
        for(int r=0;r<3;r++) for(int b=0;b<8;b++)
        {
            var game=Make("c4_q05_close",r,b);
            var d=Read(game);
            Check(d.Route==(TownDecor)r && d.Awning==((b&1)==0?Wind:Pump) && d.Sail==((b&2)==0?East:West)
                && d.Ruler==((b&4)==0?Morning:Evening) && d.Table==Hidden && d.Ring==Joined,"matrix " +r+":"+b);
            Check(new TownDecorations(game,false).Ring==Copper,"C4 with gate off");
            Check(Read(new Campaign(config,game.Service.StorageDescription)).Equals(d),"reloaded matrix");
        }
        Console.WriteLine("PASS: 24 branch combinations; actual repair, material count, reload and read-only projection");
        for(int i=1;i<=4;i++)
        {
            var game=Make("c"+i+"_c04_boss",2);
            var d=Read(game);
            Check(d.Route==(i>1 ? Clock:Hidden) && d.Awning==(i>2 ? Wind:Hidden) && d.Sail==(i>3 ? East:Hidden)
                  && d.Ruler==Hidden && d.Ring==(i>3 ? Copper:Stone) && d.Table==Hidden,"boss before close " +i);
            Check(game.TownVisualState.ClockRinging && !game.TownVisualState.BridgeOpen,"earlier repair");
        }
        var conflict=Make("c4_q05_close");
        Commit(conflict,p=>p.world.worldFlags.Add("choice:C3-B"));
        Check(Read(conflict).Sail==Hidden && Read(conflict).Ruler==Hidden,"invalid prefix");
        Console.WriteLine("PASS: repaired clock precedes C1 knot; 4 unclaimed closes, ambiguous branch suppressed");
        var g=Make("c4_q05_close",1,7);
        var before=Read(g);
        var p0=g.P;
        using(File.Open(g.Service.StorageDescription,FileMode.Open,FileAccess.Read,FileShare.None))
        {
            bool result=g.Service.TryCommitAtomic(p=>{p.world.worldFlags.Add(TrialGate.CompletionFlag);return null;},out _);
            Check(!result && g.P==p0 && new TownDecorations(g,true).Equals(before),"write lock");
        }
        Commit(g,p=>p.world.worldFlags.Add(TrialGate.CompletionFlag));
        Check(Read(g).Table==Keep,"ending confirmed");
        var ids = new[]{"c1_h01_lamplighter","c2_h01_shift","c3_h01_ferry","c4_h01_star"};
        for(int i=0;i<ids.Length;i++)
        {
            Commit(g,p=>p.claimedRewards.Add(ids[i]));
            var after=Read(g);
            Check(after.Table==(i==3 ? Full:Shift) && after.Route==before.Route && after.Awning==before.Awning
                && after.Sail==before.Sail && after.Ruler==before.Ruler && after.Ring==before.Ring,"delayed addendum "+i);
            Check(g.Rumors.Count==i+1 && g.Rumors.Chapter(i+1).Done,"source " +i);
            for(int j=2;j<=4;j++) Check(TownCanvas.LandmarkLayer(g.Rumors,j).EndsWith("_lit")== (j<=i+1),"J09 site "+j);
        }
        var second=Make("c1_c01_clear");
        Check(Read(second).Table==Hidden && Read(second).Route==Hidden && Read(second).Ring==Stone,"second account");
        Check(Read(new Campaign(config,g.Service.StorageDescription)).Table==Full,"back to first account");
        Commit(g,p=>p.claimedRewards.Remove(ids[0]));
        Check(Read(g).Table==Keep,"three addenda without lamplighter");
        Console.WriteLine("PASS: locked write + successful retry; 4 delayed addenda; J09 old-site visibility; 3 endings, slot isolation");
    }
}
