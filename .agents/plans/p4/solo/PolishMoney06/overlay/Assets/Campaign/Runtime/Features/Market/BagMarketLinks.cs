using System;
using System.Linq;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    internal sealed partial class BagIndex
    {
        partial void AddMarket(Row row)
        {
            string id = row.Def.id;
            var good = MarketEconomy.ShopGoods(Profile).FirstOrDefault(x => x.ItemId == id);
            if (good != null)
            {
                int left = Math.Max(0,good.Stock - MarketLedger.Bought(Profile,id));
                Sources.Add(($"桂婆婆的商店   每份 {GoldText.Format(good.UnitPrice)} 金币   本轮余 {left}", Ink.Heading));
            }
            if (MarketEconomy.AuctionGoods(Profile).Any(x => x.ItemId == id))
                Sources.Add(("拍卖行有机会出售，以本轮实际货架为准。",Ink.Text));

            long sale = MarketEconomy.SellUnit(id);
            if (row.Gear != null)
            {
                string reason = MarketLedger.LockReason(service,row.Gear.instanceId);
                if (reason != null) { Uses.Add(("不可出售或分解 · " + reason, Ink.Loss)); return; }
                if (sale > 0) Uses.Add(($"商店收购  {GoldText.Format(sale)} 金币",Ink.Value));
                var salvage = MarketEconomy.Salvage(id);
                if (salvage != null) Uses.Add(($"分解  {salvage.Name} ×{salvage.Quantity}    费用 {GoldText.Format(salvage.Fee)} 金币",Ink.Text));
                return;
            }
            int spare = MarketEconomy.Sellable(Profile,id);
            if (sale > 0) Uses.Add(($"商店收购  每份 {GoldText.Format(sale)} 金币   可售 {spare} 份",Ink.Text));
            if (MarketEconomy.ConsignGoods(Profile).Any(x => x.ItemId == id))
                Uses.Add(($"拍卖行寄售   商会每份报价 {GoldText.Format(MarketEconomy.ConsignUnit(id))} 金币，成交后到邮箱领款。",Ink.Text));
        }
    }
}
