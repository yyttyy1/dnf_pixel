using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.MirrorTrace;
using static DnfPixel.Input.InputActionId;
using static DnfPixel.P53.EchoBench;

static partial class BladeCheck
{
    sealed class Storage : IProfileStore
    {
        internal bool Fail;
        public ProfileLoad Load() => new();
        public void Save(GameProfile p) { if (Fail) throw new IOException("synthetic write failure"); }
        public void MoveToTrash() => throw new InvalidOperationException();
        public string Description => "cooldown synthetic";
    }

    // The only injected enemy is the old V20Trace 'clear' fixture. Other routes use live AI.
    sealed class Route
    {
        internal readonly ProgressionService Service;
        internal readonly AdventureSession Session;
        internal BattleSimulation B => Session.Battle;
        internal float Cd => B.GetSkillCooldownMs(Skill);
        internal int Tick, Kill, Clear, Entry, Starts, Clears;
        internal string Started;
        internal float ClearingCd;
        readonly InputProfile keys = InputProfile.CreateDefault();
        readonly ActionInputBuffer buffer = new();

        internal Route(string mode, bool ai, bool block = false, bool mid = false, int walk = 130)
        {
            var storage = new Storage();
            Service = new ProgressionService(Config, storage);
            var p = Service.Profile;
            p.level = 50;
            CombatBuildFactory.ActivePreset(p).weapon = null;
            p.unlockedFeatures.Add("equipment.accessory");
            p.unlockedSkills.Add(Skill);
            Need(Service.TrySetSkill(SkillSlotF, null, Skill, out var why), why);
            Session = new AdventureSession(Config, Service, ai);
            Need(Session.Enter(1, out why), why);
            var recorder = new TraceRecorder(B, 7001, 0);
            if (mode != "original") Need(B.TryWave("hero-A", p.level), "arm");
            if (mode == "tail" || mode == "off") B.Trial.HoldLast = true;
            if (mode == "off") B.Trial.HoldLast = false;
            if (!ai)
            {
                B.Enemies[0].X = 370;
                B.Enemies[0].Health = 75;
            }
            else for (int i = 0; i < walk; ++i) Step(dx: 1);
            Tick = 0; // normalise to the first cast
            storage.Fail = block;
            Step(InputKey.F);
            Need(Started == Skill && B.Mp == 371, "start");
            if (mid)
            {
                while (Tick < 45) Step();
                Need(Kill == 32 && Clear == 0 && Service.Profile.encounterCounter == 0, "unsettled");
                return;
            }
            while (Tick < 150 && Clear == 0) Step(Tick == 56 && Kill != 0 ? InputKey.X : null);
            Need(Clear > 0 && Kill > 0 && Starts == 1 && Clears == 1, $"clear {Kill}/{Clear}/{Starts}/{B.Phase}");
            if (block)
            {
                float frozen = Cd;
                for (int i = 0; i < 240; ++i) Step(InputKey.F);
                Need(Session.RewardBlocked && Cd == frozen && Service.Profile.encounterCounter == 0 &&
                    B.Room == 0 && Starts == 1, "blocked settlement did not freeze");
                storage.Fail = false;
                Need(Session.RetryReward(out why) && !Session.RetryReward(out _), "retry settlement");
            }
            Need(Session.LastReward != null && !Session.RewardBlocked && !Session.GateReached &&
                Service.Profile.encounterCounter == 1 && Service.Profile.claimedRewards.Contains("floor:1"), "settle");
            Need(B.Trial == null && B.Phase == BattlePhase.RoomCleared, "closed");
            ClearingCd = Cd;
        }

        internal void Step(InputKey? key = null, int dx = 0, int dy = 0)
        {
            if (key.HasValue) buffer.Press(keys.Resolve(key.Value));
            var cmd = Session.BuildCommand(dx, dy, buffer.IsPressed);
            buffer.Clear();
            ++Tick;
            Session.Tick(cmd);
            Started = null;
            while (Session.TryDrainEvent(out var e))
            {
                if (e.Type == CombatEventType.ActionStarted) { Started = e.Detail; ++Starts; }
                if (e.Type == CombatEventType.EnemyDied) Kill = Tick;
                if (e.Type == CombatEventType.RoomCleared) { Clear = Tick; ++Clears; }
            }
        }

        internal void Transition()
        {
            int from = Tick;
            while (B.Room == 0 && Tick - from < 120)
            {
                Step((Tick & 1) == 0 ? InputKey.X : InputKey.F, 1);
                Need(Cd == ClearingCd && B.Mp == 371 && Starts == 1, "transition advanced");
            }
            Need(Tick - from == 103 && B.Room == 1 && B.RoomActive && B.X == 280 && Clears == 1 && B.Review == null, "automatic room 2");
            Entry = Tick;
        }
    }

