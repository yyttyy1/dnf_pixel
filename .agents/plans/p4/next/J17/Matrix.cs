using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        string id, way, forks, preset, template, dir;
        int tick;
        readonly List<int> trialTicks = new();
        readonly List<int> bosses = new();
        readonly List<string> moves = new();
        int XP => config.progression.Where(r => r.level < P.level).Sum(r => r.expToNext) + P.experience;
        partial void TraceStart();
        partial void TraceBefore(CombatCommand c);
        partial void TraceAfter();
        partial void TraceSignal(CombatEvent e);
        partial void TraceEnd();

        void Signal(CombatEvent e)
        {
            TraceSignal(e);
            var b = game.Battle;
            if (b == null || !b.EncounterId.EndsWith("-04",StringComparison.Ordinal)) return;
            if (e.Type is CombatEventType.EnemyAttack or CombatEventType.EnemyWarning or CombatEventType.EnteredPhase or CombatEventType.EnemyDied)
            {
                var boss = b.Enemies.Single(a => a.Definition.kind == "boss");
                if (boss.InstanceId == e.SourceId || boss.InstanceId == e.TargetId)
                    moves.Add($"{id},{b.EncounterId},{tick},{boss.Phase},{e.Type},{e.Detail}");
            }
        }

        void Repair()
        {
            SelectGate(way == "clock" ? "捷径 · 修复钟楼" : "捷径 · 修复断桥");
            Check(game.SiteRoutes && game.Objective.StartsWith("返回"), "Missing review");
            Press(InputKey.DownArrow);
            Check(game.Objective.StartsWith("确认修复"), "Repair review");
            Press();
            Check(P.world.landmarkChoice == way && P.claimedRewards.Count == 2, "Repair changed XP");
            Load();
            Check(game.Objective.Contains("勘察"), "Survey missing");
        }

        void Fight(string node)
        {
            if (node == "C1-01")
            {
                Check(game.Trail.Active && !game.InRoom, "White stone approach");
                for (int i = 0; i < 900 && game.Trail.Near != TrailStop.Stone; ++i) Press(InputKey.None, 1);
                Check(game.Trail.Near == TrailStop.Stone, "Stone out of reach");
                Press();
            }
            var b = game.Battle;
            Check(game.Running && b?.EncounterId == node, "Room " + node);
            if (!node.StartsWith("C1-") && (node.EndsWith("-03") || node.EndsWith("-04")))
                Check(b.EncounterBranch == node.Substring(0,3) + forks[node[1]-'2'], "Wrong branch");
            bool boss = node.EndsWith("-04");
            if (boss) TraceStart();
            tick = 0;
            while (game.Running && tick < 21600)
            {
                var c = BattlePilot.Next(b, tick++);
                if (boss) TraceBefore(c);
                Play(c);
                if (boss) TraceAfter();
            }
            Check(game.Cleared && !game.Pending && P.world.worldFlags.Contains("clear:" + node), "Defeat " + node);
            if (boss)
            {
                TraceEnd();
                bosses.Add(tick);
                File.AppendAllLines(Path.Combine(dir,"signals.csv"), moves);
                moves.Clear();
            }
            Press();
            ++rooms;
        }

        void Journey(string[] grants, int[] levels, int[] xp)
        {
            Load();
            Check(P.level == 1 && !game.Ended && P.claimedRewards.Count == 0 && P.encounterCounter == 0 && !game.ReadSummit().Ready, "Not fresh");
            Check(game.Service.SwitchPreset(preset).Ok,"Preset");
            Prepare("C1-01");
            Load();
            while (P.claimedRewards.Count < 36)
            {
                int prev = P.claimedRewards.Count;
                bool survey = prev == 2 && way != "standard";
                if (survey) Repair();
                string next = game.Objective;
                bool fight = next.Contains("出发");
                string node = next.Split(' ')[0];
                if (fight && !node.StartsWith("C1-")) Prepare(node);
                if (node == "C1-04" && fight) Prepare("C1-03", true);
                if (next.Contains("选路")) next = node.Substring(0,3) + forks[node[1]-'2'] + " ";
                SelectGate(next);
                if (fight) Fight(node);
                int count = prev + (survey ? 4 : 1);
                Check(game.Walking && !game.Pending && !game.Ended && game.Rumors.Count == 0 &&
                    P.claimedRewards.Count == count && grants.Take(count).All(P.claimedRewards.Contains) &&
                    P.level == levels[count-1] && XP == xp[count-1] && P.encounterCounter == rooms &&
                    game.ReadSummit().Ready == (count == 36), $"Checkpoint {count} {next} xp={XP}");
                Load();
                File.AppendAllText(Path.Combine(dir,"ledger.csv"), $"{id},{count},{P.level},{XP},{rooms},{string.Join("|",grants.Skip(prev).Take(count-prev))}\n");
                if (count == 9) { Prepare("C1-02"); Prepare("C1-03"); }
            }
            Check(P.level == 90 && XP == 76433 && rooms == (way == "standard" ? 16 : 14) && bosses.Count == 4 &&
                P.world.landmarkChoice == (way == "standard" ? "unselected" : way) &&
                Enumerable.Range(2,3).All(n => P.world.worldFlags.Contains($"choice:C{n}-{forks[n-2]}")) &&
                new[]{"C1-02","C1-03"}.All(n => P.world.worldFlags.Contains("clear:" + n) == (way == "standard")) &&
                CampaignTables.Ledger.Where(r => r.Required == 1).Select(r => r.RewardId).OrderBy(x => x)
                    .SequenceEqual(P.claimedRewards.OrderBy(x => x)), "Ledger mismatch");
            Prepare("ENDGAME_TRIAL");
            Check(crafts == operations.Length, "Missed build operations");
            Load();
            Finish();
            Check(trialTicks.Count == 2 && trialTicks[0] == trialTicks[1], "Rematch timing");
            File.AppendAllText(Path.Combine(dir,"results.csv"),
                $"{id},{template},{preset},{way},{forks},{P.seed},{P.level},{XP},{rooms},{P.claimedRewards.Count},{crafts},{reloads},{string.Join(",",bosses)},{string.Join(",",trialTicks)},{firstEnd},{rematches},unchanged,PASS\n");
        }

        public static void Init(string folder)
        {
            File.WriteAllText(Path.Combine(folder,"ledger.csv"), "run,cumulativeGrants,level,xp,rooms,grants\n");
            File.WriteAllText(Path.Combine(folder,"signals.csv"), "run,node,tick,phase,event,detail\n");
            File.WriteAllText(Path.Combine(folder,"results.csv"), "run,template,preset,way,forks,seed,level,xp,rooms,grants,operations,reloads,c1Ticks,c2Ticks,c3Ticks,c4Ticks,trialTicks,rematchTicks,firstEnd,rematches,receipt,state\n");
        }
        public static void PlayRoutes(string folder, string template, string preset, string[] operations, string[] grants, int[] levels, int[] xp)
        {
            var rules = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Assets+"Data/Campaign.json"),
                new JsonSerializerOptions { IncludeFields = true });
            foreach (string way in new[]{"standard", "bridge", "clock"})
            foreach (char a in "AB") foreach (char b in "AB") foreach (char c in "AB")
            {
                string forks = $"{a}{b}{c}", id = template + "-" + way + "-" + forks;
                var test = new M4Game { path=Path.Combine(folder,id+".json"), dir=folder, id=id, way=way,
                    config=rules, forks=forks, preset=preset, template=template, operations=operations };
                test.Journey(grants,levels,xp);
            }
        }
    }
}
