using System;
using System.Globalization;
using System.Linq;
using DnfPixel.Adventure;

namespace DnfPixel.Progression
{
    internal sealed class MarketDraft
    {
        readonly ProgressionService service;
        readonly GameProfile next;
        internal GameProfile Profile { get; }
        internal MarketBook Book => next.market;

        internal MarketDraft(ProgressionService service, GameProfile next)
        {
            this.service = service;
            this.next = next;
            Profile = next.Clone(); // read-only projection for business rules, not a mutable save handle
        }

        internal void Gold(long delta)
        {
            long balance = checked(next.gold + delta);
            if (balance < 0) throw new ArgumentException("金币不足");
            if (delta < 0 && balance < MarketEconomy.ReserveGold(next))
                throw new ArgumentException("需要预留养成金币");
            next.gold = balance;
        }

        internal void Material(string itemId, int delta)
        {
            if (itemId == "bell_cord" || MarketEconomy.ConsignUnit(itemId) <= 0 ||
                service.Catalog.Item(itemId).kind != "material") throw new ArgumentException("任务或专属材料不可交易");
            var stack = next.materials.Find(s => s.itemId == itemId);
            int balance = checked((stack?.quantity ?? 0) + delta);
            if (balance < 0) throw new ArgumentException("材料不足");
            if (delta < 0 && -(long)delta > MarketEconomy.Sellable(next, itemId))
                throw new ArgumentException("章节尚未开放，或材料已为制作与强化预留");
            if (balance == 0) next.materials.Remove(stack);
            else if (stack != null) stack.quantity = balance;
            else next.materials.Add(new MaterialStack { itemId = itemId, quantity = balance });
        }

        internal void Grant(string itemId)
        {
            if (MarketEconomy.Salvage(itemId) == null || service.Catalog.Item(itemId).kind != "equipment" ||
                CharacterClassCatalog.ForClass(next.classId, itemId) != itemId)
                throw new ArgumentException("装备不在本职业交易清单中");
            int free = next.inventoryCapacity - next.inventory.Count;
            if (free <= 0) throw new ArgumentException("背包已满，请先整理");
            if (free <= MarketEconomy.ReserveSlots(next)) throw new ArgumentException("剩余背包位已为首胜装备预留");
            string id;
            do { id = "item_" + checked(++next.itemSequence).ToString("D4", CultureInfo.InvariantCulture); }
            while (next.inventory.Exists(i => i.instanceId == id));
            next.inventory.Add(new ItemInstance { instanceId = id, itemId = itemId });
        }

        internal void Remove(string instanceId)
        {
            string reason = MarketLedger.Protected(next, instanceId);
            if (reason != null) throw new ArgumentException(reason);
            next.inventory.Remove(next.inventory.Single(i => i.instanceId == instanceId));
        }
    }

    internal static partial class MarketLedger
    {
        internal static string LockReason(ProgressionService service, string instanceId) =>
            service == null ? "请先选择角色" : Blocked(service) ?? Protected(service.Profile, instanceId);

        internal static string Protected(GameProfile p, string id)
        {
            var item = p.inventory.Find(i => i.instanceId == id);
            if (item == null) return "装备已不在背包中";
            var preset = p.presets.Find(x => x.Contains(id));
            if (preset != null) return "请先从预设「" + preset.name + "」中换下装备";
            if (p.recipes.Exists(r => r.outputInstanceId == id)) return "这件装备保留了制作记录";
            if (item.itemId == CharacterClassCatalog.WeaponItemId(p.classId)) return "初始武器不可处理";
            if (item.rank > 0 || item.enhancement > 0) return "已升阶或强化的装备不可处理";
            if (p.echo.Faces.Values.Any(face => face.Contains(item.itemId)) &&
                !p.inventory.Exists(i => i.itemId == item.itemId && i.instanceId != id)) return "回响预设仍需保留原件";
            if (MarketEconomy.SellUnit(item.itemId) <= 0) return "专属、唯一或任务装备不可处理";
            return null;
        }

        internal static int Bought(GameProfile p, string itemId) =>
            p.market.Stock.TryGetValue("shop:" + itemId, out int bought) ? bought : 0;

        internal static MarketQuote Buy(ProgressionService service, string itemId, int quantity) => Quote(service, d => {
            var row = MarketEconomy.ShopGoods(d.Profile).SingleOrDefault(x => x.ItemId == itemId);
            if (row == null || row.UnitPrice <= 0) return "当前商店未供应此物品";
            int bought = Bought(d.Profile, itemId);
            if (quantity <= 0 || quantity > row.Stock - bought) return "数量无效或本轮库存不足";
            d.Gold(-checked(row.UnitPrice * quantity));
            if (row.Equipment) for (int i = 0; i < quantity; ++i) d.Grant(itemId);
            else d.Material(itemId, quantity);
            d.Book.Stock["shop:" + itemId] = checked(bought + quantity);
            return null;
        });

        internal static MarketQuote Sell(ProgressionService service, string itemId, int quantity) => Quote(service, d => {
            if (quantity <= 0) return "出售数量必须大于零";
            var item = d.Profile.inventory.Find(i => i.instanceId == itemId);
            if (item != null)
            {
                if (quantity != 1) return "每次仅可出售一件装备";
                d.Remove(itemId);
            }
            else d.Material(itemId, -quantity);
            long price = MarketEconomy.SellUnit(item?.itemId ?? itemId);
            if (price <= 0) return "商店不收购该物品";
            d.Gold(checked(price * quantity));
            return null;
        });

        internal static MarketQuote Salvage(ProgressionService service, string instanceId) => Quote(service, d => {
            var item = d.Profile.inventory.Find(i => i.instanceId == instanceId);
            d.Remove(instanceId);
            var row = MarketEconomy.Salvage(item.itemId);
            if (row == null || row.Quantity <= 0 || row.Fee < 0) return "没有可用的分解配方";
            d.Gold(-row.Fee);
            d.Material(row.ItemId, row.Quantity);
            return null;
        });
    }
}
