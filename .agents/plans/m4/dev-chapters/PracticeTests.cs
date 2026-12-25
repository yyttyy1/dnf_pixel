using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using Sandbox = DnfPixel.Progression.ProgressionService.DevSandbox;

public static class PracticeTests
{
    static void Check(bool valid, string reason)
    {
        if (!valid) throw new Exception(reason);
    }

    public static void Run(CombatConfig config)
    {
        var box = new Sandbox(config);
        var s = box.Service;
        var session = box.Session;
        string State() => ProfileCodec.Encode(s.Profile);
        var initial = State();
        var foreign = new Sandbox(config);
        Check(!foreign.Session.StartDevPractice(box, "C1-01", "", out _), "foreign session");
        Check(!box.JumpChapter("C2-A", "", out _) && !box.JumpChapter("C4-03", "C3-A", out _) &&
              !box.JumpChapter("C1-02", "C1-A", out _) && !box.JumpChapter("C3-04", "", out _) &&
              !box.JumpChapter("ENDGAME_TRIAL", "", out _), "non-combat/invalid branch accepted");
        Check(!session.Active && s.ActiveAdventures == 0 && State() == initial, "failed jump changed state");
        Check(box.PreviewChapter("C4-03", "C3-A", 1, 1, false).StartsWith("模拟失败") &&
              box.PreviewChapter("C3-H1", "", 1, 1, false).StartsWith("未知") &&
              box.PreviewChapter("C1-01", "", long.MaxValue, 2, false).Contains("越界") &&
              box.PreviewChapter("C2-02", "", 1, 101, false).Contains("越界") &&
              box.PreviewChapter("C1-01", "", 1, 1, false, new CombatEvent(CombatEventType.Defeated)).Contains("不匹配"),
              "bad preview accepted");
        Check(box.JumpChapter("C2-03", "C2-B", out _), "defeat probe");
        for (int t = 0; t < 12000 && session.Battle.RoomActive; t++) session.Tick(default);
        Check(session.Battle.Phase == BattlePhase.Defeated && session.RetryRoom() && session.Battle.RoomActive &&
              session.Battle.Hp == session.Battle.MaxHp && session.Battle.EncounterBranch == "C2-B", "defeat/retry");
        Check(session.LeaveDungeon(out _) && State() == initial && !session.DevPracticing, "defeat leak");
        Console.WriteLine("PASS invalid room/branch/seed/count/signal, foreign session, C2-B defeat/retry/leave");
        box.SetLevel(90);
        Check(s.Profile.level == 90 && config.chapterRooms.Length == 16, "mirror");
        var before = State();
        int tested = 0;
        foreach (var room in config.chapterRooms)
        {
            string id = room.nodeId;
            string prefix = id.Substring(0, 2);
            foreach (string fork in Sandbox.ForkRequired(id) ? new[] { prefix + "-A", prefix + "-B" } : new[] { "" })
            {
                Check(box.JumpChapter(id, fork, out string reason), reason);
                var b = session.Battle;
                Check(b.EncounterId == id && b.EncounterBranch == fork && b.Enemies.Length == room.spawns.Length, id);
                Check(!box.JumpChapter("C1-01", "", out _) && s.ActiveAdventures == 1, "nested jump");
                box.SetLevel(1);
                box.Give("iron_ore", 1);
                CombatEvent? clear = null;
                int ticks = 0;
                for (; ticks < 12000 && b.RoomActive; ticks++)
                {
                    session.Tick(BattlePilot.Next(b, ticks));
                    while (session.TryDrainEvent(out var e))
                        if (e.Type == CombatEventType.RoomCleared) clear = e;
                }
                Check(clear?.Detail == id && session.GateReached && session.LastReward == null, $"{id} {fork} {b.Phase} {ticks}");
                Check(session.LeaveDungeon(out _) && !session.DevPracticing && s.ActiveAdventures == 0, "lock");
                var preview = box.PreviewChapter(id, fork, 411, 1, false);
                Check(preview == box.PreviewChapter(id, fork, 411, 1, false, clear), "observed preview differs");
                var drop = config.firstClears.Single(d => d.nodeId == id);
                var grant = drop.grants.First();
                int xp = DevLedger.All.Single(r => r.RewardId == drop.rewardId).XP;
                Check(preview.Contains("经验 ×" + xp) && preview.Contains(box.World.ItemName(grant.itemId) + " ×") &&
                      (drop.blueprints.Length == 0 || preview.Contains("图纸：")), preview);
                Check(box.PreviewChapter(id, fork, 411, 2, true).Contains("已领无掉落 ×2"), "repeat " + id);
                Check(before == State() && before == ProfileCodec.Encode(box.Reopen().Profile), "practice leak");
                Console.WriteLine($"PASS {ticks} ticks: {preview}");
                tested++;
            }
        }
        string rolls = box.PreviewChapter("C1-01", "", 411, 100, false);
        Check(rolls.Contains("经验 ×6000") && rolls.Contains("暮铁矿石 ×600") && rolls.Contains("暮铃铜丝绳 ×100") &&
              rolls == box.PreviewChapter("C1-01", "", 411, 100, false), rolls);
        Check(tested == 22 && before == State() && initial == ProfileCodec.Encode(new Sandbox(config).Service.Profile), "isolation");
        Console.WriteLine("PASS 22 fights; deterministic preview: " + rolls);
        box.Give("pit_shoulders", 1);
        Check(s.Equip(s.Profile.inventory.Last().instanceId, "shoulder").Ok &&
              s.TrySetSkill(InputActionId.SkillSlotF, null, "swordsman_whirlwind", out _), "equip slot/skill");
        box.SetLevel(1);
        Check(s.Profile.level == 1 && CombatBuildFactory.ActivePreset(s.Profile).shoulder == null &&
              s.Profile.skillLoadout == SkillLoadout.Empty, "downgrade left stale slot or skill");
        Check(session.Enter(1, out _) && !session.DevPracticing && session.Battle.EncounterId == "" &&
              session.LeaveDungeon(out _), "practice mode leaked to ordinary play");
        Console.WriteLine("PASS downgrade with shoulder + F skill and normal room admission after practice");
    }
}
