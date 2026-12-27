using System;
using System.Collections.Generic;
using static DnfPixel.Combat.PetVariantBook;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        public int PetVariants { get; private set; }

        // Only the single-player chapter adapter opts in, after the build has been admitted.
        // Selection belongs to the battle, while pending strikes belong to the per-room pact.
        public bool EnablePetVariants(int mask)
        {
            if (Summon == null || !RoomActive || ElapsedMs != 0 || (mask & ~7) != 0 ||
                !build.HasUnlockedSkill("summoner_basic")) return false;
            for (int pet = 0; pet < 3; pet++)
                if ((mask & (1 << pet)) != 0 && (!build.HasUnlockedSkill(Skill(pet)) ||
                    Array.IndexOf(summonSlots, Skill(pet)) < 0)) return false;
            PetVariants = mask;
            return true;
        }

        public PetVariantCue PetCue(int pet) => Summon == null || (uint)pet >= 3 ? default : Summon.Variants[pet];

        bool UsesVariant(int pet, string id) => pet >= 0 && (PetVariants & (1 << pet)) != 0 && id == Skill(pet);

        void CastVariant(int choice, string id, int pet)
        {
            var s = Summon;
            var prior = s.Variants[pet];
            if (prior.Active)
            {
                if (pet != 1 || prior.Locked) return;
                var move = FeatherTarget();
                if (move == null) return;
                s.Variants[1] = new PetVariantCue(1, prior.Age, Facing, prior.CommandSequence, prior.PetInstanceId,
                    true, move.X, move.Y, prior.FromX, prior.FromY, 0, 0);
                s.Notice("移灯 · 新落点已锁");
                return;
            }

            float x = X, y = Y;
            if (pet == 0) x = Clamp(X + Facing * RailRange, Left, Right);
            if (pet == 1)
            {
                var target = FeatherTarget();
                if (target == null) return;
                x = target.X; y = target.Y;
            }
            s.Variants[pet] = new PetVariantCue(pet, 0, Facing, s.Sequence + 1, s.Instance[pet],
                pet == 0, x, y, X, Y, X, Y);
            s.ChoiceTimers[choice] = Math.Max(1, (int)Math.Round(SummonPact.ChoiceRest(choice) * build.cooldownScale));
            s.Cast = 60;
            Order(id.Substring("summoner_".Length), "cast", SummonPact.ChoiceCost(choice), pet);
            s.Notice(pet == 0 ? "离轨 · 赶快上下移出火道" : pet == 1 ? "移灯 · 再按一次换落点" : "留隙 · 离开旧印，脚下留隙");
        }

        void TickVariants(SummonPact s)
        {
            for (int pet = 0; pet < 3; pet++)
            {
                var c = s.Variants[pet];
                if (!c.Active) continue;
                if (!s.IsActive(pet) || s.Instance[pet] != c.PetInstanceId)
                {
                    s.Variants[pet] = default;
                    s.Notice(Name(pet) + " · 伙伴已离场");
                    continue;
                }
                int age = c.Age + 1;
                if (age < c.Delay)
                {
                    bool follow = pet == 2 && !c.Locked;
                    bool locked = c.Locked || age >= (pet == 1 ? LatchLock : GapLock);
                    s.Variants[pet] = new PetVariantCue(pet, age, c.Facing, c.CommandSequence, c.PetInstanceId,
                        locked, c.X, c.Y, c.FromX, c.FromY, follow ? X : c.GapX, follow ? Y : c.GapY);
                    if (!c.Locked && locked) s.Notice(pet == 1 ? "移灯 · 落点已锁" : "留隙 · 缺口已锁");
                    continue;
                }
                // Consume before hit/death callbacks, including whiffs. A whiff never returns its cost.
                s.Variants[pet] = default;
                if (pet == 0 && Math.Abs(Y - c.Y) <= RailDepth)
                {
                    s.Notice("离轨落空 · 下次向上或下移出火道");
                    continue;
                }
                ResolveVariant(c);
                if (EnemiesRemaining() == 0) return;
            }
        }

        void ResolveVariant(PetVariantCue c)
        {
            int pet = c.Pet;
            var seen = new HashSet<string>(StringComparer.Ordinal);
            float power = Power(pet) * Math.Max(0, AttackScale), total = 0;
            string kind = "summon.hit." + familiarKeys[pet];
            foreach (var enemy in enemies)
            {
                if (!enemy.IsAlive || !c.Contains(enemy.X, enemy.Y) || !seen.Add(enemy.InstanceId)) continue;
                total += ApplySummonHit(enemy, power, kind, intercept: false);
            }
            if (total <= 0) { Summon.Notice(Name(pet) + " · 未命中"); return; }
            Summon.Attack[pet] = 32;
            ReportSummon(kind, Id(pet), total, c.CommandSequence, pet, true);
            Emit(CombatEventType.Hit, "pet." + familiarKeys[pet] + "." + c.PetInstanceId, null, total, c.X, c.Y, kind);
            Summon.Notice(Name(pet) + " · 命中");
        }
    }
}
