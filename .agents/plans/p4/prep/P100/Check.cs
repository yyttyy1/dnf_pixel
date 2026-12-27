using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.P53;
using DnfPixel.P100;
using DnfPixel.Progression;
using static DnfPixel.P53.EchoBench;
using static DnfPixel.Input.InputActionId;

static class Check
{
    static readonly JsonSerializerOptions Json = new() { IncludeFields = true };
    static readonly CombatConfig Config = JsonSerializer.Deserialize<CombatConfig>(
        File.ReadAllText("Assets/Data/Campaign.json"), Json);
    static int frames, restored, lateHits, rejected;
    static string Dump(object value) => JsonSerializer.Serialize(value, Json);
    static void Need(bool ok, string what)
    {
        if (!ok) throw new Exception(what);
    }
    static void Reject(Action call, string label)
    {
        try { call(); }
        catch (InvalidOperationException) { rejected++; return; }
        throw new Exception("Unexpected acceptance: " + label);
    }

    sealed class Memory : IProfileStore
    {
        public ProfileLoad Load() => new();
        public void Save(GameProfile p) { }
        public void MoveToTrash() => throw new InvalidOperationException();
        public string Description => "P100 synthetic";
    }

    sealed record Trial(string Name, InputActionId Slot = SkillSlotF, int Stone = 0, int End = 120,
        int Start = 1, int X = 0, bool Crowd = false, int Level = 50, bool Gear = false);

    sealed class Lane
    {
        public readonly AdventureSession Session;
        public readonly BattleSimulation Battle;
        public readonly string[] Slots;
        public readonly InputProfile Keys = InputProfile.CreateDefault();
        readonly ActionInputBuffer buffer = new();
        readonly Trial t;

        public Lane(Trial test)
        {
            t = test;
            var service = new ProgressionService(Config, new Memory());
            var p = service.Profile;
            p.level = t.Level;
            if (!t.Gear) CombatBuildFactory.ActivePreset(p).weapon = null;
            else
            {
                p.inventory.Single().itemId = "watchman_blade";
                p.unlockedFeatures.Add("equipment.bracelet");
                p.inventory.Add(new ItemInstance { instanceId = "item_0002", itemId = "pulley_bracelet" });
                p.itemSequence++;
                CombatBuildFactory.ActivePreset(p).Set("bracelet", "item_0002");
            }
            p.unlockedFeatures.Add("equipment.accessory");
            p.unlockedSkills.Add(Skill);
            bool allowed = service.TrySetSkill(t.Slot, null, Skill, out string why);
            Need(allowed == (t.Level >= 44), "equip: " + why);
            Slots = service.Profile.skillLoadout.Snapshot(service.CreateBuild());
            bool stone = t.Stone > 0;
            Session = new AdventureSession(Config, service, stone);
            Need(Session.Enter(stone || t.Crowd ? 2 : 1, out why), "enter: " + why);
            Battle = Session.Battle;
            if (t.Name == "defeat")
            {
                var weak = Battle.Build;
                weak.maxHp = 10;
                Battle = new BattleSimulation(Config, true, weak, Slots);
                Battle.StartRoom(1);
            }
            if (t.Name == "remap")
                Need(Keys.Assign(t.Slot, InputKey.F, BindingConflictResolution.Swap).Changed, "remap");
            PlaceTargets();
        }

        public void PlaceTargets()
        {
            for (int i = 0; i < Battle.Enemies.Length; i++)
            {
                var enemy = Battle.Enemies[i];
                enemy.X = t.Name == "allMiss" || i == 1 && !t.Crowd ? 760 : 370;
                enemy.Y = i == 1 && t.Crowd ? 532 : 500;
                enemy.Health = t.Name == "clear" ? 75 : i == 1 && t.Crowd ? 150 : 1000;
                if (t.Stone <= 0) continue;
                enemy.State = EnemyState.Recovering;
                enemy.StateDurationMs = 4000;
                if (i != 1) continue;
                // Seed the last portion of the real thrower's warning. The room advances
                // Warning -> Attacking -> ResolveArea -> ReceiveEnemyHit without test callbacks.
                enemy.CurrentAttack = enemy.Attacks.Single(a => a.id == "thrower_stone");
                enemy.State = EnemyState.Warning;
                enemy.StateDurationMs = enemy.CurrentAttack.warningMs;
                enemy.StateMs = enemy.StateDurationMs - (t.Stone - 1.5f) * BattleSimulation.TickMs;
                enemy.TargetX = Battle.X;
                enemy.TargetY = Battle.Y;
            }
        }

