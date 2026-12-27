using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        Action<CombatEnemy, float, string> rangeContact;

        internal void PlacePosts(Action<CombatEnemy, float, string> contact)
        {
            if (enemyAi || ElapsedMs != 0 || rangeContact != null) throw new InvalidOperationException();
            CombatEnemy Post(string id, string name, float x, int hp, string skin)
            {
                var model = config.Enemy(skin);
                var definition = new EnemyDefinition { id = model.id, kind = model.kind, name = name, maxHp = hp,
                    radius = model.radius, depthRadius = model.depthRadius, attacks = Array.Empty<string>() };
                return new CombatEnemy(definition, Array.Empty<EnemyAttackDefinition>(), id, x, Y);
            }
            // The far post remains a damage meter after the qualifying mark. Each target has its
            // own definition so neither the combat data nor a subsequent story room can change.
            enemies = new[] { Post("near", "近桩", 360, 60, "watcher_guard"), Post("far", "远桩", 600, 5000, "stone_thrower") };
            rangeContact = contact;
        }

        internal void RangeArrow(float lane)
        {
            if (rangeContact == null || !RoomActive) throw new InvalidOperationException();
            var source = Enemy("stone_thrower", 950, lane, "range_bow");
            ReceiveEnemyHit(source, config.EnemyAttack("thrower_stone"));
            CheckRoom();
        }
    }
}

namespace DnfPixel.SummonTactics
{
    public enum RangeMode { Relay, Cross, Escort }

    public readonly struct RangeCue
    {
        public readonly int Tick;
        public readonly string Kind, Target;
        public readonly float X, Y, Amount;
        internal RangeCue(int tick, string kind, string target, float x, float y, float amount)
        { Tick = tick; Kind = kind; Target = target; X = x; Y = y; Amount = amount; }
    }

    public readonly struct RangeHit
    {
        public readonly int Tick;
        public readonly string Target, Source, Outcome;
        public readonly float Amount;
        public readonly bool Killed;
        public readonly long Run, Command, Pet, Attack;
        internal RangeHit(int tick, string target, string source, float amount, bool killed, SummonEvent receipt)
        {
            Tick = tick; Target = target; Source = source; Amount = amount; Killed = killed;
            Run = receipt.RunId; Command = receipt.CommandSequence; Pet = receipt.PetInstanceId;
            Attack = receipt.AttackSequence; Outcome = receipt.Outcome;
        }
    }

    // Fixed tick driver. The only damage path is BattleSimulation; markers are observations,
    // never instructions to cast a skill, consume a buff or issue a campaign reward.
    public sealed class RangeDrill
    {
        public const int Duration = 1200, FarMark = 72, EscortLife = 60;
        public readonly BattleSimulation Arena;
        public readonly RangeMode Mode;
        public readonly int Seed;
        public event Action<RangeCue> Signal;
        public event Action<RangeHit> Contact;
        public CombatEnemy Near => Arena.Enemies[0];
        public CombatEnemy Far => Arena.Enemies[1];
        public int Time { get; private set; }
        public int FirstFar { get; private set; }
        public int Transfer { get; private set; }
        public int ShiftHits { get; private set; }
        public int Hits { get; private set; }
        public int PetKills { get; private set; }
        public int Commands { get; private set; }
        public int IdleTicks { get; private set; }
        public int FirstHit { get; private set; }
        public int LastHit { get; private set; }
        public int QualifiedAt { get; private set; }
        public float Spent { get; private set; }
        public float Recovered { get; private set; }
        public float OwnerLoss => Arena.MaxHp - Arena.Hp;
        public int EscortLoss { get; private set; }
        public int Blocked { get; private set; }
        public float FarDamage => Far.MaxHealth - Far.Health;
        public float Damage => Near.MaxHealth - Near.Health + FarDamage;
        public bool Done { get; private set; }
        public bool FinishedWindow => lastCommand > Duration - 300 && LastHit > Duration - 300;
        public bool Passed => Done && Time == Duration && QualifiedAt > 0 && FinishedWindow && EscortLoss < EscortLife && Arena.Hp > 0;
        public int VolleyIn => Mode != RangeMode.Escort ? -1 : (150 - Time % 300 + 300) % 300;
        public bool Warning => VolleyIn > 0 && VolleyIn <= 108;
        public float Lane => 500 + Sign * 52;
        int Sign => (((Seed & 1) ^ (Math.Min(Time, Duration - 1) / 300 & 1)) == 0 ? -1 : 1);
        readonly string[] slots;
        readonly CombatConfig config;
        readonly List<(string id, string kind, float amount, bool killed)> pending =
            new List<(string, string, float, bool)>();
        int previousCommands, lastCommand;

        public RangeDrill(CombatConfig config, CombatBuild build, string[] equipped, RangeMode mode, int seed)
        {
            if ((uint)mode > (uint)RangeMode.Escort) throw new ArgumentOutOfRangeException(nameof(mode));
            if (equipped == null || equipped.Length != 3) throw new ArgumentException(nameof(equipped));
            this.config = config;
            slots = (string[])equipped.Clone();
            Mode = mode; Seed = seed;
            var snapshot = build.Clone();
            snapshot.attackScale = 1;
            snapshot.maxHp = snapshot.maxMp = 100;
            Arena = new BattleSimulation(config, false, snapshot, slots);
            if (snapshot.HasUnlockedSkill("summoner_basic")) SummonGear.Attach(Arena);
            Arena.PlacePosts(RecordDamage);
            Arena.SummonSignal += Receipt;
            SetLanes();
        }

