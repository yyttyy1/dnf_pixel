using System;
using System.Collections.Generic;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // One stack and an optional coin amount. Replacing a stack is one edit, never two charges.
    internal readonly struct TradeOffer
    {
        internal readonly string Item;
        internal readonly int Count;
        internal readonly long Coins;
        internal bool Empty => Count == 0 && Coins == 0;
        internal TradeOffer(string item, int count, long coins) { Item = item; Count = count; Coins = coins; }

        internal string Check(GameProfile owner)
        {
            if (Coins < 0 || Coins > TradeDesk.Spendable(owner)) return "可用金币不足";
            if (Count == 0 && Item == null) return null;
            if (Count <= 0 || string.IsNullOrEmpty(Item) || MarketEconomy.ConsignUnit(Item) <= 0)
                return "只能报价可流通材料";
            return Count > MarketEconomy.Sellable(owner, Item) ? "材料不足或需为制作、强化预留" : null;
        }
    }

    // Draft only. In solo mode there is no settlement endpoint and no write to the character.
    internal sealed class TradeDesk
    {
        internal sealed class Row
        {
            internal string Id, Name, Reason;
            internal long Held, Available;
            internal bool Money => Id == null;
        }

        internal readonly ProgressionService Service;
        internal readonly GameProfile Owner;
        internal readonly List<Row> Rows = new List<Row>();
        internal int Index { get; private set; }
        internal Row Current => Rows[Index];
        internal long Amount { get; private set; }
        internal TradeOffer Offer { get; private set; }
        internal string Note;
        internal static long Spendable(GameProfile p) => Math.Max(0, p.gold - MarketEconomy.ReserveGold(p));
        internal static int Held(GameProfile p, string item) => p.materials.Find(m => m.itemId == item)?.quantity ?? 0;

        internal TradeDesk(ProgressionService service)
        {
            Service = service;
            Owner = service.Profile;
            foreach (var stack in Owner.materials)
            {
                string id = stack.itemId;
                int available = MarketEconomy.Sellable(Owner, id);
                string reason = MarketEconomy.ConsignUnit(id) <= 0 ? "特殊材料不可交易" :
                    stack.quantity <= MarketEconomy.Reserve(Owner, id) ? "制作、强化及升阶需预留" : "本章尚未开放流通";
                Rows.Add(new Row { Id = id, Name = ItemName(id), Held = stack.quantity, Available = available,
                    Reason = available == 0 ? reason : null });
            }
            Rows.Sort((a, b) => b.Available.CompareTo(a.Available));
            long balance = Spendable(Owner);
            Rows.Insert(0, new Row { Name = "金币", Held = Owner.gold, Available = balance,
                Reason = balance == 0 ? "暂无可用金币" : null });
            foreach (var gear in Owner.inventory)
            {
                string reason = "装备暂不支持面对面交易";
                string protection = MarketLedger.LockReason(service, gear.instanceId);
                if (protection != null) reason += "。" + protection;
                Rows.Add(new Row { Id = gear.itemId, Name = ItemName(gear.itemId), Held = 1, Reason = reason });
            }
            Select(0);
        }

        internal string ItemName(string id)
        {
            foreach (var item in Service.Catalog.Config.items) if (item.id == id) return item.name;
            return "未识别的物品";
        }

        internal void Select(int index)
        {
            Index = Math.Max(0, Math.Min(index, Rows.Count - 1));
            Set(Current.Money ? Offer.Coins : Current.Id == Offer.Item ? Offer.Count : 1);
        }

        internal void Set(long amount)
        {
            Amount = Math.Min(Current.Available, Math.Max(1L, amount));
            Note = null;
        }

        internal void Step(int delta) => Set(delta > Current.Available - Amount ? Current.Available : Amount + delta);

        internal TradeOffer Proposed => Current.Money ? new TradeOffer(Offer.Item, Offer.Count, Amount)
            : new TradeOffer(Current.Id, checked((int)Amount), Offer.Coins);

        internal bool Edit(TradeOffer next)
        {
            Note = Owner != Service.Profile ? "角色进度已变，请重新报价" : next.Check(Owner);
            if (Note != null) return false;
            Offer = next;
            Note = next.Empty ? "已撤回全部报价" : "已更新我的报价";
            return true;
        }
    }
}
