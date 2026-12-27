using System;
using System.IO;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Adventure;

// Compile into the same assembly as the frozen campaign in check.py, never into Assets.
internal static class PoseReplay
{
    static readonly HashSet<string> paths = new HashSet<string>();
    static readonly EnemyPose pose = new EnemyPose();
    static int tick;
    static void Require(bool ok, string why) { if (!ok) throw new Exception(why); }

    static void Sample(CombatEnemy e, EnemyState state, float ms, float duration, int row)
    {
        e.State = state; e.StateMs = ms; e.StateDurationMs = duration;
        pose.Read(e, ++tick);
        paths.Add(pose.Path);
        string path = pose.Path;
        int col = pose.Column;
        Require(pose.Row == row && col >= 0 && col < 8, "Pose mismatch: " + path);
        pose.Read(e, tick);
        Require(pose.Path == path && pose.Row == row && pose.Column == col, "Pause drift: " + path);
    }

    public static void Main()
    {
        var scenes = new HashSet<string>();
        foreach (var node in File.ReadLines("rooms.txt"))
        {
            string selected = BattleScenery.PathFor(node, false, false);
            scenes.Add(selected);
            if (node == "C1-04")
            {
                Require(selected.EndsWith("sentry"), "Bridge goes to tower");
                scenes.Add(BattleScenery.PathFor(node, true, false));
                scenes.Add(BattleScenery.PathFor(node, true, true));
            }
            if (node.StartsWith("C3-")) Require(selected.Contains("/rift/"), "Wrong C3 terrain");
            if (node.StartsWith("C4-")) Require(selected.Contains("/court/"), "Wrong C4 terrain");
        }
        File.WriteAllLines("scenes.txt", scenes);
        foreach (string line in File.ReadLines("casts.tsv"))
        {
            var p = line.Split('\t');
            var def = new EnemyDefinition { id = p[0], kind = p[1], maxHp = 12 };
            var attack = new EnemyAttackDefinition { id = p[2] };
            var e = new CombatEnemy(def, new[] { attack }, "spawn", 800, 440);
            Sample(e, EnemyState.Approaching, 0, 0, 0);
            Require(pose.Path.EndsWith("/" + def.id), "Retry inherited another actor");
            e.X--;
            Sample(e, EnemyState.Approaching, 0, 0, 1);
            if (p[3] == "2")
            {
                e.Phase = 2;
                Sample(e, EnemyState.Staggered, 0, 900, e.Definition.id == "gatekeeper" ? 0 : 5);
                Sample(e, EnemyState.Approaching, 0, 0, 0);
                Require(pose.Path.EndsWith("_p2"), "Wrong second phase");
            }
            e.CurrentAttack = attack;
            for (int i = 0; i <= 8; ++i) Sample(e, EnemyState.Warning, i*90, 720, 2);
            if (def.id == "stone_thrower")
            {
                Sample(e, EnemyState.Warning, 449.99f, 750, 2);
                Require(pose.Column == 4, "Missing hand stone");
                Sample(e, EnemyState.Warning, 450, 750, 2);
                Require(pose.Column == 5, "In-flight stone duplicated");
            }
            string cast = pose.Path;
            Sample(e, EnemyState.Attacking, 20, 80, 3);
            Require(cast == pose.Path, "Attack art changed");
            e.CurrentAttack = null;
            Sample(e, EnemyState.Recovering, 600, 600, 4);
            Require(cast == pose.Path && pose.Column == 7, "Lost cast during recovery");
            Sample(e, EnemyState.Staggered, 0, 900, 5);
            if (def.id != "gatekeeper") continue;
            Sample(e, EnemyState.Staggered, 55, 1800, e.Phase);
            e.ChargeHitWall = true;
            Sample(e, EnemyState.Staggered, 80, 1400, 5);
            Require(pose.Path.EndsWith("_extra"), "Wall pose");
            e.FlashMs = 185;
            Sample(e, EnemyState.Approaching, 0, 0, 2+e.Phase);
        }
        File.WriteAllLines("paths.txt", paths);
        Console.WriteLine("Pose samples: " + tick + " (each redrawn under pause), distinct sheets: " + paths.Count);
    }
}