        public string Slot(int index) => slots[index];
        public int Cooldown(int index) => slots[index] == null ? 0 :
            (int)Math.Ceiling(Arena.GetSkillCooldownMs(slots[index]) / BattleSimulation.TickMs - .0001f);

        void Emit(string kind, string target, float x, float y, float value = 0) =>
            Signal?.Invoke(new RangeCue(Time, kind, target, x, y, value));

        void SetLanes()
        {
            switch (Mode)
            {
                case RangeMode.Relay:
                    Far.X = Near.IsAlive ? 600 : 470;
                    Far.Y = 500;
                    break;
                case RangeMode.Cross:
                    Near.X = 364; Near.Y = Time < 300 ? 500 : 500 - 52 * Sign;
                    Far.X = 416; Far.Y = Lane;
                    break;
                case RangeMode.Escort:
                    Near.X = 352; Near.Y = Lane;
                    Far.X = 494; Far.Y = Lane;
                    break;
            }
        }

        void ChangeLane()
        {
            if (Time == 1) Emit("open", "room", Arena.X, Arena.Y);
            if (Mode == RangeMode.Relay)
            {
                if (!Near.IsAlive && Transfer == 0)
                {
                    Transfer = Time; SetLanes();
                    Emit("swap", "far", Far.X, Far.Y);
                }
                return;
            }
            if (Time % 300 == 0 && Time < Duration)
            {
                SetLanes();
                Emit("swap", "far", Far.X, Far.Y);
            }
            if (VolleyIn == 108) Emit("warning", "escort", 220, Lane, VolleyIn);
        }

        void Arrow()
        {
            if (Arena.X < 244 || Arena.X > 900 || Math.Abs(Arena.Y - Lane) > 32 || Arena.JumpHeight > 24 ||
                Arena.Summon?.Phased == true)
            {
                EscortLoss += 20;
                Emit("escort", "escort", 220, Lane, 20);
                return;
            }
            float hp = Arena.Hp;
            Arena.RangeArrow(Lane);
            if (hp > Arena.Hp) Emit("hurt", "owner", Arena.X, Arena.Y, hp - Arena.Hp);
            else { Blocked++; Emit("block", "owner", Arena.X, Arena.Y); }
        }

        void RecordDamage(CombatEnemy post, float amount, string detail)
        {
            if (Time == 0 || Done) return;
            bool killed = post.Health == 0;
            string source = detail ?? Arena.EquippedSkillId ?? Arena.Action.ToString();
            if (post == Far && FirstFar == 0) FirstFar = Time;
            if (Mode == RangeMode.Cross && Math.Abs(Arena.Y - 500) >= 38 && Math.Abs(Arena.Y - post.Y) <= 32)
                ShiftHits++;
            Hits++;
            if (FirstHit == 0) FirstHit = Time;
            LastHit = Time;
            Emit("hit", post.InstanceId, post.X, post.Y, amount);
            if (Arena.Summon == null)
                Contact?.Invoke(new RangeHit(Time, post.InstanceId, source, amount, killed, default));
            else pending.Add((post.InstanceId, source, amount, killed));
        }

        // One group receipt can cover multiple individual losses. Flush on each accepted hit,
        // not at the end of the frame: an old return and a new hand strike can share a tick.
        void Receipt(SummonEvent e)
        {
            if (e.Kind.StartsWith("summon.command.", StringComparison.Ordinal))
            {
                Commands++; Spent += e.Amount; return;
            }
            if (!e.Kind.StartsWith("summon.hit.", StringComparison.Ordinal)) return;
            foreach (var hit in pending)
            {
                if (hit.killed && e.PetInstanceId > 0) PetKills++;
                Contact?.Invoke(new RangeHit(Time, hit.id, hit.kind, hit.amount, hit.killed, e));
            }
            pending.Clear();
        }

        void SwordCast(string id)
        {
            Commands++;
            if (id == "Chase") Spent += config.Skill("swordsman_chase").mp;
            else if (id == "Break") Spent += 25;
            else if (id == "crossing_1") Spent += 12;
            else if (id != null && Array.IndexOf(slots, id) >= 0) Spent += config.Skill(id).mp;
        }

        public void Tick(CombatCommand command, Action<CombatEvent> observe = null)
        {
            if (Done) return;
            Time++;
            ChangeLane();
            float mp = Arena.Mp, cost = Spent;
            Arena.Tick(command);
            if (VolleyIn == 0 && Arena.RoomActive) Arrow();
            while (Arena.TryDrainEvent(out var e))
            {
                if (Arena.Summon == null && e.Type == CombatEventType.ActionStarted) SwordCast(e.Detail);
                observe?.Invoke(e);
            }
            Recovered += Arena.Mp - mp + (Spent - cost);
            if (Commands != previousCommands) lastCommand = Time;
            if (Commands == previousCommands && LastHit != Time && !Arena.Walking && !Arena.IsJumping &&
                Arena.Action == CombatAction.None && (Arena.Summon == null || Arena.Summon.Cast == 0 && Arena.Summon.Blink == 0))
                IdleTicks++;
            previousCommands = Commands;
            if (QualifiedAt == 0 && Commands > 0 && !Near.IsAlive && FarDamage >= FarMark &&
                (Mode != RangeMode.Cross || ShiftHits > 0)) QualifiedAt = Time;
            Done = Time >= Duration || Arena.Hp <= 0 || EscortLoss >= EscortLife;
            if (Done)
            {
                Emit(Passed ? "clear" : "fail", "room", Arena.X, Arena.Y, Damage);
                Close();
            }
        }

        internal void Close()
        {
            Arena.SummonSignal -= Receipt;
            Arena.ClearPendingInput();
            Arena.DismissSummons();
            Done = true;
        }
    }
}
