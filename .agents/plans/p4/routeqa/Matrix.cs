using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;

// This partial augments the test harness only; no changes to room state or saves to unlock content.
public sealed partial class RescueProbe
{
    sealed class Visibility
    {
        public int elapsed, phase, mechanic, warning, attack;
        public bool warned, active;
    }
    readonly Visibility[] visibility = {new Visibility(),new Visibility(),new Visibility(),new Visibility()};

    // Count positions on actual input ticks. A warning that gets cancelled is not a landed attack.
    void Sample(BattleSimulation room)
    {
        if (!room.EncounterId.EndsWith("-04",StringComparison.Ordinal)) return;
        int c=room.EncounterId[1]-'1';
        var v=visibility[c];
        ++v.elapsed;
        foreach (var e in room.Enemies)
        {
            if (e.Definition.kind!="boss" || !e.IsAlive || e.Phase<2) continue;
            ++v.phase;
            if (e.IsWarning && !v.warned) ++v.warning;
            if (e.IsAttacking && !v.active) ++v.attack;
            v.warned=e.IsWarning;
            v.active=e.IsAttacking;
            if (c==0 ? room.BellStep!=GateBellStep.None : c==1 ? room.MineVenting :
                c==2 ? room.RiftStamp : room.CourtEchoPending) ++v.mechanic;
        }
    }

    void TrialCommand(CombatCommand c) => Press(c.BasicAttack ? InputKey.X : c.Guard ? InputKey.D :
        c.Break ? InputKey.S : c.Chase ? InputKey.A : c.Jump ? InputKey.C : InputKey.None, c.Horizontal, c.Depth);

