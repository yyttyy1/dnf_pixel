// Run via verify.ps1; separate from the Unity assembly.
using System;
using System.IO;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        public void EnableChase() => chaseWindowMs = 300;
        public void EnableParry() => parryWindowMs = 300;
        public void Hurt() => ReceiveEnemyHit(Enemies[0], Enemies[0].Attacks[0]);
    }
}

internal static class Verify
{
    static CombatConfig cfg;
    static readonly BattleHeroPose pose = new BattleHeroPose();
    static int hits, frames;

    static void Check(bool ok, string message)
    {
        if (!ok) throw new Exception(message);
    }

    static void Step(BattleSimulation b, CombatCommand command = default)
    {
        b.Tick(command);
        pose.Sample(b);
        var (clip, clock) = (pose.Clip, pose.Ms);
        pose.Sample(b); // second draw with no rule tick
        Check(clip == pose.Clip && clock == pose.Ms, "paused pose drift");
        frames++;
    }

    static void Skill(string id, string clip, float contact, int expected, CombatCommand cmd)
    {
        string[] slots = id == "" ? new string[0] : new[] {id};
        var b = new BattleSimulation(cfg, false, new CombatBuild(slots){attackScale = .05f}, slots);
        if (clip == "A") { b.EnableChase(); b.EnableParry(); }
        int count = 0;
        for (int n=0; n<160; ++n)
        {
            // Keep a living target in range of each sampled hit, including pursuit after the lunge.
            b.Enemies[0].X = b.X + (id == "swordsman_edge_storm" ? 112 : id == "swordsman_skyfall" ? 116 : 38);
            Step(b, n == 0 ? cmd : default);
            if (b.Action == CombatAction.None) break;
            Check(pose.Clip == clip, id + " unexpected clip " + pose.Clip);
            if (clip == "D") Check((pose.Ms < 310) == b.GuardActive, "guard release");
            while (b.TryDrainEvent(out var e))
            {
                if (e.Type != CombatEventType.Hit) continue;
                Check(Math.Abs(pose.Ms-contact)<.0001f, clip + id + " missed contact frame " + pose.Ms);
                hits++; count++;
                Step(b);
                Check(Math.Abs(pose.Ms-contact)<.0001f, id + " hitstop moved");
            }
        }
        Check(count == expected && pose.Clip == "idle", clip + id + " hits=" + count);
    }

    public static void Main(string[] args)
    {
        cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(args[0]), new JsonSerializerOptions {IncludeFields=true});
        Skill("", "X", 249, 1, new CombatCommand(basicAttack:true));
        Skill("", "A", 128.5f, 1, new CombatCommand(chase:true));
        Skill("", "S", 343, 1, new CombatCommand(@break:true));
        Skill("", "D", 0, 0, new CombatCommand(guard:true));
        foreach (var name in new[]{"parry", "skyfall", "whirlwind", "edge_storm"})
        {
            string id = "swordsman_" + name;
            Skill(id, name == "parry" ? "A" : name == "skyfall" ? "S" : "X",
                name == "parry" ? 128.5f : name == "skyfall" ? 343 : 249,
                name == "whirlwind" ? 2 : name == "edge_storm" ? 3 : 1,
                new CombatCommand(equippedSkillId:id));
        }
        var b = new BattleSimulation(cfg, false);
        for (int i=0; i<30; i++)
        {
            Step(b, new CombatCommand(horizontal:1));
            if (i == 0) Check(pose.Clip == "walk", "start");
        }
        Check(pose.Clip == "run", "run");
        Step(b, new CombatCommand(jump:true));
        while (b.IsJumping) {Check(pose.Clip == "jump" && pose.Ms < 560, "flight"); Step(b);}
        Check(pose.Clip == "jump" && pose.Ms >= 560, "landing");
        Step(b, new CombatCommand(guard:true));
        Check(pose.Clip == "D", "landing blocked guard");
        b.RetryRoom(); b.Hurt(); Step(b);
        Check(pose.Clip == "hurt", "no hurt");
        b.RetryRoom(); Step(b, new CombatCommand(jump:true));
        b.RetryRoom(); Step(b);
        Check(pose.Clip == "idle", "retry while airborne");
        Console.WriteLine($"OK {frames} ticks; {hits} contact + freeze checks; 8 skills, move, jump, hurt, retry");
    }
}
