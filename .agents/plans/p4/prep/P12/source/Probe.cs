// Offline P12 evidence only: compile alongside J21's unchanged rule sources.
using System;
using System.IO;
using System.Text.Json;
using DnfPixel.Combat;

internal static class Probe
{
    static CombatConfig config;
    static BattleSimulation Mage()
    {
        var b = new BattleSimulation(config, true);
        b.StartEncounter("C1-01");
        b.EnableSummoner();
        foreach (var e in b.Enemies) { e.State = EnemyState.Recovering; e.StateDurationMs = 5000; }
        return b;
    }

    static void Stone(BattleSimulation b, bool lethal = false)
    {
        var foe = b.Enemies[0];
        foe.X = b.X + 48; foe.Y = b.Y;
        foe.CurrentAttack = config.EnemyAttack("thrower_stone");
        if (lethal) foe.CurrentAttack.damage = 10000;
        foe.TargetX = b.X; foe.TargetY = b.Y;
        foe.State = EnemyState.Attacking;
        foe.StateMs = 0; foe.StateDurationMs = foe.CurrentAttack.activeMs;
        foe.AttackResolved = false;
    }

    static void Trace(BattleSimulation b, string test, int i)
    {
        var s = b.Summon;
        Console.WriteLine(JsonSerializer.Serialize(new {test, i, s.RunId, b.Facing, b.X, b.Y, b.Hp,
            b.HurtMs, b.IsJumping, b.HeroFlightMs, b.JumpHeight, b.Windborne, b.WindTicks,
            s.Blink, s.BlinkCooldown, s.Phased, s.FromX, s.FromY, s.ToX, s.ToY}));
    }

    static void Main(string[] args)
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(args[0]),
            new JsonSerializerOptions { IncludeFields = true });
        var blink = new CombatCommand(traverse:true, traverseX:1, traverseY:1);
        foreach (var test in new[]{"blink", "jump", "wind", "hurt", "air", "late", "turn", "wind-only"})
        {
            var b = Mage();
            for(int i = 0; i <= 100; i++)
            {
                if (test == "hurt" && i == 0 || test == "air" && i == 24 || test == "late" && i == 52) Stone(b);
                b.Tick(i == 0 ? test == "blink" ? blink : new CombatCommand(
                    jump:test != "hurt" && test != "wind-only", updraft:test == "wind" || test == "wind-only") :
                    test == "turn" && i == 26 ? new CombatCommand(-1,0) : default);
                Trace(b,test,i);
            }
        }
        for(int age=0; age<26; age++)
        {
            // A physical attack on each blink age. The move tick must target the new position.
            var b = Mage();
            for(int i=0; i<age; i++) b.Tick(i==0 ? blink : default);
            Stone(b);
            if(age==7) { b.Enemies[0].TargetX=b.Summon.ToX; b.Enemies[0].TargetY=b.Summon.ToY; }
            b.Tick(age==0 ? blink : default);
            Trace(b,"blink-stone",age);
        }
        foreach(var test in new[]{"blink", "jump", "wind", "hurt", "air", "down"})
        {
            var b = Mage();
            b.Tick(test=="blink" ? blink : new CombatCommand(jump:test!="hurt",updraft:test=="wind"));
            for(int i=0; i<7; i++) b.Tick(default);
            if(test=="air" || test=="hurt" || test=="down") { Stone(b, test=="down"); b.Tick(default); }
            Trace(b,"retry-" + test,0);
            b.RetryRoom();
            Trace(b,"retry-" + test,1);
        }
    }
}
