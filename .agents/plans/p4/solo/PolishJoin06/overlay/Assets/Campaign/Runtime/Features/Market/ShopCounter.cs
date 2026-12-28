using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // A counter belongs to one open page and one character. Quotes are never rebuilt on repaint.
    internal sealed class ShopCounter
    {
        internal enum Shelf { Goods, Materials, Equipment }
        internal sealed class Row
        {
            internal string Item, Name, Instance, Detail, Locked;
            internal int Owned, Available;
            internal long Unit;
            internal bool Equipment;

            internal int Count(GameProfile profile) => Equipment
                ? profile.inventory.Count(i => i.itemId == Item)
                : profile.materials.Find(m => m.itemId == Item)?.quantity ?? 0;
        }

        readonly ProgressionService service;
        readonly List<Row> rows = new List<Row>();
        MarketQuote quote;
        internal GameProfile Owner { get; private set; }
        internal Shelf Tab { get; private set; }
        internal IReadOnlyList<Row> Rows => rows;
        internal Row Selected => rows.Count == 0 ? null : rows[Index];
        internal int Index { get; private set; }
        internal int Quantity { get; private set; }
        internal bool Reviewing { get; private set; }
        internal bool Failed { get; private set; }
        internal string Note { get; private set; }
        internal string Blocked { get; private set; }
        internal bool Buying => Tab == Shelf.Goods;
        internal string Verb => Buying ? "购买" : "出售";
        internal GameProfile After { get; private set; }
        internal int Chapter { get; private set; }
        internal int UntilStock { get; private set; }
        internal long Reserve { get; private set; }

        internal ShopCounter(ProgressionService service, bool changed = false)
        {
            this.service = service;
            Reload();
            if (changed) { Failed = true; Note = "背包或进度已变化，请重新核对。"; }
        }

        void Reload()
        {
            Owner = service.Profile;
            Chapter = MarketEconomy.Chapter(Owner);
            UntilStock = (int)(3 - MarketLedger.Wins(Owner) % 3);
            Reserve = MarketEconomy.ReserveGold(Owner);
            rows.Clear();
            Reviewing = false;
            if (Buying)
            {
                foreach (var good in MarketEconomy.ShopGoods(Owner))
                {
                    int left = Math.Max(0, good.Stock - MarketLedger.Bought(Owner, good.ItemId));
                    var row = new Row { Item = good.ItemId, Name = good.Name, Unit = good.UnitPrice,
                        Equipment = good.Equipment, Available = left,
                        Detail = $"第 {good.Chapter} 章供货    本轮库存 {left}/{good.Stock}",
                        Locked = left == 0 ? $"已售罄，再胜 {UntilStock} 场补货。" : null };
                    row.Owned = row.Count(Owner);
                    rows.Add(row);
                }
            }
            else if (Tab == Shelf.Materials)
            {
                foreach (var stack in Owner.materials)
                {
                    if (stack.quantity <= 0) continue;
                    string id = stack.itemId;
                    long price = MarketEconomy.SellUnit(id);
                    int available = MarketEconomy.Sellable(Owner, id);
                    rows.Add(new Row { Item = id, Name = service.Catalog.Item(id).name,
                        Unit = price, Owned = stack.quantity, Available = available,
                        Detail = price == 0 ? "不收购此材料" : $"保留 {MarketEconomy.Reserve(Owner, id)} 份    可售 {available} 份",
                        Locked = price == 0 ? "此材料不在收购清单内。" : available == 0 ? "现有材料需预留，暂无多余的份额。" : null });
                }
            }
            else
            {
                for (int i = 0; i < Owner.inventory.Count; ++i)
                {
                    var item = Owner.inventory[i];
                    long price = MarketEconomy.SellUnit(item.itemId);
                    string reason = MarketLedger.LockReason(service, item.instanceId);
                    if (price == 0 && reason == null) reason = "此装备不在收购清单内。";
                    var row = new Row { Item = item.itemId, Name = service.Catalog.Item(item.itemId).name,
                        Instance = item.instanceId, Equipment = true, Unit = price,
                        Detail = $"背包 #{i + 1}    {item.rank} 阶    强化 +{service.EnhancementLevel(item)}",
                        Available = reason == null ? 1 : 0, Locked = reason };
                    row.Owned = row.Count(Owner);
                    rows.Add(row);
                }
            }
            Select(Index);
        }

        internal void Switch(Shelf tab)
        {
            if (Reviewing || Tab == tab) return;
            Tab = tab;
            Index = 0;
            Reload();
        }

        internal void Select(int index)
        {
            if (Reviewing) return;
            Index = Math.Max(0, Math.Min(index, rows.Count - 1));
            SetQuantity(1);
        }

        internal void SetQuantity(long value)
        {
            if (Reviewing) return;
            Note = null;
            Failed = false;
            var row = Selected;
            Quantity = (int)Math.Max(1, Math.Min(value, row?.Available ?? 0));
            Blocked = row == null ? "暂无物品" : row.Locked;
            After = null;
            quote = null;
            if (Blocked != null) return;
            quote = Buying ? MarketLedger.Buy(service, row.Item, Quantity)
                : MarketLedger.Sell(service, row.Instance ?? row.Item, Quantity);
            if (!quote.Ok) { Blocked = quote.Message; return; }
            var after = quote.After;
            int change = Buying ? Quantity : -Quantity;
            if (Owner.gold - after.gold != change * row.Unit || row.Count(after) - row.Owned != change ||
                (Buying && MarketLedger.Bought(after, row.Item) - MarketLedger.Bought(Owner, row.Item) != Quantity) ||
                (row.Instance != null && after.inventory.Exists(i => i.instanceId == row.Instance)))
            {
                Blocked = "钱物或库存与报价不符，请重新选物。";
                return;
            }
            After = after;
        }

        internal long Maximum
        {
            get
            {
                var row = Selected;
                if (row == null || row.Locked != null || row.Unit <= 0) return 0;
                if (!Buying) return Math.Min(row.Available, (long.MaxValue - Owner.gold) / row.Unit);
                int space = row.Equipment ? Math.Max(0, Owner.inventoryCapacity - Owner.inventory.Count - MarketEconomy.ReserveSlots(Owner)) : int.MaxValue - row.Owned;
                return Math.Min(Math.Min(row.Available, space), Math.Max(0, Owner.gold - Reserve) / row.Unit);
            }
        }

        internal bool Cancel()
        {
            if (!Reviewing) return false;
            Reviewing = false;
            return true;
        }

        internal bool Advance()
        {
            if (Owner != service.Profile)
            {
                Reload();
                Failed = true;
                Note = "背包或进度已变化，请重新核对。";
                return false;
            }
            if (Blocked != null) return false;
            if (!Reviewing)
            {
                Note = null;
                Failed = false;
                Reviewing = true;
                return true;
            }
            // Commit only the displayed quote. Repricing silently here could trade a different item.
            string receipt = $"已{Verb} {Selected.Name} ×{Quantity}，{(Buying ? "支付" : "收到")} {GoldText.Format(Math.Abs(After.gold - Owner.gold))} 金币。";
            int quantity = Quantity;
            bool ok = MarketLedger.Commit(service, quote, out string message);
            Reload();
            if (!ok) SetQuantity(quantity);
            Failed = !ok;
            Note = ok ? receipt : message;
            return ok;
        }
    }
}
