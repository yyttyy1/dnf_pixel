using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    // One actual M4 player per seat. Only the two locked sword forms can use optional slots, during open Core.
    internal sealed class RaidFighter
    {
        readonly TrialPlayer sword;
        readonly BattleSimulation caster;
        internal TrialPlayer Sword => sword;
        internal BattleSimulation Caster => caster;
        internal string PulseSignal { get; private set; }
        readonly string job;
        readonly float cost;
        readonly int basicReach, breakReach;
        readonly TrialRules rules;
        int messageTime;
        string feedback;

        internal float X => sword?.X ?? caster.X;
        internal float Y => sword?.Y ?? caster.Y;
        internal float Hp => sword?.Hp ?? caster.Hp;
        internal bool Alive => Hp > 0;
        internal bool Airborne => sword != null ? sword.VisualJump > 0 : caster.IsJumping || caster.Summon.Blink > 0;
        internal bool Grounded => Alive && !Airborne;
        internal bool Free => Grounded && (sword != null ? sword.Action == CombatAction.None && sword.VisualHurt <= 0 :
            caster.HurtMs <= 0 && caster.Summon.Cast == 0);
        internal CombatAction HitAction { get; private set; }
        internal float Damage { get; private set; }
        internal int Beats, Interrupts, Swaps, Saves, Blocks, Flanks, Rescue;
        internal int FlankTick = -1000;
        internal float CoreDamage;
        int liftContacts, arcContacts;
        internal bool Marked;

        internal RaidFighter(CombatConfig config, TrialRules rules, string job, CombatBuild build, string[] slots = null)
        {
            this.rules = rules;
            this.job = job;
            if (job == CharacterClassCatalog.Summoner)
            {
                var data = SummonGrowth.Project(config, job);
                caster = new BattleSimulation(data, false, build);
                SummonGear.Attach(caster);
                caster.StartTrialCaster(rules);
                cost = caster.TrialInterceptCost;
                // Same owner ranges as HandStrike and SelectTarget(owl), including conductor radius.
                basicReach = 128 + rules.TargetRadius;
                breakReach = 700 + rules.TargetRadius;
                return;
            }
            var learned = new HashSet<string>(config.skills.Where(s => build.HasUnlockedSkill(s.id)).Select(s => s.id));
            sword = new TrialPlayer(config, build, learned, rules.SpawnX, rules.CenterY, slots);
            cost = config.Skill("swordsman_break").mp;
            int Reach(string id) => rules.TargetRadius + (int)config.Skill(id).segments
                .SelectMany(seg => seg.events ?? Array.Empty<SkillEvent>()).Where(e => e.active && e.type == "hitbox")
                .Max(e => e.offset[0] + e.size[0] * .5f);
            basicReach = Reach("swordsman_basic_attack");
            breakReach = Reach("swordsman_break");
        }

        internal void Say(string text) { feedback = text; messageTime = 72; }
        internal void Drain()
        {
            if (sword != null) sword.Drain(); else caster.DrainTrialCaster();
        }
        internal void ClearInput() => caster?.Summon.CancelHolds();
        internal void End() => caster?.EndTrialCaster();
        internal void Revive()
        {
            if (sword != null) sword.RescueInTrial(60); else caster.RescueTrialCaster(60);
            Rescue = 0;
            Say("获救");
        }

        internal bool Pulse(int x, int y)
        {
            if (!Alive) return false;
            string result = (sword != null ? sword.VisualJump > 0 : caster.IsJumping) ? "Evade" :
                sword?.Pulse(x, y, rules.PulseDamage) ?? caster.TrialPulse(x, y);
            PulseSignal = result;
            if (!Alive)
            {
                caster?.SuspendSummons();
                Marked = false;
                FlankTick = -1000;
                Say("倒下");
            }
            else if (result == "Block" || result == "PerfectBlock")
            {
                Say(result == "Block" ? "格挡" : "精挡");
                return true;
            }
            else Say(result == "Hurt" ? "受击" : "脱线");
            return false;
        }

        // Both players resolve against the same phase and pre-hit pool. No client-provided hits.
        internal void Tick(CombatCommand c, Mechanic phase, int x, int y, bool open, bool occupied,
            bool warning, float pool)
        {
            Damage = 0;
            PulseSignal = null;
            HitAction = CombatAction.None;
            if (!Alive) return;
            if (messageTime > 0 && --messageTime == 0) feedback = null;
            string Miss() => !open ? "未开窗" : !occupied ? "换到本人钟" :
                Math.Abs(Y - y) > 32 ? "未对线" : "背向或太远";
            if (caster != null)
            {
                bool attempted = c.BasicAttack || c.Break;
                bool dry = c.Break && (caster.Mp < cost || caster.Summon.OwlCooldown > 0);
                Damage = caster.TickTrialCaster(c, phase, x, y, open && occupied, pool, warning);
                HitAction = caster.TrialAction;
                if (attempted && Damage <= 0 && !dry && (!open || !occupied || Math.Abs(Y-y) > 32 ||
                    (x - X) * caster.Facing < -rules.TargetRadius || Math.Abs(x-X) > (c.Break ? breakReach : basicReach)))
                    Say(Miss());
                return;
            }
            sword.Tick(c, (hit, damage) => {
                bool form = sword.FormId != null;
                if (!open || !occupied || (form ? phase != Mechanic.Core ||
                    !SwordForms.Reaches(hit, x - X, y - Y, sword.Facing) : Math.Abs(Y - y) > 32 ||
                    Math.Abs(X + sword.Facing * hit.offset[0] - x) > hit.size[0] * .5f + rules.TargetRadius))
                { Say(Miss()); return false; }
                if ((phase == Mechanic.Beat || phase == Mechanic.Fold) &&
                    sword.Action != CombatAction.BasicAttack && sword.Action != CombatAction.Chase) return false;
                if (sword.FormId == SwordForms.Lift) ++liftContacts;
                if (sword.FormId == SwordForms.Arc) ++arcContacts;
                HitAction = sword.Action;
                Damage += damage;
                return true;
            }, phase == Mechanic.Core && open && occupied);
        }

        internal RaidSeat Read(int padX, int padY, bool lit)
        {
            var pact = caster?.Summon;
            return new RaidSeat {
                Job = job, X = X, Y = Y, Hp = Hp, Mp = sword?.Mp ?? caster.Mp,
                FormId = sword?.FormId, LiftContacts = liftContacts, ArcContacts = arcContacts,
                FormSegment = sword?.FormId == null ? null : sword.VisualSegment,
                FormProgress = sword?.FormId == null ? 0 : sword.VisualProgress,
                LiftCooldownMs = sword?.FormCooldown(SwordForms.Lift) ?? 0,
                ArcCooldownMs = sword?.FormCooldown(SwordForms.Arc) ?? 0,
                MaxHp = rules.MaxHp, MaxMp = rules.MaxMp, InterruptCost = cost,
                Facing = sword?.Facing ?? caster.Facing, BasicReach = basicReach, InterruptReach = breakReach,
                InterruptCooldown = pact?.OwlCooldown ?? (int)Math.Ceiling(sword.TrialBreakCooldown / CombatFrameClock.TickMs),
                Bond = pact?.Bond ?? 0, FoxLife = pact?.Life(0) ?? 0,
                OwlLife = pact?.Life(1) ?? 0, StoneLife = pact?.Life(2) ?? 0,
                PadX = padX, PadY = padY, Lit = lit, Marked = Marked, Airborne = Airborne,
                Beats = Beats, Interrupts = Interrupts, Swaps = Swaps, Saves = Saves,
                Blocks = Blocks, Flanks = Flanks, Rescue = Rescue, CoreDamage = CoreDamage, Feedback = feedback
            };
        }
    }
}
