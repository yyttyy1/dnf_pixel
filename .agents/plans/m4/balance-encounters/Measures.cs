using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

namespace M4.Journey
{
    // Private test fixture. Attack events are nominal; remaining health comes from the simulation.
    sealed class Measures
    {
        public readonly List<string> cues = new();
        public void See(int tick, CombatEvent e)
        {
            string kind = e.Type switch {
                CombatEventType.EnemyWarning => "W", CombatEventType.EnemyAttack => "A",
                CombatEventType.PlayerHurt => "H", CombatEventType.Interrupted => "I",
                CombatEventType.EnteredPhase => "P", CombatEventType.EnemyDied => "K",
                _ => null
            };
            if (kind != null) cues.Add($"{tick}:{kind}:{e.SourceId}:{e.TargetId}:{e.Detail}:{e.Damage:0.###}");
        }

        // One sentinel from mine-balance: after the slinger dies commit to the second shield.
        // Do not submit a claim or touch the campaign's active combat instance.
        public static object Swap(ProgressionService service)
        {
            Tape record = null;
            string expected = null;
            object row = null;
            for (int pass = 0; pass < 2; pass++)
            {
                var b = ChapterBattle.Start(service, "C2-03", "C2-A");
                var t = new Tape(b.EncounterId, record);
                while (b.RoomActive && t.Tick < 10800)
                {
                    b.Tick(t.Next(() => BattlePilot.Next(b, t.Tick, b.Enemies[1].IsAlive ? null : "rail-2")));
                    while (b.TryDrainEvent(out var ev)) t.Observe(ev);
                }
                if (b.RoomActive || t.Clears + t.Defeats != 1) throw new Exception("Swap unresolved");
                row = new { ticks = t.Tick, b.Hp, b.MaxHp, won = t.Clears == 1, trace = t.Summary(), t.measure.cues };
                if (pass == 1 && Tape.Encode(row) != expected) throw new Exception("Swap replay drift");
                record = t;
                expected = Tape.Encode(row);
            }
            return row;
        }
    }
}
