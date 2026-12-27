using System;
using System.IO;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;

internal static partial class Check
{
    static CombatConfig config;
    static int count;

    static void Need(bool ok, string name)
    {
        if (!ok) throw new Exception(name);
        ++count;
    }

    static void Wait(BattleSimulation b, int ticks)
    {
        for (int i = 0; i < ticks; ++i) b.Tick(default);
    }

    static BattleSimulation Room(int mana = 100)
    {
        var b = new BattleSimulation(config, false, new CombatBuild { maxMp = mana });
        b.StartEncounter("C1-01");
        return b;
    }

    static void Main()
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        var t = new FamiliarTrial();
        t.Issue(FamiliarTrial.Order.Ember);
        int hp = t.Boss;
        for (int i = 0; i < 12; ++i) t.Advance(.25f, 0);
        Need(t.Boss < hp && t.Bond > 9, "trial must demonstrate passive damage risk");
        Console.WriteLine($"Trial control: three idle seconds after one summon = {hp - t.Boss} damage, {t.Bond} resonance");

        var sword = Room();
        float health = sword.Enemies[0].Health;
        Wait(sword, 360);
        Need(sword.RoomActive && sword.Enemies[0].Health == health, "idle campaign");
        sword.Tick(new CombatCommand(guard: true));
        Need(sword.Action == CombatAction.Guard, "swordsman D guard");
        sword.RetryRoom();
        sword.Tick(new CombatCommand(traverse: true));
        Need(sword.Traversing && sword.Mp == 88, "swordsman E crossing");
#if SUMMONER
        CheckSummoner();
        Integration();
#endif
        Console.WriteLine($"PASS: {count} checks, fixed 120 Hz, no profile IO");
    }
}