    string Journey(string forks, int[] levels, string template, string preset)
    {
        Check(P.level == 1 && P.claimedRewards.Count == 0 && !g.Ended, "not fresh");
        Check(g.Service.SwitchPreset(preset).Ok,"missing preset "+preset);
        Prepare("C1-01");
        Load();
        FirstChapter();
        Choose("交付首章委托");
        Load();
        Check(P.level == 10 && P.claimedRewards.Count == 9 && P.world.landmarkChoice == (way == "standard" ? "unselected" : way), "C1 choice");
        Prepare("C1-02"); Prepare("C1-03");
        int choices = 0, fights = 0;
        string bosses = "";
        int[] timings = new int[3];
        for (int step = 9; step < levels.Length; ++step)
        {
            string next = g.Objective;
            string node = next.Split(' ')[0];
            int region = node[1] - '2';
            Check(region >= 0 && region <= 2, "expected regional route");
            string fork = node.Substring(0, 3) + forks[region];
            if (next.Contains("选路"))
            {
                choices++;
                Choose(fork + " ");
            }
            else if (next.Contains("出发"))
            {
                Prepare(node);
                Load();
                Check(g.Objective == next,"lost objective after crafting");
                Press(confirm);
                var b = g.Battle;
                Check(g.Running && b != null && b.EncounterId == node, "wrong room");
                if (node.EndsWith("-03") || node.EndsWith("-04")) Check(b.EncounterBranch == fork,"wrong regional spawn");
                bool boss = node.EndsWith("-04");
                string before = Receipt;
                int t = 0;
                // Simulate a write failure during each regional boss payout. Combat must not run twice.
                using (boss ? Block() : null)
                {
                    for (; t < 21600 && g.Running; ++t) Pilot(t);
                    Check(!g.Running && !g.Defeated,$"{node} stopped {b.Phase}, HP {b.Hp}, alive {string.Join(",",b.Enemies.Where(e=>e.IsAlive).Select(e=>e.Definition.id+":"+e.Health))}");
                    if (boss)
                    {
                        Check(g.Pending && !g.Cleared && before == Receipt, "locked boss receipt");
                        Press(confirm);
                        Check(g.Pending && before == Receipt, "locked retry");
                    }
                }
                if (boss) { Press(confirm); timings[region] = t; bosses += $" {node}={t}t/{(int)b.Hp}hp"; }
                Check(g.Cleared && !g.Pending && P.world.worldFlags.Contains("clear:"+node),"payout after unlock");
                Press(confirm);
                ++fights;
            }
            else Press(confirm);
            Check(!g.InRoom && !g.Pending && P.claimedRewards.Count == step+1 && P.level == levels[step], $"checkpoint {step+1} {next}");
            Load();
        }
        int rooms = way == "standard" ? 16 : 14;
        Check(fights == 12 && choices == 3 && P.encounterCounter == rooms && P.level == 90 && g.Objective.StartsWith("终局试炼"),"endgame gate");
        Prepare("ENDGAME_TRIAL");
        Load();
        string receipt = Receipt;
        Press(confirm);
        Check(g.InTrial && g.Running && !g.Ended && g.Trial.PresetId == preset,"entry or build");
        var inputs = new TrialInputs(template);
        int ticks = 0;
        for (; ticks < 21600 && g.Running; ++ticks) TrialCommand(inputs.Next(g.Trial));
        Check(g.Cleared && !g.Ended && receipt == Receipt, "trial not cleared or premature payout: " + g.LastSignal);
        using (Block())
        {
            Press(confirm);
            Check(g.InTrial && g.Cleared && !g.Ended && receipt == Receipt,"ending changed while locked");
        }
        Press(confirm);
        Check(g.Ended && !g.InRoom,"ending retry");
        Load();
        Check(g.Ended && P.level == 90 && P.encounterCounter == rooms && g.Objective.Contains("再战"),"ending lost");
        string done = Receipt;
        Press(confirm);
        inputs = new TrialInputs(template);
        for (int t=0; t<21600 && g.Running; ++t) TrialCommand(inputs.Next(g.Trial));
        Check(g.Cleared && g.Ended, "rematch");
        Press(confirm);
        Load();
        Check(g.Ended && !g.InRoom && done == Receipt, "rematch paid twice");
        // End-of-game backup must still be readable if a future save is interrupted.
        var shadow = path+".recovery";
        File.Copy(path,shadow+".bak");
        File.WriteAllText(shadow,"{truncated");
        var recover = new Campaign(config,shadow);
        Check(recover.Ended && ProfileCodec.Encode(recover.P) == Snapshot,"backup recovery mismatch");
        Check(recover.Service.SaveNow(out _) && File.ReadAllText(shadow+".bak") == File.ReadAllText(path),"save after recovery damaged backup");
        Check(new Campaign(config,shadow).Ended, "recovered ending missing");
        Console.WriteLine($"PASS {name}: Lv90 {rooms} rooms, 36 grants,{bosses}, trial={ticks}t, retry/rematch/backup");
        return $"{template},{preset},{way},{forks},{P.seed},{rooms},{P.claimedRewards.Count},{string.Join(",",timings)},{ticks},PASS";
    }

    public static void Matrix(string folder,string json,string[] operations,int[] levels,string template,string preset)
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json), new JsonSerializerOptions { IncludeFields=true });
        int count = 0;
        foreach (var way in new[]{"standard","bridge","clock"})
        foreach (var a in "AB") foreach (var b in "AB") foreach (var c in "AB")
        {
            string forks = $"{a}{b}{c}";
            var run = new RescueProbe(config,folder,way,template+"-"+way+"-"+forks,operations);
            var result = run.Journey(forks,levels,template,preset);
            File.AppendAllText(Path.Combine(folder,"results.csv"), result+"\n");
            for (int chapter=0;chapter<4;chapter++)
            {
                var v=run.visibility[chapter];
                File.AppendAllText(Path.Combine(folder,"visibility.csv"),
                    $"{template},{way},{forks},C{chapter+1},{v.elapsed},{v.phase},{v.mechanic},{v.warning},{v.attack}\n");
            }
            count++;
        }
        Console.WriteLine($"PASS {template} {count}/24 distinct routes");
    }
}
