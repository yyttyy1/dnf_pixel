using System;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    // A saved slot is not necessarily usable in this encounter. Keep all three indices,
    // even the locked ones; a disabled key must never cast a different skill.
    internal static class ExpeditionForms
    {
        internal const string Version = "1.1-C2";
        internal static bool Supports(string job, string id) => job == CharacterClassCatalog.Swordsman && SwordForms.Includes(id);

        internal static string Reason(Exception error)
        {
            if (!(error is ArgumentException)) return "构筑无法读取";
            string why = error.Message;
            if (why.StartsWith("Unknown skill:", StringComparison.Ordinal)) return "技能不存在或与职业不符";
            if (why.StartsWith("Unlearned equipped skill:", StringComparison.Ordinal)) return "装配了尚未学会的技能";
            if (why.StartsWith("Invalid skill binding:", StringComparison.Ordinal) ||
                why.IndexOf("skill", StringComparison.OrdinalIgnoreCase) >= 0) return "技能重复或槽位不符";
            return why;
        }

        internal static string[] Playable(string job, string[] slots)
        {
            if (slots == null || slots.Length != 3) throw new ArgumentException("远征技能栏需要三个槽位");
            return Array.ConvertAll(slots, id => Supports(job, id) ? id : null);
        }

        // Both peers use the shared projection. No lookups against the guest's own
        // profession table for a partner, and no new build when the connection returns.
        internal sealed class Roster
        {
            readonly string[] jobs = new string[2];
            readonly string[][] locked = new string[2][];

            public string Admit(ExpeditionLink link, ProgressionCatalog shared, string rules, string admission,
                int remoteSeat, string player, string wire)
            {
                if (remoteSeat != link.PeerSeat) return "远征席位不符";
                using var gate = new RaidBuildLock(shared, rules, "roster");
                if (!gate.TryEnterWire(remoteSeat, player, rules, wire, out var other, out string reason))
                    return "房主构筑不可用：" + reason;
                if (!gate.TryEnterWire(link.LocalSeat, link.PlayerId, rules, admission, out var mine, out reason))
                    return "本席构筑不可用：" + reason;
                jobs[remoteSeat] = other.ClassId;
                jobs[link.LocalSeat] = mine.ClassId;
                locked[remoteSeat] = other.Skills;
                locked[link.LocalSeat] = mine.Skills;
                return "";
            }

            public bool Matches(ExpeditionView view, int seat)
            {
                var mine = locked[seat];
                if (mine == null || view?.Slots?.Length != mine.Length) return false;
                for (int i = 0; i < mine.Length; i++) if (view.Slots[i] != mine[i]) return false;
                if (view.Battle == null) return true;
                if (view.Battle.Seats?.Length != jobs.Length) return false;
                for (int i = 0; i < jobs.Length; i++)
                {
                    var member = view.Battle.Seats[i];
                    if (member == null || member.Job != jobs[i]) return false;
                    if (member.FormId != null && (!Supports(member.Job, member.FormId) ||
                        Array.IndexOf(locked[i], member.FormId) < 0)) return false;
                }
                return true;
            }
        }

        internal static string Hints(ExpeditionView view, int seat, InputRouter keys, CombatConfig local)
        {
            var frame = view.Battle;
            var member = frame?.Seats[seat];
            string Hint(int i)
            {
                string id = view.Slots[i];
                string label = keys.KeyLabel(Campaign.Slots[i]) + " ";
                if (id == null) return label + "空";
                var skill = local.Skill(id);
                label += skill.name;
                if (!Supports(skill.@class, id)) return label + "停用";
                if (member == null || frame.Step != 5 || frame.LocalTick < frame.OpenTick) return label + "开核后";
                float cd = id == SwordForms.Lift ? member.LiftCooldownMs : member.ArcCooldownMs;
                return label + (cd > 0 ? Math.Ceiling(cd / 1000) + "秒" : member.Mp < skill.mp ? "缺蓝" : skill.mp + "蓝");
            }
            return Hint(0) + "  ·  " + Hint(1) + "  ·  " + Hint(2);
        }
    }
}
