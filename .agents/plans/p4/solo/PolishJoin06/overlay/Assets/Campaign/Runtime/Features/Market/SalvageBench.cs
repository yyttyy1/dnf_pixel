using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // One bench per open page. The index is for display only; the ledger receives an instance ID.
    internal sealed class SalvageBench
    {
        internal const int PageSize = 6;
        internal sealed class Row
        {
            internal string Instance, Item, Name, Detail, Reason, Usage;
            internal int Copies;
        }

        readonly ProgressionService service;
        readonly List<Row> rows = new List<Row>();
        MarketQuote quote;
        internal GameProfile Owner { get; private set; }
        internal IReadOnlyList<Row> Rows => rows;
        internal int Index { get; private set; }
        internal Row Selected => rows.Count == 0 ? null : rows[Index];
        internal bool Reviewing { get; private set; }
        internal bool Confirm { get; set; }
        internal string Blocked { get; private set; }
        internal string Error { get; private set; }
        internal string Receipt { get; private set; }
        internal string Material, Yield, Balance, Cost;

        internal SalvageBench(ProgressionService service)
        {
            this.service = service;
            Reload();
        }

        void Reload(string receipt = null)
        {
            Owner = service.Profile;
            rows.Clear();
            foreach (var item in Owner.inventory)
            {
                var def = service.Catalog.Item(item.itemId);
                var presets = Owner.presets.Where(p => p.Contains(item.instanceId))
                    .Select(p => p.name + (p.id == Owner.activePresetId ? "（当前）" : ""));
                var usage = string.Join("、", presets);
                var reason = MarketLedger.LockReason(service, item.instanceId);
                if (usage.Length > 0) reason = "请先在所有引用它的预设中换下这件装备。";
                else if (reason == null && MarketEconomy.Salvage(item.itemId) == null)
                    reason = "分解机不接收这类装备。";
                rows.Add(new Row {
                    Instance = item.instanceId, Item = item.itemId, Name = def.name,
                    Detail = $"需求 Lv.{def.requiredLevel}    {item.rank} 阶    强化 +{service.EnhancementLevel(item)}",
                    Copies = Owner.inventory.Count(i => i.itemId == item.itemId), Reason = reason, Usage = usage
                });
            }
            Confirm = Reviewing = false;
            Receipt = receipt;
            if (receipt == null) Select(Index);
            else
            {
                Index = Math.Max(0, Math.Min(rows.Count - 1, Index));
                quote = null;
            }
        }

        internal void Select(int index)
        {
            if (Reviewing) return;
            Index = Math.Max(0, Math.Min(rows.Count - 1, index));
            quote = null;
            Confirm = false;
            Receipt = Error = Blocked = Material = Yield = Balance = Cost = null;
            var row = Selected;
            Blocked = row?.Reason;
            if (row == null || Blocked != null) return;

            var proposal = MarketLedger.Salvage(service, row.Instance);
            if (!proposal.Ok) { Blocked = proposal.Message; return; }
            var product = MarketEconomy.Salvage(row.Item);
            var after = proposal.After;
            int before = service.MaterialCount(product.ItemId);
            int total = after.materials.Find(s => s.itemId == product.ItemId)?.quantity ?? 0;
            long fee = Owner.gold - after.gold;
            if (total - before != product.Quantity || fee != product.Fee ||
                after.inventory.Count != Owner.inventory.Count - 1 || after.inventory.Exists(i => i.instanceId == row.Instance))
            {
                Blocked = "分解数量或费用与报价不符，无法确认。";
                return;
            }
            quote = proposal;
            Material = product.ItemId;
            Yield = $"{product.Name}  ×{product.Quantity}";
            Balance = $"材料持有    {before}  →  {total}";
            Cost = $"费用 {GoldText.Format(fee)} 金币    ·    余额 {GoldText.Format(after.gold)}";
        }

        internal bool Cancel()
        {
            if (!Reviewing) return false;
            Confirm = Reviewing = false;
            return true;
        }

        internal bool Advance()
        {
            if (Owner != service.Profile)
            {
                Reload();
                Error = "背包已更新，请重新选择。";
                return false;
            }
            if (Receipt != null) { Select(Index); return true; }
            if (quote == null) return false;
            if (!Reviewing)
            {
                Error = null;
                Reviewing = true;
                Confirm = false;
                return true;
            }
            if (!Confirm) return Cancel();

            // Commit the exact quote on screen. Never replace it with a new offer at confirmation.
            var row = Selected;
            string reason = MarketLedger.LockReason(service, row.Instance);
            if (reason != null || !MarketLedger.Commit(service, quote, out reason))
            {
                Reload();
                Error = reason;
                return false;
            }
            Reload($"原背包 #{Index + 1}  {row.Name} ×1    同款剩余 {row.Copies - 1}");
            return true;
        }
    }
}
