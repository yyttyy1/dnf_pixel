using System;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Combat;
using M4.SoloTrial;

namespace M4.Journey
{
    public static partial class Runner
    {
        static CombatCommand TrialCommand(TrialGate g, TrialInputs pattern, string style)
        {
            var cmd = pattern.Next(g);
            int t = g.LocalTick + 1;
            // Five core X's: let the actual rules expire instead of stopping on a short donor tape.
            if (style == "core5" && g.Step == 5 && t > 435) return default;
            if (style == "doubleA" || style == "singleA")
            {
                // Bank enough MP for two A's even on guard, then shorten only the return leg.
                if (g.Step == 2) return new CombatCommand(basicAttack:t is 65 or 150 or 232 or 312 or 414, @break:t == 488);
                if (g.Step == 4 && t >= 225 && style == "doubleA")
                    return t == 225 ? new CombatCommand(-1, chase:true) : default;
            }
            if (g.Step == 2)
            {
                switch (style)
                {
                    case "lateXX": case "lateXXX":
                        if (t == 226 || t == 306 || (style == "lateXXX" && t == 414))
                            return new CombatCommand(basicAttack:true);
                        return new CombatCommand(@break:t == (style == "lateXX" ? 414 : 488));
                    case "missD": return cmd.Guard ? default : cmd;
                    case "earlyD": return new CombatCommand(guard:t == 150, @break:t == 260);
                    case "missX": return t == 150 ? default : cmd;
                }
            }
            if (style == "wrongLane" && g.Step == 3 && cmd.Depth != 0) return default;
            if (style == "missA" && g.Step == 3 && cmd.Chase) return default;
            return cmd;
        }

        static TapeRun TrialProbe(Entry en, string style, TapeRun donor = null)
        {
            var g = en.Gate();
            var pilot = new TrialInputs(style switch {
                "chase" or "missA" or "singleA" or "doubleA" => "chase", "flow" or "missX" => "flow", _ => "guard" });
            var commands = new List<CombatCommand>();
            var signals = new List<string>();
            var drain = new List<object>();
            var closeTicks = new List<int>();
            var chaseTries = new List<object>();
            int belowS = 0;
            while (g.TryDrain(out var start)) signals.Add(start);
            while (g.State == TrialState.Fighting && commands.Count < (donor?.Ticks ?? en.D.plan.roomTickLimit))
            {
                int stage = g.Step, tick = g.LocalTick + 1;
                var cmd = donor == null ? TrialCommand(g, pilot, style) : donor.Inputs[commands.Count];
                commands.Add(cmd);
                float previous = g.Mp;
                g.Tick(cmd);
                if (cmd.Chase) chaseTries.Add(new { stage, tick, before = previous, after = g.Mp, action = g.Action.ToString() });
                if (g.Mp < 25) belowS++;
                if (stage == 2 && (g.Mp != previous || cmd.Break || g.Step != stage || tick % 180 == 0))
                    drain.Add(new { tick, g.Hp, g.Mp, g.BossHp, S = cmd.Break });
                if (g.Step != stage || g.State != TrialState.Fighting) closeTicks.Add(tick);
                while (g.TryDrain(out var msg)) signals.Add(msg);
            }
            string result = g.State == TrialState.Fighting ? (donor == null ? "limit" : "tapeEnd") : g.Failure ?? g.State.ToString();
            string hash = Tape.Hash(Tape.Encode(commands)), eventHash = Tape.Hash(string.Join("\n", signals));
            Tests.Add(new { en.Id, style, mode = donor == null ? "adaptive" : "fixed", source = donor?.Hash,
                ticks = commands.Count, result, g.Hp, g.Mp, belowS, enemyHp = g.BossHp, closeTicks, drain,
                chaseTries, input = hash, events = eventHash, signals });
            Check(g.ReturnToTown(), "Trial exit");
            return new TapeRun(commands, hash, result, commands.Count, eventHash);
        }

        static void TrialMatrix(Entry[] group)
        {
            foreach (var style in new[]{"chase", "guard", "flow", "guardLong", "core5", "doubleA", "singleA", "lateXX", "lateXXX", "missD", "earlyD", "missX", "wrongLane", "missA"})
            {
                var runs = group.ToDictionary(e => e.Route.template, e => TrialProbe(e, style));
                string from = style switch { "guardLong" or "core5" or "doubleA" or "singleA" => "chase", "lateXX" or "lateXXX" => "flow", _ => style };
                if (!runs.TryGetValue(from, out var donor)) continue;
                foreach (var en in group)
                {
                    var replay = TrialProbe(en, style, donor);
                    if (en.Route.template == from)
                        Check(replay.Events == donor.Events && replay.Hash == donor.Hash && replay.Result == donor.Result,
                            "Trial tape changed: " + en.Id + style);
                }
            }
        }
    }
}
