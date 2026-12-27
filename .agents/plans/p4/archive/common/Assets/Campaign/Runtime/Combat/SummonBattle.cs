using System;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        public SummonPact Summon { get; private set; }
        public event Action<SummonEvent> SummonSignal;
        Func<long, Func<SummonEvent, bool, SummonBonus>> summonGear;
        readonly string[] summonSlots = new string[3];
        public string SummonSlot(int slot) => summonSlots[slot];
        static readonly string[] familiarKeys = { "ember", "mist", "stone" };
        static readonly int[] pactCosts = { 32, 28, 22 };

        // Attach once on admission. A retry gets a new run and a fresh gear ledger.
        public void EnableSummoner(Func<long, Func<SummonEvent, bool, SummonBonus>> gearFactory = null)
        {
            if (Summon != null) return;
            if (!RoomActive || ElapsedMs != 0 || action != CombatAction.None)
                throw new InvalidOperationException("Choose a profession before the first combat tick.");
            summonGear = gearFactory;
            SummonSignal += RememberSummonPose;
            Summon = new SummonPact(summonGear);
        }

        public void DismissSummons() => Summon?.Dismiss();

        // Losing focus cancels the old precision bonus, contracts and pending input. Spending and
        // cooldowns persist, so focus changes cannot generate free MP or bypass an intercept lock.
        public void SuspendSummons()
        {
            if (Summon == null || !RoomActive) return;
            var old = Summon;
            old.Dismiss();
            Summon = new SummonPact(summonGear) {
                WardCooldown = old.WardCooldown, BlinkCooldown = old.BlinkCooldown,
                FoxCooldown = old.FoxCooldown, OwlCooldown = old.OwlCooldown, StoneCooldown = old.StoneCooldown
            };
            old.ChoiceTimers.CopyTo(Summon.ChoiceTimers, 0);
        }

        int ReportSummon(string kind, string outcome, float amount, long command, int slot = -1, bool hit = false)
        {
            var s = Summon;
            var e = new SummonEvent(s.RunId, command, slot < 0 ? 0 : s.Instance[slot],
                !hit || slot < 0 ? 0 : ++s.Strike[slot], kind, outcome, amount);
            bool high = MaxHp > 0 && Hp * 100 >= MaxHp * build.highHpThresholdPercent;
            var bonus = s.Gear?.Invoke(e, high) ?? default;
            Mp = Math.Min(MaxMp, Mp + Math.Max(0, bonus.Mp));
            s.FoxCooldown = Math.Max(0, s.FoxCooldown - (int)Math.Round(Math.Max(0, bonus.RefundMs) / TickMs));
            SummonSignal?.Invoke(e);
            return Math.Clamp(bonus.InterceptPercent, 0, 100);
        }

        int Order(string key, string outcome, int cost = 0, int slot = -1)
        {
            Mp -= cost;
            string kind = "summon.command." + key;
            Emit(CombatEventType.ActionStarted, "player", null, 0, X, Y, kind);
            return ReportSummon(kind, outcome, cost, ++Summon.Sequence, slot);
        }

        // Return only shared movement to the old buffer. No sword skill, slot or crossing can leak in.
        CombatCommand SummonInput(CombatCommand c)
        {
            var s = Summon;
            s.AgeOneTick();
            if (s.Feather > 0 && --s.Feather == 0)
            {
                Sweep(2, s.FeatherX, s.FeatherY, s.FeatherCommand);
                s.CancelFeather();
                if (EnemiesRemaining() == 0) return default;
            }
            if (hurtMs > 0) { s.CancelHolds(); return new CombatCommand(c.Horizontal, c.Depth); }
            if (s.Blink > 0)
            {
                if (s.Blink == SummonPact.BlinkTime - 7) CourtMove(s.ToX, s.ToY);
                return default;
            }
            if (c.Horizontal != 0) Facing = c.Horizontal;
            if (c.Traverse && !IsJumping && s.BlinkCooldown == 0 && StartBlink(c)) return default;
            if (c.Ward && s.WardCooldown == 0)
            {
                s.Ward = SummonPact.WardTime;
                s.WardCooldown = SummonPact.WardRest;
                s.WardConsumed = false;
                Order("ward", "cast");
                s.WardSequence = s.Sequence;
            }
            if (c.Updraft && WindCooldown == 0) Order("wind", "cast");
            if (c.Jump && !IsJumping) Order("jump", "cast");
            if (IsJumping || c.Jump) s.CancelHolds();
            else
            {
                if (s.Read(0, c.BasicAttack, c.Held, s.Bond >= 100 && s.Active > 0, out bool rally))
                {
                    if (rally) Rally();
                    else if (s.Hand == 0) HandStrike();
                }
                for (int i = 0; i < 3 && EnemiesRemaining() > 0; ++i)
                {
                    bool down = i == 0 ? c.Chase : i == 1 ? c.Break : c.Guard;
                    if (s.Read(i + 1, down, c.Held, s.IsActive(i) && s.Life(i) <= SummonPact.Renewal,
                        out bool renew)) DirectPet(i, renew);
                }
                if (EnemiesRemaining() > 0) IssueChoice(c);
            }
            return new CombatCommand(c.Horizontal, c.Depth, jump: c.Jump, updraft: c.Updraft);
        }

        CombatEnemy FeatherTarget()
        {
            CombatEnemy farthest = null;
            float distance = -1;
            foreach (var enemy in enemies)
            {
                float dx = (enemy.X - X) * Facing;
                if (!enemy.IsAlive || dx < 0 || dx > 700 || dx <= distance ||
                    Math.Abs(enemy.Y - Y) > 88 || MineBlocked(enemy, preview: true)) continue;
                distance = dx;
                farthest = enemy;
            }
            return farthest;
        }

        SkillAvailability SummonAvailability(int choice)
        {
            string id = SummonPact.ChoiceId(choice);
            if (!build.HasUnlockedSkill("summoner_basic") || !build.HasUnlockedSkill(id)) return SkillAvailability.Locked;
            if (Array.IndexOf(summonSlots, id) < 0) return SkillAvailability.NotEquipped;
            var s = Summon;
            if (s == null || !RoomActive || Hp <= 0) return SkillAvailability.Inactive;
            if (hurtMs > 0 || IsJumping || s.Blink > 0) return SkillAvailability.Busy;
            if (s.ChoiceTimers[choice] > 0) return SkillAvailability.Cooldown;
            int pet = SummonPact.ChoicePet(choice);
            if (pet < 0 ? s.Active == 0 : !s.IsActive(pet)) return SkillAvailability.NeedsPartner;
            if (Mp < SummonPact.ChoiceCost(choice)) return SkillAvailability.LowMp;
            if (choice == 2 && FeatherTarget() == null) return SkillAvailability.NeedsTarget;
            return SkillAvailability.Ready;
        }

        // Resolve at most one learned command per edge, in the immutable F/G/H order.
        void IssueChoice(CombatCommand command)
        {
            var s = Summon;
            foreach (string id in summonSlots)
            {
                if (id == null || !command.Requests(id)) continue;
                int choice = SummonPact.ChoiceSlot(id);
                var status = SummonAvailability(choice);
                if (status != SkillAvailability.Ready)
                {
                    if (status == SkillAvailability.NeedsPartner) s.Notice("请先召唤对应伙伴");
                    if (status == SkillAvailability.NeedsTarget) s.Notice("面向目标后再发落羽");
                    if (status == SkillAvailability.LowMp) s.Notice("蓝量不足，手击命中可回蓝");
                    if (status == SkillAvailability.Cooldown) s.Notice("指令冷却中");
                    continue;
                }
                int pet = SummonPact.ChoicePet(choice);
                s.ChoiceTimers[choice] = Math.Max(1, (int)Math.Round(SummonPact.ChoiceRest(choice) * build.cooldownScale));
                s.Cast = 60;
                if (pet >= 0) s.Attack[pet] = 62;
                if (choice == 2)
                {
                    var mark = FeatherTarget();
                    s.FeatherX = mark.X;
                    s.FeatherY = mark.Y;
                    s.Feather = SummonPact.FeatherDelay;
                    s.FeatherCommand = s.Sequence + 1;
                }
                else if (choice == 1)
                {
                    s.CancelFeather();
                    Array.Clear(s.Attack, 0, s.Attack.Length);
                    s.Recall = SummonPact.RecallTime;
                }
                else if (choice == 3) s.Shelter = SummonPact.ShelterTime;
                Order(id.Substring("summoner_".Length), "cast", SummonPact.ChoiceCost(choice), pet);
                if (choice == 0) Sweep(choice, X, Y, s.Sequence);
                else s.Notice(choice == 1 ? "回哨 · 下一次指令增伤" : choice == 2 ? "落羽 · 已锁定" : "镇场 · 受到伤害减半");
                return;
            }
        }

        // One attack receipt for the group. Individual deaths stay with ApplySummonHit.
        void Sweep(int choice, float x, float y, long sequence)
        {
            int pet = SummonPact.ChoicePet(choice);
            if (!Summon.IsActive(pet)) return;
            string kind = "summon.hit." + familiarKeys[pet];
            float damage = 0, power = SummonPact.ChoicePower(choice) * Math.Max(0, AttackScale);
            foreach (var enemy in enemies)
            {
                if (!enemy.IsAlive || Math.Abs(enemy.X - x) > (choice == 0 ? 230 : 110) ||
                    Math.Abs(enemy.Y - y) > (choice == 0 ? 64 : 56)) continue;
                damage += ApplySummonHit(enemy, power, kind);
            }
            if (damage <= 0) { Summon.Notice("未命中 · 留意敌人脚下"); return; }
            ReportSummon(kind, choice == 0 ? "drive" : "feather", damage, sequence, pet, true);
            Emit(CombatEventType.Hit, "pet." + familiarKeys[pet] + "." + Summon.Instance[pet], null, damage, x, y, kind);
        }

        bool StartBlink(CombatCommand c)
        {
            var s = Summon;
            int dx = c.TraverseX, dy = c.TraverseY;
            if (dx == 0 && dy == 0)
            {
                dx = Facing;
                if (X + dx * 104 < Left || X + dx * 104 > Right) dx = -dx;
            }
            float scale = dx != 0 && dy != 0 ? .707107f : 1;
            s.FromX = X; s.FromY = Y;
            s.ToX = Clamp(X + 176 * dx * scale, Left, Right);
            s.ToY = Clamp(Y + 92 * dy * scale, Back, Front);
            if (s.ToX == X && s.ToY == Y) { s.Notice("墙边无法再移，换个方向"); return false; }
            if (dx != 0) Facing = dx;
            s.Blink = SummonPact.BlinkTime;
            s.BlinkCooldown = SummonPact.BlinkRest;
            s.CancelHolds();
            Order("blink", "cast");
            return true;
        }

        bool PerfectWard => Summon != null && !Summon.Phased &&
            Summon.Ward > SummonPact.WardTime - SummonPact.PerfectTime;

        // Ward covers all directions. Only an early frontal catch is a precision block.
        bool DefendSummon(CombatEnemy enemy, EnemyAttackDefinition attack, bool front)
        {
            var s = Summon;
            if (s.Phased) return true;
            if (s.Ward <= 0) { PoseReceipt = default; s.Blink = 0; s.CancelHolds(); return false; }
            bool perfect = front && PerfectWard;
            if (!s.WardConsumed)
            {
                s.WardConsumed = true;
                Mp = Math.Min(MaxMp, Mp + 16);
                ReportSummon("summon.guard.success", perfect ? "perfect" : "success", 16, s.WardSequence);
                s.Notice(perfect ? "精拦 · 护阵回蓝" : "护阵挡下攻击");
            }
            Emit(perfect ? CombatEventType.PerfectBlocked : CombatEventType.Blocked,
                "player", enemy.InstanceId, 0, X, Y, attack.id);
            return true;
        }

        void DirectPet(int i, bool renew)
        {
            var s = Summon;
            bool summon = !s.IsActive(i);
            if (renew && (summon || s.Life(i) > SummonPact.Renewal)) return;
            bool intercept = i == 1 && !renew;
            bool pursuit = i == 0 && !summon && !renew;
            bool bash = i == 2 && !summon && !renew;
            if (intercept && s.OwlCooldown > 0 || pursuit && s.FoxCooldown > 0 || bash && s.StoneCooldown > 0)
            { s.Notice("指令冷却中"); return; }
            int cost = pursuit ? 20 : intercept ? 25 : bash ? 0 : pactCosts[i];
            if (Mp < cost) { s.Notice("蓝量不足，手击命中可回蓝"); return; }
            if (summon) { s.Instance[i] = ++s.NextPet; s.Strike[i] = 0; }
            if (summon || renew) s.Remaining[i] = SummonPact.Duration;
            int Rest(int ticks) => Math.Max(1, (int)Math.Round(ticks * build.cooldownScale));
            if (intercept) s.OwlCooldown = Rest(SummonPact.OwlRest);
            if (pursuit) s.FoxCooldown = Rest(SummonPact.FoxRest);
            if (bash) s.StoneCooldown = Rest(240);
            s.Cast = 60;
            string outcome = renew ? "renew" : intercept ? (summon ? "cast_and_summon" : "intercept") :
                pursuit ? "pursuit" : bash ? "bash" : "summon";
            int bonus = Order(familiarKeys[i], outcome, cost, i);
            if (renew || !intercept && summon) { s.Notice(renew ? "续约成功" : "契约成立，再按一次发令"); return; }
            // The interruption is the owner's command; companion hits cannot operate a mechanism.
            float power = intercept ? 23 * (1 + bonus / 100f) : pursuit ? 27 : 13;
            if (s.Recall > 0) power *= 1.5f;
            if (PetStrike(i, outcome, power, intercept) > 0) s.Recall = 0;
        }

        void HandStrike()
        {
            var s = Summon;
            s.Hand = s.Cast = 40;
            Order("basic", "cast");
            Emit(CombatEventType.Swing, "player");
            // Only the player's own hand can dispel a reflection or strike the gate panels.
            if (inCourt) StrikeCourtProps(X + 64 * Facing, 64);
            float damage = 0;
            foreach (var enemy in enemies)
            {
                float dx = (enemy.X - X) * Facing;
                if (!enemy.IsAlive || dx < -enemy.Radius || dx > 128 + enemy.Radius ||
                    Math.Abs(enemy.Y - Y) > 32) continue;
                damage += ApplySummonHit(enemy, 12 * AttackScale, "summon.hit.basic");
            }
            if (damage <= 0) return;
            Mp = Math.Min(MaxMp, Mp + 8);
            s.Bond = Math.Min(100, s.Bond + 12);
            ReportSummon("summon.hit.basic", "success", damage, s.Sequence);
            Emit(CombatEventType.Hit, "player", null, damage, X, Y, "summon.hit.basic");
        }

        // Shared by direct hits, commanded pets and delayed skills. The battle owns the
        // death receipt, while the caller emits the one actually landed attack signal.
        float ApplySummonHit(CombatEnemy target, float power, string kind, bool intercept = false)
        {
            if (!target.IsAlive || power <= 0 || MineBlocked(target, intercept)) return 0;
            if (inCourt)
            {
                bool landed = false, cut = false, blocked = false;
                CourtPlayerHit(target, power, ref landed, ref cut, ref blocked, intercept, kind);
                return landed ? target.Damage : 0;
            }
            string attack = intercept && target.IsInterruptible ? target.CurrentAttack.id : null;
            float open = InMine ? target.Attacks[0].recoveryMs : RiftOpenMs(target, 900);
            float damage = Math.Min(target.Health, power);
            DamageEnemy(target, damage, kind);
            if (target.IsAlive && (attack != null || intercept && MineShieldRaised(target)))
            {
                EnemyBrain.Interrupt(target, open);
                Emit(CombatEventType.Interrupted, "player", target.InstanceId, 0, target.X, target.Y, attack);
            }
            return damage;
        }

        CombatEnemy SelectTarget(int i, bool rally)
        {
            float best = float.MaxValue;
            CombatEnemy target = null;
            foreach (var e in enemies)
            {
                if (!e.IsAlive || MineBlocked(e, i == 1 && !rally, preview: true)) continue;
                if (inCourt && CourtMirrorGuarded(e) && (X - e.X) * e.Facing >= 0) continue;
                float x = (e.X - X) * Facing, y = Math.Abs(e.Y - Y);
                int reach = rally ? 620 : i == 0 ? 320 : i == 1 ? 700 : 150;
                if (x < -e.Radius || x > reach + e.Radius || y > (rally || i == 1 ? 88 : 48)) continue;
                // Owl prefers interruptible threats, then the back line. Other pets take the nearest target.
                float score = (i == 1 ? -x - (e.IsInterruptible ? 1000 : 0) : x) + y * 2;
                if (score >= best) continue;
                best = score; target = e;
            }
            return target;
        }

        float PetStrike(int i, string outcome, float power, bool interrupt = false)
        {
            var s = Summon;
            bool rally = outcome == "rally";
            var target = SelectTarget(i, rally);
            if (target == null) { s.Notice("面向敌人，靠近后再发令"); return 0; }
            string source = "pet." + familiarKeys[i] + "." + s.Instance[i];
            string kind = "summon.hit." + familiarKeys[i];
            // The owner gets the single EnemyDied receipt for bounty/settlement; Hit retains the pet identity.
            float damage = ApplySummonHit(target, power * AttackScale, kind, interrupt);
            if (damage <= 0) return 0;
            if (!rally)
            {
                s.Attack[i] = 62;
                s.Bond = Math.Min(100, s.Bond + 20);
            }
            ReportSummon(kind, outcome, damage, s.Sequence, i, true);
            Emit(CombatEventType.Hit, source, target.InstanceId, damage, target.X, target.Y, kind);
            return damage;
        }

        void Rally()
        {
            var s = Summon;
            if (s.Active == 0 || s.Bond < 100 || SelectTarget(0, true) == null)
            { s.Notice("合击需要在场伙伴和前方目标"); return; }
            s.Bond = 0;
            s.Burst = 50;
            s.Cast = 60;
            Order("rally", "cast");
            float damage = 0;
            for (int i = 0; i < 3 && EnemiesRemaining() > 0; ++i)
                if (s.IsActive(i)) damage += PetStrike(i, "rally", 45);
            if (damage > 0) ReportSummon("summon.combo.success", "success", damage, s.Sequence);
        }
    }
}
