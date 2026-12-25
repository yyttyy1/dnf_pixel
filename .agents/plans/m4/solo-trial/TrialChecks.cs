using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace M4.SoloTrial
{
    // Fixed local tick scripts for testing only. No writes to room state or profiles during combat.
    public static class TrialChecks
    {
        static void Check(bool ok, string label)
        {
            if (!ok) throw new InvalidOperationException(label);
        }

        public static GameProfile Fixture()
        {
            var p = new GameProfile { level = 90 };
            p.claimedRewards.AddRange(new[] { "c4_c04_boss", "c4_q05_close" });
            p.unlockedSkills.AddRange(new[] { "swordsman_basic_attack", "swordsman_guard", "swordsman_chase",
                "swordsman_break", "swordsman_edge_storm" });
            return p;
        }

        static CombatCommand X() => new CombatCommand(1, basicAttack: true);
        static CombatCommand Script(int step, int t, int sign, string id)
        {
            switch (step)
            {
                case 0:
                    if (t == 190) return X();
                    if (id == "chase" && t == 245) return new CombatCommand(chase: true);
                    if (t == 270) return X();
                    break;
                case 1:
                    if (t == 115 || t == 195) return X();
                    break;
                case 2:
                    if (id == "guard" || id == "plain")
                    {
                        if (t == 168) return new CombatCommand(guard: true);
                    }
                    else if (t == 65 || t == 150) return X();
                    if (t == 260) return new CombatCommand(@break: true);
                    break;
                case 3:
                    if (t >= 65 && t <= 103) return new CombatCommand(depth: -sign);
                    if (t == 125 || t == 275) return X();
                    if (id == "chase" && t == 170) return new CombatCommand(chase: true);
                    if (t >= 205 && t <= 259) return new CombatCommand(1);
                    break;
                case 4:
                    if (t >= 65 && t <= 142) return new CombatCommand(depth: sign);
                    if (t == 180 || t == 330) return X();
                    if (t >= 260 && t <= (id == "chase" ? 296 : 314)) return new CombatCommand(-1);
                    break;
                case 5:
                    if (t >= 55 && t <= 93) return new CombatCommand(depth: -sign);
                    if (t >= 115 && (t - 115) % 80 == 0) return X();
                    break;
            }
            return default;
        }

        static string Replay(TrialRoom room, string id, string stop = "")
        {
            int sign = 1;
            var trace = new List<string>();
            while (room.State == TrialState.Fighting)
            {
                if (room.Step == 3) sign = room.TargetY < 500 ? 1 : -1;
                var cmd = Script(room.Step, room.LocalTick + 1, sign, id);
                if (stop == room.Phase.ToString() || (stop == "Defeated" && room.Step == 2)) cmd = default;
                if (stop == "Drain" && room.Step == 2 && room.LocalTick < 100) cmd = new CombatCommand(depth: -1);
                if (stop == "Defeated" && room.Step == 2 && room.LocalTick == 90) cmd = new CombatCommand(@break: true);
                if (stop == "Early" && room.Step == 0) cmd = room.LocalTick == 4 || room.LocalTick == 88 ? X() : default;
                if (stop == "WrongLane" && room.Step == 3) cmd = room.LocalTick == 124 || room.LocalTick == 274 ? X() : default;
                int before = room.Step;
                room.Tick(cmd);
                while (room.TryDrain(out var e)) trace.Add(e);
                if (room.Step != before && room.Step == 2) Check(room.Mp == 0, "drain transition");
                if (room.Step != before && room.Step == 3)
                {
                    float mp = id == "flow" ? 19 : id == "chase" ? 11 : 0;
                    Check(room.Mp == mp && room.BossHp == (id == "guard" ? 60 : 80), "fixed modifier effects " + id);
                    trace.Add("postS=" + room.Mp + "mp/" + room.BossHp + "boss");
                }
                Check(room.Elapsed <= 4000, "runaway");
            }
            return string.Join(" ", trace);
        }

        public static string[] Run(CombatConfig config, TrialRules rules, Cue[] cues, Dictionary<string, CombatBuild> builds)
        {
            var output = new List<string>();
            var room = new TrialRoom(config, rules, cues);
            var p = Fixture();
            var clears = new HashSet<string> { "C4-04" };
            var sets = new[] { "fixture.set" };
            bool Enter(string id, ulong seed = 20261225) => room.Enter("ENDGAME_TRIAL", p, clears, builds[id], sets, seed);
            p.level = 89;
            Check(!Enter("plain"), "level");
            p.level = 90;
            clears.Clear();
            Check(!Enter("plain"), "true clear");
            clears.Add("C4-04");
            foreach (string reward in p.claimedRewards.ToArray())
            {
                p.claimedRewards.Remove(reward);
                Check(!Enter("plain"), reward);
                p.claimedRewards.Add(reward);
            }
            Check(!room.Enter("C4-04", p, clears, builds["plain"], sets, 1), "wrong node");
            output.Add("Gate PASS: reject other node, Lv89, missing actual C4-04 win, missing either claim");
            foreach (string id in new[] { "plain", "guard", "flow", "chase" })
            {
                Check(Enter(id) && !Enter(id), "gate");
                var b = room.Build;
                Check(b.maxHp == 100 && b.maxMp == 100 && b.attackScale == 1 && b.damageReductionPercent == 0,
                    "standard stats");
                Check(id == "plain" || builds[id].maxHp > 900 && builds[id].attackScale > 10, "real equipment");
                Check(room.HasSet("fixture.set") && room.HasSkill("swordsman_edge_storm"), "retain unlocks");
                var trace = Replay(room, id);
                Check(room.State == TrialState.Cleared, id + " " + trace + " X=" + room.X + " Y=" + room.Y);
                Check(room.BossHp == 0 && !room.Retry() && !room.TryDrain(out _), "single clear");
                Check(Math.Abs(room.Hp - (id == "chase" ? 59.2f : id == "flow" ? 66 : 100)) < .001f, "risk modifier");
                output.Add(FormattableString.Invariant($"{id} WIN seed=20261225 tick={room.Elapsed} hp={room.Hp:F1} {trace}"));
                room.Leave();
                Check(Enter(id) && Replay(room, id) == trace, "same seed exact replay");
                room.Leave();
            }
            foreach (string stop in new[] { "Beat", "Early", "Defeated", "Drain", "Fold", "WrongLane", "Core" })
            {
                Check(Enter("chase"), "gate");
                var log = Replay(room, "chase", stop);
                string expected = stop == "Defeated" ? stop : "Expired:" + (stop == "Early" ? "Beat" : stop == "WrongLane" ? "Fold" : stop);
                Check(room.State == TrialState.Failed && room.Failure == expected && !log.Contains("Victory"), log);
                if (stop == "WrongLane" || stop == "Early") Check(room.Marks == 0, "wrong cue credited");
                if (stop == "Defeated") Check(room.Hp == 0 && room.Mp == 0, "death");
                int end = room.Elapsed;
                room.Tick(X());
                Check(room.Elapsed == end && room.Retry() && room.Elapsed == 0 && room.Step == 0 && room.Hp == 100 &&
                    room.Mp == 100 && room.BossHp == 100 && room.Action == CombatAction.None, "retry");
                Replay(room, "chase");
                Check(room.State == TrialState.Cleared, "retry victory");
                output.Add(stop + " FAIL as expected: " + expected + "@" + end + " -> retry WIN@" + room.Elapsed);
                room.Leave();
            }
            Check(Enter("guard"), "start abandon");
            room.Tick(X());
            room.Leave();
            Check(room.State == TrialState.Town && room.Build == null && !room.TryDrain(out _) && !room.Retry() &&
                p.claimedRewards.Count == 2 && p.level == 90, "abandon without settlement");
            var lanes = new HashSet<int>();
            for (ulong seed = 0; seed < 8; seed++)
            {
                Check(Enter("plain", seed), "seed gate");
                Replay(room, "plain", "Fold");
                lanes.Add(room.TargetY);
                Check(room.Retry(), "seed restart");
                Replay(room, "plain");
                Check(room.State == TrialState.Cleared, "mirrored lanes");
                room.Leave();
            }
            Check(lanes.SetEquals(new[] {444,556}), "seed coverage");
            output.Add("PASS abandon to town, no settlement; seeds 0..7 mirrored Y=444/556 retry clear");
            return output.ToArray();
        }
    }
}