        public Beat Step(int i)
        {
            void Press(InputKey key) => buffer.Press(Keys.Resolve(key));
            if (i == t.Start || t.Name == "spam" && (i == 2 || i == 60 || i == 116))
                Press(t.Name == "emptySlot" ? InputKey.H : Keys.GetKey(t.Slot));
            if (i == t.X) Press(InputKey.X);
            if (t.Name == "gear" && i == 147) Press(InputKey.A);
            int x = t.Name == "turn" && i >= 57 && i < 77 ? -1 : 0;
            int y = t.Name == "walk" && i >= 56 && i < 77 ? 1 : 0;
            var command = Session.BuildCommand(x, y, buffer.IsPressed);
            buffer.Clear();
            var before = Sample.Read(Battle);
            Battle.Tick(command);
            var events = new List<CombatEvent>();
            while (Battle.TryDrainEvent(out var e)) events.Add(e);
            return new Beat(i, command, before, Sample.Read(Battle), events.ToArray());
        }
    }

    static object Run(Trial t)
    {
        var control = new Lane(t);
        var room = new Lane(t);
        var id = t.Name == "remap" ? new CastId(t.Name + "/1", 1, "hero-B", 7)
            : new CastId(t.Name + "/1", 0, "hero-A", 1);
        BladeObserver Probe(CastId key) => new(Config, room.Battle.Build, room.Slots, t.Level, key, true);
        var watch = Probe(id);
        var disabled = new BladeObserver(Config, room.Battle.Build, room.Slots, t.Level, id);
        var log = new List<Beat>();
        EchoBench Replay()
        {
            int start = watch.Accepted.Value;
            var first = log[start - 1].Before;
            var build = room.Battle.Build;
            build.maxMp = first.Mp;
            var model = new EchoBench(Config, build, room.Slots, "swordsman", t.Level, id, true,
                first.Targets, first.Actor);
            foreach (var b in log.Skip(start - 1))
            {
                if (model.Capture().Targets.Any(t => t.Hp > 0)) model.Tick(b.Command);
                else model.Advance(TickQ);
                if (b.After.Hp < b.Before.Hp) model.Hurt();
            }
            return model;
        }
        for (int tick = 1; tick <= t.End; tick++)
        {
            var plain = control.Step(tick);
            var frame = room.Step(tick);
            log.Add(frame);
            disabled.Observe(plain);
            watch.Observe(frame);
            Need(disabled.Accepted == null && disabled.Simulation == null && Dump(plain) == Dump(frame)
                && Dump(Sample.Read(room.Battle)) == Dump(plain.After), "on/off drift: " + t.Name + tick);
            frames++;
            if (watch.Accepted == null || watch.Closed != null || tick != 32 && tick != 57) continue;
            var saved = JsonSerializer.Deserialize<View>(Dump(watch.Simulation));
            watch.Restore(saved, Replay);
            restored++;
            Reject(() => watch.Restore(saved with { Source = id with { Seat = 1 - id.Seat } }, Replay), "wrong seat");
            Reject(() => watch.Restore(saved with { Remaining = new[] { 9 } }, Replay), "invented pulse");
            foreach (var hit in saved.Hits)
            {
                Need(watch.RejectReplay(hit.Id), "repeated hit");
                lateHits++;
            }
            Need(Dump(saved) == Dump(watch.Simulation), "restored state changed");
        }
        var row = log.Last().After;
        int starts = log.Sum(b => b.Events.Count(e => e.Type == CombatEventType.ActionStarted && e.Detail == Skill));
        if (t.Name == "priority" || t.Name == "emptySlot" || t.Level < 44)
        {
            Need(starts == 0 && watch.Simulation == null && row.CooldownMs == 0, "phantom cast");
            if (t.Name == "priority") Need(log.First().Command.Requests(Skill) &&
                log.First().After.Action == CombatAction.BasicAttack, "no simultaneous input");
            return new { t.Slot, t.Level, starts, row.CooldownMs, row.Mp };
        }
        Need(starts == 1 && watch.Accepted == t.Start && log[t.Start - 1].Command.Requests(Skill), "cast count");
        if (t.Name == "retry" || t.Name == "leave")
        {
            var checkpoint = watch.Simulation;
            if (t.Name == "retry") Need(room.Session.RetryRoom(), "retry");
            else Need(room.Session.LeaveDungeon(out _), "leave");
            watch.Close(t.Name);
            Reject(() => watch.Restore(checkpoint, Replay), "closed room");
            if (t.Name == "retry")
            {
                room.PlaceTargets();
                var next = Probe(id with { RunId = "retry/2" });
                for (int i = 1; i <= 120; ++i)
                {
                    next.Observe(room.Step(i));
                    if (i != 32) continue;
                    Reject(() => next.Restore(checkpoint, Replay), "previous attempt");
                    Need(next.RejectReplay(checkpoint.Hits.Single().Id), "old ticket");
                }
                Need(next.Simulation.Hits.Length == 3 && next.ActualHits.Length == 3 &&
                    next.ActualHits.All(h => h.Id.Source.RunId == "retry/2"), "fresh run");
            }
        }
        var v = watch.Simulation;
        var real = watch.ActualHits;
        if (watch.Closed != null)
        {
            watch.Observe(log.Last());
            Need(watch.Closed == t.Name && v.Remaining.Length == 0 && v.FrozenQ == 0 &&
                Dump(v) == Dump(watch.Simulation), "late after close");
        }
        else Need(Dump(v) == Dump(Replay().Capture()), "uninterrupted comparison");
        Need(v.Transfers == (t.Stone == 26 ? 0 : 1) && v.Hits.Concat(real).All(h =>
            h.Id.Source == id && h.Id.Segment == Segment && h.SourceSkill == Skill), "source");
        if (t.Stone > 0)
        {
            Need(watch.Interrupted == t.Stone && log[t.Stone-1].Events.Any(e =>
                e.Type == CombatEventType.PlayerHurt && e.Detail == "thrower_stone") &&
                log[t.Stone-1].After.HurtMs == 360 && log[t.Stone-1].After.Actor.X == 246,
                "stone timing: " + t.Name + " @ " + watch.Interrupted);
            Need(real.Length == (t.Stone < 32 ? 0 : 1) && v.Hits.Length ==
                (t.Stone == 26 ? 0 : t.Name == "defeat" ? 1 : 3), "interrupted contacts");
            if (t.Name != "defeat") Need(watch.FirstInputTick == t.Stone + 45 &&
                watch.SimulationInputTick == watch.FirstInputTick && row.Mp == 371 && v.Mp == 371 &&
                Math.Abs(v.CooldownMs - (14000 - t.End * BattleSimulation.TickMs +
                    (t.Stone == 26 ? 0 : 95))) < .01f, "interrupt recovery and cooldown");
        }
        else if (t.Name == "turn") Need(real.Length == 2 && v.Hits.Length == 3 &&
            v.Actor.Facing == -1 && v.Origin.Facing == 1, "locked facing");
        // J30 delta is (HP - (HP - damage)) in float. Keep IDs exact and allow less than
        // 0.001 HP of subtraction error for the fractional attack from the equipped sword.
        else Need(real.Select(h => h.Id).SequenceEqual(v.Hits.Select(h => h.Id)) &&
            real.Zip(v.Hits, (a,b) => Math.Abs(a.Damage - b.Damage)).All(d => d < .001f),
            "contact mismatch: " + t.Name + Dump(real) + Dump(v.Hits));
        if (t.Crowd) Need(real.Length == 5 && real.Sum(h => h.Damage) == 630 &&
            watch.StopMs.Sum() == 95, "overkill and stop");
        if (t.Name == "clear" || t.Name == "leave" || t.Name == "retry" || t.Name == "defeat")
            Need(watch.Closed == t.Name && real.Length == 1, "closed: " + t.Name);
        if (t.Name == "clear") Need(log[56].Command.BasicAttack && v.FreeQ == 1380 &&
            watch.SimulationInputTick == null && watch.FirstInputTick == null && v.BasicTick == null &&
            watch.BasicTick == null && real[0].Damage == 75, "accepted after last target died");
        if (t.Name == "buffer") Need(watch.BasicTick == null && v.BasicTick == 57, "buffer probe");
        if (t.Gear)
        {
            Need(watch.BasicTick == 116 && log[114].After.Mp == 371 && log[145].After.Mp == 383 &&
                log[146].After.Action == CombatAction.Chase && row.Mp == 363 &&
                Math.Abs(room.Battle.ChaseCooldownMs - 3571.667f) < .01f && v.Mp == 371,
                "gear: " + Dump(row) + " chase CD=" + room.Battle.ChaseCooldownMs);
        }
        var mpChanges = log.Where(b => b.Before.Mp != b.After.Mp)
            .Select(b => new { b.Tick, from = b.Before.Mp, to = b.After.Mp });
        return new { id, slot = t.Slot.ToString(), key = room.Keys.GetKey(t.Slot).ToString(), t.Level,
            watch.Accepted, watch.WaveTick, watch.Interrupted, mpChanges,
            watch.Closed, row.Hp, damageTaken = log[0].Before.Hp - row.Hp, room.Battle.ChaseCooldownMs,
            original = new { firstInputTick = watch.FirstInputTick, watch.FirstWalkTick, watch.BasicTick,
                pulseTicks = watch.PulseTicks, stopMs = watch.StopMs, row.Actor, row.Mp, row.CooldownMs,
                damage = real.Sum(h => h.Damage), hits = Tickets(real) },
            simulation = new { firstInputTick = watch.SimulationInputTick, v.FirstWalkTick,
                v.BasicTick, v.Transfers, v.ReleaseQ, v.FreeQ, v.WaveEndQ, v.Origin, v.Actor,
                pulseTicks = v.Pulses.Select(p => (p.AtQ + TickQ - 1) / TickQ),
                stopMs = v.Pulses.Select(p => p.StopQ / 3), v.Mp, v.CooldownMs,
                damage = v.Hits.Sum(h => h.Damage), hits = Tickets(v.Hits) } };
    }

