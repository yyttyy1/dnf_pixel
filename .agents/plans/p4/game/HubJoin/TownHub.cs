#define HUB_ROUTE
#define HUB_JOURNAL
#define HUB_RESULT
#define HUB_ITEMS
#define HUB_CHARACTER
#define HUB_ECONOMY
#define HUB_LEDGER
#define HUB_MAIL
#define HUB_AUCTION
#define HUB_SHOP
#define HUB_SALVAGE
#define HUB_AUCTIONVIEW
#define HUB_TRADE
using System;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // Installation enables exactly the pages shipped with this build.
        sealed class HubTab
        {
            internal readonly AtlasPage Id;
            internal readonly string Name;
            internal readonly InputKey Key;
            internal readonly Action<Rect> Draw;
            internal readonly Action Close, Keys, Open;
            internal readonly Func<bool> Back;

            internal HubTab(AtlasPage id, string name, InputKey key = InputKey.None,
                Action<Rect> draw = null, Action close = null, Action keys = null,
                Func<bool> back = null, Action open = null)
            {
                Id = id; Name = name; Key = key;
                Draw = draw; Close = close; Keys = keys; Back = back; Open = open;
            }
        }

        HubTab[] hubTabs;
        HubTab[] HubTabs => hubTabs ??= new[] {
#if HUB_CHARACTER
            new HubTab(AtlasPage.HubCharacter,"角色",InputKey.P,DrawCharacter,CloseCharacter,CharacterKeys),
#endif
#if HUB_ITEMS
            new HubTab(AtlasPage.HubItems,"背包",InputKey.I,DrawItems,CloseItems,ItemsKeys),
#endif
            new HubTab(AtlasPage.HubJournal,"任务",InputKey.J),
            new HubTab(AtlasPage.HubSkills,"技能",InputKey.K),
#if HUB_TRADE
            new HubTab(AtlasPage.HubTrade,"交易",InputKey.T,DrawTrade,CloseTrade,TradeKeys,TradeBack),
#endif
            new HubTab(AtlasPage.Guide,"远行指南"),
#if HUB_SHOP
            new HubTab(AtlasPage.HubShop,"商店",InputKey.B,DrawShop,CloseShop,ShopKeys,ShopBack),
#endif
#if HUB_SALVAGE
            new HubTab(AtlasPage.HubSalvage,"分解",InputKey.V,DrawSalvage,CloseSalvage,SalvageKeys,SalvageBack),
#endif
#if HUB_AUCTIONVIEW
            new HubTab(AtlasPage.HubAuction,"拍卖",InputKey.O,DrawAuction,CloseAuction,AuctionKeys,AuctionBack,OpenAuction),
#endif
#if HUB_MAIL
            new HubTab(AtlasPage.HubMail,"邮箱",InputKey.L,DrawMail,CloseMail,MailKeys,MailBack),
#endif
            new HubTab(AtlasPage.Forge,"装备工坊"), new HubTab(AtlasPage.Wardrobe,"衣橱"),
            new HubTab(AtlasPage.Bounty,"委托册"), new HubTab(AtlasPage.Residents,"居民"),
            new HubTab(AtlasPage.Codex,"怪物图鉴"), new HubTab(AtlasPage.Story,"暮铃镇志"),
            new HubTab(AtlasPage.Roster,"角色名册"), new HubTab(AtlasPage.Saves,"旧档继承"),
            new HubTab(AtlasPage.Sword,"剑技道场"), new HubTab(AtlasPage.Summon,"召唤试炼"),
            new HubTab(AtlasPage.Lobby,"双人大厅")
        };

        HubTab HubFind(AtlasPage id)
        {
            foreach (var tab in HubTabs) if (tab.Id == id) return tab;
            return null;
        }

        bool HubAllowed(AtlasPage id) => id == AtlasPage.Closed || id == AtlasPage.EchoHunt ||
            (id != AtlasPage.HubJournal && id != AtlasPage.HubSkills && HubFind(id) != null);

        bool HubFree(InputKey key) => key != InputKey.None && keys.Profile.FindOwner(key) == InputActionId.None;

        bool HubShortcut()
        {
            foreach (var item in HubTabs)
                if (HubFree(item.Key) && UnityKeyboardAdapter.IsDown(item.Key))
                { HubChoose(item.Id); return true; }
            return false;
        }

        void HubChoose(AtlasPage id)
        {
            if (id != AtlasPage.HubJournal && id != AtlasPage.HubSkills) { SetAtlas(id); return; }
            // These panels own their keyboard input and return path in WorldDriver.
            if (atlas != AtlasPage.Closed) SetAtlas(AtlasPage.Closed);
            Shortcut(id == AtlasPage.HubJournal ? 4 : 3);
            Fence();
        }

#if HUB_ITEMS
        void HubOpenItem(string instanceId)
        {
            SetAtlas(AtlasPage.HubItems);
            if (atlas == AtlasPage.HubItems) SelectItemInstance(instanceId);
        }
#endif

        void HubKeys()
        {
            var item = HubFind(atlas);
            if (item?.Keys == null || UnityEngine.Input.compositionString.Length != 0) return;
            keys.Poll();
            try
            {
                bool confirm = keys.IsPressed(InputActionId.Interact);
                item.Keys();
                if (confirm) Fence(); // A matching mouse-up cannot confirm the next prompt.
            }
            finally { keys.ClearUnconsumed(); }
        }

        string HubMailLabel(string normal)
        {
#if HUB_MAIL
            int count = DnfPixel.Progression.MarketMailBox.Pending(game.P);
            if (count > 0) return normal + " · " + (count > 99 ? "99+" : count.ToString());
#endif
            return normal;
        }

        GUIStyle hubButton;
        bool HubMenu()
        {
            hubButton ??= new GUIStyle(button) { fontSize = 19 };
            int i = 0;
            foreach (var item in HubTabs)
            {
                if (TestSeatLocked(item.Id)) continue;
                bool footer = item.Id == AtlasPage.HubJournal || item.Id == AtlasPage.HubSkills;
                int col = footer ? (item.Id == AtlasPage.HubJournal ? 0 : 1) : i % 2;
                int x = 63 + col * 122, y = footer ? 600 : 132 + i / 2 * 46;
                if (!footer) ++i;
                bool active = item.Id == atlas;
                string text = item.Id == AtlasPage.HubMail ? HubMailLabel(item.Name) : item.Name;
                if (text == item.Name && HubFree(item.Key)) text += "  " + item.Key;
                var previous = GUI.backgroundColor;
                GUI.backgroundColor = active ? new Color(1f,.73f,.32f) : new Color(.62f,.6f,.79f);
                bool pressed = GUI.Button(new Rect(x,y,116,42),text,hubButton);
                GUI.backgroundColor = previous;
                if (pressed && !active)
                {
                    GUI.FocusControl(null);
                    HubChoose(item.Id);
                    return true;
                }
                if (active) TrialLine(x+4,y+7,4,28,Gold);
            }
            return false;
        }
    }
}
