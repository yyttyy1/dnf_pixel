using System;
using DnfPixel.Combat;

namespace DnfPixel.LanternWalk
{
    // Festival loadout: base actions only. No profile, gear callbacks or reward ledger.
    public sealed partial class LanternDuel
    {
        public int X { get; private set; }
        public int Y { get; private set; }
        public int Facing { get; private set; }
        public int MaxHp => 100;
        public int MaxMp => 100;
        public int Hp { get; private set; } = 100;
        public int Mp { get; private set; } = 100;
        public bool Summoner { get; }
        public CombatAction Action { get; private set; }
        public int JumpHeight => (int)Math.Round(26 * Math.Sin(Math.PI * jump / 68));
        public int PartnerHits { get; private set; }
        public bool PartnerActive => pact != null && pact.IsActive(0);
        public bool OwlActive => pact != null && pact.IsActive(1);
        public bool StoneActive => pact != null && pact.IsActive(2);
        public int LastHitTick { get; private set; } = -100;
        public int LastHurtTick { get; private set; } = -100;
        public int LastGuardTick { get; private set; } = -100;
        public string Segment => active?.SegmentId;
        public float SegmentT => active?.SegmentProgress ?? 0f;
        public SummonEvent LastSummon { get; private set; }
        public int LastSummonTick { get; private set; } = -100;
        public int JumpTicks => jump;
        public int WardTicks => pact?.Ward ?? 0;

        int jump, chase;
        SkillTimeline[] moves;
        SkillTimeline active;
        SummonPact pact;

        void PrepareActions(CombatConfig config)
        {
            if (config == null) throw new ArgumentNullException(nameof(config));
            if (Summoner) pact = new SummonPact(null);
            else moves = new[] {
                new SkillTimeline(config, "swordsman_basic_attack"), new SkillTimeline(config, "swordsman_chase"),
                new SkillTimeline(config, "swordsman_break"), new SkillTimeline(config, "swordsman_guard")
            };
        }

        void CloseActions()
        {
            pact?.Dismiss();
            active?.CancelCurrent();
            active = null;
            Action = CombatAction.None;
            jump = 0;
        }

        void ReadOwner(CombatCommand c)
        {
            if (jump > 0) jump--;
            if (chase > 0) chase--;
            pact?.AgeOneTick();
            bool free = active == null && Tick - LastHurtTick >= 16;
            if (free)
            {
                if (c.Horizontal != 0) Facing = c.Horizontal;
                int speed = c.Horizontal != 0 && c.Depth != 0 ? 1 + Tick % 2 : 2;
                X = Math.Clamp(X + speed * c.Horizontal, LanternRoute.West, LanternRoute.East);
                Y = Math.Clamp(Y + c.Depth, LanternRoute.North, LanternRoute.South);
                if (jump == 0 && c.Jump) jump = 68;
            }
            if (Summoner) ReadPact(free && jump == 0 ? c : default);
            else ReadSword((free || Action == CombatAction.BasicAttack) && jump == 0 ? c : default);
        }

        void ReadSword(CombatCommand c)
        {
            if (c.Chase && chase > 0 && Start(CombatAction.Chase)) chase = 0;
            else if (active == null && c.Break) Start(CombatAction.Break);
            else if (active == null && c.Guard) Start(CombatAction.Guard);
            else if (c.BasicAttack) Start(CombatAction.BasicAttack);
            foreach (var move in moves) if (move != active) move.Advance(CombatFrameClock.TickMs, null);
            if (active == null) return;
            string previous = Segment;
            active.Advance(CombatFrameClock.TickMs, SwordHit);
            if (Action == CombatAction.Chase && previous == "dash" && Segment == "strike")
                X = Math.Clamp(X + Facing * 46, LanternRoute.West, LanternRoute.East);
            if (!active.IsCasting) { active = null; Action = CombatAction.None; }
        }

        bool Start(CombatAction next)
        {
            var move = moves[(int)next - 1];
            if (move.MpCost > Mp || !move.TryStart()) return false;
            if (active != move) active?.CancelCurrent();
            active = move;
            Action = next;
            Mp -= (int)move.MpCost;
            return true;
        }

