using System;
using System.Collections.Generic;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        enum AuctionTab { Shelf, Post, Mine }
        enum AuctionFocus { List, Quantity, Price, Review }

        const int AuctionPageSize = 5;
        internal IAuctionExchange AuctionExchange { get; set; }
        IAuctionExchange auctionSource;
        long auctionRevision;
        string auctionStatus;
        AuctionTab auctionTab;
        AuctionFocus auctionFocus;
        AuctionBook auctionBook;
        GameProfile auctionOwner;
        AuctionQuote auctionQuote;
        int auctionIndex, auctionCount;
        long auctionPrice;
        bool auctionAccept, auctionError;
        string auctionNote;
        GUIStyle auctionText;

        IReadOnlyList<AuctionRow> AuctionRows => auctionTab == AuctionTab.Shelf ? auctionBook.Shelf :
            auctionTab == AuctionTab.Post ? auctionBook.Materials : auctionBook.Orders;
        AuctionRow AuctionSelection => AuctionRows.Count == 0 ? null : AuctionRows[auctionIndex];
        bool AuctionBusy => game.InRoom || game.Pending;
        bool AuctionStale => auctionOwner != game.P || auctionSource != AuctionExchange ||
            auctionRevision != (AuctionExchange?.Revision ?? 0) || auctionStatus != AuctionExchange?.Status;
        bool AuctionReady => string.IsNullOrEmpty(auctionStatus) && auctionBook?.IsOpen == true;

        void CloseAuction()
        {
            auctionBook = null;
            auctionOwner = null;
            auctionSource = null;
            auctionRevision = 0;
            auctionStatus = null;
            auctionQuote = null;
            auctionTab = AuctionTab.Shelf;
            auctionFocus = AuctionFocus.List;
            auctionIndex = auctionCount = 0;
            auctionPrice = 0;
            auctionAccept = auctionError = false;
            auctionNote = null;
        }

        // Hub calls this once on entry. Retry and freeze are actions, never repaint work.
        void OpenAuction()
        {
            CloseAuction();
            if (AuctionBusy) return;
            AuctionExchange?.Retry();
            AuctionLoad();
            if (!string.IsNullOrEmpty(auctionStatus) || auctionBook?.IsOpen == true) return;
            bool ok = AuctionBook.Open(game.Service, AuctionExchange, out string reason);
            AuctionLoad();
            if (!ok) { auctionError = true; auctionNote = reason; }
        }

        void AuctionLoad()
        {
            CloseAuction();
            auctionOwner = game.P;
            auctionSource = AuctionExchange;
            auctionRevision = auctionSource?.Revision ?? 0;
            auctionStatus = auctionSource?.Status;
            if (!string.IsNullOrEmpty(auctionStatus)) return;
            auctionBook = new AuctionBook(game.Service, auctionSource);
            if (auctionBook.IsOpen) AuctionSelect(AuctionTab.Shelf, 0);
        }

        void AuctionSelect(AuctionTab tabId, int index)
        {
            auctionTab = tabId;
            auctionIndex = Math.Max(0, Math.Min(index, AuctionRows.Count - 1));
            auctionFocus = AuctionFocus.List;
            auctionAccept = false;
            var row = AuctionSelection;
            auctionPrice = row?.Unit ?? 0;
            auctionCount = tabId == AuctionTab.Mine ? row?.Count ?? 0 : 1;
            AuctionPreview();
        }

        void AuctionPreview()
        {
            auctionNote = null;
            auctionError = false;
            var row = AuctionSelection;
            auctionQuote = row == null || !string.IsNullOrEmpty(row.Reason) ? null :
                auctionTab == AuctionTab.Shelf ? auctionBook.Buy(row, auctionCount) :
                auctionTab == AuctionTab.Post ? auctionBook.Post(row, auctionCount, auctionPrice) :
                auctionBook.Cancel(row);
        }

        void AuctionAdjust(AuctionFocus field, int delta, bool preset = false)
        {
            var row = AuctionSelection;
            auctionFocus = field;
            if (field == AuctionFocus.Quantity)
                auctionCount = preset ? row.Limit : (int)Math.Max(1, Math.Min(row.Limit, (long)auctionCount + delta));
            else
                auctionPrice = preset ? row.Bid : Math.Max(row.MinPrice, Math.Min(row.MaxPrice, auctionPrice + delta));
            AuctionPreview();
        }

        bool AuctionBack()
        {
            if (auctionFocus == AuctionFocus.List) return false;
            auctionFocus = AuctionFocus.List;
            auctionAccept = false;
            return true;
        }

        void AuctionReview()
        {
            if (auctionQuote?.Allowed != true) return;
            auctionFocus = AuctionFocus.Review;
            auctionAccept = false;
            auctionNote = null;
        }

        // All totals on the review page and the commit refer to the same quote. Consume it once.
        void AuctionSubmit()
        {
            if (auctionFocus != AuctionFocus.Review || auctionQuote?.Allowed != true) return;
            if (AuctionBusy || AuctionStale) { CloseAuction(); return; }
            var quote = auctionQuote;
            var tabId = auctionTab;
            var index = auctionIndex;
            auctionQuote = null;
            auctionFocus = AuctionFocus.List;
            bool ok = AuctionBook.Confirm(game.Service, quote, out string message);
            AuctionLoad();
            if (AuctionReady) AuctionSelect(ok && tabId == AuctionTab.Post ? AuctionTab.Mine : tabId,
                ok && tabId == AuctionTab.Post ? 0 : index);
            auctionError = !ok;
            auctionNote = message;
            Fence();
        }

        void AuctionKeys()
        {
            if (AuctionBusy || AuctionStale) return;
            bool use = keys.IsPressed(InputActionId.Interact);
            if (!AuctionReady) { if (use) OpenAuction(); return; }
            int x = keys.IsPressed(InputActionId.MoveRight) ? 1 : keys.IsPressed(InputActionId.MoveLeft) ? -1 : 0;
            int y = keys.IsPressed(InputActionId.MoveDown) ? 1 : keys.IsPressed(InputActionId.MoveUp) ? -1 : 0;
            if (auctionFocus == AuctionFocus.Review)
            {
                if (x != 0) auctionAccept = x < 0;
                else if (use) { if (auctionAccept) AuctionSubmit(); else AuctionBack(); }
                return;
            }
            if (auctionFocus == AuctionFocus.List)
            {
                if (x != 0) AuctionSelect((AuctionTab)(((int)auctionTab + 3 + x) % 3), 0);
                else if (y != 0) AuctionSelect(auctionTab, auctionIndex + y);
                else if (use && auctionQuote != null)
                {
                    if (auctionTab == AuctionTab.Mine) AuctionReview();
                    else { auctionFocus = AuctionFocus.Quantity; auctionNote = null; }
                }
                return;
            }
            if (y != 0 && auctionTab == AuctionTab.Post)
                auctionFocus = auctionFocus == AuctionFocus.Quantity ? AuctionFocus.Price : AuctionFocus.Quantity;
            else if (x != 0) AuctionAdjust(auctionFocus, x);
            else if (use) AuctionReview();
        }

        static readonly Color AuctionDim = new Color32(183,193,216,255), AuctionWarn = new Color32(255,166,142,255),
            AuctionSlate = new Color32(43,51,73,255), AuctionLit = new Color32(42,78,79,255);

        void AuctionLabel(int x, int y, int w, int h, string text, Color tone, int size = 17, bool center = false)
        {
            auctionText.alignment = center ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft;
            auctionText.normal.textColor = tone;
            auctionText.fontSize = size;
            var content = new GUIContent(text);
            while (auctionText.fontSize > 14 && auctionText.CalcSize(content).x > w) auctionText.fontSize--;
            GUI.Label(new Rect(x,y,w,h),content,auctionText);
        }

        bool AuctionButton(int x, int y, int w, string text, bool on = false, bool enabled = true)
        {
            var rect = new Rect(x,y,w,36);
            var hover = enabled && rect.Contains(Event.current.mousePosition);
            ForgeFill(rect, !enabled ? Ink : hover ? new Color32(76,84,108,255) : on ? AuctionLit : AuctionSlate);
            if (on) ForgeFill(new Rect(x,y+34,w,2),Gold);
            AuctionLabel(x+2,y,w-4,36,text, !enabled ? AuctionDim : on ? Gold : Ivory,17,true);
            bool left = Event.current.button == 0 && Event.current.isMouse;
            return enabled && GUI.Button(rect,GUIContent.none,GUIStyle.none) && left;
        }

        void DrawAuction(Rect area)
        {
            ForgeFill(area,Ink);
            if (auctionText == null)
            {
                auctionText = Style(17,Ivory);
                auctionText.wordWrap = auctionText.richText = false;
                auctionText.clipping = TextClipping.Clip;
            }
            if (AuctionBusy)
            {
                CloseAuction();
                AuctionLabel(10,185,880,60,"请先完成结算并返回城镇。",AuctionWarn,21,true);
                return;
            }
            if (AuctionStale)
            {
                bool review = auctionFocus == AuctionFocus.Review;
                AuctionLoad();
                if (review) { auctionNote = "货架或背包已变化，已取消确认。请重新核对。"; auctionError = true; }
            }
            if (!AuctionReady)
            {
                AuctionLabel(20,86,860,50,"暮铃镇  /  拍卖行",Gold,25,true);
                AuctionLabel(20,153,860,40,auctionStatus ?? "本轮开市后，NPC 货位固定至下一次换货。",Ivory,19,true);
                AuctionLabel(20,198,860,40,auctionNote ?? "玩家寄售优先展示，每 3 场有效胜利换一轮 NPC 商品。",auctionError ? AuctionWarn : AuctionDim,17,true);
                if (AuctionButton(325,264,250,Key(InputActionId.Interact) + (auctionStatus == null ? "   开市" : "   重试同步"),true)) OpenAuction();
                return;
            }
            if (auctionFocus == AuctionFocus.Review) { AuctionReceipt(); return; }
            if (AuctionHeader() || AuctionList()) return;
            AuctionDetails();
            var tip = auctionFocus == AuctionFocus.List ? "上下选物  ·  左右切页签  ·  " + Key(InputActionId.Interact) + " 查看报价" :
                (auctionTab == AuctionTab.Post ? "上下切换数量与单价  ·  " : "") + "左右调整  ·  " + Key(InputActionId.Interact) + " 核对  ·  " + Key(InputActionId.Pause) + " 返回列表";
            AuctionLabel(10,408,880,38,auctionNote ?? tip,auctionError ? AuctionWarn : auctionNote != null ? Jade : AuctionDim,17,true);
        }

        bool AuctionHeader()
        {
            if (AuctionButton(8,6,106,"逛市场",auctionTab == AuctionTab.Shelf)) { AuctionSelect(AuctionTab.Shelf,0); return true; }
            if (AuctionButton(121,6,106,"我要寄售",auctionTab == AuctionTab.Post)) { AuctionSelect(AuctionTab.Post,0); return true; }
            if (AuctionButton(234,6,146,$"我的单 {auctionBook.Orders.Count}/{AuctionBook.OrderLimit}",auctionTab == AuctionTab.Mine))
            { AuctionSelect(AuctionTab.Mine,0); return true; }
            AuctionLabel(402,0,210,27,$"第 {auctionBook.Round} 轮   ·   再胜 {auctionBook.WinsLeft} 场换货",Gold,16);
            AuctionLabel(402,24,218,25,"每 3 胜轮换  ·  练习不计",AuctionDim,15);
            AuctionLabel(624,5,auctionSource == null ? 267 : 178,36,$"金币  {auctionBook.Gold}",Jade,19,true);
            if (auctionSource != null && AuctionButton(808,6,84,"同步")) { OpenAuction(); return true; }
            return false;
        }

        bool AuctionList()
        {
            var rows = AuctionRows;
            int first = auctionIndex / AuctionPageSize * AuctionPageSize;
            string heading = auctionTab == AuctionTab.Shelf ? "正在出售" : auctionTab == AuctionTab.Post ? "背包物品" : "寄售中";
            Panel(8,53,372,350);
            AuctionLabel(17,57,352,28,$"{heading}   /   {rows.Count} 项",Gold);
            if (rows.Count == 0)
            {
                string empty = auctionTab == AuctionTab.Shelf ? "暂无商品" : auctionTab == AuctionTab.Post ? "背包暂无寄售物品" : "当前没有寄售单";
                AuctionLabel(16,175,356,60,empty,AuctionDim,19,true);
                return false;
            }
            for (int i = first; i < rows.Count && i < first + AuctionPageSize; ++i)
            {
                var row = rows[i];
                int y = 88 + (i - first) * 54;
                var rect = new Rect(10,y,368,50);
                bool selected = i == auctionIndex;
                ForgeFill(rect,selected ? AuctionLit : rect.Contains(Event.current.mousePosition) ? new Color32(67,76,96,255) : AuctionSlate);
                if (selected) ForgeFill(new Rect(10,y,4,50),Gold);
                ForgeTile(row.ItemId,20,y+5,40);
                AuctionLabel(66,y,206,25,(selected ? "› " : "") + row.Name,selected ? Gold : Ivory,17);
                AuctionLabel(274,y,96,25,"× " + row.Count,Jade,16,true);
                bool locked = !string.IsNullOrEmpty(row.Reason);
                string caption = auctionTab == AuctionTab.Shelf ? (row.NpcSeller ? "NPC · " : "玩家 · ") + row.SellerName :
                    auctionTab == AuctionTab.Post ? "可寄售 " + row.Limit : "等待成交";
                AuctionLabel(66,y+23,155,25,locked ? "受限 · 查看原因" : caption,locked ? AuctionWarn : AuctionDim,15);
                AuctionLabel(224,y+23,148,25,(auctionTab == AuctionTab.Post ? "建议 " : "单价 ") + row.Unit,Gold,15,true);
                bool left = Event.current.button == 0 && Event.current.isMouse;
                if (GUI.Button(rect,GUIContent.none,GUIStyle.none) && left) { AuctionSelect(auctionTab,i); return true; }
            }
            int next = first + AuctionPageSize;
            if (AuctionButton(10,365,97,"上页",false,first > 0)) { AuctionSelect(auctionTab, first - AuctionPageSize); return true; }
            AuctionLabel(110,365,169,36,$"{first / AuctionPageSize + 1} / {(rows.Count - 1) / AuctionPageSize + 1}",Ivory,16,true);
            if (AuctionButton(281,365,97,"下页",false,next < rows.Count)) { AuctionSelect(auctionTab,next); return true; }
            return false;
        }

        void AuctionDetails()
        {
            Panel(390,53,502,350);
            var row = AuctionSelection;
            if (row == null)
            {
                AuctionLabel(400,176,482,55,"选择一项查看价格和限制。",AuctionDim,19,true);
                return;
            }
            AuctionLabel(405,57,470,30,row.Name,Gold,21);
            string seller = row.NpcSeller ? "NPC 卖家  ·  " + row.SellerName :
                row.SellerId.Length == 0 ? "本人寄售" : "玩家卖家  ·  " + row.SellerName;
            AuctionLabel(405,88,470,25,seller,AuctionDim,16);
            AuctionLabel(405,115,470,25,$"当前持有 {row.Owned}   ·   本次上限 {row.Limit}" +
                (auctionTab == AuctionTab.Post ? $"   ·   商会报价 {row.Bid} 金币/份" : ""), AuctionDim,15);
            if (!string.IsNullOrEmpty(row.Reason))
            {
                AuctionLabel(405,155,470,48,"暂不可操作：" + row.Reason,AuctionWarn,17);
            }
            else
            {
                AuctionLabel(405,151,140,28,"数量",Ivory,17);
                bool adjust = auctionTab != AuctionTab.Mine;
                if (adjust && AuctionButton(545,148,38,"−",false,auctionCount > 1)) AuctionAdjust(AuctionFocus.Quantity,-1);
                AuctionLabel(587,148,63,36,auctionCount.ToString(),Jade,19,true);
                if (adjust && AuctionButton(654,148,38,"+",false,auctionCount < row.Limit)) AuctionAdjust(AuctionFocus.Quantity,1);
                if (adjust && AuctionButton(717,148,83,"最大",false,auctionCount != row.Limit)) AuctionAdjust(AuctionFocus.Quantity,0,true);
                if (!adjust) AuctionLabel(672,148,198,36,"整单撤回",Ivory);
                if (auctionTab == AuctionTab.Post)
                {
                    AuctionLabel(405,199,140,28,"挂牌单价",Ivory,17);
                    if (AuctionButton(545,196,38,"−")) AuctionAdjust(AuctionFocus.Price,-1);
                    AuctionLabel(587,196,126,36,auctionPrice.ToString(),Jade,18,true);
                    if (AuctionButton(717,196,38,"+")) AuctionAdjust(AuctionFocus.Price,1);
                    if (AuctionButton(761,196,110,"商会价")) AuctionAdjust(AuctionFocus.Price,0,true);
                    AuctionLabel(405,230,470,24,$"允许范围  {row.MinPrice} – {row.MaxPrice}   ·   步长 1",AuctionDim,14);
                }
                else
                {
                    AuctionLabel(405,199,470,25,auctionTab == AuctionTab.Shelf ?
                        $"单价  {row.Unit} 金币" : "撤单可随时取回，未成交不扣费",Ivory,16);
                }
                if (auctionQuote?.Allowed != true)
                {
                    AuctionLabel(405,261,470,48,auctionQuote?.Reason ?? "报价已失效，请重新选择。",AuctionWarn);
                    return;
                }
                long net = auctionQuote.Net;
                AuctionLabel(405,261,470,25,adjust ? $"数量 × 单价   =   {auctionQuote.Gross} 金币" :
                    $"返还物品 ×{auctionCount}   ·   持有 {row.Owned} → {auctionQuote.OwnedAfter}",Gold,17);
                AuctionLabel(405,288,470,25,auctionTab == AuctionTab.Post ?
                    $"成交后邮件到账  ·  手续费 0  ·  净额 {net}" : auctionTab == AuctionTab.Shelf ?
                    $"支付后余额  {auctionQuote.GoldAfter}" : "取回后不改变金币",Jade,16);
                if (auctionTab == AuctionTab.Post && auctionSource == null)
                    AuctionLabel(405,316,470,24,auctionQuote.WillSell ? "下轮由商会收购" : "高于商会价，本轮不会成交。",auctionQuote.WillSell ? Jade : AuctionWarn,15);
                string action = auctionTab == AuctionTab.Shelf ? "核对购买" : auctionTab == AuctionTab.Post ? "核对寄售" : "核对撤单";
                if (AuctionButton(653,343,221,action,auctionFocus != AuctionFocus.List)) AuctionReview();
            }
        }

        void AuctionReceipt()
        {
            Panel(8,53,372,350);
            AuctionLabel(22,85,340,44,"核对后再确认",Gold,23);
            AuctionLabel(22,135,340,42,$"当前金币  {auctionBook.Gold}",Jade,18);
            AuctionLabel(22,183,340,42,$"{Key(InputActionId.MoveLeft)} 确认    {Key(InputActionId.MoveRight)} 取消",Ivory);
            AuctionLabel(22,232,340,42,$"{Key(InputActionId.Interact)} 执行选择",Ivory);
            Panel(390,53,502,350);
            var row = AuctionSelection;
            var quote = auctionQuote;
            AuctionLabel(405,62,470,35,"最后确认",Gold,23);
            AuctionLabel(405,103,470,30,row == null ? "货单已变化" : row.Name,Ivory,19);
            if (quote == null || !quote.Allowed)
            {
                AuctionLabel(405,153,470,52,quote?.Reason ?? "报价已过期，请返回列表重试。",AuctionWarn,18);
                if (AuctionButton(520,337,170,"返回报价",true)) AuctionBack();
                return;
            }
            string verb = auctionTab == AuctionTab.Shelf ? "买入" : auctionTab == AuctionTab.Post ? "挂出" : "撤回";
            AuctionLabel(405,145,470,25,$"动作  ·  {verb}     数量  {quote.Count}",Ivory,17);
            AuctionLabel(405,177,470,25,$"单价  {quote.Unit}     总额  {quote.Gross} 金币",Gold,17);
            AuctionLabel(405,209,470,25,$"手续费  {quote.Fee}     净额  {quote.Net}",Ivory,17);
            AuctionLabel(405,241,470,25,$"确认后金币  {quote.GoldAfter}     持有数量  {quote.OwnedAfter}",Jade,16);
            string warning = auctionTab == AuctionTab.Post ?
                (quote.WillSell ? "成交后会把全额寄到邮箱。" : "挂单不会立即变现，价格合适时才会成交。") :
                auctionTab == AuctionTab.Shelf ? (row.NpcSeller ? "向 NPC 购买，金币扣除后物品直接入包。" : "向玩家购买，货款将寄到卖家邮箱。") : "撤单会退回物品，不改变金币。";
            AuctionLabel(405,277,470,40,warning,AuctionDim,15);
            if (AuctionButton(405,337,160,"确认",auctionAccept)) { auctionAccept = true; AuctionSubmit(); }
            if (AuctionButton(575,337,160,"取消",!auctionAccept)) { auctionAccept = false; AuctionBack(); }
        }

    }
}
