using System;
using System.Linq;
using DnfPixel.P71;
using DnfPixel.P102;
using DnfPixel.P103;

namespace DnfPixel.P106
{
    // One character, one store. Selection and the confirmation dialog use instance ids,
    // never the ordinal at which an item happened to be painted on a previous frame.
    public sealed class StonePanel
    {
        readonly StoneStore store;
        readonly StoneExchange exchange;
        readonly bool enabled;
        readonly StoneDesk inspector;
        Func<int> active, remaining;
        Func<int,string> change;
        long boundRevision;
        public string Selection { get; private set; }
        public bool Removing { get; private set; }
        public ExchangeQuote Pending { get; private set; }
        public string Notice { get; private set; }
        public int Condition { get; private set; }

        public StonePanel(StoneStore store, StoneExchange exchange, bool samples = false)
        {
            this.store = store ?? throw new ArgumentNullException(nameof(store));
            if (exchange == null || !exchange.IsFor(store)) throw new ArgumentException(nameof(exchange));
            this.exchange = exchange;
            var s = store.Read();
            inspector = StoneDesk.Inspect(s.Job);
            enabled = samples && s.Pool.Length != 0;
            if (enabled) Selection = s.Inventory.FirstOrDefault().InstanceId;
        }

        public string BindBattle(Func<int> active, Func<int> remaining, Func<int,string> change)
        {
            var s = store.Read();
            if (!enabled) return "pool_closed";
            if (!s.Locked || active == null || remaining == null || change == null) return "invalid";
            this.active = active; this.remaining = remaining; this.change = change;
            boundRevision = s.Revision;
            Pending = null; Removing = false;
            return "ok";
        }

        bool Bound(StoneState s) => s.Locked && s.Revision == boundRevision && change != null;
        internal int Active(StoneState s) => Bound(s) ? active() : s.Active;
        internal int Remaining(StoneState s) => Bound(s) ? remaining() : 0;

        public string Compatibility => inspector.Job == "summoner" ? "no_segment" :
            inspector.InspectWave(Condition == 1 ? 43 : 44, Condition != 2,
                new[] {Condition == 3 ? null : "swordsman_edge_storm", null, null});

        internal static string Name(string kind) => kind switch {
            "mock_A" => "岚纹·迎风", "mock_A2" => "岚纹·回旋", "mock_B" => "灯纹·余焰",
            "sample_sword_3" => "钟纹·清音", "mock_C" => "月纹·初弦", "mock_C2" => "月纹·满弦",
            "mock_D" => "星纹·微光", "sample_summon_3" => "霜纹·凝露", _ => "未开放"
        };

        internal static string Explain(string code) => code switch {
            "locked" => "两套预设都已锁定，返镇后才能改配或转换。",
            "busy" => "请先收招，再切换预设。", "cooling" => "切换仍在冷却，稍后再试。",
            "duplicate" => "这枚已装在同一预设中。", "same_skill" => "同一技能只能装一枚，请换一组纹样。",
            "same" or "unchanged" => "已经是当前配置。", "missing" => "请先从库存中选一枚护石。",
            "equipped" => "这枚正在装备，请先卸下。", "referenced" => "备用预设还在使用这枚护石，请先卸下。",
            "incompatible" => "不在同职业转换池，不能换砂或定向兑换。", "no_sand" => "还需一份护石砂。",
            "write_failed" => "保存失败，原配置已保留。可重试。", "replay" => "这次转换已经完成。",
            "wrong_owner" or "mismatch" or "stale" => "配置已变化，请重新检查。",
            "level" => "刃风需要 44 级。", "unlearned" => "尚未学会刃风。", "unbound" => "刃风未装入技能栏。",
            "proposal_only" => "刃风中段仅有提案，未开放。", "no_segment" => "召唤指令没有可改造的技能段。",
            "pool_closed" => "正式护石池尚未开放。", _ => "条件不符，已保留原配置。"
        };

        internal string Tell(string code, string success)
        {
            Notice = code == "ok" ? success : Explain(code);
            return code;
        }

        string Preview(ExchangeQuote quote)
        {
            if (quote.Ready) Pending = quote;
            return Tell(quote.Code, "请核对数量和物品。取消不会消耗护石或护石砂。");
        }

        public string Command(string id, long? paintedRevision = null)
        {
            if (!enabled) return Tell("pool_closed", null);
            if (Pending != null)
            {
                if (id == "cancel") { Pending = null; return Tell("ok", "已取消转换。"); }
                if (id != "confirm") return "modal";
                var quote = Pending;
                string code = exchange.Confirm(quote);
                if (code != "write_failed") Pending = null;
                if (code == "ok")
                {
                    Selection = quote.Action == "grind" ? null : quote.InstanceId;
                    Removing = false;
                }
                return Tell(code, quote.Action == "grind" ? "已换得一份护石砂。" : "已兑换并选中新护石。");
            }
            if (string.IsNullOrEmpty(id)) return Tell("invalid", null);
            var s = store.Read();
            if (paintedRevision.HasValue && paintedRevision != s.Revision) return Tell("stale", null);
            if (id == "inspect")
            {
                Condition = (Condition + 1) % 4;
                return Tell("ok", Explain(Compatibility));
            }
            for (int row = 0; row < StoneDesk.PresetCount; ++row)
            {
                if (id == "switch:" + row)
                {
                    string result = s.Locked ? (Bound(s) ? change(row) : "locked") : store.TrySwitch(row);
                    return Tell(result, "已启用预设" + (row == 0 ? "甲。" : "乙。"));
                }
                for (int slot = 0; slot < StoneDesk.Width; ++slot)
                {
                    if (id != $"slot:{row}:{slot}") continue;
                    if (s.Locked) return Tell("locked", null);
                    if (!Removing && Selection == null) return Tell("missing", null);
                    return Tell(store.TrySet(row, slot, s.Presets[row][slot], Removing ? null : Selection),
                        Removing ? "已卸下，可继续选择槽位。" : "已装入，两套预设可共用同一枚护石。");
                }
            }
            if (s.Locked) return Tell("locked", null);
            if (id == "remove")
            {
                Removing = !Removing;
                return Tell("ok", Removing ? "请选择要卸下的槽位。" : "已退出卸下模式。");
            }
            if (id.StartsWith("pick:", StringComparison.Ordinal))
            {
                var instance = id.Substring(5);
                if (s.SkillOf(instance) == null) return Tell("missing", null);
                Selection = instance; Removing = false;
                return Tell("ok", "点槽位装入或替换。同一套内，每个技能只能装一枚。");
            }
            if (id == "grind") return Preview(exchange.PreviewSalvage(Selection));
            if (id.StartsWith("redeem:", StringComparison.Ordinal)) return Preview(exchange.PreviewRedeem(id.Substring(7)));
            return Tell("invalid", null);
        }
    }
}
