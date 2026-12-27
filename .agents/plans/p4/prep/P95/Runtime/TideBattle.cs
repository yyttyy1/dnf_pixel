using System;
using System.Collections.Generic;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        public Tidehart Tide { get; } = new Tidehart();

        // Admission is explicitly requested by the solo campaign after EnableSummoner.
        public bool EnableTidehart(int level)
        {
            if (Summon == null || !RoomActive || ElapsedMs != 0 || !build.HasUnlockedSkill("summoner_basic"))
                return false;
            if (level != Tidehart.Level) { Tide.Notice("引潮鹿需达到 50 级"); return false; }
            Tide.Enabled = true;
            return true;
        }

        // One edge, not a held key. Never map this ID through the three equipped slots.
        public bool PressTidehart()
        {
            if (!Tide.Enabled || !RoomActive || Hp <= 0 || Tide.Queued) return false;
            Tide.Queued = true;
            return true;
        }

        void TideInput(CombatCommand c, long previous)
        {
            var s = Summon;
            if (previous != s.Sequence || c.Held != SummonHold.None || c.Traverse || c.Updraft || c.Jump ||
                c.Ward || c.BasicAttack || c.Chase || c.Break || c.Guard || c.EquippedSkillId != null ||
                c.SecondSkillId != null || c.ThirdSkillId != null || EnemiesRemaining() == 0) return;
            if (Tide.Waiting)
            {
                if (Tide.Age < Tidehart.DelayTicks) { Tide.Notice("水印未稳 · 稍候再按"); return; }
                if (!Tide.PreviewValid(X, Y)) { Tide.Notice("请移至距首岸 48–480 像素处"); return; }
                Tide.Wave(X, Y);
                TideHit(false);
                return;
            }
            if (Tide.Cooldown > 0 || Tide.Phase != "idle") { Tide.Notice("引潮鹿冷却中"); return; }
            if (s.Active == 0) { Tide.Notice("请先召唤一只伙伴"); return; }
            if (Mp < Tidehart.EffectiveCost) { Tide.Notice("引潮鹿蓝量不足"); return; }
            Tide.Mark(s, X, Y, Math.Max(1, (int)Math.Round(Tidehart.CooldownTicks * CooldownScale)));
            Order("tidehart", "cast", Tidehart.EffectiveCost);
        }

        // Resolve after other commands, so a recall on the exact echo tick wins.
        void ResolveTideEcho()
        {
            if (!Tide.EchoPending || Tide.PhaseAge < Tidehart.EchoTicks) return;
            Tide.Echo();
            if (EnemiesRemaining() > 0) TideHit(true);
        }

        void TideHit(bool echo)
        {
            const string kind = "summon.hit.tidehart";
            int radius = echo ? Tidehart.EchoRadius : Tidehart.MainRadius;
            float power = (echo ? Tidehart.EchoPower : Tidehart.MainPower) * Math.Max(0, AttackScale);
            string phase = echo ? "echo" : "wave";
            var seen = new HashSet<string>(StringComparer.Ordinal);
            float total = 0;
            foreach (var target in enemies)
            {
                if (!target.IsAlive || !Tide.Contains(target.X, target.Y, radius) || !seen.Add(target.InstanceId)) continue;
                float damage = ApplySummonHit(target, power, kind);
                if (damage <= 0) continue;
                total += damage;
                Emit(CombatEventType.Hit, "pet.tidehart." + Tide.PetInstanceId, target.InstanceId,
                    damage, target.X, target.Y, kind + "." + phase);
            }
            // One command receipt at the first bank; one owner signal per landed pulse.
            // The supporting familiar is not striking and must not proc its equipment.
            if (total > 0) ReportSummon(kind, phase, total, Tide.CommandSequence,
                temporaryPet: Tide.PetInstanceId, pulse: echo ? 2 : 1);
            Tide.Notice((echo ? "窄线回响" : "踏浪") + (total > 0 ? "命中" : "落空"));
        }
    }
}
