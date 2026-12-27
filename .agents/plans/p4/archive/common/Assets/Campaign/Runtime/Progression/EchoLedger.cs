using System;
using System.Collections.Generic;
using System.Linq;

namespace DnfPixel.Progression
{
    // Only a finished echo creates a receipt. A saved receipt survives interruption between
    // recording victory and granting it; both the target and roll refer to the original entry.
    internal sealed class EchoReceipt
    {
        internal readonly long Number, Seed;
        internal readonly string Node, Target;
        internal readonly bool Counter;
        internal EchoReceipt(long number, long seed, string node, string target, bool counter)
        { Number = number; Seed = seed; Node = node; Target = target; Counter = counter; }
        // A character's persisted salt varies across slots even when the world seeds match.
        internal static long SeedFor(GameProfile p, long number) => unchecked((p.seed ^ p.weaponForge.salt) + number * 15485863L + 806041L);
        internal bool Direct => Target.Length > 0 && DeterministicRng.Chance(Seed, .10f);
    }

    internal sealed class EchoLedger
    {
        internal static readonly string[] Rooms = { "C1-04", "C2-04", "C3-04", "C4-04" };
        internal long Wins, Rewarded;
        internal string Target = "";
        internal EchoReceipt Pending;
        internal List<string> Found = new List<string>(), Bought = new List<string>(), Counters = new List<string>();
        internal readonly Dictionary<string, List<string>> Faces = new Dictionary<string, List<string>>();

        internal int Count => Found.Count + Bought.Count;
        internal bool Full => Count == EchoPattern.All.Length;
        internal long Pieces => Rewarded - Bought.Count * 2;
        internal long Remaining => Math.Max(0, 2 * (EchoPattern.All.Length - Count) - Pieces);
        internal bool Owned(string id) => Found.Contains(id) || Bought.Contains(id);
        internal int Used(string preset) => Faces.TryGetValue(preset, out var rows) ? rows.Count : 0;
        internal bool Reversed(string preset, string item) => Faces.TryGetValue(preset, out var rows) && rows.Contains(item);

        internal EchoLedger Clone()
        {
            var copy = new EchoLedger { Wins = Wins, Rewarded = Rewarded, Target = Target, Pending = Pending,
                Found = new List<string>(Found), Bought = new List<string>(Bought), Counters = new List<string>(Counters) };
            foreach (var row in Faces) copy.Faces.Add(row.Key, new List<string>(row.Value));
            return copy;
        }

        internal void Validate(GameProfile p)
        {
            var items = new HashSet<string>();
            foreach (var item in Found.Concat(Bought))
                if (EchoPattern.Find(item) == null || !items.Add(item)) throw new ArgumentException("回响图样重复或不存在");
            if (Target != "" && (EchoPattern.Find(Target) == null || Owned(Target)))
                throw new ArgumentException("回响目标无效");
            if (Rewarded > Wins || Rewarded < Found.Count || (!Full && Wins != Rewarded) || Pieces < 0 ||
                Wins < Counters.Count || Counters.Distinct().Count() != Counters.Count || Counters.Any(k => !Rooms.Contains(k)))
                throw new ArgumentException("回响收支或战术记录无效");
            if ((Wins != 0 || Target != "" || Pending != null) && !Open(p)) throw new ArgumentException("回响尚未开放");
            foreach (var row in Faces)
            {
                var ids = row.Value;
                if (!p.presets.Any(r => r.id == row.Key) || ids.Count < 1 || ids.Count > 2 || ids.Distinct().Count() != ids.Count ||
                    ids.Any(id => !Owned(id) || !p.inventory.Any(i => i.itemId == id)))
                    throw new ArgumentException("预设反面超限、未解锁或缺少原件");
            }
            var r = Pending;
            if (r != null && (r.Number != checked(Wins + 1) || r.Seed != EchoReceipt.SeedFor(p, r.Number) ||
                !Rooms.Contains(r.Node) || Target != r.Target)) throw new ArgumentException("回响待结算凭据无效");
        }

        // This predicate is deliberately one-way: the story and the trial never require echo progress.
        internal static bool Open(GameProfile p) =>
            (p.classId == CharacterClassCatalog.Swordsman || p.classId == CharacterClassCatalog.Summoner) &&
            p.level == ProgressionCatalog.MaxLevel &&
            p.world.worldFlags.Contains("clear:C4-04") && p.claimedRewards.Contains("c4_c04_boss") &&
            p.claimedRewards.Contains("c4_q05_close");

        internal string Pin(string id)
        {
            if (id != "" && (EchoPattern.Find(id) == null || Owned(id))) return "只能钉住尚未拥有的图样";
            if (id == Target) return "目标未变";
            Target = id;
            return null;
        }

        internal string Buy(string id)
        {
            if (EchoPattern.Find(id) == null || Owned(id)) return "图样不存在或已拥有";
            if (Pieces < 2) return "兑换一张图样需要两枚回响片";
            Bought.Add(id);
            if (Target == id) Target = "";
            return null;
        }

        internal string Turn(GameProfile p, string preset, string item, bool reverse)
        {
            if (p.activePresetId != preset || !Owned(item)) return "请重新确认预设和图样";
            if (Reversed(preset, item) == reverse) return "已经是这一面";
            if (!reverse)
            {
                Faces[preset].Remove(item);
                if (Used(preset) == 0) Faces.Remove(preset);
                return null;
            }
            if (!EchoPattern.Find(item).Equipped(p)) return "请先在当前预设穿上原件";
            if (Used(preset) >= 2) return "每套预设最多两件反面，请先还原一件";
            if (!Faces.TryGetValue(preset, out var rows)) Faces.Add(preset, rows = new List<string>());
            rows.Add(item);
            return null;
        }

        internal string Record(EchoReceipt receipt)
        {
            if (Pending != null || receipt.Number != Wins + 1 || receipt.Target != Target) return "回响胜利已登记或过期";
            Pending = receipt;
            return null;
        }

        internal string Grant(long number)
        {
            var r = Pending;
            if (r == null || number != r.Number || number != Wins + 1) return "回响已结算或凭据过期";
            if (!Full)
            {
                Rewarded++;
                if (r.Direct) { Found.Add(r.Target); Target = ""; }
            }
            if (r.Counter && !Counters.Contains(r.Node)) Counters.Add(r.Node);
            Wins = number;
            Pending = null;
            return null;
        }
    }
}
