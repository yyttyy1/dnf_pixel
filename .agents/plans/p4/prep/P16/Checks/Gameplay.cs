using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    static partial class RaidChecks
    {
        static partial void Observe(string job, string plan, RaidBuildSeat seat)
        {
            if (job == "swordsman") Sword(plan, seat);
            else Caster(plan, seat);
        }

        static void Sword(string plan, RaidBuildSeat seat)
        {
            var cfg = shared.Config;
            var learned = new HashSet<string>(cfg.skills.Select(s => s.id).Where(seat.Build.HasUnlockedSkill));
            TrialPlayer Start() => new TrialPlayer(cfg, seat.Build, learned, 500, 500);
            var player = Start();
            player.Tick(new CombatCommand(guard: true), null);
            Check(player.Pulse(540, 500, 34) == "PerfectBlock", "frontal perfect");
            float damage = 0;
            for (int n = 0; n < 220 && damage == 0; n++)
                player.Tick(new CombatCommand(@break: true), (hit, d) => { damage += d; return true; });
            Check(Near(damage, plan == "B" ? 40 : 20), "perfect break");
            float Mp(float hurt)
            {
                var s = Start();
                if (hurt > 0) s.Pulse(540, 500, hurt);
                s.Drain();
                for (int n = 0; n < 180 && s.Mp == 0; n++) s.Tick(new CombatCommand(basicAttack: true), (e, d) => true);
                return s.Mp;
            }
            float high = Mp(0), low = Mp(31);
            Check(high == (plan == "C" ? 22 : 8) && low == (plan == "C" ? 14 : 8), "sword high/low");
            if (plan == "C") Check(Mp(30) == 22, "70 inclusive");
            var hurt = Start();
            hurt.Pulse(540, 500, 34);
            Check(Near(hurt.Hp, plan == "A" ? 59.2f : 66), "actual boot cost");
            int Gap(bool land)
            {
                var s = Start();
                int first = 0, second = 0;
                bool chase = false;
                for (int i = 1; i <= 840 && second == 0; i++)
                {
                    var command = new CombatCommand(basicAttack: !chase, chase: chase);
                    chase = false;
                    s.Tick(command, (e, d) => {
                        if (s.Action == CombatAction.BasicAttack) chase = true;
                        if (s.Action != CombatAction.Chase) return true;
                        if (first == 0) first = i; else second = i;
                        return land;
                    });
                }
                Check(first > 0 && second > first, "second chase");
                return second - first;
            }
            int onHit = Gap(true), onMiss = Gap(false);
            Check(plan == "A" ? onHit < onMiss && onMiss < 480 : onHit >= 480 && onMiss >= 480, "chase refund only on hit");
            File.AppendAllText("actions.csv", $"swordsman,{plan},{onHit},{onMiss},{damage},{high},{low},{hurt.Hp},-\n");
        }

        static void Caster(string plan, RaidBuildSeat seat)
        {
            var cfg = SummonGrowth.Project(shared.Config, "summoner");
            var events = new List<SummonEvent>();
            BattleSimulation Start()
            {
                var sim = new BattleSimulation(cfg, false, seat.Build);
                SummonGear.Attach(sim);
                sim.SummonSignal += events.Add;
#if P16_FULL
                sim.StartTrialCaster(CampaignTables.Rules[0]);
#endif
                return sim;
            }
            float Tick(BattleSimulation sim, CombatCommand input, bool open = true)
            {
#if P16_FULL
                return sim.TickTrialCaster(input, Mechanic.Drain, (int)sim.X + 45, (int)sim.Y, open, 100);
#else
                foreach (var e in sim.Enemies) { e.X = sim.X + 45; e.Y = open ? sim.Y : -800; e.Health = 500; }
                sim.Tick(input);
                return 0;
#endif
            }
            int Fox(bool hit)
            {
                var sim = Start();
                Tick(sim, new CombatCommand(chase: true));
                Tick(sim, new CombatCommand(chase: true), hit);
                return sim.Summon.FoxCooldown;
            }
            int landed = Fox(true), missed = Fox(false);
            Check(landed == (plan == "A" ? 216 : 480) && missed == (plan == "A" ? 336 : 480), "fox hit-only refund");
            var mage = Start();
            Tick(mage, new CombatCommand(chase: true));
            float before = mage.Mp;
            Tick(mage, new CombatCommand(basicAttack: true));
            float high = mage.Mp - before;
            Check(high == (plan == "C" ? 22 : 8), "owner high MP");
            // Three pets, one long press. No pet may issue a second hand credit or pursuit refund.
            Tick(mage, new CombatCommand(chase: true));
            Tick(mage, new CombatCommand(@break: true));
            Tick(mage, new CombatCommand(guard: true));
            Tick(mage, new CombatCommand(guard: true));
            for (int handIndex = 0; handIndex < 3; handIndex++)
            {
                for (int i = 0; i < 40; i++) Tick(mage, default);
                Tick(mage, new CombatCommand(basicAttack: true));
            }
            Check(mage.Summon.Bond == 100 && mage.Summon.Active == 3, "three live contracts");
            float beforeRally = mage.Mp;
            Tick(mage, new CombatCommand(basicAttack: true, held: SummonHold.Attack));
            for (int i = 1; i < 36; i++) Tick(mage, new CombatCommand(held: SummonHold.Attack));
            Check(events.Count(e => e.Outcome == "rally") == 3 && events.Count(e => e.Kind == "summon.combo.success") == 1 &&
                mage.Mp == beforeRally, "rally counts once and pays no hand bonus");
            float low = -1, hp = -1, damage = -1;
            long lowHpRun = -1;
#if P16_FULL
            var guard = Start();
            Tick(guard, new CombatCommand(ward: true));
            Check(guard.TrialPulse((int)guard.X + 45, (int)guard.Y) == "PerfectBlock", "real intercept");
            damage = Tick(guard, new CombatCommand(@break: true));
            Check(Near(damage, plan == "B" ? 46 : 23) && guard.Mp == 75, "intercept x1 / x2");
            var hurt = Start();
            lowHpRun = hurt.Summon.RunId;
            hurt.TrialPulse((int)hurt.X + 45, (int)hurt.Y);
            hp = hurt.Hp;
            Check(Near(hp, plan == "A" ? 59.2f : 66), "caster boot cost");
            hurt.DrainTrialCaster();
            for (int i = 0; i < 160 && hurt.Mp == 0; i++) Tick(hurt, new CombatCommand(basicAttack: true));
            low = hurt.Mp;
            Check(low == (plan == "C" ? 14 : 8), "owner low MP");
#endif
            int refund = 0, hand = 0, intercept = 0, combos = 0;
            foreach (var run in events.GroupBy(e => e.RunId))
            {
                var gear = new SummonGear(run.Key, seat.Build);
                foreach (var evt in run)
                {
                    var credit = gear.Accept(evt, run.Key != lowHpRun);
                    refund += credit.RefundMs;
                    hand += credit.Mp;
                    intercept += credit.InterceptPercent;
                    var copy = gear.Accept(evt, run.Key != lowHpRun);
                    Check(copy.Mp + copy.RefundMs + copy.InterceptPercent == 0, "duplicate hand event");
                }
                combos += gear.ComboCount;
            }
            Check(combos == 1 && refund == seat.Build.chaseHitCooldownRefundMs * 2, "one effect per successful command");
#if P16_FULL
            Check(intercept == seat.Build.perfectBlockBreakBonusPercent && hand == (plan == "C" ? 62 : 0), "one trigger each");
#else
            Check(hand == (plan == "C" ? 56 : 0), "single hand trigger");
#endif
            File.AppendAllText("actions.csv", $"summoner,{plan},{landed},{missed},{damage},{high},{low},{hp},{events.Count}\n");
        }
    }
}
