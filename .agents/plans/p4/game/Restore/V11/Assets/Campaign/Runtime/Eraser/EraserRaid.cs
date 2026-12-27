using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    // Host-owned encounter only. Admission, run identity, persistence and awards belong to the caller.
    public sealed partial class EraserRaid
    {
        readonly CombatConfig config;
        readonly TrialRules rules = CampaignTables.Rules.Single();
        readonly Cue[] cues = CampaignTables.Cues;
        readonly string[] jobs;
        readonly CombatBuild[] builds;
        readonly RaidFighter[] team;
        readonly List<RaidCredit> events = new List<RaidCredit>(6);
        readonly int laneSign;
        TrialState state;
        string failure;
        int step, local, elapsed, marks, hold, nextPulse, laneY, locked, flankExtra, counterExtra, rescueExtra;
        float hp;

        bool Pair => team.Length == 2;
        internal RaidFighter Solo => !Pair ? team[0] : throw new InvalidOperationException();
        Cue Current => cues[step];
        bool Fold => Current.Kind == Mechanic.Fold;
        int Last => Current.LastTick + flankExtra + counterExtra + rescueExtra;
        int TargetY => rules.CenterY + laneSign * Current.DepthOffset;
        int TargetX => Fold && !Pair && marks == 1 ? Current.FarX : Current.TargetX;
        int PadX(int i) => i == 0 ? TargetX : Current.FarX;
        int Period => Current.PulseEvery > 0 ? Current.PulseEvery :
            Fold || Current.Kind == Mechanic.Core ? BellRaid.BeamPeriod : 0;
        int Warning => Math.Min(BellRaid.Warning, Period * 2 / 3);
        float Pool => rules.BossHp * team.Length;
        bool Lit(int i) => Fold && team[i].Grounded && Math.Abs(team[i].X - PadX(i)) <= 50 && Math.Abs(team[i].Y - TargetY) <= 28;
        bool InRange(RaidFighter p) => p.Grounded && Math.Abs(p.X - TargetX) <= 132 && Math.Abs(p.Y - TargetY) <= 52;
        bool Flank => Pair && Current.Kind == Mechanic.Core && InRange(team[0]) && InRange(team[1]) &&
            (team[0].X - TargetX) * (team[1].X - TargetX) < 0;

        public EraserRaid(CombatConfig config, ulong seed, string[] jobs, CombatBuild[] builds)
            : this(config, seed, jobs, builds, null) { }

        internal EraserRaid(CombatConfig config, ulong seed, string[] jobs, CombatBuild[] builds, string[][] slots)
        {
            if (config == null || jobs == null || builds == null || jobs.Length < 1 || jobs.Length > 2 || jobs.Length != builds.Length)
                throw new ArgumentException("远征需要一或两席已锁定的构筑");
            this.config = config;
            this.jobs = (string[])jobs.Clone();
            this.builds = new CombatBuild[jobs.Length];
            team = new RaidFighter[jobs.Length];
            // Reuse the campaign's validation of phase order, cue windows and arena bounds.
            _ = new TrialRoom(config, rules, cues);
            for (int i = 0; i < jobs.Length; i++)
            {
                var b = builds[i]?.Clone();
                bool mage = CharacterClassCatalog.Require(jobs[i]) == CharacterClassCatalog.Summoner;
                if (b == null || b.maxHp != rules.MaxHp || b.maxMp != rules.MaxMp || b.attackScale != rules.AttackScale ||
                    b.damageReductionPercent != rules.Defense || !b.HasUnlockedSkill(mage ? "summoner_basic" : "swordsman_basic_attack") ||
                    !b.HasUnlockedSkill(mage ? "summoner_mist" : "swordsman_break"))
                    throw new ArgumentException("远征构筑尚未同步或缺少本人招式");
                this.builds[i] = b;
            }
            lockedSlots = FreezeSlots(this.jobs, this.builds, slots);
            laneSign = DeterministicRng.Range(ref seed, 2) == 0 ? 1 : -1;
            Start();
        }

        void Start()
        {
            events.Clear();
            for (int i = 0; i < team.Length; i++) team[i] = new RaidFighter(config, rules, jobs[i], builds[i], lockedSlots[i]);
            failure = null;
            state = TrialState.Fighting;
            hp = Pool;
            elapsed = 0;
            Begin(0);
        }

        void Begin(int index)
        {
            step = index;
            local = hold = marks = flankExtra = counterExtra = rescueExtra = 0;
            nextPulse = Period;
            laneY = TargetY;
            locked = -1;
            foreach (var p in team)
            {
                p.Marked = false;
                if (Current.Kind == Mechanic.Drain) p.Drain();
            }
        }

        public bool Retry()
        {
            if (state != TrialState.Failed) return false;
            Start();
            return true;
        }

        public void ClearSeat(int seat)
        {
            if (seat < 0 || seat >= team.Length) throw new ArgumentOutOfRangeException(nameof(seat));
            if (state != TrialState.Fighting) return;
            team[seat].ClearInput();
            if (Pair) team[1-seat].Rescue = 0;
        }

        void Finish(string reason)
        {
            failure = reason;
            state = reason == null ? TrialState.Cleared : TrialState.Failed;
            foreach (var p in team) p.End();
        }

        void Credit(RaidFighter p, RaidCreditKind kind, float amount = 1, int? source = null)
        {
            events.Add(new RaidCredit { Seat = p == team[0] ? 0 : 1, Step = source ?? step, Kind = kind, Amount = amount });
            switch (kind)
            {
                case RaidCreditKind.Beat: p.Beats++; break;
                case RaidCreditKind.Interrupt: p.Interrupts++; break;
                case RaidCreditKind.Swap: p.Swaps++; break;
                case RaidCreditKind.Save: p.Saves++; break;
                case RaidCreditKind.Block: p.Blocks++; break;
                case RaidCreditKind.Flank: p.Flanks++; break;
                case RaidCreditKind.CoreDamage: p.CoreDamage += amount; break;
            }
        }

        // Tick once per host clock, never again after the terminal frame. A disconnect cannot
        // silently turn a two-person relay into a solo room or transfer somebody's mark.
        public void Step(RaidPress a, RaidPress b = default)
        {
            if (state != TrialState.Fighting) return;
            events.Clear();
            local++;
            elapsed++;
            bool open = local >= Current.OpenTick;
            bool attack = nextPulse > 0 && nextPulse <= Last;
            if (attack && local == nextPulse - Warning)
            {
                int aim = (nextPulse / Period - 1) % team.Length;
                locked = team[aim].Alive ? aim : 1 - aim;
                laneY = (int)Math.Round(team[locked].Y);
            }
            // One snapshot of the target per tick: the second command cannot hit the next phase.
            int prior = step;
            for (int i = 0; i < team.Length; i++)
            {
                var press = i == 0 ? a : b;
                var c = press.Combat;
                if (Pair && press.InteractHeld && CanHelp(i))
                {
                    team[i].ClearInput();
                    c = default; // rescue takes priority over a ward when in reach
                }
                team[i].Tick(c, Current.Kind, PadX(i), TargetY, open, !Fold || Lit(i),
                    Current.Kind == Mechanic.Core && locked >= 0, hp);
            }
            if (open)
            {
                switch (Current.Kind)
                {
                    case Mechanic.Beat: Beat(); break;
                    case Mechanic.Drain: Drain(); break;
                    case Mechanic.Fold: FoldBells(); break;
                    case Mechanic.Core: Core(); break;
                }
            }
            if (state != TrialState.Fighting) return;
            if (prior != step)
            {
                if (Pair) Rescue(a, b, prior);
                return;
            }
            if (attack && local == nextPulse)
            {
                if (locked >= 0) foreach (var p in team)
                    if (p.Pulse(TargetX, laneY)) Credit(p, RaidCreditKind.Block);
                locked = -1;
                nextPulse += Period;
                if (!team[0].Alive && (!Pair || !team[1].Alive)) { Finish("Defeated"); return; }
                if (Pair && Fold && (!team[0].Alive || !team[1].Alive))
                {
                    hold = 0;
                    CountMarks();
                    // A late knockdown otherwise leaves fewer ticks than revive + charge alone.
                    // Allow one rescue and a walk back across the bells, with no repeat farming.
                    rescueExtra = BellRaid.Revive + BellRaid.Charge + BellRaid.Hz;
                }
            }
            if (Pair) Rescue(a, b, prior);
            // Check after damage, interruptions, extensions and final legal hits.
            if (local >= Last) Finish("Expired:" + Current.Kind);
        }

        static bool MarkHit(RaidFighter p) => p.Damage > 0 &&
            (p.HitAction == CombatAction.BasicAttack || p.HitAction == CombatAction.Chase);

        void Beat()
        {
            foreach (var p in team)
            {
                if (!MarkHit(p)) continue;
                Credit(p, RaidCreditKind.Beat);
                p.Say("本人留印");
                if (++marks == 2) { Begin(step + 1); return; }
            }
        }

        void Drain()
        {
            foreach (var p in team)
            {
                if (p.Damage <= 0 || p.HitAction != CombatAction.Break) continue;
                hp = Math.Max(1, hp - p.Damage);
                Credit(p, RaidCreditKind.Interrupt);
                p.Say("打断");
                Begin(step + 1);
                return; // one shared conductor, even on simultaneous breaks
            }
        }

        void CountMarks() => marks = (team[0].Marked ? 1 : 0) + (team[1].Marked ? 1 : 0);

        void FoldBells()
        {
            if (!Pair)
            {
                var p = team[0];
                if (!Lit(0) || !MarkHit(p)) return;
                p.Say("本人留印");
                if (++marks == 2) { Credit(p, RaidCreditKind.Swap); Begin(step + 1); }
                return;
            }
            for (int i = 0; i < team.Length; i++)
            {
                var p = team[i];
                if (p.Marked || !Lit(i) || !MarkHit(p)) continue;
                p.Marked = true;
                p.Say("本人留印");
            }
            CountMarks();
            // A personal mark survives a dodge; occupancy and its hold do not.
            hold = marks == 2 && Lit(0) && Lit(1) ? hold + 1 : 0;
            if (hold < BellRaid.Charge) return;
            foreach (var p in team) Credit(p, RaidCreditKind.Swap);
            Begin(step + 1);
        }

        bool CanHelp(int i)
        {
            var p = team[i];
            var ally = team[1-i];
            return !ally.Alive && p.Free && Math.Abs(p.X - ally.X) <= 66 && Math.Abs(p.Y - ally.Y) <= 40;
        }

        void Rescue(RaidPress a, RaidPress b, int sourceStep)
        {
            if (team[0].Alive && team[1].Alive) return;
            int i = team[0].Alive ? 0 : 1;
            var target = team[1-i];
            target.Rescue = (i == 0 ? a : b).InteractHeld && CanHelp(i) ? target.Rescue + 1 : 0;
            if (target.Rescue < BellRaid.Revive) return;
            target.Revive();
            Credit(team[i], RaidCreditKind.Save, source: sourceStep);
            team[i].Say("救起");
        }

        void Core()
        {
            // Extension requires a pair of actual opposite-side hits, never just an idle body.
            // Pair each hit at most once. A single warning can similarly be stopped only once.
            bool flank = Flank;
            foreach (var p in team)
            {
                if (!flank) p.FlankTick = -1000;
                if (p.Damage <= 0) continue;
                if (flank) p.FlankTick = local;
                if (locked >= 0 && p.HitAction == CombatAction.Break)
                {
                    locked = -1;
                    nextPulse += Period;
                    counterExtra = Math.Min(BellRaid.Hz * 2, counterExtra + BellRaid.Hz);
                    Credit(p, RaidCreditKind.Interrupt);
                    p.Say("打断");
                }
            }
            if (flank && local - team[0].FlankTick <= 72 && local - team[1].FlankTick <= 72)
            {
                flankExtra = Math.Min(180, flankExtra + 60);
                foreach (var p in team) { p.FlankTick = -1000; Credit(p, RaidCreditKind.Flank); p.Say("夹击"); }
            }
            float raw = team[0].Damage + (Pair ? team[1].Damage : 0);
            if (!(raw > 0)) return;
            // Share an overkill proportionally so the host cannot steal a simultaneous finish.
            float removed = Math.Min(hp, raw);
            foreach (var p in team) if (p.Damage > 0) Credit(p, RaidCreditKind.CoreDamage, removed * p.Damage / raw);
            hp -= removed;
            if (hp <= 0) Finish(null);
        }

        public RaidFrame Snapshot()
        {
            var seats = new RaidSeat[team.Length];
            for (int i = 0; i < team.Length; i++) seats[i] = team[i].Read(Fold ? PadX(i) : 0, Fold ? TargetY : 0, Lit(i));
            return new RaidFrame {
                State = state, Failure = failure, Step = step, Name = Current.Name, LocalTick = local, Elapsed = elapsed,
                OpenTick = Current.OpenTick, LastTick = Last, ExtraTicks = Last - Current.LastTick, Marks = marks,
                TargetX = TargetX, TargetY = TargetY, BossHp = hp, MaxBossHp = Pool,
                PulseIn = nextPulse > 0 && nextPulse <= Last ? nextPulse - local : 0,
                LaneY = laneY, LockedSeat = locked, Hold = hold, HoldRequired = Pair && Fold ? BellRaid.Charge : 0,
                RescueRequired = BellRaid.Revive, Flank = Flank, Seats = seats, Events = events.ToArray()
            };
        }
    }
}