    static object Boundaries(string mode)
    {
        // An early exit before RoomCleared cannot claim an unsettled reward.
        var early = new Route(mode, true, mid: true);
        while (early.Tick < 80) early.Step();
        Need(early.Session.LeaveDungeon(out _) && early.B.Trial == null, "clean early leave");
        int grantsAt80 = early.Service.Profile.encounterCounter;
        var basic = new Route(mode, true);
        basic.Transition();
        basic.Step(InputKey.X);
        Need(basic.Started == "BasicAttack", "first X");
        var move = new Route(mode, true);
        move.Transition();
        move.Step(dx: 1);
        Need(move.B.Walking && move.B.X > 280 && move.Starts == 1, "first right");
        var r = new Route(mode, true, block: true);
        void Locked()
        {
            var cd = r.Cd;
            Need(!r.Service.TrySetSkill(SkillSlotF, Skill, null, out _) &&
                r.Service.SwitchPreset("build_b").Code == ProgressionCode.Locked && r.Cd == cd &&
                r.Service.Profile.activePresetId == "build_a", "combat edit");
        }
        Locked();
        r.Transition();
        Locked();
        using var next = new TraceRecorder(r.B, 7002, 0);
        Need(!r.B.TryWave("hero-A", 50), "rearm on cooldown");
        r.Step(InputKey.F);
        r.B.ClearPendingInput();
        Need(r.B.GetSkillAvailability(Skill) == SkillAvailability.Cooldown, "clear input reset cd");
        for (int i = 0; i < 24; ++i) r.Step();
        Need(!r.B.TryWave("hero-A", 50) && r.Starts == 1, "rearm mid-room");
        Need(r.Session.LeaveDungeon(out _) && r.Service.SwitchPreset("build_b").Ok &&
            r.Service.TrySetSkill(SkillSlotF, Skill, null, out _) && r.Service.TrySetSkill(SkillSlotG, null, Skill, out _), "switch in town");
        Need(r.Session.Enter(2, out _) && r.Cd == 0, "new session");
        r.Step(InputKey.F);
        Need(r.Starts == 1, "stale slot");
        r.Step(InputKey.G);
        Need(r.Started == Skill && r.Service.Profile.encounterCounter == 1, "new slot");
        var retries = new List<object>();
        foreach (var when in new[] { "afterKill", "transition", "next" })
        {
            var s = new Route(mode, true, mid: when == "afterKill");
            if (when == "next") s.Transition();
            if (when == "transition") for (int i = 0; i < 64; ++i) s.Step(InputKey.X);
            int old = s.B.Room, grants = s.Service.Profile.encounterCounter;
            Need(s.Session.RetryRoom() && s.B.Room == old && s.Cd == 0 && s.B.Mp == s.B.MaxMp &&
                s.B.Trial == null && s.Service.Profile.encounterCounter == grants, "retry reset");
            s.Step(InputKey.F);
            Need(s.Started == Skill && s.B.Mp == 371, "retry F");
            retries.Add(new { when, room = old + 1, grants, first = s.Started });
        }
        return new { mode, grantsAt80, firstX = basic.Started, firstRight = move.B.X, blockedTicks = 240, grants = r.Service.Profile.encounterCounter,
            newG = r.Started, retries };
    }

    static object Press(string mode, bool ai, int press, bool approach = false)
    {
        var r = new Route(mode, ai);
        r.Transition();
        int deadline = press < 0 ? -press : r.Entry + press;
        for (int t = 1; r.Tick + 1 < deadline; ++t)
        {
            var enemy = r.B.Enemies[1];
            bool walk = approach && t >= 1340;
            r.Step(dx: walk && enemy.X - r.B.X > 90 ? 1 : 0,
                dy: walk && Math.Abs(enemy.Y - r.B.Y) > 2 ? Math.Sign(enemy.Y - r.B.Y) : 0);
            Need(r.Starts == 1, "transition input leaked");
        }
        var state = r.B.GetSkillAvailability(Skill).ToString();
        var cd = r.Cd;
        int? accepted = null;
        var hp = r.B.Hp;
        for (int i = 0; i < 90; ++i)
        {
            r.Step(i == 0 ? InputKey.F : null);
            if (r.Started == Skill) accepted = r.Tick;
        }
        Need(r.Starts == (accepted == null ? 1 : 2) && r.B.Mp == (accepted == null ? 371 : 311), "cast receipt");
        return new { mode, ai, approach, press, state, cd, hp, accepted, roomTick = accepted - r.Entry,
            mp = r.B.Mp, kills = r.B.Enemies.Count(e => !e.IsAlive) };
    }

    internal static void Rooms()
    {
        var times = new List<object>();
        var presses = new List<object>();
        var exits = new List<object>();
        var late = new List<object>();
        foreach (bool ai in new[] { false, true })
        foreach (var mode in new[] { "original", "flight", "tail", "off" })
        {
            var r = new Route(mode, ai);
            r.Transition();
            while (r.Cd > 0 && r.Tick < 1900) r.Step();
            times.Add(new { ai, mode, r.Kill, r.Clear, r.ClearingCd, r.Entry, ready = r.Tick + 1,
                relative = r.Tick + 1 - r.Entry, hp = r.B.Hp, availability = r.B.GetSkillAvailability(Skill).ToString() });
            if (!ai) continue;
            foreach (int t in new[] {1, 1561, 1562, 1578, 1612, 1613, 1629, -1788}) presses.Add(Press(mode, ai, t));
            presses.Add(Press(mode, ai, 1578, true));
            exits.Add(Boundaries(mode));
            foreach (int walk in new[] {114, 99})
            {
                var second = new Route(mode, true, walk: walk);
                second.Transition();
                while (second.Cd > 0 && second.Tick < 1900) second.Step();
                second.Step(InputKey.F);
                Need(second.Started == Skill, "late wave recast");
                late.Add(new { mode, walk, second.Kill, second.Clear, second.ClearingCd, second.Entry,
                    accepted = second.Tick, roomTick = second.Tick - second.Entry });
            }
        }
        File.WriteAllText("rooms.json", Dump(new { times, presses, exits, late }));
        Console.WriteLine($"PASS {times.Count} cleared, {presses.Count} inputs, {exits.Count} lifecycle");
    }
}