        bool SwordHit(SkillEvent hit)
        {
            // Campaign floor is 1194 px wide. Keep actor overlap tolerance at either scale.
            int reach = (int)Math.Round((hit.offset[0] + hit.size[0] / 2f) * 640 / 1194) + 12;
            bool landed = Strike(reach, 22, (int)hit.damage);
            if (landed && Action == CombatAction.BasicAttack) { chase = 54; Mp = Math.Min(MaxMp, Mp + 8); }
            return landed;
        }

        void ReadPact(CombatCommand c)
        {
            if (c.Ward && pact.WardCooldown == 0)
            {
                pact.Ward = SummonPact.WardTime;
                pact.WardCooldown = SummonPact.WardRest;
                Remember("ward", "cast");
                pact.WardSequence = pact.Sequence;
            }
            if (c.BasicAttack && pact.Hand == 0)
            {
                pact.Hand = 40;
                Remember("basic", "cast");
                if (Strike(78, 22, 12)) Mp = Math.Min(MaxMp, Mp + 8);
            }
            else if (c.Chase) Order(0);
            else if (c.Break) Order(1);
            else if (c.Guard) Order(2);
            Action = pact.Hand > 0 ? CombatAction.BasicAttack : pact.Ward > 0 ? CombatAction.Guard :
                pact.Cast > 0 ? CombatAction.EquippedSkill : CombatAction.None;
        }

        void Remember(string key, string outcome, int slot = -1, int cost = 0)
        {
            LastSummon = new SummonEvent(pact.RunId, ++pact.Sequence, slot < 0 ? 0 : pact.Instance[slot], 0,
                "summon.command." + key, outcome, cost);
            LastSummonTick = Tick;
        }

        // Every partner strike comes from a fresh command edge. The first fox/stone
        // order only summons; the owl intercepts on its first command as in J26.
        void Order(int slot)
        {
            bool summon = !pact.IsActive(slot);
            int cost = slot == 1 ? 25 : slot == 0 ? summon ? 32 : 20 : summon ? 22 : 0;
            if (Mp < cost || slot == 1 && pact.OwlCooldown > 0 || !summon &&
                (slot == 0 && pact.FoxCooldown > 0 || slot == 2 && pact.StoneCooldown > 0)) return;
            Mp -= cost;
            pact.Cast = 36;
            if (summon)
            {
                pact.Instance[slot] = ++pact.NextPet;
                pact.Remaining[slot] = SummonPact.Duration;
            }
            Remember(slot == 0 ? "ember" : slot == 1 ? "mist" : "stone",
                summon ? slot == 1 ? "cast_and_summon" : "summon" :
                slot == 0 ? "pursuit" : slot == 1 ? "intercept" : "bash", slot, cost);
            if (summon && slot != 1) return;
            if (slot == 0) pact.FoxCooldown = SummonPact.FoxRest;
            if (slot == 1) pact.OwlCooldown = SummonPact.OwlRest;
            if (slot == 2) pact.StoneCooldown = 240;
            Strike(slot == 0 ? 180 : slot == 1 ? 380 : 92, slot == 1 ? 44 : 24,
                slot == 0 ? 27 : slot == 1 ? 23 : 13, true);
        }

        void Sweep(int damage)
        {
            if (Math.Abs(X - WarningX) > WarningHalfWidth || Math.Abs(Y - WarningY) > WarningHalfDepth ||
                JumpHeight >= 16) return;
            if (Summoner ? pact.Ward > 0 : Facing == -EnemyFacing && (Segment == "perfect" || Segment == "guard"))
            {
                LastGuardTick = Tick;
                Mp = Math.Min(MaxMp, Mp + 16);
                if (Summoner)
                {
                    bool perfect = Facing == -EnemyFacing && pact.Ward > SummonPact.WardTime - SummonPact.PerfectTime;
                    LastSummon = new SummonEvent(pact.RunId, pact.WardSequence, 0, 0,
                        "summon.guard.success", perfect ? "perfect" : "success", 16);
                    LastSummonTick = Tick;
                }
                return;
            }
            Hp = Math.Max(0, Hp - damage);
            LastHurtTick = Tick;
            active?.CancelCurrent();
            active = null;
            Action = CombatAction.None;
        }
    }
}
