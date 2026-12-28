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
        GUIStyle auctionText;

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

        int AuctionFit(GUIContent content, int width, int size)
        {
            auctionText.fontSize = size;
            int measured = Mathf.CeilToInt(auctionText.CalcSize(content).x);
            while (auctionText.fontSize > 14 && measured > width)
            {
                auctionText.fontSize--;
                measured = Mathf.CeilToInt(auctionText.CalcSize(content).x);
            }
            return Math.Min(measured,width);
        }

        void AuctionLabel(int x, int y, int w, int h, string text, Color tone, int size = 17, bool center = false, bool right = false)
        {
            auctionText.alignment = center ? TextAnchor.MiddleCenter : right ? TextAnchor.MiddleRight : TextAnchor.MiddleLeft;
            auctionText.normal.textColor = tone;
            var content = new GUIContent(text);
            AuctionFit(content,w,size);
            GUI.Label(new Rect(x,y,w,h),content,auctionText);
        }

        bool AuctionButton(int x, int y, int w, string text, bool on = false, bool enabled = true, int height = 36)
        {
            bool left = Event.current.button == 0 && Event.current.isMouse;
            return TownAction(new Rect(x,y,w,height),text,on,enabled) && left;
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
                bool review = AuctionDialogOpen;
                AuctionLoad();
                if (review) { auctionNote = "货单已变化，请重新选择。"; auctionError = true; Fence(); return; }
            }
            if (!AuctionReady)
            {
                AuctionLabel(20,86,860,50,"暮铃镇  /  拍卖行",Gold,25,true);
                AuctionLabel(20,153,860,40,auctionStatus ?? "本轮开市后，NPC 货位固定至下一次换货。",Ivory,19,true);
                AuctionLabel(20,198,860,40,auctionNote ?? "玩家寄售优先展示，每 3 场有效胜利换一轮 NPC 商品。",auctionError ? AuctionWarn : AuctionDim,17,true);
                if (AuctionButton(325,264,250,Key(InputActionId.Interact) + (auctionStatus == null ? "   开市" : "   重试同步"),true)) OpenAuction();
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
                else if (AuctionSelection != null)
                    AuctionLabel(10,408,880,38,Key(InputActionId.Interact) + "  " + AuctionVerb, AuctionDim,16,true);
            }
            finally { GUI.enabled = enabled; }
            if (AuctionDialogOpen) AuctionDialog();
        }

        string AuctionVerb => auctionTab == AuctionTab.Shelf ? "购买" : auctionTab == AuctionTab.Post ? "寄售" : "撤回";

        bool AuctionHeader()
        {
            if (AuctionButton(8,6,106,"逛市场",auctionTab == AuctionTab.Shelf)) { AuctionSelect(AuctionTab.Shelf,0); return true; }
            if (AuctionButton(121,6,106,"我要寄售",auctionTab == AuctionTab.Post)) { AuctionSelect(AuctionTab.Post,0); return true; }
            if (AuctionButton(234,6,146,$"我的单 {auctionBook.Orders.Count}/{AuctionBook.OrderLimit}",auctionTab == AuctionTab.Mine))
            { AuctionSelect(AuctionTab.Mine,0); return true; }
            AuctionLabel(400,5,212,36,$"第 {auctionBook.Round} 轮   ·   再胜 {auctionBook.WinsLeft} 场换货",AuctionDim,16);
            string balance = GoldText.Format(auctionBook.Gold);
            if (auctionSource != null && balance.Length > 16) balance = GoldText.Short(auctionBook.Gold);
            var amount = new GUIContent(balance);
            int end = auctionSource == null ? 882 : 800;
            int width = AuctionFit(amount,end-650,20);
            int coinX = end-width+auctionText.padding.left-8-24;
            GUI.DrawTexture(new Rect(coinX,12,24,24),TownGlyphs.Get("coin"));
            auctionText.alignment = TextAnchor.MiddleLeft;
            auctionText.normal.textColor = Gold;
            GUI.Label(new Rect(end-width,4,width,38),amount,auctionText);
            if (auctionSource != null && AuctionButton(808,6,84,"同步")) { OpenAuction(); return true; }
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
            if (AuctionButton(269,362,108,"上一页",false,first > 0)) { AuctionSelect(auctionTab, first - AuctionPageSize); return true; }
            AuctionLabel(378,362,144,36,$"{first / AuctionPageSize + 1} / {(rows.Count - 1) / AuctionPageSize + 1}",Ivory,17,true);
            if (AuctionButton(523,362,108,"下一页",false,next < rows.Count)) { AuctionSelect(auctionTab,next); return true; }
            return false;
        }

        void AuctionStepper(AuctionFocus field, int y)
        {
            var row = AuctionSelection;
            bool price = field == AuctionFocus.Price, active = auctionFocus == field;
            long value = price ? auctionPrice : auctionCount;
            long min = price ? row.MinPrice : 1, max = price ? row.MaxPrice : row.Limit;
            AuctionLabel(224,y,64,42,price ? "单价" : "数量",active ? Gold : Ivory,18);
            if (AuctionButton(292,y,54,"−",false,value > min,42)) AuctionAdjust(field,-1);
            ForgeFill(new Rect(350,y+3,128,36),AuctionWell);
            if (active) ForgeFill(new Rect(350,y+37,128,2),Gold);
            AuctionLabel(351,y,126,42,price ? GoldText.Format(value) : value.ToString(),Jade,19,true);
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
                AuctionLabel(224,line+3,110,36,post ? "成交收入" : "支付总额",Ivory,18);
                AuctionLabel(336,line+3,338,36,GoldText.Format(quote.Net)+" 金币",Gold,21,right:true);
                if (post)
                {
                    bool aboveBid = auctionSource == null && !quote.WillSell;
                    string status = aboveBid ? "高于商会收购价，本轮不会成交" :
                        auctionSource == null ? "下轮商会收购，货款寄至邮箱" : "成交后货款寄至邮箱";
                    AuctionLabel(224,291,452,27,status,aboveBid ? AuctionWarn : AuctionDim,16,true);
                }
                else
                {
                    AuctionLabel(224,258,112,32,"购买后余额",AuctionDim,16);
                    AuctionLabel(338,258,336,32,GoldText.Format(quote.GoldAfter)+" 金币",Jade,18,right:true);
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
            if (AuctionButton(474,328,200,Key(InputActionId.Interact)+"  确认"+AuctionVerb,true,allowed,44)) AuctionSubmit();
        }
    }
}
