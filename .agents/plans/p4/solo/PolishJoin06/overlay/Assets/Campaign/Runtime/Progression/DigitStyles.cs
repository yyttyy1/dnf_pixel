using System;
using DnfPixel.Adventure;

namespace DnfPixel.Progression
{
    // Indices are permanent. The existing per-character feature list survives older v7
    // clients, paired trades and profile clones. A fresh character needs no extra fields.
    internal static class DigitStyles
    {
        internal const int Count = 6, FreeCount = 2, Price = 20;
        const string Prefix = "digits.";
        static readonly string[] Names = { "晷刻", "霜棱", "星裂", "炽锋", "珠露", "街机" };
        static readonly string[] Owned = { null, null, "digits.own.2", "digits.own.3", "digits.own.4", "digits.own.5" };
        static readonly string[] Active = { null, "digits.use.1", "digits.use.2", "digits.use.3", "digits.use.4", "digits.use.5" };

        internal static string Name(int id) => id >= 0 && id < Count ? Names[id] : "未知外观";
        internal static bool Owns(GameProfile p, int id) => p != null && id >= 0 && id < Count &&
            (id < FreeCount || p.unlockedFeatures.Contains(Owned[id]));

        internal static int Current(GameProfile p)
        {
            if (p != null)
                for (int id = 1; id < Count; id++)
                    if (p.unlockedFeatures.Contains(Active[id])) return id;
            return 0;
        }

        internal static int Remaining(GameProfile p)
        {
            int left = 0;
            for (int id = FreeCount; id < Count; id++) if (!Owns(p, id)) left++;
            return left;
        }

        // Called after ProfileCodec has rejected null, empty and duplicate flags.
        internal static void Validate(GameProfile p)
        {
            bool selected = false;
            foreach (string flag in p.unlockedFeatures)
            {
                if (!flag.StartsWith(Prefix, StringComparison.Ordinal)) continue;
                if (Array.IndexOf(Owned, flag) >= FreeCount) continue;
                int id = Array.IndexOf(Active, flag);
                if (selected || !Owns(p, id)) throw new ArgumentException("伤害数字外观记录无效");
                selected = true;
            }
        }

        internal static string BuyBlock(GameProfile p)
        {
            if (p == null) return "请先选择角色";
            if (Remaining(p) == 0) return "伤害数字已集齐";
            if (p.echo.Pending != null) return "请先完成回响结算";
            if (p.gold < Price) return $"金币不足，还差 {GoldText.Format(Price - p.gold)} 金币";
            if (p.gold - Price < MarketEconomy.ReserveGold(p)) return "需保留冒险金币";
            return null;
        }

        static string Blocked(ProgressionService service, GameProfile expected)
        {
            if (service.Profile != expected) return "角色或进度已变化，请重新确认";
            if (service.ActiveAdventures != 0) return "请先回镇再调整伤害数字";
            return expected.echo.Pending != null ? "请先完成回响结算" : null;
        }

        internal static bool Equip(ProgressionService service, GameProfile expected, int id, out string message)
        {
            if (service == null) { message = "请先选择角色"; return false; }
            bool ok = service.TryCommitAtomic(p => {
                string error = Blocked(service, expected);
                if (error != null) return error;
                if (!Owns(p, id)) return "尚未获得这套伤害数字";
                int old = Current(p);
                if (old == id) return "这套伤害数字已启用";
                if (old != 0) p.unlockedFeatures.Remove(Active[old]);
                if (id != 0) p.unlockedFeatures.Add(Active[id]);
                return null;
            }, out message);
            if (ok && string.IsNullOrEmpty(message)) message = "已启用「" + Name(id) + "」";
            return ok;
        }

        // Stable per character and pool size. Reopening a preview or retrying a failed
        // write never rerolls a pack or advances the combat/drop RNG.
        static int Draw(GameProfile p)
        {
            int left = Remaining(p);
            ulong state = unchecked((ulong)(p.seed ^ p.weaponForge.salt) ^ 0x4449474954530000UL ^ (ulong)left);
            int pick = DeterministicRng.Range(ref state, left);
            for (int id = FreeCount; id < Count; id++)
                if (!Owns(p, id) && pick-- == 0) return id;
            throw new InvalidOperationException("伤害数字奖池异常");
        }

        internal static bool Buy(ProgressionService service, GameProfile expected, out int won, out string message)
        {
            won = -1;
            if (service == null) { message = "请先选择角色"; return false; }
            int draw = -1;
            bool ok = service.TryCommitAtomic(p => {
                string error = Blocked(service, expected) ?? BuyBlock(p);
                if (error != null) return error;
                draw = Draw(p);
                p.unlockedFeatures.Add(Owned[draw]);
                p.gold -= Price;
                // Advancing the shop revision mirrors the receipt into the rotating backup.
                p.market.Revision = checked(p.market.Revision + 1);
                return null;
            }, out message);
            if (!ok) return false;
            won = draw;
            if (string.IsNullOrEmpty(message)) message = "获得伤害数字「" + Name(won) + "」";
            return true;
        }
    }
}
