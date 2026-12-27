using DnfPixel.Input;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        enum AtlasPage { Closed, Guide, Roster, Wardrobe, Residents, Codex, Bounty, Forge, Story, Saves, Sword, Summon, Lobby, EchoHunt = 102 }
        static readonly string[] AtlasNames = { "", "远行指南", "角色名册", "衣橱", "居民", "怪物图鉴", "委托册",
            "装备工坊", "暮铃镇志", "旧档继承", "剑技道场", "召唤试炼", "双人大厅" };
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
            var hallKey = TestSeatLocked(AtlasPage.Lobby) ? InputKey.None : AtlasShortcut(InputKey.F3);
            return (rosterKey == InputKey.None ? "" : rosterKey + " 名册    ") +
                   (hallKey == InputKey.None ? "" : hallKey + " 双人大厅");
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
            if (blocked) return false;
            if (UnityKeyboardAdapter.IsDown(AtlasShortcut(InputKey.F2))) SetAtlas(AtlasPage.Roster);
            else if (!TestSeatLocked(AtlasPage.Lobby) && UnityKeyboardAdapter.IsDown(AtlasShortcut(InputKey.F3))) SetAtlas(AtlasPage.Lobby);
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

        bool TestSeatLocked(AtlasPage page) => game.Summoner &&
            (page == AtlasPage.Lobby && !HasExpedition || page == AtlasPage.Sword);

        void SetAtlas(AtlasPage next)
        {
            if (world.Party != null && next != AtlasPage.Closed || TestSeatLocked(next) || next == atlas || (next != AtlasPage.Closed && (!game.Walking || world.AtQuay || world.TravelOpen))) return;
            if (atlas == AtlasPage.Lobby) { if (openingExpedition) StopExpedition(); CloseLobby(); }
            CancelRosterForm();
            clearAtlasFocus = true;
            if (atlas == AtlasPage.Wardrobe) CloseWardrobe();
            atlas = next;
            Fence();
            game.Sound(next == AtlasPage.Closed ? "UiCancel" : "UiConfirm");
        }

        bool TickAtlas()
        {
            if (atlas == AtlasPage.Closed) return OpenAtlasShortcut();
            if (!game.Walking) { SetAtlas(AtlasPage.Closed); return false; }
            // Lobby heartbeats must continue even when focus is on another window.
            if (atlas == AtlasPage.Lobby) { TickLobby(!PreferencesFrame()); return true; }
            if (PreferencesFrame()) return true;
            if (atlas == AtlasPage.EchoHunt) { EchoBoardKeys(); return true; }
            var back = keys.Profile.GetKey(InputActionId.Pause);
            bool editing = atlas == AtlasPage.Roster || atlas == AtlasPage.Saves;
            if (editing || back == InputKey.None) back = InputKey.Escape;
            if (UnityKeyboardAdapter.IsDown(back) && UnityEngine.Input.compositionString.Length == 0)
            {
                if (CancelRosterForm()) { Fence(); game.Sound("UiCancel"); }
                else SetAtlas(AtlasPage.Closed);
            }
            else if (atlas == AtlasPage.Sword) TickSword(Time.unscaledDeltaTime);
            else if (atlas == AtlasPage.Summon) TickSummon(Time.unscaledDeltaTime);
            return true;
        }

        void DrawAtlas()
        {
            if (clearAtlasFocus) { GUI.FocusControl(null); clearAtlasFocus = false; }
            if (atlas == AtlasPage.EchoHunt) { DrawEchoHunt(); return; }
            Panel(46,53,1188,614);
            Label(80,69,294,"暮铃镇   /   冒险册",title);
            if (atlas==AtlasPage.Lobby)
            {
                Label(390,70,406,$"{RosterName}    Lv.{game.P.level}",small);
                var shortcut=AtlasShortcut(InputKey.F1);
                string hint=shortcut==InputKey.None ? "" : "  "+shortcut;
                if (Button(812,66,198,"本机设置"+hint)) { OpenLobbySettings(); return; }
            }
            else Label(390,70,590,$"{RosterName}    Lv.{game.P.level}    {BountyTitle}",small);
            if (Button(1022,66,178,"返回街上")) { SetAtlas(AtlasPage.Closed); return; }
            int visible = 0;
            for (int i = 1; i < AtlasNames.Length; ++i)
            {
                if (TestSeatLocked((AtlasPage)i)) continue;
                int col = visible % 2, row = visible++ / 2;
                if (Button(63 + col * 122,146 + row * 70,116,AtlasNames[i],(int)atlas == i))
                {
                    GUI.FocusControl(null);
                    SetAtlas((AtlasPage)i);
                    return;
                }
            }
            Label(76,595,1126,atlas == AtlasPage.Lobby && HasExpedition ? "Enter 创建远征，Shift + Enter 加入，Esc 返回。练习不结算奖励。" : atlas == AtlasPage.Lobby ? "Esc 逐级返回：练习 → 房间 → 连接 → 街上。切换页签会断开连接，练习不结算奖励。" : StoryLine,small,54);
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
                    case AtlasPage.Sword: DrawSword(area); break;
                    case AtlasPage.Summon: DrawSummon(area); break;
                    case AtlasPage.Lobby: DrawLobby(area); break;
                }
            }
            finally { GUI.EndGroup(); }
        }
    }
}
