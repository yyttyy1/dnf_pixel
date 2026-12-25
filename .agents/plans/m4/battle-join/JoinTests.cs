using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

public static class JoinTests
{
    static void Check(bool ok, string what)
    {
        if (!ok) throw new InvalidOperationException(what);
    }

    static void Spawn(BattleSimulation b, ChapterRoomDefinition room, string branch)
    {
        Check(b.RoomActive && b.ElapsedMs == 0 && b.CurrentRoomName == room.name && b.EncounterId == room.nodeId &&
            b.EncounterBranch == branch && b.Room == room.roomIndex && b.Enemies.Length == room.spawns.Length &&
            b.Hp == b.MaxHp && b.Mp == b.MaxMp && b.HurtMs == 0 && b.Action == CombatAction.None &&
            b.BasicCooldownMs == 0 && b.BreakCooldownMs == 0 && b.GuardCooldownMs == 0 && b.ChaseCooldownMs == 0 &&
            b.CourtWall == null && !b.TryDrainEvent(out _), "bad room state " + room.nodeId);
        for (int i = 0; i < room.spawns.Length; ++i)
        {
            var enemy = b.Enemies[i];
            var s = room.spawns[i];
            Check(enemy.Definition.id == s.enemyId && enemy.InstanceId == s.instanceId && enemy.X == s.x && enemy.Y == s.y &&
                enemy.Health == enemy.MaxHealth && enemy.Phase == 1 && enemy.State == EnemyState.Approaching &&
                enemy.AttackSequence == 0 && enemy.CurrentAttack == null, "spawn mismatch: " + s.instanceId);
        }
        bool upper = branch.EndsWith("-A");
        if (room.nodeId == "C2-03") Check(b.Y == (upper ? 458 : 544), "mine switch");
        if (room.nodeId == "C2-04") Check(b.MineLinkActive, "mine escort did not relink");
        if (branch.StartsWith("C3-")) Check(b.OnDryBank(BattleSimulation.Back) == upper &&
            b.OnDryBank(BattleSimulation.Front) != upper && b.RiftBranch == branch, "rift bank");
    }

    static void DirtyRetry(BattleSimulation b, ChapterRoomDefinition room, string branch)
    {
        var old = b.Enemies;
        try { b.StartEncounter(room.nodeId, branch == "" ? "C2-A" : null); throw new Exception("accepted wrong branch"); }
        catch (ArgumentException) {}
        try { b.StartEncounter("C3-H1"); throw new Exception("hidden room spawned"); }
        catch (ArgumentException) {}
        Check(old == b.Enemies && b.EncounterBranch == branch, "bad request mutated encounter");
        b.Tick(new CombatCommand(@break:true));
        if (room.nodeId == "C4-03") Check(b.CourtWall?.GapTop == (branch == "C4-A" ? 442 : 508), "court gap");
        for (int i = 0; i < 20000 && b.RoomActive; ++i)
            b.Tick(new CombatCommand(room.nodeId == "C3-01" ? Math.Sign(380 - b.X) : 0));
        Check(b.Phase == BattlePhase.Defeated && b.Hp == 0, "missing defeat: " + room.nodeId);
        b.RetryRoom(); // leave defeat and other events queued to catch stale output
        Check(!old.Intersect(b.Enemies).Any(), "enemies reused on retry");
        Spawn(b, room, branch);
    }

    sealed class Tape
    {
        public readonly List<CombatCommand> Commands = new List<CombatCommand>();
        public readonly List<(int tick, CombatEvent signal)> Events = new List<(int, CombatEvent)>();
        public int Bell = -1;

        public string Hash()
        {
            using var data = new MemoryStream();
            using var writer = new BinaryWriter(data);
            writer.Write(Bell);
            foreach (var c in Commands)
            {
                writer.Write(c.Horizontal); writer.Write(c.Depth); writer.Write(c.BasicAttack); writer.Write(c.Chase);
                writer.Write(c.Break); writer.Write(c.Guard); writer.Write(c.Jump);
                writer.Write(c.EquippedSkillId ?? ""); writer.Write(c.SecondSkillId ?? ""); writer.Write(c.ThirdSkillId ?? "");
            }
            return Convert.ToHexString(SHA256.HashData(data.ToArray())).ToLowerInvariant();
        }
    }

    static Tape Play(BattleSimulation b, string route, Tape recorded = null)
    {
        var log = new Tape();
        int limit = recorded?.Commands.Count ?? 120 * 90;
        for (int n = 0; n < limit && !b.Finished; ++n)
        {
            if (recorded != null ? recorded.Bell == n : route == "clock" && log.Bell == -1 && b.Enemies[0].IsWarning)
            {
                Check(b.RingBell(), "missed C1 clock interruption");
                log.Bell = n;
            }
            var cmd = recorded != null ? recorded.Commands[n] : BattlePilot.Next(b, n);
            log.Commands.Add(cmd);
            b.Tick(cmd);
            while (b.TryDrainEvent(out var ev)) log.Events.Add((n, ev));
        }
        for (int i = 0; i < 50; ++i) b.Tick(new CombatCommand(basicAttack:true));
        int Count(CombatEventType t) => log.Events.Count(ev => ev.signal.Type == t);
        Check(b.Phase == BattlePhase.Completed && b.Hp > 0 && !b.TryDrainEvent(out _) &&
            Count(CombatEventType.EnemyDied) == b.Enemies.Length && Count(CombatEventType.Defeated) == 0 &&
            Count(CombatEventType.EnemyWarning) > 0 && Count(CombatEventType.RoomCleared) == 1 &&
            Count(CombatEventType.Victory) == 1 && log.Events[^2].signal.Type == CombatEventType.RoomCleared &&
            log.Events[^2].signal.Detail == b.EncounterId && log.Events[^1].signal.Type == CombatEventType.Victory &&
            (log.Bell >= 0) == (route == "clock"), "exit sequence: " + b.EncounterId + "/" + route);
        return log;
    }

