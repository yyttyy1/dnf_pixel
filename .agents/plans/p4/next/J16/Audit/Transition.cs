using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Nodes;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using static DnfPixel.Adventure.CampaignTables;

// Compile twice. Only J07 writes the legacy source; J16 never manufactures its own v4 input.
static class Transition
{
    static readonly string[] Skills = { "swordsman_whirlwind", "swordsman_parry", "swordsman_skyfall" };
    static readonly string Original = Path.GetFullPath("legacy.json");
    static readonly string Save = Path.GetFullPath("active.json");
    static readonly string Backup = Save + ".bak";
    static CombatConfig config;
    static void Must(bool ok,string why) { if (!ok) throw new Exception(why); }
    static string Text(string file) => File.ReadAllText(file);
    static Campaign Open(string file) => new Campaign(config,file);
    static JsonObject Payload(string file, int expected)
    {
        SaveEnvelope.Decode(Text(file),out int version,out string payload);
        Must(version == expected,"wrong version: " + file);
        return JsonNode.Parse(payload).AsObject();
    }
    static void Slots(Campaign c)
    {
        Must(c.P.presets.Count == 3 && c.P.skillLoadout.Snapshot(c.Service.CreateBuild()).SequenceEqual(Skills),"skill / preset loss");
    }

    static void Main(string[] args)
    {
        config = JsonSerializer.Deserialize<CombatConfig>(Text(args[0]), new JsonSerializerOptions { IncludeFields = true });
#if LEGACY
        if (args.Length == 1)
        {
            var old = Open(Original);
            Must(old.Service.TryCommitAtomic(p => {
                foreach (var r in Ledger.Where(r => r.Required == 1))
                {
                    old.Service.AddExperience(p,r.XP);
                    p.claimedRewards.Add(r.RewardId);
                    if (r.Kind == "encounter") p.world.worldFlags.Add(r.Trigger);
                }
                p.world.worldFlags.AddRange(new[]{"choice:C2-A","choice:C3-B","choice:C4-A"});
                foreach (var id in new[]{"tempered_blade","reckless_boots","pulley_bracelet","dial_compass"})
                    p.inventory.Add(new ItemInstance { instanceId = "audit_" + id, itemId = id });
                return null;
            },out string reason), reason);
            for (int i=0; i<3; i++) Must(old.SetSkill(Campaign.Slots[i], null, Skills[i]),old.Message);
            Slots(Open(Original));
            Must(Payload(Original,4)["echo"] == null && old.P.level == 90,"unexpected legacy state");
            Console.WriteLine("PASS J07 v4 produced by Campaign: synthetic required receipts, four equipment pieces, 3 skill slots");
            return;
        }
        // J07 can resume from a separate original copy but must not overwrite a newer main or backup.
        string rollback = Path.GetFullPath("rollback.json");
        Must(Text(Original)==Text(rollback),"rollback bytes");
        Slots(Open(rollback));
        foreach (bool newerMain in new[]{true,false})
        {
            string check = Path.GetFullPath(newerMain ? "older-main.json" : "older-backup.json");
            File.Copy(newerMain ? Save : Original, check);
            File.Copy(newerMain ? Original : Save,check+".bak");
            string main = Text(check), bak = Text(check+".bak");
            var old = Open(check);
            Slots(old);
            Must(!old.Service.SwitchPreset("build_b").Ok && Text(check)==main && Text(check+".bak")==bak,"J07 overwrote v5");
        }
        Console.WriteLine("PASS J07 rollback copy loads; J07 refuses to overwrite either v5 main or v5 backup");
#else
        File.Copy(Original,Save);
        var c = Open(Save);
        var gate = Refining.Plans[0];
        Must(c.ReadSummit().Ready && c.CanEcho && c.Rumors.Count == 0 && c.Rumors.EndingTitle == "留门", "post-v4 story state");
        Slots(c);
        Must(Refining.Sources(c.P) == (ForgeSeal)15 && c.P.refining==0 && c.P.echo.Count==0 && c.P.echo.Wins==0,"v4 defaults");
        var pre = ProfileCodec.Encode(c.P);
        using (new FileStream(Save+".writer",FileMode.OpenOrCreate,FileAccess.Write,FileShare.None))
            Must(c.Service.Refine(c.P,gate).Code == ProgressionCode.SaveFailed && !c.PinEcho("dial_compass"),"write lock ignored");
        Must(ProfileCodec.Encode(c.P)==pre && Text(Save)==Text(Original) && !File.Exists(Backup),"failed update mutated profile");
        Must(c.Service.Refine(c.P,gate).Ok,"first v5 write");
        var upgraded = Payload(Save,5);
        Must(upgraded["refining"]["crafted"].GetValue<int>()==1 && upgraded["refining"]["sources"].GetValue<int>()==15 && upgraded["echo"]!=null,"combined v5");
        var v4 = Payload(Original,4);
        foreach (var row in v4) Must(row.Value?.ToJsonString()==upgraded[row.Key]?.ToJsonString(),"legacy field changed: "+row.Key);
        Must(Text(Backup)==Text(Original),"missing exact backup");
        File.Copy(Backup,"rollback.json");
        string first = Text(Save);
        c = Open(Save);
        Must(c.Service.Refine(c.P,gate).Code == ProgressionCode.AlreadyCrafted && first==Text(Save) && Text(Backup)==Text(Original),"migrated twice");
        Console.WriteLine("PASS v4 read only / both writes locked / first refinement writes combined v5 / all old fields unchanged / repeat blocked");

        foreach (string missing in new[]{"echo","refining"})
        {
            string copy = Path.GetFullPath(missing + ".json");
            var bad = Payload(Save,5);
            bad.Remove(missing);
            var damaged = SaveEnvelope.Create(bad.ToJsonString(),5);
            File.WriteAllText(copy,damaged);
            File.Copy(Original,copy+".bak");
            var load = new ProfileStorage(copy).Load();
            Must(load.Status==ProfileLoadStatus.RecoveredBackup && load.Profile.refining==0 && load.Profile.echo.Count==0,"invalid v5 accepted: "+missing);
            var recovered = Open(copy);
            Must(recovered.PinEcho("dial_compass") && Payload(copy,5)["refining"]!=null && Text(copy+".bak")==Text(Original),"recovery failed");
            Must(Directory.GetFiles(".",missing+".json.rejected-*").Any(f=>Text(f)==damaged),"malformed original lost");
        }
        Console.WriteLine("PASS well-formed envelopes missing either v5 section -> v4 backup -> first echo write restores both, retaining damaged original");
        Must(c.Service.ApplyOutfit("build_a").Ok && c.Service.SetSeal(c.P,gate,true).Ok,"preset + seal");
        // Seed one already-owned pattern; this checks cross-feature serialization, not the drop table.
        Must(c.Service.TryCommitAtomic(p => { p.echo.Wins=p.echo.Rewarded=1; p.echo.Found.Add("pulley_bracelet"); return null; },out string error),error);
        Must(c.TurnEcho("build_a","pulley_bracelet",true) && c.PinEcho("dial_compass"),"reverse + target");
        c = Open(Save);
        var fx = new List<ModifierDefinition>();
        var card = CombatBuildFactory.AppendItem(c.P,c.Service.Catalog,c.Service.Catalog.Item("pulley_bracelet"),fx);
        var build = c.Service.CreateBuild();
        Must(card && fx.Count==1 && fx[0].operation=="EmpowerNextBreakPercent" && fx[0].value==15 && build.perfectBlockBreakBonusPercent==15 && build.chaseHitCooldownRefundMs==1000,"card/actual build disagree");
        foreach (var id in new[]{"build_b","build_c","build_a"})
        {
            Must(c.Service.SwitchPreset(id).Ok,"switch " + id);
            c = Open(Save); Slots(c);
            Must(gate.Equipped(CombatBuildFactory.ActivePreset(c.P))==(id=="build_a") && c.P.echo.Reversed(id,"pulley_bracelet")== (id=="build_a") && c.P.echo.Target=="dial_compass", "preset bleed");
        }
        Console.WriteLine("PASS reverse card + active build + seal; A/B/C save and reload retain independent slots, shared skill bar and echo target");
        MenuProbe.Run(c,config);
#endif
    }
}
