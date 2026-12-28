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
                message = $"获得「{DigitStyles.Name(won)}」！";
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
            if (!digitReview) { DrawDigitShelf(); return; }
            bool enabled = GUI.enabled;
            GUI.enabled = false;
            try { DrawDigitShelf(); }
            finally { GUI.enabled = enabled; }
            ShopShade();
            DrawDigitGiftReview();
        }

        void DrawDigitShelf()
        {
            var owner = shop.Owner;
            int current = DigitStyles.Current(owner), left = DigitStyles.Remaining(owner);
            bool owned = DigitStyles.Owns(owner, digitChoice), worn = digitChoice == current;
            ShopLabel(14, 0, 171, 35, "伤害数字 · " + DigitStyles.Name(digitChoice), Gold, 21);
            ShopLabel(14, 35, 171, 31, "使用中  /  " + DigitStyles.Name(current), Jade, 16);
            ShopLabel(185, 0, 96, 24, "普通", Ivory, 16, true);
            ShopLabel(281, 0, 126, 24, "破势", Ivory, 16, true);
            ShopLabel(407, 0, 120, 24, "受击", Ivory, 16, true);
            DigitSample(new Rect(185,25,96,41), digitChoice, "62");
            DigitSample(new Rect(281,25,126,41), digitChoice, "230", true);
            DigitSample(new Rect(407,25,120,41), digitChoice, "−48", false, true);
            string caption = worn ? "使用中" : owned ? "启用" : "仅预览";
            if (ShopButton(544, 12, 144, 45, caption, true, owned && !worn)) { EquipDigit(); return; }
            string balance = GoldText.Format(owner.gold);
            ShopLabel(698, 6, 196, 55, (balance.Length > 15 ? "金币\n" : "金币  ") + balance, Gold,
                balance.Length > 22 ? 12 : balance.Length > 12 ? 15 : 19, true);

            Panel(6, 69, 888, 337);
            if (ShopTabs()) return;
            ShopLabel(734, 77 - TownFrames.ButtonTextLift(17), 148, 40, $"收藏  {DigitStyles.Count - left} / {DigitStyles.Count}", Gold, 17, true);
            for (int i = 0; i < DigitStyles.Count; i++)
            {
                int x = 15 + (i % DigitColumns) * 294, y = 125 + (i / DigitColumns) * 100;
                var rect = new Rect(x, y, 282, 92);
                bool selected = digitChoice == i;
                bool has = DigitStyles.Owns(owner, i);
                bool hover = GUI.enabled && rect.Contains(Event.current.mousePosition);
                var tint = selected ? Gold : hover ? Ivory : (Color)new Color32(75,83,105,255);
                ForgeFill(rect, tint);
                ForgeFill(new Rect(x+2,y+2,278,88), selected ? new Color32(66,51,47,255) : new Color32(32,40,61,255));
                string name = DigitStyles.Name(i), state = i == current ? "使用中" : has ? "已获得" : "未获得";
                int grow = Mathf.Clamp(Mathf.Max(MarketWidth(name,22),MarketWidth(state,16)) + 8 - 84,0,58);
                ShopLabel(x+16, y+11, 84+grow, 36, name, selected ? Gold : Ivory, 22);
                ShopLabel(x+16, y+47, 84+grow, 30, state,
                    i == current ? Jade : has ? Ivory : ForgeMuted, 16);
                var sample = new Rect(x+106+grow,y+10,164-grow,72);
                ForgeFill(sample, new Color32(14,19,36,150));
                DigitSample(sample, i, "1286");
                if (GUI.Button(rect, GUIContent.none, GUIStyle.none)) { SelectDigit(i); return; }
            }

            string reason = DigitStyles.BuyBlock(owner);
            var gift = new Rect(15, 331, 870, 64);
            bool over = reason == null && GUI.enabled && gift.Contains(Event.current.mousePosition);
            ForgeFill(gift, over ? Gold : (Color)new Color32(75,83,105,255));
            ForgeFill(new Rect(17,333,866,60), over ? new Color32(66,51,47,255) : new Color32(32,40,61,255));
            GUI.DrawTexture(new Rect(29,343,40,40), TownGlyphs.Get("style"));
            ShopLabel(79, 331 - TownFrames.ButtonTextLift(21), 212, 64, "伤害数字随机礼包", Gold, 21);
            ShopLabel(293, 331 - TownFrames.ButtonTextLift(17), left > 0 ? 330 : 450, 64, reason ?? "随机获得 1 款新外观，不重复", left > 0 && reason != null ? ForgeRose : Ivory);
            if (left > 0) ShopLabel(625, 331 - TownFrames.ButtonTextLift(19), 120, 64, $"{GoldText.Format(DigitStyles.Price)} 金币", Gold, 19, true);
            string action = left == 0 ? "已集齐" : reason != null ? "暂不可购" : Key(Jump) + "  购买";
            ShopLabel(747, 331 - TownFrames.ButtonTextLift(18), 130, 64, action, reason == null ? Jade : ForgeMuted, 18, true);
            if (reason == null && GUI.Button(gift, GUIContent.none, GUIStyle.none)) { ReviewDigitGift(); return; }
            if (digitNote != null) ShopLabel(16, 406, 868, 44, digitNote, digitError ? ForgeRose : Jade, 17, true);
        }

        void DrawDigitGiftReview()
        {
            var owner = shop.Owner;
            int count = DigitStyles.Remaining(owner);
            Panel(192, 45, 516, 350);
            ShopLabel(204, 57, 492, 42, "伤害数字随机礼包", Gold, 23, true);
            ShopLabel(204, 99, 492, 32, $"随机解锁以下 1 款外观，每款概率 1/{count}", Ivory, 18, true);
            int x = 450 - count * 60;
            for (int i = DigitStyles.FreeCount; i < DigitStyles.Count; i++)
            {
                if (DigitStyles.Owns(owner, i)) continue;
                ForgeFill(new Rect(x+3, 139, 114, 88), new Color32(35,44,63,255));
                ShopLabel(x+3, 141, 114, 32, DigitStyles.Name(i), Gold, 18, true);
                DigitSample(new Rect(x+5, 174, 110, 48), i, "1286");
                x += 120;
            }
            ShopLabel(204, 231, 492, 36, $"支付 {GoldText.Format(DigitStyles.Price)} 金币，开启后不自动启用", Ivory, 17, true);
            string balance = GoldText.Format(owner.gold);
            string after = GoldText.Format(owner.gold - DigitStyles.Price);
            ShopLabel(204, 268, 492, 46, $"余额  {balance}  →  {after}", Jade,
                balance.Length > 22 ? 13 : balance.Length > 15 ? 16 : 19, true);
            string back = keys.Profile.GetKey(Pause) == InputKey.None ? "Esc" : Key(Pause);
            if (ShopButton(220, 326, 212, 48, back + "  取消")) { ShopBack(); game.Sound("UiCancel"); Fence(); return; }
            if (ShopButton(468, 326, 212, 48, "确认购买", true)) BuyDigitGift();
        }
    }
}