    static object Tickets(Contact[] hits) => hits.Select(h => new { h.Id.Event, h.Id.Target, h.Damage });

    static void Main()
    {
        string before = Dump(Config);
        var trials = new Trial[] {
            new("allHit"), new("allMiss"), new("turn"), new("walk"), new("basic", X:57),
            new("buffer", X:48), new("gear", Gear:true, X:116, End:180), new("crowd", Crowd:true),
            new("slotG", SkillSlotG, Level:44), new("remap", SkillSlotH, Start:5), new("spam"),
            new("emptySlot"), new("priority", X:1), new("locked", Level:43),
            // End after wave and hurt recovery, before the thrower resumes moving.
            new("pre", Stone:26, End:100), new("release", Stone:27, End:100), new("firstHit", Stone:32, End:100),
            new("defeat", Stone:32), new("clear", X:57), new("leave", End:32), new("retry", End:32)
        };
        var rows = new Dictionary<string,object>();
        foreach (var t in trials) rows.Add(t.Name, Run(t));
        Need(before == Dump(Config), "source table changed");
        File.WriteAllText("comparison.json", JsonSerializer.Serialize(new {
            authorized = Authorized, defaultOn = BladeObserver.DefaultOn, Skill, Segment, frames, restored,
            lateHits, rejected, rows }));
        Console.WriteLine($"PASS {rows.Count} cases; {frames} on/off ticks; {restored} resumes; " +
            $"{lateHits} repeated hits; {rejected} rejected checkpoints");
    }
}
