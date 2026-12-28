using System;
using System.Linq;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        const int MailPageSize = 5;
        GameProfile mailOwner;
        int mailIndex, mailClaimCount;
        MarketQuote mailQuote;
        string mailNote;

        void CloseMail()
        {
            mailOwner = null;
            mailIndex = mailClaimCount = 0;
            mailQuote = null;
            mailNote = null;
        }

        bool MailReady()
        {
            if (!game.Walking || world.TravelOpen || world.AtQuay || world.Party != null)
            {
                CloseMail();
                return false;
            }
            if (mailOwner != game.P)
            {
                CloseMail();
                mailOwner = game.P;
            }
            return true;
        }

        bool MailBack()
        {
            if (mailQuote == null) return false;
            mailQuote = null;
            mailNote = "已取消，金币仍在信中。";
            return true;
        }

        int MailCount => mailOwner.market.Mails.Count;
        MarketMail MailAt(int i) => mailOwner.market.Mails[MailCount - 1 - i];

        void MailSelect(int index)
        {
            mailNote = null;
            mailIndex = (index + MailCount) % MailCount;
        }

        void MailTurn(int delta)
        {
            int pages = (MailCount + MailPageSize - 1) / MailPageSize;
            MailSelect((mailIndex / MailPageSize + pages + delta) % pages * MailPageSize);
        }

        void MailRead()
        {
            var item = MailAt(mailIndex);
            if (item.Read) return;
            bool read = MarketMailBox.Open(game.Service, item.Id, out string error);
            mailOwner = game.P;
            mailNote = read ? "已标为已读。金币可随时领取。" : error;
            game.Sound(read ? "UiConfirm" : "UiError");
        }

        void MailReview(bool all)
        {
            var quote = all ? MarketMailBox.ClaimAll(game.Service) :
                MarketMailBox.Claim(game.Service, MailAt(mailIndex).Id);
            mailNote = quote.Ok ? null : quote.Message;
            if (quote.Ok)
            {
                mailClaimCount = all ? MarketMailBox.Pending(mailOwner) : 1;
                mailQuote = quote;
            }
            game.Sound(quote.Ok ? "UiConfirm" : "UiError");
        }

        void MailConfirm()
        {
            var quote = mailQuote;
            mailQuote = null;
            long amount = quote.After.gold - mailOwner.gold;
            bool saved = MarketLedger.Commit(game.Service, quote, out string error);
            mailOwner = game.P;
            mailNote = saved ? $"已领取 {mailClaimCount} 封邮件，金币 +{GoldText.Format(amount)}。" : error;
            game.Sound(saved ? "Saved" : "UiError");
        }

        void MailKeys()
        {
            if (!MailReady() || MailCount == 0) return;
            if (mailQuote != null)
            {
                if (keys.IsPressed(Interact)) MailConfirm();
                return;
            }
            if (keys.IsPressed(MoveUp)) MailSelect(mailIndex - 1);
            else if (keys.IsPressed(MoveDown)) MailSelect(mailIndex + 1);
            else if (keys.IsPressed(MoveLeft)) MailTurn(-1);
            else if (keys.IsPressed(MoveRight)) MailTurn(1);
            else if (keys.IsPressed(Jump)) MailRead();
            else if (keys.IsPressed(BasicAttack)) MailReview(true);
            else if (keys.IsPressed(Interact)) MailReview(false);
        }

        static string MailText(string text, int limit)
        {
            text = text.Replace('<', '〈').Replace('>', '〉');
            if (text.Length <= limit) return text;
            if (char.IsHighSurrogate(text[limit - 1])) --limit;
            return text.Substring(0, limit) + "…";
        }

        string MailItem(MarketMail row, int limit)
        {
            var item = Array.Find(game.Service.Catalog.Config.items, x => x.id == row.ItemId);
            return MailText(item?.name ?? row.ItemId, limit) + " × " + row.Count;
        }

        void DrawMail(Rect area)
        {
            Panel(0, 0, area.width, area.height);
            if (!MailReady())
            {
                Label(210, 202, 520, "请先回到暮铃镇，再查收拍卖来信。", body);
                return;
            }
            int unread = mailOwner.market.Mails.Count(m => !m.Read);
            int pending = MarketMailBox.Pending(mailOwner);
            Label(16, 7, 180, "拍卖来信", title);
            Label(202, 8, 302, $"未读 {unread}    待领 {pending}", small);
            TownFrames.Text(new Rect(504, 8, 381, 42), $"持有金币  {GoldText.Format(mailOwner.gold)}", font, 23, Ivory, TextAnchor.MiddleRight, dark:true);
            if (MailCount == 0)
            {
                Label(313, 127, 316, "还没有成交邮件", title);
                Label(173, 198, 638, "在拍卖行寄售物品，成交后可在这里领取全部货款。");
                Label(298, 245, 370, "金币不会过期，离线也会保留。", small);
                return;
            }
            if (mailQuote != null) { MailReviewPanel(); return; }

            Panel(6, 58, 388, 337);
            Panel(404, 58, 490, 337);
            int first = mailIndex / MailPageSize * MailPageSize;
            for (int i = first; i < Math.Min(first + MailPageSize, MailCount); ++i)
            {
                var row = MailAt(i);
                string state = row.Claimed ? "已领" : row.Read ? "待领" : "未读";
                string line = (i == mailIndex ? "› " : "") + state + "   " + MailItem(row, 8);
                if (Button(14, 69 + (i - first) * 53, 372, line, i == mailIndex))
                {
                    MailSelect(i);
                    MailRead();
                    return;
                }
            }
            int pages = (MailCount + MailPageSize - 1) / MailPageSize;
            if (pages > 1 && Button(14, 337, 106, "上一页")) { MailTurn(-1); return; }
            Label(140, 341 - TownFrames.ButtonTextLift(small.fontSize), 126, $"{first / MailPageSize + 1} / {pages}", small);
            if (pages > 1 && Button(280, 337, 106, "下一页")) { MailTurn(1); return; }

            var letter = MailAt(mailIndex);
            Label(420, 70, 454, "寄售成交  ·  " + (letter.Claimed ? "已领取" : "待领取"), title);
            Label(420, 121, 454, MailItem(letter, 13));
            Label(420, 164, 454, "买家  " + MailText(letter.Buyer, 14));
            Label(420, 207, 454, $"成交金额  {GoldText.Format(letter.Gold)} 金币", small);
            Label(420, 250, 454, letter.Claimed ? "货款已入账，邮件保留备查。" : "免手续费，未领金币永久保留。", small);
            if (!letter.Read && Button(418, 323, 132, "标为已读")) { MailRead(); return; }
            if (!letter.Claimed && Button(558, 323, 150, "领取此信", true)) { MailReview(false); return; }
            if (pending > 0 && Button(716, 323, 160, "一键领取")) { MailReview(true); return; }
            string help = $"{Key(MoveUp)}/{Key(MoveDown)} 选信   {Key(MoveLeft)}/{Key(MoveRight)} 翻页   " +
                $"{Key(Jump)} 已读   {Key(BasicAttack)} 一键领取";
            Label(16, 400, 868, mailNote == null ? help : MailText(mailNote, 54), small, 46);
        }

        void MailReviewPanel()
        {
            Panel(71, 65, 758, 370);
            Label(105, 84, 685, $"确认领取  ·  {mailClaimCount} 封", title);
            long before = mailOwner.gold, after = mailQuote.After.gold;
            Label(105, 141, 685, $"拍卖成交款   +{GoldText.Format(after - before)} 金币     手续费 0");
            Label(105, 187, 685, $"领取前   {GoldText.Format(before)} 金币", small);
            Label(105, 229, 685, $"领取后   {GoldText.Format(after)} 金币", small);
            Label(105, 279, 685, "仅领取当前选定的货款，已领取的邮件可随时查看。", small);
            if (Button(107, 350, 313, $"{Key(Pause)}  取消")) { MailBack(); return; }
            if (Button(443, 350, 348, "确认领取", true)) MailConfirm();
        }
    }
}
