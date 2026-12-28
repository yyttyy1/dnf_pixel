using System;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        const int ShopColumns = 3, ShopPageSize = ShopColumns * 3;
        static readonly int shopMerchant = Array.FindIndex(ResidentStories.People, npc => npc.id == "granny");
        static readonly string[] shopShelves = { "买入", "卖材料", "卖装备", "随机道具" };
        ShopCounter shop;
        GUIStyle shopText;
        bool ShopDialogOpen => digitReview || shop?.Reviewing == true;
        Vector2 shopPointer;
        bool shopPointerKnown;
        int shopHover = -1;

        void CloseShop()
        {
            CloseDigitShop();
            shopHover = -1;
            shopPointerKnown = false;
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
                shopHover = -1;
                shopPointerKnown = false;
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

        void ShopSelect(int index)
        {
            shopHover = -1;
            shop.Select(index);
        }

        void ShopOpen(int index)
        {
            if (shop.Reviewing || shop.Rows.Count == 0) return;
            ShopSelect(index);
            ShopAdvance();
        }

        void ShopAdjust(long quantity)
        {
            // Invalidate the old quote first. Advance here only enters review, never commits.
            long next = Math.Max(1L, Math.Min(quantity, shop.Maximum));
            if (next == shop.Quantity || !shop.Cancel()) return;
            shop.SetQuantity(next);
            if (!shop.Advance()) game.Sound("UiError");
        }

        void ShopKeys()
        {
            if (!ShopReady()) return;
            if (digitPage) { DigitKeys(); return; }
            if (shop.Reviewing)
            {
                if (keys.IsPressed(MoveLeft)) ShopAdjust(shop.Quantity - 1);
                else if (keys.IsPressed(MoveRight)) ShopAdjust(shop.Quantity + 1L);
                else if (keys.IsPressed(MoveUp)) ShopAdjust(shop.Maximum);
                else if (keys.IsPressed(MoveDown)) ShopAdjust(1);
                else if (keys.IsPressed(Interact)) ShopAdvance();
                return;
            }
            int cursor = shopHover >= 0 ? shopHover : shop.Index;
            if (keys.IsPressed(BasicAttack)) SwitchShopShelf((int)shop.Tab + 1);
            else if (keys.IsPressed(MoveUp)) ShopSelect(cursor - ShopColumns);
            else if (keys.IsPressed(MoveDown)) ShopSelect(cursor + ShopColumns);
            else if (keys.IsPressed(MoveLeft)) ShopSelect(cursor - 1);
            else if (keys.IsPressed(MoveRight)) ShopSelect(cursor + 1);
            else if (keys.IsPressed(Interact)) ShopOpen(cursor);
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

        void ShopShade()
        {
            ForgeFill(new Rect(0,0,900,450), new Color32(7,10,21,166));
            // A double click on the gift strip must not also press the dialog's confirmation.
            var e = Event.current;
            if (e.type == EventType.MouseDown && e.clickCount > 1 && e.mousePosition.y >= 326) e.Use();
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
            if (!shop.Reviewing) { DrawShopShelf(); return; }
            bool enabled = GUI.enabled;
            GUI.enabled = false;
            try { DrawShopShelf(); }
            finally { GUI.enabled = enabled; }
            ShopShade();
            ShopReview();
        }

        void SwitchShopShelf(int index)
        {
            shopHover = -1;
            shopPointerKnown = false;
            if (index == shopShelves.Length - 1) { OpenDigitShop(false); return; }
            CloseDigitShop();
            shop.Switch((ShopCounter.Shelf)index);
        }

        bool ShopTabs()
        {
            int active = digitPage ? shopShelves.Length - 1 : (int)shop.Tab;
            for (int i = 0; i < shopShelves.Length; i++)
            {
                if (!ShopButton(14 + i * 112, 77, 106, 40, shopShelves[i], i == active) || i == active) continue;
                SwitchShopShelf(i);
                return true;
            }
            return false;
        }

        static Rect ShopSlot(int position) => new Rect(15 + position % ShopColumns * 294,
            121 + position / ShopColumns * 70, 282, 66);

        void DrawShopShelf()
        {
            var npc = ResidentStories.People[shopMerchant];
            var portrait = ResidentStreet.Art(shopMerchant, true);
            if (portrait) GUI.DrawTexture(new Rect(8, 2, 64, 64), portrait, ScaleMode.ScaleToFit);
            ShopLabel(82, 3, 218, 33, npc.name + "  ·  " + npc.role, Gold, 22);
            ShopLabel(82, 36, 218, 26, npc.place, ForgeMuted);
            ShopLabel(300, 3, 234, 33, $"第 {shop.Chapter} 章  ·  {ResidentStories.Chapters[shop.Chapter - 1]}", Ivory, 19);
            ShopLabel(300, 36, 234, 26, $"再胜 {shop.UntilStock} 场补货", Jade);
            GUI.DrawTexture(new Rect(557, 11, 20, 20), TownGlyphs.Get("coin"));
            string balance = GoldText.Format(shop.Owner.gold);
            ShopLabel(586, 3, 300, 35, balance, Gold, balance.Length > 21 ? 16 : 22);
            ShopLabel(557, 36, 328, 26, $"装备格  {shop.Owner.inventory.Count} / {shop.Owner.inventoryCapacity}", Ivory);

            Panel(6, 69, 888, 337);
            if (ShopTabs()) return;
            int first = shop.Index / ShopPageSize * ShopPageSize;
            int last = Math.Min(shop.Rows.Count, first + ShopPageSize);
            int pages = (shop.Rows.Count + ShopPageSize - 1) / ShopPageSize;
            if (pages > 1)
            {
                if (ShopButton(588,77,93,40,"上一页",false,first > 0)) { ShopSelect(first - ShopPageSize); return; }
                ShopLabel(683,77,106,40,$"{first / ShopPageSize + 1} / {pages}",Ivory,17,true);
                if (ShopButton(791,77,93,40,"下一页",false,last < shop.Rows.Count)) { ShopSelect(last); return; }
            }
            else ShopLabel(756,77,124,40,$"共 {shop.Rows.Count} 件",ForgeMuted,17,true);

            // Hover is a visual cursor only. Do not clone profiles or change a quote on repaint.
            Vector2 pointer = Event.current.mousePosition;
            if (Event.current.type == EventType.Repaint && (!shopPointerKnown || pointer != shopPointer))
            {
                shopPointer = pointer;
                shopHover = -1;
                if (shopPointerKnown && GUI.enabled)
                    for (int i = first; i < last; ++i)
                        if (ShopSlot(i - first).Contains(pointer)) { shopHover = i; break; }
                shopPointerKnown = true;
            }
            int cursor = shopHover >= 0 ? shopHover : shop.Index;
            for (int i = first; i < last; ++i)
            {
                Rect rect = ShopSlot(i - first);
                ShopCard(rect, i, cursor == i);
                if (GUI.Button(rect, GUIContent.none, GUIStyle.none)) { ShopOpen(i); return; }
            }
            if (shop.Rows.Count == 0)
                ShopLabel(15, 150, 870, 145, shop.Buying ? "本章暂无商品。" : "背包中暂无这类物品。", ForgeMuted, 20, true);
            else
            {
                var row = shop.Rows[cursor];
                string reason = cursor == shop.Index ? shop.Blocked : row.Locked;
                ForgeFill(new Rect(18, 339, 864, 1), new Color32(90,85,89,255));
                ShopLabel(23, 346, 645, 46, reason ?? row.Detail, reason == null ? ForgeMuted : ForgeRose);
                if (reason == null) ShopLabel(680, 346, 193, 46, $"{Key(Interact)}  {shop.Verb}", Ivory, 17, true);
            }
            if (shop.Note != null) ShopLabel(16,406,868,44,shop.Note,shop.Failed ? ForgeRose : Jade,17,true);
        }

        void ShopCard(Rect rect, int index, bool selected)
        {
            var row = shop.Rows[index];
            int x = (int)rect.x, y = (int)rect.y;
            bool locked = row.Locked != null;
            Color edge = selected ? Gold : new Color32(70,83,103,255);
            ForgeFill(rect, edge);
            ForgeFill(new Rect(x+2,y+2,278,62), selected ? new Color32(67,52,45,255) : new Color32(32,40,61,255));
            ForgeFill(new Rect(x+8,y+7,52,52), new Color32(14,19,36,180));
            ForgeTile(row.Item, x+10, y+9, 48);
            if (locked) ForgeFill(new Rect(x+8,y+7,52,52), new Color32(14,19,36,95));
            ShopLabel(x+71,y+3,205,30,row.Name,locked ? ForgeMuted : selected ? Gold : Ivory,row.Name.Length > 9 ? 16 : 19);
            if (locked)
                ShopLabel(x+71,y+33,108,27,shop.Buying ? "已售罄" : "不可出售", ForgeMuted, 16);
            else
            {
                GUI.DrawTexture(new Rect(x+72,y+37,20,20),TownGlyphs.Get("coin"));
                ShopLabel(x+97,y+32,78,29,GoldText.Format(row.Unit), Gold, 17);
            }
            string count = shop.Buying ? "余 " + row.Available : row.Equipment ? "#" + (index+1) : "有 " + row.Owned;
            ShopLabel(x+173,y+33,104,27,count,locked ? ForgeMuted : Jade,count.Length > 9 ? 13 : 16,true);
        }

        void ShopReview()
        {
            var row = shop.Selected;
            int q = shop.Quantity;
            long limit = shop.Maximum;
            Panel(192,45,516,350);
            ForgeFill(new Rect(221,68,64,64), new Color32(14,19,36,180));
            ForgeTile(row.Item,229,76,48);
            ShopLabel(299,62,385,38,shop.Verb + "  ·  " + row.Name, Gold, 23);
            ShopLabel(299,100,385,34,row.Detail,Ivory);
            ForgeFill(new Rect(220,143,460,1),new Color32(90,85,89,255));
            ShopLabel(222,158,70,42,"数量",Ivory,18);
            if (ShopButton(292,158,54,42,"−",false,q > 1)) { ShopAdjust(q-1); return; }
            ForgeFill(new Rect(349,160,130,38),new Color32(14,19,36,200));
            ShopLabel(349,158,130,42,q.ToString(),Gold,20,true);
            if (ShopButton(482,158,54,42,"+",false,q < limit)) { ShopAdjust(q+1L); return; }
            if (ShopButton(548,158,126,42,"最大",false,q < limit)) { ShopAdjust(limit); return; }

            string total = GoldText.Format(Math.Abs(shop.After.gold - shop.Owner.gold));
            ShopLabel(222,209,188,40,"单价  " + GoldText.Format(row.Unit),Ivory,18);
            ShopLabel(411,209,272,40,(shop.Buying ? "支付  " : "实收  ") + total + " 金币",Gold,total.Length > 12 ? 16 : 20,true);
            string after = GoldText.Format(shop.After.gold);
            ShopLabel(222,250,460,30,"交易后余额  " + after, Jade, after.Length > 22 ? 15 : 18);
            string detail = shop.Buying ? $"持有  {row.Owned} → {row.Count(shop.After)}" : "出售后无法回购原件";
            ShopLabel(222,282,460,30,detail,shop.Buying ? ForgeMuted : ForgeRose);
            string back = keys.Profile.GetKey(Pause) == InputKey.None ? "Esc" : Key(Pause);
            if (ShopButton(226,328,200,44,back + "  取消")) { ShopBack(); game.Sound("UiCancel"); Fence(); return; }
            if (ShopButton(474,328,200,44,Key(Interact) + "  确认" + shop.Verb,true)) ShopAdvance();
        }
    }
}
