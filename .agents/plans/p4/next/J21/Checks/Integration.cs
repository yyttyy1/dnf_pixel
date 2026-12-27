using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

internal static partial class Check
{
    static void Integration()
    {
        var profile = InputProfile.CreateDefault();
        Need(profile.Assign(InputActionId.Interact, InputKey.V).Changed, "remap ward");
        CombatCommand Read(InputKey key, bool consumed = false) =>
            SummonControls.Read(0, 0, id => profile.GetKey(id) == key, id => profile.GetKey(id) == key, consumed);
        var b = Mage();
        b.StartEncounter("C1-04");
        var boss = b.Enemies[0];
        boss.CurrentAttack = config.EnemyAttack("gate_wall_charge");
        boss.State = EnemyState.Warning;
        b.Tick(Read(InputKey.D));
        b.Tick(Read(InputKey.A));
        b.Tick(Read(InputKey.A));
        Need(boss.State == EnemyState.Warning && !b.BellPreview && b.BellStep == GateBellStep.None,
            "familiar must not activate the bell");
        while (b.TryDrainEvent(out var e))
            Need(e.Type != CombatEventType.WallStunned && e.SourceId != "world.bell", "fabricated rescue");
        bool rang = b.RingBell();
        b.Tick(Read(InputKey.V, rang));
        Need(rang && boss.State == EnemyState.Staggered && b.Summon.Ward == 0, "bell did not own its edge");
        b.Tick(Read(InputKey.Z));
        Need(b.Summon.Ward == 0, "old Z still active after remap");
        b.Tick(Read(InputKey.V));
        Need(b.Summon.Ward == 108, "new V press must open ward");
        var lastRun = b.Summon.RunId;
        var spend = b.Mp;
        b.SuspendSummons();
        Need(b.Summon.Active == 0 && b.Summon.Ward == 0 && b.Summon.Bond == 0, "lost focus retained pets");
        Need(b.Summon.RunId != lastRun && b.Summon.WardCooldown > 0 && b.Mp == spend,
            "focus replay retained ledger, cleared ward cooldown or refunded costs");
        Console.WriteLine("Z -> V remap, actual bell before ward, no pet interaction, focus dismissal");

        var build = new CombatBuild(new[] { "summoner_basic" }) {
            maxMp = 240, cooldownScale = .8f, basicHitMpBonus = 4, basicHitHighHpBonus = 6,
            highHpThresholdPercent = 70, chaseHitCooldownRefundMs = 500, perfectBlockBreakBonusPercent = 100
        };
        b = new BattleSimulation(config, false, build);
        b.StartEncounter("C1-02");
        SummonGear.Attach(b);
        var events = new List<SummonEvent>();
        b.SummonSignal += events.Add;
        foreach (var enemy in b.Enemies) { enemy.X = b.X + 60; enemy.Y = b.Y; enemy.Health = 10000; }
        b.Tick(Read(InputKey.A));
        b.Tick(Read(InputKey.A));
        Need(b.Summon.FoxCooldown == 324, "pursuit refund must apply once after CDR");
        float mp = b.Mp;
        b.Tick(Read(InputKey.X));
        Need(b.Mp == mp + 18 && events.Count(e => e.Kind == "summon.hit.basic") == 1,
            "hand strike on two targets should restore 8 + 4 + 6 once");
        b.Tick(Read(InputKey.S));
        b.Tick(Read(InputKey.D));
        b.Tick(Read(InputKey.D));
        for (int n = 0; n < 5 && b.Summon.Bond < 100; ++n) { Wait(b, 45); b.Tick(Read(InputKey.X)); }
        Need(b.Summon.Active == 3 && b.Summon.Bond == 100, "three pet resonance");
        mp = b.Mp;
        b.Tick(Read(InputKey.X));
        Hold(b, SummonHold.Attack, 35);
        var rally = events.Single(e => e.Kind == "summon.combo.success");
        var hits = events.Where(e => e.CommandSequence == rally.CommandSequence && e.AttackSequence > 0).ToList();
        Need(hits.Count == 3 && hits.Sum(e => e.Amount) == 135 && b.Mp == mp, "rally ownership and MP");
        var repeat = new SummonGear(rally.RunId, build);
        foreach (var e in events) { repeat.Accept(e, true); repeat.Accept(e, true); }
        Need(repeat.CommandCount == events.Count(e => e.Kind.StartsWith("summon.command.")) &&
            repeat.ComboCount == 1 && repeat.PetAttackCount == 6, "gear duplicate replay");
        b.RetryRoom();
        Need(b.Summon.RunId != rally.RunId && b.Summon.Active == 0, "retry reused ledger");
        Console.WriteLine("G08: two targets, CDR, pursuit refund, three-pet combo, duplicate delivery, fresh retry ledger");

        b = new BattleSimulation(config, true, build);
        b.StartEncounter("C1-01");
        SummonGear.Attach(b);
        var foe = b.Enemies[0];
        foe.X = b.X + 48; foe.Y = b.Y;
        foe.CurrentAttack = config.EnemyAttack("thrower_stone");
        foe.TargetX = b.X; foe.TargetY = b.Y;
        foe.State = EnemyState.Attacking;
        foe.StateDurationMs = foe.CurrentAttack.activeMs;
        b.Tick(Read(InputKey.V));
        b.Tick(Read(InputKey.S));
        Need(foe.Health == foe.MaxHealth - 46 && b.Summon.OwlCooldown == 768, "precision intercept");
        b.Tick(Read(InputKey.A));
        b.Tick(Read(InputKey.A));
        int death = 0, clear = 0;
        while (b.TryDrainEvent(out var e))
        {
            if (e.Type == CombatEventType.EnemyDied && e.SourceId == "player") death++;
            if (e.Type == CombatEventType.RoomCleared) clear++;
        }
        Need(death == 1 && clear == 1 && b.Summon.Active == 0, "owner kill receipt and room cleanup");
        Console.WriteLine("G08: actual precision block -> +100% intercept; one kill, one room clear");
    }
}
