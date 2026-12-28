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
            new HubTab(AtlasPage.HubJournal,"任务",InputKey.J), // footer, not a nested atlas page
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
            new HubTab(AtlasPage.Roster,"角色名册"), new HubTab(AtlasPage.Saves,"旧档继承")
        };

        HubTab HubFind(AtlasPage id)
        {
            foreach (var tab in HubTabs) if (tab.Id == id) return tab;
            return null;
        }

        bool HubAllowed(AtlasPage id) => id == AtlasPage.Closed || id == AtlasPage.EchoHunt ||
            (id != AtlasPage.HubJournal && HubFind(id) != null);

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
            if (id != AtlasPage.HubJournal) { SetAtlas(id); return; }
            // P73 owns task selection, tracking and keyboard input. Never nest it in the atlas.
            if (atlas != AtlasPage.Closed) SetAtlas(AtlasPage.Closed);
            Shortcut(4);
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

        // Each section opens a real page. The current page is the source of truth,
        // even if a keyboard shortcut or another panel opened it directly.
        static readonly (string title, string icon, AtlasPage[] pages)[] HubSections = {
            ("远行与见闻", "map", new[] { AtlasPage.Guide, AtlasPage.Bounty, AtlasPage.Codex, AtlasPage.Story }),
            ("角色与装备", "sword", new[] { AtlasPage.HubCharacter, AtlasPage.HubItems, AtlasPage.Forge, AtlasPage.Wardrobe }),
            ("集市与交易", "coin", new[] { AtlasPage.HubShop, AtlasPage.HubSalvage, AtlasPage.HubAuction, AtlasPage.HubTrade }),
            ("信箱与名册", "mail", new[] { AtlasPage.HubMail, AtlasPage.Residents, AtlasPage.Roster, AtlasPage.Saves })
        };

        bool HubMenu()
        {
            int y = 136;
            foreach (var section in HubSections)
            {
                HubTab first = null;
                foreach (var id in section.pages) if ((first = HubFind(id)) != null) break;
                if (first == null) continue;
                bool open = Array.IndexOf(section.pages, atlas) >= 0;
                string heading = !open && first.Id == AtlasPage.HubMail ? HubMailLabel(section.title) : section.title;
                if (TownFrames.Button(new Rect(63,y,238,50),heading,font,open,TownGlyphs.Get(section.icon)) && !open)
                { GUI.FocusControl(null); HubChoose(first.Id); return true; }
                y += 58;
                if (!open) continue;
                foreach (var id in section.pages)
                {
                    var item = HubFind(id);
                    if (item == null) continue;
                    bool active = item.Id == atlas;
                    string text = id == AtlasPage.HubMail ? HubMailLabel(item.Name) : item.Name;
                    if (HubFree(item.Key)) text += "    " + item.Key;
                    if (active) TrialLine(74,y+10,4,24,Gold);
                    if (TownFrames.Button(new Rect(88,y,213,44),text,font,active,null,19) && !active)
                    { GUI.FocusControl(null); HubChoose(id); return true; }
                    y += 50;
                }
                y += 8;
            }
            var journal = HubFind(AtlasPage.HubJournal);
            string task = "任务 · 冒险手记" + (HubFree(journal.Key) ? "  " + journal.Key : "");
            if (TownFrames.Button(new Rect(63,595,238,50),task,font,false,TownGlyphs.Get("quest"),19))
            { GUI.FocusControl(null); HubChoose(journal.Id); return true; }
            return false;
        }
    }
}