    // Independent admission fixture per room. No XP, gear or receipts are granted by this probe.
    static void RouteReplay(ProgressionService service, ChapterGraph graph, RewardLink[] ledger,
        string id, string branch, Tape tape)
    {
        var p = service.Profile;
        foreach (var r in ledger.TakeWhile(x => x.Trigger != "clear:" + id))
        {
            if (r.Trigger.StartsWith("resolve:")) continue;
            p.claimedRewards.Add(r.RewardId);
            if (r.Trigger.StartsWith("clear:")) p.world.worldFlags.Add(r.Trigger);
        }
        for (int c = 2; c < id[1] - '0'; ++c) p.world.worldFlags.Add($"choice:C{c}-A");
        if (branch != "") p.world.worldFlags.Add("choice:" + branch);
        var intents = new List<ChapterIntent>();
        var route = new ChapterRoute(new WorldService(service), graph,
            (node, fork) => ChapterBattle.Start(service, node, fork), intent => {
                intents.Add(intent);
                return new ProgressionResult { Code = ProgressionCode.SaveFailed };
            });
        Check(route.Enter(id) && route.Current.Branch == branch && !route.OnInteraction(id, "clear:" + id),
              "admission mismatch: " + id);
        var observed = new List<CombatEvent>();
        foreach (var cmd in tape.Commands) route.Tick(cmd, observed.Add);
        var exit = intents.Single();
        Check(route.Phase == ChapterPhase.Pending && !route.RetryRoom() && exit.NodeId == id && exit.Trigger == "clear:" + id &&
              exit.Route == (branch == "" ? route.Current.AreaId : branch) && exit.Victory.HasValue &&
              exit.Victory.Value.Equals(tape.Events[^2].signal) &&
              observed.SequenceEqual(tape.Events.Take(tape.Events.Count - 1).Select(x => x.signal)), "route dispatch " + id);
        route.ReturnToTown();
        Check(!route.RetrySettlement() && intents.Count == 2 && intents.Last() == exit && !route.Enter(id), "receipt replay");
    }

    public static void Run(CombatConfig cfg, RegionLink[] regions, NodeLink[] nodes, RewardLink[] ledger, string path)
    {
        var graph = new ChapterGraph(regions, nodes, ledger);
        Check(cfg.chapterRooms.Length == 16 && cfg.enemies.Length == 12 && cfg.enemyAttacks.Length == 18 &&
              cfg.riftRules.Length == 7 && cfg.chapterRooms.Select(x => x.roomIndex).Distinct().Count() == 16, "joined config");
        var results = new List<string> {"node,route,level,ticks,hp,mp,events,input_sha256"};
        foreach (var r in cfg.chapterRooms)
        {
            var id = r.nodeId;
            bool first = id.StartsWith("C1-");
            int level = first ? new[] {1, 3, 5, 8}[id[4]-'1'] : nodes.Single(n => n.NodeId == id).RequiredLevel;
            string[] routes = first ? r.entrances.Select(x => x.route).ToArray() : id[4] >= '3' ?
                new[] {id.Substring(0,3)+"A",id.Substring(0,3)+"B"} : new[] {""};
            foreach (string route in routes)
            {
                var service = new ProgressionService(cfg, new ProfileStorage(Path.Combine(path, id + route + ".json")));
                service.AddExperience(service.Profile, cfg.progression.Where(x => x.level < level).Sum(x => (int)x.expToNext));
                Check(service.Profile.level == level, "test level mismatch");
                string branch = first ? "" : route;
                var b = ChapterBattle.Start(service, id, branch);
                Spawn(b, r, branch);
                var tape = Play(b, route);
                var copy = ChapterBattle.Start(service, id, branch);
                DirtyRetry(copy, r, branch);
                var replay = Play(copy, route, tape);
                Check(tape.Events.SequenceEqual(replay.Events) && b.Hp == copy.Hp && b.Mp == copy.Mp &&
                    b.ElapsedMs == copy.ElapsedMs && b.X == copy.X && b.Y == copy.Y, "replay mismatch: " + id);
                if (!first) RouteReplay(service, graph, ledger, id, branch, tape);
                results.Add($"{id},{route},{level},{tape.Commands.Count},{b.Hp},{b.Mp},{tape.Events.Count},{tape.Hash()}");
                Console.WriteLine($"PASS {id}/{route} Lv{level} HP={b.Hp}/{b.MaxHp} ticks={tape.Commands.Count}");
            }
        }
        Check(results.Count == 25, "branch coverage");
        File.WriteAllLines(Path.Combine(path, "runs.csv"), results, new UTF8Encoding(false));
    }
}
