using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using System.IO;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.World;

public static class GmProbe
{
    public static void Check(bool valid, string reason)
    {
        if (!valid) throw new Exception(reason);
    }

    public static void Run(string assets)
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Path.Combine(assets,"Data/CombatConfig.json")), new JsonSerializerOptions { IncludeFields = true });
        var box = new CampaignGm(config);
        var session = box.Game;
        var s = session.Service;
        string State() => ProfileCodec.Encode(s.Profile);
        var initial = State();
        var foreign = new CampaignGm(config);
        try { foreign.Game.EnterGm(box, "C1-01", ""); throw new Exception("foreign session"); }
        catch (ArgumentException) { }
        Check(!box.Jump("C2-A", "" ) && !box.Jump("C4-03", "C3-A" ) &&
              !box.Jump("C1-02", "C1-A" ) && !box.Jump("C3-04", "" ) &&
              !box.Jump("ENDGAME_TRIAL", "" ), "non-combat/invalid branch accepted");
        Check(!session.InRoom && s.ActiveAdventures == 0 && State() == initial, "failed jump changed state");
        Check(box.Preview("C4-03", "C3-A", 1, 1, false).StartsWith("模拟失败") &&
              box.Preview("C3-H1", "", 1, 1, false).StartsWith("未知") &&
              box.Preview("C1-01", "", long.MaxValue, 2, false).Contains("越界") &&
              box.Preview("C2-02", "", 1, 101, false).Contains("越界") &&
              box.Preview("C1-01", "", 1, 1, false, new CombatEvent(CombatEventType.Defeated)).Contains("不匹配"),
              "bad preview accepted");
        Check(box.Jump("C2-03", "C2-B" ), "defeat probe");
        for (int t = 0; t < 12000 && session.Battle.RoomActive; t++) session.Tick(default);
        Check(session.Battle.Phase == BattlePhase.Defeated && Retry(session) && session.Battle.RoomActive &&
              session.Battle.Hp == session.Battle.MaxHp && session.Battle.EncounterBranch == "C2-B", "defeat/retry");
        Check(Leave(session) && State() == initial && !session.GmPractice, "defeat leak");
        Console.WriteLine("PASS invalid room/branch/seed/count/signal, foreign session, C2-B defeat/retry/leave");
        box.SetLevel(90);
        Check(s.Profile.level == 90 && config.chapterRooms.Length == 16, "mirror");
        var before = State();
        int tested = 0;
        foreach (var room in config.chapterRooms)
        {
            string id = room.nodeId;
            string prefix = id.Substring(0, 2);
            foreach (string fork in GmPreview.ForkRequired(id) ? new[] { prefix + "-A", prefix + "-B" } : new[] { "" })
            {
                Check(box.Jump(id, fork), box.Feedback);
                var b = session.Battle;
                Check(b.EncounterId == id && b.EncounterBranch == fork && b.Enemies.Length == room.spawns.Length, id);
                Check(!box.Jump("C1-01", "" ) && s.ActiveAdventures == 1, "nested jump");
                box.SetLevel(1);
                box.Give("iron_ore", 1);
                CombatEvent? clear = null;
                session.Signal = e => { if (e.Type == CombatEventType.RoomCleared) clear = e; };
                int ticks = 0;
                for (; ticks < 12000 && b.RoomActive; ticks++)
                {
                    session.Tick(BattlePilot.Next(b, ticks));

                }
                Check(clear?.Detail == id && session.Cleared && !session.Pending, $"{id} {fork} {b.Phase} {ticks}");
                Check(Leave(session) && !session.GmPractice && s.ActiveAdventures == 0, "lock");
                var preview = box.Preview(id, fork, 411, 1, false);
                Check(preview == box.Preview(id, fork, 411, 1, false, clear), "observed preview differs");
                var drop = config.firstClears.Single(d => d.nodeId == id);
                var grant = drop.grants.First();
                int xp = CampaignTables.Ledger.Single(r => r.RewardId == drop.rewardId).XP;
                Check(preview.Contains("经验 ×" + xp) && preview.Contains(new WorldService(s).ItemName(grant.itemId) + " ×") &&
                      (drop.blueprints.Length == 0 || preview.Contains("图纸：")), preview);
                Check(box.Preview(id, fork, 411, 2, true).Contains("已领无掉落 ×2"), "repeat " + id);
                Check(before == State(), "practice leak");
                Console.WriteLine($"PASS {ticks} ticks: {preview}");
                tested++;
            }
        }
        string rolls = box.Preview("C1-01", "", 411, 100, false);
        Check(rolls.Contains("经验 ×6000") && rolls.Contains("暮铁矿石 ×600") && rolls.Contains("暮铃铜丝绳 ×100") &&
              rolls == box.Preview("C1-01", "", 411, 100, false), rolls);
        Check(tested == 22 && before == State() && initial == ProfileCodec.Encode(new CampaignGm(config).Game.P), "isolation");
        Console.WriteLine("PASS 22 fights; deterministic preview: " + rolls);
        box.Give("pit_shoulders", 1);
        Check(s.Equip(s.Profile.inventory.Last().instanceId, "shoulder").Ok &&
              s.TrySetSkill(InputActionId.SkillSlotF, null, "swordsman_whirlwind",out _), "equip slot/skill");
        box.SetLevel(1);
        Check(s.Profile.level == 1 && CombatBuildFactory.ActivePreset(s.Profile).shoulder == null &&
              s.Profile.skillLoadout == SkillLoadout.Empty, "downgrade left stale slot or skill");
        Check(!box.Give("worn_sword",s.Profile.inventoryCapacity) && !box.SetLevel(0) && !box.SetLevel(91),"guard");
        Check(box.Reset() && ProfileCodec.Encode(box.Game.P) == initial,"reset");
        new M4Game().Test(config,assets);
    }
    static bool Retry(Campaign session) { session.Retry(); return session.Running; }
    static bool Leave(Campaign session) { session.Leave(); return !session.InRoom; }
}
