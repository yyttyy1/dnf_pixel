using System;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        const int ShopPageSize = 5;
        static readonly int shopMerchant = Array.FindIndex(ResidentStories.People, npc => npc.id == "granny");
        static readonly string[] shopShelves = { "买入", "卖材料", "卖装备", "随机道具" };
        ShopCounter shop;
        GUIStyle shopText;

        void CloseShop()
        {
            CloseDigitShop();
            shop = null;
        }

        bool ShopBack()
        {
            if (digitReview) { digitReview = false; return true; }
            if (digitFromCharacter) { SetAtlas(AtlasPage.HubCharacter); return true; }
            return shop != null && shop.Cancel();
        }

        bool ShopReady()
        {
            if (shopMerchant < 0 || !game.Walking || world.AtQuay || world.Party != null || world.TravelOpen)
            {
                CloseShop();
                return false;
            }
            if (shop == null || shop.Owner != game.P)
            {
                // Invalidate the original quote and selection before accepting another action.
                CloseDigitShop();
                shop = new ShopCounter(game.Service, shop != null);
            }
            return true;
        }

        void ShopAdvance()
        {
            bool committing = shop.Reviewing;
            bool ok = shop.Advance();
            game.Sound(!ok ? "UiError" : committing ? "Saved" : "UiConfirm");
            Fence();
        }

        void ShopKeys()
        {
            if (!ShopReady()) return;
            if (digitPage) { DigitKeys(); return; }
            if (shop.Reviewing)
            {
                if (keys.IsPressed(Interact)) ShopAdvance();
                return;
            }
            if (keys.IsPressed(BasicAttack)) SwitchShopShelf((int)shop.Tab + 1);
            else if (keys.IsPressed(MoveUp)) shop.Select(shop.Index - 1);
            else if (keys.IsPressed(MoveDown)) shop.Select(shop.Index + 1);
            else if (keys.IsPressed(MoveLeft)) shop.SetQuantity(shop.Quantity - 1);
            else if (keys.IsPressed(MoveRight)) shop.SetQuantity(shop.Quantity + 1L);
            else if (keys.IsPressed(Interact)) ShopAdvance();
        }

        void ShopLabel(int x, int y, int w, int h, string text, Color color, int size = 17, bool centered = false)
        {
            if (shopText == null) shopText = Style(size, color);
            shopText.alignment = centered ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft;
            shopText.normal.textColor = color;
            shopText.fontSize = size;
            Label(x, y, w, text, shopText, h);
        }

        bool ShopButton(int x, int y, int w, int h, string text, bool chosen = false, bool enabled = true)
        {
            return TownAction(new Rect(x,y,w,h),text,chosen,enabled);
        }

        void DrawShop(Rect area)
        {
            if (!ShopReady())
            {
                Label(25, 172, 850, shopMerchant < 0 ? "杂货商暂未出摊。" : "请先完成结算，回到暮铃镇再交易。", body);
                return;
            }
            ForgeFill(area, Ink);
            if (digitPage) { DrawDigitShop(); return; }
            var npc = ResidentStories.People[shopMerchant];
            var portrait = ResidentStreet.Art(shopMerchant, true);
            if (portrait) GUI.DrawTexture(new Rect(8, 2, 64, 64), portrait, ScaleMode.ScaleToFit);
            ShopLabel(82, 3, 218, 33, npc.name + "  ·  " + npc.role, Gold, 22);
            ShopLabel(82, 36, 218, 26, npc.place, Ivory);
            ShopLabel(300, 3, 210, 33, $"第 {shop.Chapter} 章  ·  {ResidentStories.Chapters[shop.Chapter - 1]}", Ivory, 19);
            ShopLabel(300, 36, 223, 26, $"每 3 胜补货，还差 {shop.UntilStock} 胜", Jade);
            ShopLabel(533, 4, 356, 33, $"金币   {game.P.gold}", Gold, 21);
            ShopLabel(533, 36, 356, 26, $"装备格   {game.P.inventory.Count} / {game.P.inventoryCapacity}    材料不占格", Ivory);
            if (shop.Reviewing) { ShopReview(); return; }

            Panel(6, 72, 410, 317);
            Panel(425, 72, 469, 317);
            if (ShopList()) return;
            if (shop.Selected == null)
                ShopLabel(445, 154, 428, 100, shop.Buying ? "本章暂无商品。" : "背包中暂无这类物品。", Ivory, 20, true);
            else ShopDetails();

            string help = $"{Key(BasicAttack)} 切换货架    {Key(MoveUp)} / {Key(MoveDown)} 选物    " +
                $"{Key(MoveLeft)} / {Key(MoveRight)} 改数量    {Key(Interact)} 核对";
            ShopLabel(16, 395, 870, 49, shop.Note ?? help, shop.Failed ? ForgeRose : shop.Note == null ? ForgeMuted : Jade, 17, true);
        }

        void SwitchShopShelf(int index)
        {
            if (index == shopShelves.Length - 1) { OpenDigitShop(false); return; }
            CloseDigitShop();
            shop.Switch((ShopCounter.Shelf)index);
        }

        bool ShopTabs()
        {
            int active = digitPage ? shopShelves.Length - 1 : (int)shop.Tab;
            for (int i = 0; i < shopShelves.Length; i++)
            {
                if (!ShopButton(14 + i * 100, 81, 95, 37, shopShelves[i], i == active) || i == active) continue;
                SwitchShopShelf(i);
                return true;
            }
            return false;
        }

        bool ShopList()
        {
            if (ShopTabs()) return true;
            int first = shop.Index / ShopPageSize * ShopPageSize;
            for (int i = first; i < Math.Min(shop.Rows.Count, first + ShopPageSize); ++i)
            {
                int y = 124 + (i - first) * 44;
                var row = shop.Rows[i];
                var rect = new Rect(14, y, 394, 41);
                bool selected = i == shop.Index;
                ForgeFill(rect, selected ? new Color32(91,69,47,255) : rect.Contains(Event.current.mousePosition) ?
                    new Color32(63,67,91,255) : new Color32(35,44,63,255));
                if (selected) ForgeFill(new Rect(14, y, 4, 41), Gold);
                ForgeTile(row.Item, 23, y + 4, 32);
                ShopLabel(62, y, 178, 41, (selected ? "› " : "") + row.Name, selected ? Gold : Ivory, 17);
                string amount = shop.Buying ? "余 " + row.Available : row.Equipment ? "#" + (i + 1) : "有 " + row.Owned;
                ShopLabel(236, y, 92, 41, amount, Ivory, 15, true);
                string price = row.Locked == null ? row.Unit + " 金" : shop.Buying ? "售罄" : "锁定";
                ShopLabel(330, y, 76, 41, price, row.Locked == null ? Jade : ForgeMuted, 16, true);
                if (GUI.Button(rect, GUIContent.none, GUIStyle.none)) { shop.Select(i); return true; }
            }
            int pages = Math.Max(1, (shop.Rows.Count + ShopPageSize - 1) / ShopPageSize);
            ShopLabel(147, 347, 128, 37, $"{first / ShopPageSize + 1} / {pages}", Ivory, 17, true);
            if (ShopButton(14, 347, 121, 37, "上一页", false, first > 0)) shop.Select(first - ShopPageSize);
            else if (ShopButton(287, 347, 121, 37, "下一页", false, first + ShopPageSize < shop.Rows.Count)) shop.Select(first + ShopPageSize);
            else return false;
            return true;
        }

        string ShopGold() => $"金币    {shop.Owner.gold}  →  {shop.After.gold}";

        string ShopStock()
        {
            var row = shop.Selected;
            string units = $"持有  {row.Owned} → {row.Count(shop.After)}";
            if (shop.Buying) return units + $"     货架  {row.Available} → {row.Available - shop.Quantity}";
            if (!row.Equipment) return units;
            return units + $"     装备格  {shop.Owner.inventory.Count} → {shop.After.inventory.Count}";
        }

        void ShopDetails()
        {
            var row = shop.Selected;
            ForgeTile(row.Item, 441, 87, 54);
            ShopLabel(511, 79, 367, 35, row.Name, Gold, 22);
            ShopLabel(511, 113, 367, 32, row.Detail, Ivory);
            if (row.Locked != null)
            {
                ShopLabel(447, 162, 420, 40, $"持有   {row.Owned}", Ivory, 19);
                ShopLabel(447, 213, 420, 74, row.Locked, ForgeRose, 18);
                ShopButton(691, 338, 185, 41, shop.Buying ? "已售罄" : "不可出售", false, false);
                return;
            }
            int q = shop.Quantity;
            ShopLabel(442, 148, 432, 36, $"单价 {row.Unit} × {q}    {(shop.Buying ? "需付" : "实收")} {row.Unit * q} 金币", Gold, 18);
            if (ShopButton(442, 190, 65, 40, "−", false, q > 1)) { shop.SetQuantity(q - 1); return; }
            ShopLabel(510, 190, 145, 40, $"数量  {q}", Ivory, 17, true);
            if (ShopButton(658, 190, 65, 40, "+", false, q < row.Available)) { shop.SetQuantity(q + 1L); return; }
            if (ShopButton(735, 190, 141, 40, "最大", false, shop.Maximum > 0 && q != shop.Maximum))
            { shop.SetQuantity(shop.Maximum); return; }

            if (shop.Blocked == null)
            {
                ShopLabel(442, 236, 434, 38, ShopGold(), Jade, shop.Owner.gold >= 1000000000000000L ? 15 : 17);
                ShopLabel(442, 274, 434, 38, ShopStock(), Ivory);
            }
            else
            {
                ShopLabel(442, 236, 434, 30, $"持有   {row.Owned}", Ivory);
                ShopLabel(442, 267, 434, 64, shop.Blocked, ForgeRose);
            }
            string hint = shop.Buying ? (shop.Reserve > 0 ? $"需预留 {shop.Reserve} 金币" : "按章进货，限量供应") : "出售后无法回购原件";
            ShopLabel(442, 338, 239, 41, hint, ForgeMuted, 16);
            if (ShopButton(691, 338, 185, 41, "核对" + shop.Verb, true, shop.Blocked == null)) ShopAdvance();
        }

        void ShopReview()
        {
            // A separate review replaces all other hit targets and moves confirm away from the preview button.
            var row = shop.Selected;
            Panel(56, 73, 788, 368);
            ForgeTile(row.Item, 92, 94, 64);
            ShopLabel(179, 87, 625, 41, $"核对{shop.Verb}   /   {row.Name}  ×{shop.Quantity}", Gold, 23);
            ShopLabel(179, 128, 625, 35, row.Detail, Ivory, 18);
            ForgeFill(new Rect(86, 179, 728, 129), new Color32(35,44,63,255));
            long net = Math.Abs(shop.After.gold - shop.Owner.gold);
            ShopLabel(105, 182, 688, 39, $"单价  {row.Unit}  ×  {shop.Quantity}        {(shop.Buying ? "支付" : "实收")}  {net} 金币", Gold, 20);
            ShopLabel(105, 223, 688, 39, ShopGold(), Jade, 19);
            ShopLabel(105, 264, 688, 39, ShopStock(), Ivory, 19);
            string hint = shop.Buying ? "确认后立即入包并保存。" : "确认后立即出售并保存，无法撤回。";
            ShopLabel(92, 317, 716, 38, hint, shop.Buying ? Ivory : ForgeRose, 18, true);
            string back = keys.Profile.GetKey(Pause) == InputKey.None ? "Esc" : Key(Pause);
            if (Button(128, 383, 251, back + "  取消")) { ShopBack(); game.Sound("UiCancel"); Fence(); return; }
            if (Button(498, 383, 251, Key(Interact) + "  确认" + shop.Verb, true)) ShopAdvance();
        }
    }
}
