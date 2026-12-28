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
        bool auctionError;
        string auctionNote;

        IReadOnlyList<AuctionRow> AuctionRows => auctionTab == AuctionTab.Shelf ? auctionBook.Shelf :
            auctionTab == AuctionTab.Post ? auctionBook.Materials : auctionBook.Orders;
        AuctionRow AuctionSelection => AuctionRows.Count == 0 ? null : AuctionRows[auctionIndex];
        bool AuctionBusy => game.InRoom || game.Pending;
        bool AuctionStale => auctionOwner != game.P || auctionSource != AuctionExchange ||
            auctionRevision != (AuctionExchange?.Revision ?? 0) || auctionStatus != AuctionExchange?.Status;
        bool AuctionReady => string.IsNullOrEmpty(auctionStatus) && auctionBook?.IsOpen == true;
        bool AuctionDialogOpen => auctionFocus != AuctionFocus.List;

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
            auctionError = false;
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
            auctionError = false;
            auctionNote = null;
            auctionQuote = null;
        }

        // Browsing only changes the highlighted row. Build the draft on explicit activation.
        void AuctionOpenRow()
        {
            var row = AuctionSelection;
            if (row == null || AuctionBusy || AuctionStale || AuctionDialogOpen) return;
            if (!string.IsNullOrEmpty(row.Reason) || row.Limit <= 0)
            {
                auctionNote = string.IsNullOrEmpty(row.Reason) ? "暂无可用数量" : row.Reason;
                auctionError = true;
                game.Sound("UiError");
                return;
            }
            auctionPrice = row.Unit;
            auctionCount = auctionTab == AuctionTab.Mine ? row.Count : 1;
            auctionFocus = auctionTab == AuctionTab.Mine ? AuctionFocus.Review : AuctionFocus.Quantity;
            AuctionPreview();
            Fence();
            game.Sound("UiConfirm");
        }

        void AuctionPreview()
        {
            auctionNote = null;
            auctionError = false;
            var row = AuctionSelection;
            auctionQuote = auctionTab == AuctionTab.Shelf ? auctionBook.Buy(row, auctionCount) :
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
            if (!AuctionDialogOpen) return false;
            AuctionSelect(auctionTab, auctionIndex);
            return true;
        }

        // The amounts shown in the dialog and the commit refer to the same quote. Consume it once.
        void AuctionSubmit()
        {
            if (!AuctionDialogOpen || auctionQuote?.Allowed != true) return;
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
            game.Sound(ok ? "UiConfirm" : "UiError");
        }

        void AuctionKeys()
        {
            if (AuctionBusy || AuctionStale) return;
            bool use = keys.IsPressed(InputActionId.Interact);
            if (!AuctionReady) { if (use) OpenAuction(); return; }
            int x = keys.IsPressed(InputActionId.MoveRight) ? 1 : keys.IsPressed(InputActionId.MoveLeft) ? -1 : 0;
            int y = keys.IsPressed(InputActionId.MoveDown) ? 1 : keys.IsPressed(InputActionId.MoveUp) ? -1 : 0;
            if (!AuctionDialogOpen)
            {
                if (x != 0) AuctionSelect((AuctionTab)(((int)auctionTab + 3 + x) % 3), 0);
                else if (y != 0) AuctionSelect(auctionTab, auctionIndex + y);
                else if (use) AuctionOpenRow();
                return;
            }
            if (y != 0 && auctionTab == AuctionTab.Post)
                auctionFocus = auctionFocus == AuctionFocus.Quantity ? AuctionFocus.Price : AuctionFocus.Quantity;
            else if (x != 0 && auctionTab != AuctionTab.Mine) AuctionAdjust(auctionFocus, x);
            else if (use) AuctionSubmit();
        }

        static readonly Color AuctionDim = new Color32(183,193,216,255), AuctionWarn = new Color32(255,166,142,255),
            AuctionSlate = new Color32(43,51,73,255), AuctionLit = new Color32(42,78,79,255),
            AuctionWell = new Color32(19,25,41,239), AuctionRule = new Color32(174,148,98,140);

        void AuctionLabel(int x, int y, int w, int h, string text, Color tone, int size = 17, bool center = false, bool right = false) =>
            ShopLabel(x,y,w,h,text,tone,size,center,right);

        bool AuctionButton(int x, int y, int w, string text, bool on = false, bool enabled = true, int height = 36)
        {
            bool left = Event.current.button == 0 && Event.current.isMouse;
            return TownAction(new Rect(x,y,w,height),text,on,enabled) && left;
        }

        void DrawAuction(Rect area)
        {
            ForgeFill(area,Ink);
            if (AuctionBusy)
            {
                CloseAuction();
                AuctionLabel(10,185,880,60,"请先完成结算并返回城镇。",AuctionWarn,21,true);
                return;
            }
            if (AuctionStale)
            {
                bool review = AuctionDialogOpen;
                AuctionLoad();
                if (review) { auctionNote = "货单已变化，请重新选择。"; auctionError = true; Fence(); return; }
            }
            if (!AuctionReady)
            {
                AuctionLabel(20,86,860,50,"暮铃镇  /  拍卖行",Gold,25,true);
                AuctionLabel(20,153,860,40,auctionStatus ?? "本轮开市后，NPC 货位固定至下一次换货。",Ivory,19,true);
                AuctionLabel(20,198,860,40,auctionNote ?? "玩家寄售优先展示，每 3 场有效胜利换一轮 NPC 商品。",auctionError ? AuctionWarn : AuctionDim,17,true);
                if (AuctionButton(325,264,250,auctionStatus == null ? "开市" : "重试同步",true)) OpenAuction();
                return;
            }
            // Preserve control IDs between pointer and repaint passes, but fence the list.
            bool enabled = GUI.enabled;
            if (AuctionDialogOpen) GUI.enabled = false;
            try
            {
                if (AuctionHeader() || AuctionList()) return;
                var message = auctionNote ?? AuctionSelection?.Reason;
                if (!string.IsNullOrEmpty(message))
                    AuctionLabel(10,408,880,38,message,auctionError || auctionNote == null ? AuctionWarn : Jade,17,true);
            }
            finally { GUI.enabled = enabled; }
            if (AuctionDialogOpen) AuctionDialog();
        }

        string AuctionVerb => auctionTab == AuctionTab.Shelf ? "购买" : auctionTab == AuctionTab.Post ? "寄售" : "撤回";

        bool AuctionHeader()
        {
            // Anchor the wallet on the right. Tabs and restock text share the unoccupied strip.
            string shelf = "逛市场", post = "我要寄售", mine = $"我的单 {auctionBook.Orders.Count}/{AuctionBook.OrderLimit}";
            string cycle = $"第 {auctionBook.Round} 轮   ·   再胜 {auctionBook.WinsLeft} 场换货", sync = "同步";
            int syncWidth = Mathf.Clamp(MarketWidth(sync)+20,84,124);
            int end = auctionSource == null ? 882 : 884-syncWidth;
            string balance = GoldText.Format(auctionBook.Gold);
            if (MarketWidth(balance,14)+8 > end-650) balance = GoldText.Short(auctionBook.Gold);
            int width = Math.Min(MarketWidth(balance,20)+8,end-650);
            int coinX = end-width-28;
            int reserved = Mathf.Clamp(MarketWidth(cycle,16)+8,180,Math.Min(280,coinX-410));
            MarketTabWidths(coinX-50-reserved,shelf,post,mine);
            int second = 15 + marketWidths[0], third = second + marketWidths[1] + 7;
            if (AuctionButton(8,6,marketWidths[0],shelf,auctionTab == AuctionTab.Shelf)) { AuctionSelect(AuctionTab.Shelf,0); return true; }
            if (AuctionButton(second,6,marketWidths[1],post,auctionTab == AuctionTab.Post)) { AuctionSelect(AuctionTab.Post,0); return true; }
            if (AuctionButton(third,6,marketWidths[2],mine,auctionTab == AuctionTab.Mine)) { AuctionSelect(AuctionTab.Mine,0); return true; }
            int cycleX = third + marketWidths[2] + 20;
            AuctionLabel(cycleX,5,coinX-8-cycleX,36,cycle,AuctionDim,16);
            GUI.DrawTexture(new Rect(coinX,12,24,24),TownGlyphs.Get("coin"));
            AuctionLabel(end-width,4,width,38,balance,Gold,20,right:true);
            if (auctionSource != null && AuctionButton(892-syncWidth,6,syncWidth,sync)) { OpenAuction(); return true; }
            return false;
        }

        bool AuctionList()
        {
            var rows = AuctionRows;
            bool shelf = auctionTab == AuctionTab.Shelf, post = auctionTab == AuctionTab.Post;
            int first = auctionIndex / AuctionPageSize * AuctionPageSize;
            Panel(8,50,884,354);
            AuctionLabel(31,56,248,30,post ? "背包物品" : "物品名称",AuctionDim,16);
            AuctionLabel(280,56,165,30,shelf ? "卖家" : post ? "持有" : "状态",AuctionDim,16,true);
            AuctionLabel(450,56,92,30,post ? "可寄售" : "数量",AuctionDim,16,true);
            AuctionLabel(546,56,146,30,post ? "商会单价" : "单价",AuctionDim,16,right:true);
            AuctionLabel(700,56,158,30,post ? "预计收入" : "整组价格",AuctionDim,16,right:true);
            ForgeFill(new Rect(24,86,852,1),AuctionRule);
            if (rows.Count == 0)
            {
                string empty = shelf ? "暂无商品" : post ? "背包暂无寄售物品" : "当前没有寄售单";
                AuctionLabel(20,176,860,60,empty,AuctionDim,19,true);
                return false;
            }
            for (int i = first; i < rows.Count && i < first + AuctionPageSize; ++i)
            {
                var row = rows[i];
                int y = 90 + (i - first) * 54;
                var rect = new Rect(20,y,860,52);
                bool selected = i == auctionIndex, locked = !string.IsNullOrEmpty(row.Reason);
                bool hover = !AuctionDialogOpen && rect.Contains(Event.current.mousePosition);
                ForgeFill(rect,selected ? AuctionLit : hover ? new Color32(62,74,96,255) : i % 2 == 0 ? AuctionSlate : AuctionWell);
                if (selected) ForgeFill(new Rect(20,y,4,52),Gold);
                ForgeFill(new Rect(32,y+4,44,44),AuctionWell);
                ForgeTile(row.ItemId,34,y+6,40);
                AuctionLabel(86,y,190,52,row.Name,locked ? AuctionDim : selected ? Gold : Ivory,18);
                if (shelf)
                    AuctionLabel(280,y,165,52,(row.NpcSeller ? "商人  " : "玩家  ")+row.SellerName,row.NpcSeller ? AuctionDim : Jade,16,true);
                else
                    AuctionLabel(280,y,165,52,post ? row.Owned.ToString() : "寄售中",AuctionDim,17,true);
                int quantity = post ? row.Limit : row.Count;
                string remaining = shelf && quantity == 0 ? "售罄" : quantity.ToString();
                AuctionLabel(450,y,92,52,remaining,locked ? AuctionWarn : Jade,18,true);
                AuctionLabel(546,y,146,52,GoldText.Format(row.Unit),locked ? AuctionDim : Ivory,18,right:true);
                string total = quantity > 0 && row.Unit <= long.MaxValue / quantity ? GoldText.Format(row.Unit * quantity) : "—";
                AuctionLabel(700,y,158,52,total,locked ? AuctionDim : Gold,19,right:true);
                bool left = Event.current.button == 0 && Event.current.isMouse;
                if (GUI.Button(rect,GUIContent.none,GUIStyle.none) && left)
                {
                    AuctionSelect(auctionTab,i);
                    AuctionOpenRow();
                    return true;
                }
            }
            int next = first + AuctionPageSize;
            AuctionLabel(33,362,197,36,$"共 {rows.Count} 项",AuctionDim,16);
            string prevPage = "上一页", nextPage = "下一页";
            int grow = Mathf.Clamp(Math.Max(MarketWidth(prevPage),MarketWidth(nextPage)) + 20 - 108,0,66);
            int inset = grow / 2;
            if (AuctionButton(269-grow+inset,362,108+grow,prevPage,false,first > 0)) { AuctionSelect(auctionTab, first - AuctionPageSize); return true; }
            AuctionLabel(378+inset,362 - TownFrames.ButtonTextLift(17),144-inset*2,36,$"{first / AuctionPageSize + 1} / {(rows.Count - 1) / AuctionPageSize + 1}",Ivory,17,true);
            if (AuctionButton(523-inset,362,108+grow,nextPage,false,next < rows.Count)) { AuctionSelect(auctionTab,next); return true; }
            return false;
        }

        void AuctionStepper(AuctionFocus field, int y)
        {
            var row = AuctionSelection;
            bool price = field == AuctionFocus.Price, active = auctionFocus == field;
            long value = price ? auctionPrice : auctionCount;
            long min = price ? row.MinPrice : 1, max = price ? row.MaxPrice : row.Limit;
            string title = price ? "单价" : "数量", amount = price ? GoldText.Format(value) : value.ToString();
            int shift = MarketStepShift(title,amount,64);
            AuctionLabel(224,y - TownFrames.ButtonTextLift(18),64+shift,42,title,active ? Gold : Ivory,18);
            if (AuctionButton(292+shift,y,54,"−",false,value > min,42)) AuctionAdjust(field,-1);
            ForgeFill(new Rect(350+shift,y+3,128-shift,36),AuctionWell);
            if (active) ForgeFill(new Rect(350+shift,y+37,128-shift,2),Gold);
            AuctionLabel(351+shift,y - TownFrames.ButtonTextLift(19),126-shift,42,amount,Jade,19,true);
            if (AuctionButton(482,y,54,"+",false,value < max,42)) AuctionAdjust(field,1);
            if (AuctionButton(548,y,126,price ? "商会价" : "最大",false,value != (price ? row.Bid : max),42))
                AuctionAdjust(field,0,true);
        }

        void AuctionDialog()
        {
            var row = AuctionSelection;
            bool post = auctionTab == AuctionTab.Post, cancel = auctionTab == AuctionTab.Mine;
            ShopShade();
            Panel(192,45,516,350);
            ForgeFill(new Rect(221,68,64,64),AuctionWell);
            ForgeTile(row.ItemId,229,76,48);
            AuctionLabel(299,62,244,38,AuctionVerb+"  ·  "+row.Name,Gold,23);
            AuctionLabel(548,62,134,38,(cancel ? "寄售 " : post ? "可寄售 " : "可购买 ")+row.Limit,Jade,16,right:true);
            string info = post ? $"单价范围 {GoldText.Format(row.MinPrice)} ~ {GoldText.Format(row.MaxPrice)}   ·   每次 {GoldText.Format(1)}" :
                cancel ? $"挂牌单价  {GoldText.Format(row.Unit)} 金币" : $"{row.SellerName}    ·    单价  {GoldText.Format(row.Unit)} 金币";
            AuctionLabel(299,100,385,34,info,Ivory,16);
            ForgeFill(new Rect(220,143,460,1),AuctionRule);
            if (!cancel)
            {
                AuctionStepper(AuctionFocus.Quantity,158);
                if (post) AuctionStepper(AuctionFocus.Price,205);
            }
            else AuctionLabel(224,162,452,40,"整单撤回，物品直接返还背包。",Ivory,17,true);
            var quote = auctionQuote;
            bool allowed = quote?.Allowed == true;
            if (!allowed)
                AuctionLabel(223,252,454,54,quote?.Reason ?? "货单已变化，请重新选择。",AuctionWarn,16,true);
            else if (cancel)
            {
                AuctionLabel(224,211,452,38,$"取回  {quote.Count}  份",Gold,21,true);
                AuctionLabel(224,258,452,36,$"持有  {row.Owned}  →  {quote.OwnedAfter}",Jade,18,true);
            }
            else
            {
                int line = post ? 252 : 218;
                ForgeFill(new Rect(224,line,452,1),AuctionRule);
                string sum = GoldText.Format(quote.Net)+" 金币", caption = post ? "成交收入" : "支付总额";
                int extra = Mathf.Clamp(MarketWidth(caption,18)+8-110,0,Mathf.Clamp(330-MarketWidth(sum,21),0,120));
                AuctionLabel(224,line+3,110+extra,36,caption,Ivory,18);
                AuctionLabel(336+extra,line+3,338-extra,36,sum,Gold,21,right:true);
                if (post)
                {
                    bool aboveBid = auctionSource == null && !quote.WillSell;
                    string status = aboveBid ? "高于商会收购价，本轮不会成交" :
                        auctionSource == null ? "下轮商会收购，货款寄至邮箱" : "成交后货款寄至邮箱";
                    AuctionLabel(224,291,452,27,status,aboveBid ? AuctionWarn : AuctionDim,16,true);
                }
                else
                {
                    string after = GoldText.Format(quote.GoldAfter)+" 金币", wallet = "购买后余额";
                    int delta = Mathf.Clamp(MarketWidth(wallet,16)+8-112,0,Mathf.Clamp(328-MarketWidth(after,18),0,120));
                    AuctionLabel(224,258,112+delta,32,wallet,AuctionDim,16);
                    AuctionLabel(338+delta,258,336-delta,32,after,Jade,18,right:true);
                }
            }
            string back = keys.Profile.GetKey(InputActionId.Pause) == InputKey.None ? "Esc" : Key(InputActionId.Pause);
            if (AuctionButton(226,328,200,back+"  取消",false,true,44))
            {
                AuctionBack();
                Fence();
                game.Sound("UiCancel");
                return;
            }
            if (AuctionButton(474,328,200,"确认"+AuctionVerb,true,allowed,44)) AuctionSubmit();
        }
    }
}
