using System;
using System.Reflection;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;

// Compiled alongside copied scripts for this probe only. No Unity scene or fake Campaign implementation.
public static class MemoryProbe
{
    static int touches;
    public static void Block() { ++touches; throw new InvalidOperationException("disk access"); }
    static void Check(bool ok, string reason)
    {
        if (!ok || touches != 0) throw new Exception($"{reason}; disk access attempts: {touches}");
    }
    static GmMemoryStore Store(Campaign c)
    {
        var field = typeof(ProgressionService).GetField("store", BindingFlags.NonPublic | BindingFlags.Instance);
        return (GmMemoryStore)field.GetValue(c.Service);
    }
    static string Snapshot(Campaign c) => ProfileCodec.Encode(c.P);

    public static void Run(CombatConfig config, string oldPath)
    {
        var gm = new CampaignGm(config);
        var first = gm.Game;
        var pristine = Snapshot(first);
        var second = new Campaign(config, oldPath); // simulate the pre-GM caller supplying a real-looking path
        var owner = Store(first);
        Check(!ReferenceEquals(owner, Store(second)) && first.P.level == 1 && pristine == Snapshot(second), "initial isolation");
        Check(gm.SetLevel(90) && first.P.level == 90, gm.Feedback);
        Check(gm.Give("iron_ore", 11) && first.Service.MaterialCount("iron_ore") == 11, gm.Feedback);
        Check(gm.Give("worn_sword", 2) && first.P.inventory.Count == 3, gm.Feedback);
        Check(gm.ToggleDiscovery(WorldService.HiddenEventId) && first.P.world.discoveredEvents.Contains(WorldService.HiddenEventId), gm.Feedback);
        Check(first.Service.SaveNow(out string reason), reason);
        var modified = Snapshot(first);
        var saved = owner.Load().Profile;
        Check(saved != first.P && ProfileCodec.Encode(saved) == modified, "save round trip");
        saved.inventory.Clear();
        Check(ProfileCodec.Encode(owner.Load().Profile) == modified && Snapshot(first) == modified, "snapshot alias");
        Check(gm.Preview("C1-01", "", 41, 2, false).Contains("经验"), gm.Feedback);
        Check(gm.Preview("C4-04", "C4-B", 41, 2, true).Contains("已领"), gm.Feedback);
        Check(gm.Jump("C4-04", "C4-B") && first.GmPractice, gm.Feedback);
        first.Tick(default);
        Check(!gm.Reset() && !gm.Reset(true, null) && !gm.Give("iron_ore", 1), "mutating active practice");
        first.Leave();
        Check(!first.InRoom && Snapshot(first) == modified && ProfileCodec.Encode(owner.Load().Profile) == modified,
              "preview or practice leaked into save");
        Check(Snapshot(second) == pristine && second.Service.SaveNow(out reason) && second.Service.DeleteSave().Ok,
              "parallel session with explicit path");
        Campaign prepared = null;
        Check(!gm.Reset(false, next => { prepared = next; throw new Exception("simulate world setup failure"); }) &&
              prepared != null && Store(prepared) != owner && Snapshot(prepared) == pristine &&
              gm.Game == first && Snapshot(first) == modified, "failed reset must not replace the current character");
        Check(gm.Reset() && gm.Game != first && Store(gm.Game) != owner && Snapshot(gm.Game) == pristine,
              "reset reused profile");
        Check(Snapshot(new CampaignGm(config).Game) == pristine && Snapshot(first) == modified, "restart leaked mutable state");
        Check(new InputRouter().RestoreDefaults(), "keybinding save");
        Console.WriteLine("PASS development memory: independent instances, explicit old path, level/grants/discovery, save/load clone, " +
                          "preview, practice, failed reset rollback, reset/delete, fresh instance, keybinding save; disk attempts = " + touches);
    }
}
