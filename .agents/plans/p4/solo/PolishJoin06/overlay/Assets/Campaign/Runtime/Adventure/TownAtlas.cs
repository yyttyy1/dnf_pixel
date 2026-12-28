using DnfPixel.Input;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        enum AtlasPage { Closed, Guide, Roster, Wardrobe, Residents, Codex, Bounty, Forge, Story, Saves, Sword, Summon, Lobby, EchoHunt = 102,
            HubCharacter = 110, HubItems, HubJournal, HubShop, HubSalvage, HubAuction, HubMail, HubTrade }
        AtlasPage atlas;
        bool clearAtlasFocus;

        // Never steal a player binding. Reserve F4 for the system and F5 for quick save.
        InputKey AtlasShortcut(InputKey preferred)
        {
            if (keys.Profile.FindOwner(preferred) == InputActionId.None) return preferred;
            for (var key = preferred == InputKey.F2 ? InputKey.F6 : InputKey.F7;
                 key <= InputKey.F12; key = (InputKey)((int)key + 2))
                if (keys.Profile.FindOwner(key) == InputActionId.None) return key;
            return InputKey.None;
        }

        string AtlasShortcutHint()
        {
            var rosterKey = AtlasShortcut(InputKey.F2);
            return (rosterKey == InputKey.None ? "冒险册 → 名册" : rosterKey + " 名册") + "    新建或切换剑士";
        }

        // J42 suppresses street shortcuts while transferring or at the quay.
        partial void BlockAtlasShortcut(ref bool blocked);

        bool OpenAtlasShortcut()
        {
            if (!game.Walking || tab != 0 || game.SiteMenu || game.Practice != null || !focused || release ||
                controls.Paused || settingsOpen || bindings.IsOpen || openKeys || UnityEngine.Input.compositionString.Length != 0)
                return false;
            bool blocked = false;
            BlockAtlasShortcut(ref blocked);
            if (blocked || UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(InputActionId.Pause))) return false;
            if (HubShortcut()) return true;
            if (UnityKeyboardAdapter.IsDown(AtlasShortcut(InputKey.F2))) SetAtlas(AtlasPage.Roster);
            else return false;
            return true;
        }

        bool CancelRosterForm()
        {
            if (atlas != AtlasPage.Roster || rosterForm == RosterForm.Browse) return false;
            rosterForm = RosterForm.Browse;
            rosterFocusField = rosterConfirm = false;
            rosterCursor = 0;
            rosterDraft = "";
            rosterNote = null;
            clearAtlasFocus = true;
            return true;
        }

        void ReloadRoster()
        {
            // Recreate the campaign and all character-bound sidecars together.
            Fence();
            SceneManager.LoadScene(gameObject.scene.name);
        }

        void SetAtlas(AtlasPage next)
        {
            // The echo board has its own route, outside the numbered town tabs.
            if (next != TownStylePage && !HubAllowed(next)) return;
            if (world.Party != null && next != AtlasPage.Closed || next == atlas || (next != AtlasPage.Closed && (!game.Walking || world.AtQuay || world.TravelOpen))) return;
            if (atlas == AtlasPage.Lobby) { if (openingExpedition) StopExpedition(); CloseLobby(); }
            HubFind(atlas)?.Close?.Invoke();
            CancelRosterForm();
            clearAtlasFocus = true;
            if (atlas == AtlasPage.Wardrobe) CloseWardrobe();
            if (atlas == TownStylePage) canvas.ReleasePreviews();
            atlas = next;
            if (atlas == TownStylePage) styleNotice = null;
            Fence();
            HubFind(next)?.Open?.Invoke();
            game.Sound(next == AtlasPage.Closed ? "UiCancel" : "UiConfirm");
        }

        bool TickAtlas()
        {
            if (atlas == AtlasPage.Closed) return OpenAtlasShortcut();
            if (!game.Walking) { SetAtlas(AtlasPage.Closed); return false; }
            if (PreferencesFrame()) return true;
            if (atlas == TownStylePage) { TownStyleKeys(); return true; }
            if (atlas == AtlasPage.EchoHunt) { EchoBoardKeys(); return true; }
            var back = keys.Profile.GetKey(InputActionId.Pause);
            bool editing = atlas == AtlasPage.Roster || atlas == AtlasPage.Saves;
            if (editing || back == InputKey.None) back = InputKey.Escape;
            if (UnityKeyboardAdapter.IsDown(back) && UnityEngine.Input.compositionString.Length == 0)
            {
                if (CancelRosterForm() || HubFind(atlas)?.Back?.Invoke() == true) { Fence(); game.Sound("UiCancel"); }
                else SetAtlas(AtlasPage.Closed);
            }
            else HubKeys();
            return true;
        }

        void DrawAtlas()
        {
            if (atlas == TownStylePage) { DrawTownStyle(); return; }
            if (atlas == AtlasPage.EchoHunt) { DrawEchoHunt(); return; }
            Panel(46,53,1188,614);
            TownFrames.Plate(new Rect(62,64,1156,60),true);
            TownHeading(78,70,294,"book","暮铃镇  /  冒险册");
            if (atlas==AtlasPage.Lobby)
            {
                Label(390,70,406,$"{RosterName}    Lv.{game.P.level}",small);
                var shortcut=AtlasShortcut(InputKey.F1);
                string hint=shortcut==InputKey.None ? "" : "  "+shortcut;
                if (Button(812,66,198,"本机设置"+hint)) { OpenLobbySettings(); return; }
            }
            else TownFrames.Text(new Rect(390,70,610,48),$"{RosterName}    Lv.{game.P.level}    {BountyTitle}",font,21,Ivory);
            bool enabled = GUI.enabled;
            if ((atlas == AtlasPage.HubShop && ShopDialogOpen) || (atlas == AtlasPage.HubAuction && AuctionDialogOpen))
                GUI.enabled = false;
            try
            {
                if (Button(1022,69,178,"返回街上")) { SetAtlas(AtlasPage.Closed); return; }
                if (HubMenu()) return;
            }
            finally { GUI.enabled = enabled; }
            Label(330,590,870,StoryLine,small,60);
            var area = new Rect(0,0,900,450);
            GUI.BeginGroup(new Rect(314,132,area.width,area.height));
            try
            {
                switch (atlas)
                {
                    case AtlasPage.Guide: DrawGuide(area); break;
                    case AtlasPage.Roster: DrawRoster(area); break;
                    case AtlasPage.Wardrobe: DrawWardrobe(area); break;
                    case AtlasPage.Residents: DrawResidents(area); break;
                    case AtlasPage.Codex: DrawCodex(area); break;
                    case AtlasPage.Bounty: DrawBounty(area); break;
                    case AtlasPage.Forge: DrawForge(area); break;
                    case AtlasPage.Story: DrawStory(area); break;
                    case AtlasPage.Saves: DrawSaves(area); break;
                    default: HubFind(atlas)?.Draw?.Invoke(area); break;
                }
            }
            finally { GUI.EndGroup(); }
        }
    }
}
