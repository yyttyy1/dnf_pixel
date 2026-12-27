using System;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        const AtlasPage ExchangePage = (AtlasPage)187;
        HubTab exchangeTab;
        ExchangeRoom exchangeRoom;
        ExchangePanel exchangePanel;
        string exchangeName, exchangeAddresses, exchangeAddress = "", exchangePort = LanPeer.DefaultPort.ToString();
        GUIStyle exchangeInput;
        static readonly ExchangeOp[] ExchangeTabs = { ExchangeOp.Buy, ExchangeOp.Post, ExchangeOp.Cancel, ExchangeOp.Claim };
        static readonly string[] ExchangeNames = { "逛市场", "我要寄售", "我的单", "成交邮件" };

        void OpenExchange()
        {
            exchangeName = RosterName;
            exchangeRoom = new ExchangeRoom(config, DataFolder, RosterId);
            exchangePanel = new ExchangePanel(exchangeRoom);
        }

        void CloseExchange()
        {
            if (exchangeRoom == null) return;
            exchangeRoom.Dispose();
            exchangeRoom = null;
            exchangePanel = null;
            LobbyBackground(false);
        }

        void ExchangeConnect(bool host)
        {
            if (game.Pending || game.InRoom || !game.Walking || world.Party != null || world.AtQuay || world.TravelOpen) return;
            exchangeRoom.Connect(host, exchangeName, "暮铃寄售", exchangeAddress, exchangePort);
            if (host && exchangeRoom.Active) exchangeAddresses = string.Join("    ", LanPeer.LocalAddresses());
            LobbyBackground(exchangeRoom.Active);
            clearAtlasFocus = true;
            Fence();
        }

        void ExchangeBack()
        {
            if (exchangePanel.Reviewing) exchangePanel.Back();
            else if (exchangeRoom.Active) { exchangeRoom.Leave(); LobbyBackground(false); }
            else SetAtlas(AtlasPage.HubTrade);
            Fence();
        }

        void ExchangeTick(bool allow)
        {
            var page = exchangePanel;
            var room = exchangeRoom;
            bool wasReady = room.Ready;
            room.Tick(Time.unscaledDeltaTime);
            LobbyBackground(room.Active);
            bool reviewed = page.Reviewing;
            page.Update();
            if (!focused) page.Back();
            if (wasReady != room.Ready || reviewed && !page.Reviewing) { Fence(); return; }
            if (!allow || UnityEngine.Input.compositionString.Length != 0) return;
            if (UnityKeyboardAdapter.IsDown(InputKey.Escape)) { ExchangeBack(); return; }
            if (!room.Active)
            {
                if (UnityKeyboardAdapter.IsDown(InputKey.Enter))
                    ExchangeConnect(!UnityKeyboardAdapter.IsHeld(InputKey.LeftShift) && !UnityKeyboardAdapter.IsHeld(InputKey.RightShift));
                return;
            }
            if (!room.Ready || room.Waiting) return;
            keys.Poll();
            try
            {
                if (keys.IsPressed(Pause)) { ExchangeBack(); return; }
                if (keys.IsPressed(Interact))
                {
                    if (page.Reviewing) page.Confirm(); else page.Review();
                    Fence();
                    return;
                }
                if (page.Reviewing) return;
                int dx = keys.IsPressed(MoveLeft) ? -1 : keys.IsPressed(MoveRight) ? 1 : 0;
                int dy = keys.IsPressed(MoveUp) ? -1 : keys.IsPressed(MoveDown) ? 1 : 0;
                if (keys.IsPressed(BasicAttack)) page.Select(ExchangeTabs[(Array.IndexOf(ExchangeTabs, page.Tab)+1)%4], 0);
                else if (dy != 0) page.Select(page.Tab, page.Index + dy);
                else if (dx != 0) page.Step(dx, UnityKeyboardAdapter.IsHeld(InputKey.LeftShift) || UnityKeyboardAdapter.IsHeld(InputKey.RightShift));
            }
            finally { keys.ClearUnconsumed(); }
        }

        void DrawExchange(Rect area)
        {
            ForgeFill(area, Ink);
            var room = exchangeRoom;
            if (room == null) return;
            TradeText(12, 3, 202, 41, "双人寄售", Gold, 23);
            if (TradeButton(760, 5, 128, 36, room.Active ? "断开连接" : "返回报价"))
            {
                exchangePanel.Back();
                ExchangeBack();
                return;
            }
            if (!room.Active) { ExchangeSetup(); return; }
            if (!room.Ready)
            {
                TradeText(14, 133, 872, 58, room.Message, Ivory, 20, true);
                TradeText(14, 200, 872, 48, room.Host ? "房主端口  " + exchangePort + "    ·    告诉队友本机局域网地址" :
                    "正在核对上次的寄售记录", Jade, 18, true);
                if (room.Host) TradeText(14, 257, 872, 50, exchangeAddresses, Ivory, 17, true);
                return;
            }
            TradeText(196, 3, 340, 41, (room.Host ? "房主" : "队友") + "    ·    搭档  " + room.PeerName, Ivory);
            TradeText(518, 3, 235, 41, $"双人金币  {room.View.Gold}", Jade, 18, true);
            if (room.Waiting) { TradeText(18, 170, 864, 60, "正在向房主核对，断线后可重新连接。", Ivory, 19, true); return; }
            var page = exchangePanel;
            if (page.Reviewing) { ExchangeConfirm(page); return; }
            for (int i = 0; i < ExchangeTabs.Length; ++i)
            {
                string title = ExchangeNames[i] + (i == 3 ? " · " + room.View.Unclaimed : "");
                if (TradeButton(10 + i*154, 51, 147, 37, title, true, ExchangeTabs[i] == page.Tab))
                { page.Select(ExchangeTabs[i], 0); return; }
            }
            if (TradeButton(754, 51, 134, 37, "同步货架")) { room.Sync(); page.Update(); return; }
            Panel(9, 97, 395, 296);
            Panel(415, 97, 475, 296);
            int start = page.Index / 5 * 5;
            for (int i = start; i < Math.Min(start+5, page.Rows.Length); ++i)
            {
                int y = 104 + (i-start)*48;
                var row = page.Rows[i];
                if (TradeButton(17, y, 379, 44, "", true, page.Index == i)) { page.Select(page.Tab, i); return; }
                ForgeTile(row.Item, 25, y+5, 33);
                TradeText(66, y, 221, 44, row.Name + " ×" + row.Count, page.Index == i ? Gold : Ivory);
                string who = row.Npc ? "NPC" : row.Op == ExchangeOp.Buy ? "玩家" : row.Op == ExchangeOp.Claim ? "待领" : "本人";
                TradeText(285, y, 105, 44, who + " · " + row.Unit, Jade, 16, true);
            }
            if (page.Current == null) TradeText(18, 170, 377, 70, page.Tab == ExchangeOp.Claim ? "没有待领取的货款" : "暂无寄售单", Ivory, 18, true);
            if (TradeButton(18, 348, 94, 35, "上页", start > 0)) { page.Select(page.Tab, start-5); return; }
            if (TradeButton(299, 348, 94, 35, "下页", start+5 < page.Rows.Length)) { page.Select(page.Tab, start+5); return; }
            TradeText(115, 348, 181, 35, $"{start/5+1} / {Math.Max(1,(page.Rows.Length+4)/5)}", Ivory, 16, true);
            ExchangeDetail(page);
            string hint = $"{Key(BasicAttack)} 切页签   ↑↓ 选物   ←→ 数量   Shift + ←→ 单价   {Key(Interact)} 核对   Esc 返回";
            TradeText(10, 399, 880, 45, string.IsNullOrEmpty(page.Note) ? hint : page.Note, Ivory, 16, true);
        }

        void ExchangeSetup()
        {
            exchangeInput ??= new GUIStyle(GUI.skin.textField) { font = font, fontSize = 19, alignment = TextAnchor.MiddleLeft, richText = false };
            TradeText(210, 3, 536, 41, "同一局域网  /  使用独立的双人档", Jade, 17);
            Panel(9, 56, 880, 242);
            TradeText(29, 74, 70, 38, "昵称", Gold);
            exchangeName = GUI.TextField(new Rect(101, 74, 232, 38), exchangeName, 12, exchangeInput);
            TradeText(355, 74, 56, 38, "端口", Gold);
            exchangePort = GUI.TextField(new Rect(418, 74, 94, 38), exchangePort, 5, exchangeInput);
            TradeText(530, 74, 101, 38, "房主地址", Gold);
            exchangeAddress = GUI.TextField(new Rect(630, 74, 236, 38), exchangeAddress, 15, exchangeInput);
            TradeText(28, 125, 840, 33, "房主只填昵称和端口。队友再填房主的局域网 IPv4 地址，双方端口要相同。", Ivory);
            if (TradeButton(29, 172, 405, 49, "创建寄售房    Enter", true, true)) { ExchangeConnect(true); return; }
            if (TradeButton(458, 172, 407, 49, "加入寄售房    Shift + Enter")) { ExchangeConnect(false); return; }
            TradeText(26, 232, 839, 54, exchangeRoom.Message ?? "重连时请保持原房主和角色，未确认的交易会自动核对。", Jade, 16);
            string handout = $"新搭档首次开市：每人 {ExchangeRoom.Capital} 金币。房主领矿石，队友领木料，扣除养成预留后各可售 {ExchangeRoom.Surplus} 份。";
            TradeText(17, 306, 870, 43, handout, Gold, 17);
            TradeText(17, 352, 870, 40, "钱物只在这对角色的双人档内流通，由房主保存。重连不补货，单机背包和金币独立。", Ivory, 17);
            TradeText(17, 395, 870, 40, "断线后由原房主重新建房，队友再加入。昵称可以改，角色和房主不能换。", Ivory, 17);
        }

        static string ExchangeAction(ExchangeOp op) => op == ExchangeOp.Post ? "寄售" : op == ExchangeOp.Buy ? "购买" :
            op == ExchangeOp.Cancel ? "撤单" : "领取";

        static string ExchangeResult(ExchangePanel page)
        {
            var row = page.Current;
            if (row.Op == ExchangeOp.Cancel) return $"全单退回   ·   持有 {row.Owned} → {row.Owned + page.Count}   ·   不扣费";
            if (row.Op == ExchangeOp.Post) return $"成交后邮件到账 {page.Total} 金币   ·   手续费 0";
            if (row.Op == ExchangeOp.Claim) return $"领取 {page.Total} 金币   ·   余额 {page.Balance}";
            return $"共需 {page.Total} 金币   ·   购买后余额 {page.Balance}";
        }

        void ExchangeDetail(ExchangePanel page)
        {
            var row = page.Current;
            if (row == null) { TradeText(428, 173, 449, 70, "选择一项查看详情。", Ivory, 18, true); return; }
            TradeText(432, 108, 441, 34, row.Name, Gold, 20);
            string source = row.Op == ExchangeOp.Buy ? (row.Npc ? "NPC 商人 · " + row.Seller : "玩家卖家 · " + exchangeRoom.PeerName) :
                row.Op == ExchangeOp.Claim ? "玩家买家 · " + exchangeRoom.PeerName : $"双人背包持有 {row.Owned}   ·   可用 {row.Limit}";
            TradeText(432, 142, 440, 33, source, Ivory);
            if (!page.CanSubmit)
            {
                TradeText(432, 195, 435, 72, row.Reason != "" ? row.Reason : "已达可用金额或数量上限", Gold);
                return;
            }
            bool change = row.Op == ExchangeOp.Buy || row.Op == ExchangeOp.Post;
            TradeText(432, 185, 155, 33, $"数量　{page.Count}", Ivory);
            if (change)
            {
                if (TradeButton(587, 181, 57, 37, "−", page.Count > 1)) page.Step(-1);
                if (TradeButton(650, 181, 57, 37, "+", page.Count < row.Limit)) page.Step(1);
                if (TradeButton(714, 181, 151, 37, "最大 · " + row.Limit, page.Count < row.Limit)) page.Step(row.Limit);
            }
            TradeText(432, 226, 155, 33, (row.Op == ExchangeOp.Claim ? "货款　" : "单价　") + page.Unit, Ivory);
            if (row.Op == ExchangeOp.Post)
            {
                if (TradeButton(587, 223, 57, 37, "−", page.Unit > 1)) page.Step(-1, true);
                if (TradeButton(650, 223, 57, 37, "+", page.Unit < row.MaxPrice)) page.Step(1, true);
                TradeText(715, 223, 150, 37, $"范围 1–{row.MaxPrice}", Gold, 16, true);
            }
            TradeText(432, 270, 439, 48, ExchangeResult(page), Jade, 17);
            if (TradeButton(437, 327, 426, 48, "核对" + ExchangeAction(row.Op), true, true)) { page.Review(); Fence(); }
        }

        void ExchangeConfirm(ExchangePanel page)
        {
            var row = page.Current;
            if (!page.CanSubmit) { page.Back(); return; }
            Panel(85, 67, 730, 318);
            TradeText(110, 84, 680, 42, "确认" + ExchangeAction(row.Op) + "    ·    " + row.Name + " × " + page.Count, Gold, 22, true);
            string detail = row.Op == ExchangeOp.Post ? $"现在托管 {page.Count} 份，背包余 {row.Owned-page.Count} 份，成交前可撤回。" :
                row.Op == ExchangeOp.Cancel ? "只取回尚未售出的数量，已成交的货款保留在邮箱。" :
                row.Op == ExchangeOp.Claim ? "货款只可领取一次，领取后直接存入双人钱包。" :
                row.Npc ? "向 NPC 购买，金币由商会回收。" : "向玩家购买，货款将寄到卖家邮箱。";
            TradeText(108, 137, 684, 38, detail, Ivory, 17, true);
            TradeText(108, 182, 684, 39, row.Op == ExchangeOp.Claim ? "成交邮件   ·   " + exchangeRoom.PeerName :
                $"单价 {page.Unit}   ·   手续费 0   ·   当前余额 {exchangeRoom.View.Gold}", Ivory, 17, true);
            TradeText(108, 227, 684, 40, ExchangeResult(page), Jade, 19, true);
            if (TradeButton(140, 299, 277, 54, "取消   Esc")) { page.Back(); Fence(); return; }
            if (TradeButton(461, 299, 277, 54, "确认   " + Key(Interact), true, true)) { page.Confirm(); Fence(); }
        }
    }
}
