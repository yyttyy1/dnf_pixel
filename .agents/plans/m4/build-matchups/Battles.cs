using System;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace M4.Journey
{
    public static partial class Runner
    {
        static CombatCommand Choose(BattleSimulation b, string style, int tick)
        {
            var cmd = BattlePilot.Next(b, tick);
            var e = b.Enemies.FirstOrDefault(x => x.IsAlive && x.Definition.id == "court_scribe") ??
                    b.Enemies.FirstOrDefault(x => x.IsAlive);
            if (e == null || style == "xs") return cmd;
            if (style == "skipS") return cmd.Break ? new CombatCommand(cmd.Horizontal, cmd.Depth, basicAttack:true) : cmd;
            if (style == "chase" && b.CanChase) return new CombatCommand(Math.Sign(e.X - b.X), chase:true);
            // Reuse the approach and D/S timing from combat-c3/RiftChecks.GateReplay.
            if (style == "guard" && b.EncounterId == "C3-04" && tick <= 160)
                return new CombatCommand(tick < 40 ? 1 : 0, guard:tick == 72, @break:tick == 160);
            if (style == "guard" && b.EncounterId == "C3-02" && tick <= 106)
                return new CombatCommand(tick < 16 || tick == 106 ? 1 : 0, guard:tick == 106);
            // Stop feeding buffered X's long enough to release the next skill or guard.
            if (b.Action != CombatAction.None && (style == "flow" || style == "guard"))
                return new CombatCommand(cmd.Horizontal, cmd.Depth);
            if (b.HurtMs > 0 || b.Action != CombatAction.None) return cmd;
            float dx = Math.Abs(e.X - b.X), dy = Math.Abs(e.Y - b.Y);
            int face = Math.Sign(e.X - b.X);
            if (style == "guard" && b.GuardCooldownMs <= 0)
            {
                var incoming = b.Enemies.Where(x => x.IsAlive && x.IsWarning &&
                        x.CurrentAttack.id is not ("rift_ebb" or "rift_flood" or "rift_reflux" or "court_script" or "court_seal"))
                    .OrderBy(x => x.StateDurationMs - x.StateMs).FirstOrDefault();
                if (incoming != null)
                {
                    float left = incoming.StateDurationMs - incoming.StateMs;
                    if (incoming.CurrentAttack.shape == "line")
                        left += Math.Max(0, Math.Abs(incoming.X - b.X) - incoming.Radius) * 1000 / incoming.CurrentAttack.speed;
                    if (left <= 105) return new CombatCommand(Math.Sign(incoming.X - b.X), guard:true);
                    if (left < 710 && dx <= 68 + e.Radius && dy <= 25) return default;
                }
                var charge = b.Enemies.FirstOrDefault(x => x.IsAttacking && x.CurrentAttack?.shape == "line" && !x.AttackResolved);
                if (charge != null && Math.Abs(charge.X - b.X) <= charge.Radius + charge.CurrentAttack.speed * .1f)
                    return new CombatCommand(Math.Sign(charge.X - b.X), guard:true);
            }
            if (style == "flow" && dy <= 25 && !cmd.Break)
            {
                if (dx >= 52 && dx <= 148 && b.GetSkillAvailability("swordsman_skyfall") == SkillAvailability.Ready)
                    return new CombatCommand(face, thirdSkillId:"swordsman_skyfall");
                if (dx <= 66 && b.GetSkillAvailability("swordsman_whirlwind") == SkillAvailability.Ready)
                    return new CombatCommand(face, equippedSkillId:"swordsman_whirlwind");
            }
            return cmd;
        }

        sealed record TapeRun(List<CombatCommand> Inputs, string Hash, string Result, int Ticks, string Events);
        static TapeRun Battle(Entry en, string style, TapeRun donor = null)
        {
            var b = en.Room();
            var commands = new List<CombatCommand>();
            var events = new List<string>();
            var stats = new Dictionary<string,int>();
            void Count(string name) => stats[name] = stats.GetValueOrDefault(name) + 1;
            float minMp = b.Mp, recovered = 0, lost = 0, drained = 0;
            int belowS = 0;
            var limit = donor?.Ticks ?? en.D.plan.roomTickLimit;
            while (b.RoomActive && commands.Count < limit)
            {
                int index = commands.Count;
                var cmd = donor == null ? Choose(b, style, index) : donor.Inputs[index];
                commands.Add(cmd);
                float before = b.Mp;
                b.Tick(cmd);
                minMp = Math.Min(minMp, b.Mp);
                if (b.Mp < 25) belowS++;
                recovered += Math.Max(0, b.Mp - before);
                lost += Math.Max(0, before - b.Mp);
                while (b.TryDrainEvent(out var e))
                {
                    events.Add(commands.Count + ":" + Tape.Encode(e));
                    switch (e.Type)
                    {
                        case CombatEventType.Hit: Count("hit:" + e.Detail); break;
                        case CombatEventType.ActionStarted: Count("cast:" + e.Detail); break;
                        case CombatEventType.MpDrained: drained += e.Damage; break;
                        case CombatEventType.PlayerHurt: Count("hurt:" + e.Detail); break;
                        case CombatEventType.Interrupted: Count((e.SourceId == "player" ? "cut:" : "cancel:") + e.Detail); break;
                        case CombatEventType.PerfectBlocked: case CombatEventType.Blocked:
                        case CombatEventType.BreakFailed: case CombatEventType.Defeated:
                        case CombatEventType.RoomCleared: Count(e.Type.ToString()); break;
                    }
                }
            }
            string result = b.RoomActive ? (donor == null ? "limit" : "tapeEnd") : b.Phase.ToString();
            string hash = Tape.Hash(Tape.Encode(commands));
            string eventHash = Tape.Hash(string.Join("\n", events));
            if (donor != null && commands.Count == donor.Ticks) Check(hash == donor.Hash, "Command drift");
            Tests.Add(new { en.Id, style, mode = donor == null ? "adaptive" : "fixed", source = donor?.Hash,
                ticks = commands.Count, result, b.Hp, b.Mp, minMp, belowS, recovered, lost, riftDrained = drained,
                enemyHp = b.Enemies.Sum(e => e.Health), stats, input = hash, events = eventHash });
            return new TapeRun(commands, hash, result, commands.Count, eventHash);
        }

        static void BattleMatrix(Entry[] group)
        {
            foreach (var style in new[]{ "xs", "chase", "guard", "flow", "skipS" })
            {
                var runs = group.ToDictionary(e => e.Route.template, e => Battle(e, style));
                if (style == "skipS") continue;
                string name = style == "xs" ? runs.OrderByDescending(r => r.Value.Ticks).First().Key : style;
                var donor = runs[name];
                foreach (var en in group)
                {
                    var replay = Battle(en, style, donor);
                    if (en.Route.template == name)
                        Check(replay.Events == donor.Events && replay.Hash == donor.Hash && replay.Result == donor.Result,
                            "Own tape changed: " + en.Id + style);
                }
            }
        }
    }
}
