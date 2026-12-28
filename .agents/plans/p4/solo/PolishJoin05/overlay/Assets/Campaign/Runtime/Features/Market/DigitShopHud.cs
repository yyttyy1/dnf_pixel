using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        const int DigitColumns = 3;
        bool digitPage, digitFromCharacter, digitReview, digitError;
        int digitChoice;
        string digitNote;

        void OpenDigitShop(bool fromCharacter)
        {
            if (atlas != AtlasPage.HubShop || !ShopReady() || shop.Reviewing) return;
            digitPage = true;
            digitFromCharacter = fromCharacter;
            digitReview = false;
            SelectDigit(DigitStyles.Current(shop.Owner));
        }

        void CloseDigitShop()
        {
            digitPage = digitFromCharacter = digitReview = digitError = false;
            digitChoice = 0;
            digitNote = null;
        }

        void SelectDigit(int id)
        {
            digitChoice = id;
            digitNote = null;
            digitError = false;
        }

        void DigitKeys()
        {
            if (digitReview)
            {
                if (keys.IsPressed(Interact)) BuyDigitGift();
                return;
            }
            if (keys.IsPressed(BasicAttack)) SwitchShopShelf(0);
            else if (keys.IsPressed(MoveLeft)) SelectDigit((digitChoice + DigitStyles.Count - 1) % DigitStyles.Count);
            else if (keys.IsPressed(MoveRight)) SelectDigit((digitChoice + 1) % DigitStyles.Count);
            else if (keys.IsPressed(MoveUp) || keys.IsPressed(MoveDown)) SelectDigit((digitChoice + DigitColumns) % DigitStyles.Count);
            else if (keys.IsPressed(Jump)) ReviewDigitGift();
            else if (keys.IsPressed(Interact)) EquipDigit();
        }

        void DigitFeedback(bool ok, string message)
        {
            digitError = !ok;
            digitNote = message;
            game.Sound(ok ? "Saved" : "UiError");
            Fence();
        }

        void EquipDigit()
        {
            if (digitChoice == DigitStyles.Current(shop.Owner)) return;
            if (!DigitStyles.Owns(shop.Owner, digitChoice))
            {
                DigitFeedback(false, "尚未获得，可从随机礼包中开出。");
                return;
            }
            bool ok = DigitStyles.Equip(game.Service, shop.Owner, digitChoice, out string message);
            if (ok) shop = new ShopCounter(game.Service);
            DigitFeedback(ok, ok ? $"已启用「{DigitStyles.Name(digitChoice)}」" : message);
        }

        void ReviewDigitGift()
        {
            string reason = DigitStyles.BuyBlock(shop.Owner);
            if (reason != null) { DigitFeedback(false, reason); return; }
            digitReview = true;
            game.Sound("UiConfirm");
            Fence();
        }

        void BuyDigitGift()
        {
            if (!digitReview) return;
            digitReview = false;
            // Use the exact profile behind the quote. A purchase never auto-equips the draw.
            bool ok = DigitStyles.Buy(game.Service, shop.Owner, out int won, out string message);
            if (ok)
            {
                shop = new ShopCounter(game.Service);
                SelectDigit(won);
                message = $"获得「{DigitStyles.Name(won)}」！   {Key(Interact)}  立即启用";
            }
            DigitFeedback(ok, message);
        }

        // Render the actual battle atlas, including the selected HUD's heavy and hurt rows.
        void DigitSample(Rect rect, int id, string text, bool heavy = false, bool hurt = false)
        {
            if (Event.current.type == EventType.Repaint)
                damageDigits.Preview(rect, id, game.Summoner ? 0 : fightTheme, text, heavy, hurt);
        }

        void DrawDigitShop()
        {
            if (digitReview) { DrawDigitGiftReview(); return; }
            var owner = shop.Owner;
            int current = DigitStyles.Current(owner), left = DigitStyles.Remaining(owner);
            bool owned = DigitStyles.Owns(owner, digitChoice), worn = digitChoice == current;
            ShopLabel(14, 0, 175, 35, "伤害数字 · " + DigitStyles.Name(digitChoice), Gold, 21);
            ShopLabel(14, 35, 175, 31, "使用中  /  " + DigitStyles.Name(current), Jade, 16);
            ShopLabel(185, 0, 96, 24, "普通", Ivory, 16, true);
            ShopLabel(281, 0, 126, 24, "破势", Ivory, 16, true);
            ShopLabel(407, 0, 120, 24, "受击", Ivory, 16, true);
            DigitSample(new Rect(185,25,96,41), digitChoice, "62");
            DigitSample(new Rect(281,25,126,41), digitChoice, "230", true);
            DigitSample(new Rect(407,25,120,41), digitChoice, "−48", false, true);
            string caption = worn ? "使用中" : owned ? Key(Interact) + "  启用" : "仅预览";
            if (ShopButton(544, 12, 144, 45, caption, true, owned && !worn)) { EquipDigit(); return; }
            ShopLabel(698, 6, 196, 55, $"金币  {owner.gold}", Gold, owner.gold > 999999999L ? 15 : 19, true);

            Panel(6, 72, 553, 317);
            if (ShopTabs()) return;
            ShopLabel(411, 80, 139, 38, $"收藏  {DigitStyles.Count - left} / {DigitStyles.Count}", Gold, 17, true);
            for (int i = 0; i < DigitStyles.Count; i++)
            {
                int x = 16 + (i % DigitColumns) * 178, y = 127 + (i / DigitColumns) * 109;
                var rect = new Rect(x, y, 172, 101);
                bool selected = digitChoice == i;
                bool has = DigitStyles.Owns(owner, i);
                var tint = selected ? Gold : rect.Contains(Event.current.mousePosition) ? Ivory : (Color)new Color32(75,83,105,255);
                ForgeFill(rect, tint);
                ForgeFill(new Rect(x+2,y+2,168,97), selected ? new Color32(66,51,47,255) : new Color32(32,40,61,255));
                ShopLabel(x+10, y+5, 72, 30, DigitStyles.Name(i), selected ? Gold : Ivory, 19);
                ShopLabel(x+89, y+5, 78, 30, i == current ? "使用中" : has ? "已获得" : "未获得",
                    i == current ? Jade : has ? Ivory : ForgeMuted, 16, true);
                DigitSample(new Rect(x+8,y+39,156,54), i, "1286");
                if (GUI.Button(rect, GUIContent.none, GUIStyle.none)) { SelectDigit(i); return; }
            }
            ShopLabel(16, 343, 530, 37, digitNote ?? "选择数字预览效果，切换外观不改变伤害。",
                digitError ? ForgeRose : digitNote != null ? Jade : ForgeMuted, 16, true);

            Panel(568, 72, 326, 317);
            GUI.DrawTexture(new Rect(584,89,40,40), TownGlyphs.Get("style"));
            ShopLabel(632, 86, 250, 45, "伤害数字随机礼包", Gold, 22);
            ShopLabel(583, 139, 296, 40, $"{DigitStyles.Price} 金币  /  份", Ivory, 20, true);
            ForgeFill(new Rect(585,181,292,1), new Color32(102,88,71,255));
            ShopLabel(583, 188, 296, 34, "每份永久解锁 1 款新外观", Ivory, 18, true);
            ShopLabel(583, 221, 296, 34, left == 0 ? "已全部收集" : $"剩余 {left} 款  ·  每款概率 1/{left}", Jade, 17, true);
            string reason = DigitStyles.BuyBlock(owner);
            ShopLabel(584, 257, 294, 66, left == 0 ? "六款外观均可自由切换。" : reason ?? "确认后立即开启，不会重复。",
                left > 0 && reason != null ? ForgeRose : ForgeMuted, 16, true);
            string purchase = left == 0 ? "已集齐" : reason != null ? "暂不可购" : Key(Jump) + "  核对购买";
            if (ShopButton(590, 333, 282, 44, purchase, true, reason == null)) { ReviewDigitGift(); return; }
            string help = $"{Key(BasicAttack)} 切换货架     {Key(MoveLeft)} / {Key(MoveRight)} 预览     " +
                $"{Key(Interact)} 启用     {Key(Jump)} 核对礼包";
            ShopLabel(16, 395, 870, 49, help, ForgeMuted, 17, true);
        }

        void DrawDigitGiftReview()
        {
            var owner = shop.Owner;
            int count = DigitStyles.Remaining(owner);
            Panel(56, 73, 788, 368);
            ShopLabel(78, 84, 744, 44, "核对购买  /  伤害数字随机礼包", Gold, 23, true);
            ShopLabel(78, 130, 744, 35, $"从以下 {count} 款未拥有的外观中抽取 1 款，每款概率 1/{count}。", Ivory, 18, true);
            int x = 450 - count * 85;
            for (int i = DigitStyles.FreeCount; i < DigitStyles.Count; i++)
            {
                if (DigitStyles.Owns(owner, i)) continue;
                ForgeFill(new Rect(x+3, 174, 164, 90), new Color32(35,44,63,255));
                ShopLabel(x+3, 176, 164, 32, DigitStyles.Name(i), Gold, 18, true);
                DigitSample(new Rect(x+6, 209, 158, 48), i, "1286");
                x += 170;
            }
            ShopLabel(75, 272, 750, 41, $"支付 {DigitStyles.Price} 金币       余额  {owner.gold}  →  {owner.gold - DigitStyles.Price}", Jade, 19, true);
            ShopLabel(75, 317, 750, 36, "确认后立即开启，外观永久保留，当前使用的数字不变。", Ivory, 17, true);
            string back = keys.Profile.GetKey(Pause) == InputKey.None ? "Esc" : Key(Pause);
            if (Button(128, 383, 251, back + "  取消")) { ShopBack(); game.Sound("UiCancel"); Fence(); return; }
            if (Button(498, 383, 251, Key(Interact) + "  确认购买", true)) BuyDigitGift();
        }
    }
}
