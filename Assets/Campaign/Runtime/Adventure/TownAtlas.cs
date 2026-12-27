using DnfPixel.Input;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        enum AtlasPage { Closed, Guide, Roster, Wardrobe, Residents, Codex, Bounty, Forge, Story, Saves, Sword, Summon, Lobby }
        static readonly string[] AtlasNames = { "", "远行指南", "角色名册", "衣橱", "居民", "怪物图鉴", "委托册",
            "装备工坊", "暮铃镇志", "旧档继承", "剑技道场", "召唤试炼", "双人大厅" };
        AtlasPage atlas;

        void ReloadRoster()
        {
            // Recreate the campaign and all character-bound sidecars together.
            Fence();
            SceneManager.LoadScene(gameObject.scene.name);
        }

        void SetAtlas(AtlasPage next)
        {
            if (next == atlas || (next != AtlasPage.Closed && !game.Walking)) return;
            if (atlas == AtlasPage.Lobby) CloseLobby();
            atlas = next;
            Fence();
            game.Sound(next == AtlasPage.Closed ? "UiCancel" : "UiConfirm");
        }

        bool TickAtlas()
        {
            if (atlas == AtlasPage.Closed) return false;
            if (!game.Walking) { SetAtlas(AtlasPage.Closed); return false; }
            // Lobby heartbeats must continue even when focus is on another window.
            if (atlas == AtlasPage.Lobby) TickLobby();
            if (PreferencesFrame()) return true;
            var back = keys.Profile.GetKey(InputActionId.Pause);
            bool editing = atlas == AtlasPage.Roster || atlas == AtlasPage.Saves || atlas == AtlasPage.Lobby;
            if (editing || back == InputKey.None) back = InputKey.Escape;
            if (UnityKeyboardAdapter.IsDown(back) && UnityEngine.Input.compositionString.Length == 0)
                SetAtlas(AtlasPage.Closed);
            else if (atlas == AtlasPage.Sword) TickSword(Time.unscaledDeltaTime);
            else if (atlas == AtlasPage.Summon) TickSummon(Time.unscaledDeltaTime);
            return true;
        }

        void DrawAtlas()
        {
            Panel(46,53,1188,614);
            Label(80,69,294,"暮铃镇   /   冒险册",title);
            Label(390,70,590,$"{RosterName}    Lv.{game.P.level}    {BountyTitle}",small);
            if (Button(1022,66,178,"返回街上")) { SetAtlas(AtlasPage.Closed); return; }
            for (int i = 1; i < AtlasNames.Length; ++i)
            {
                int col = (i - 1) % 2, row = (i - 1) / 2;
                if (Button(63 + col * 122,146 + row * 70,116,AtlasNames[i],(int)atlas == i))
                {
                    GUI.FocusControl(null);
                    SetAtlas((AtlasPage)i);
                    return;
                }
            }
            Label(76,595,1126,atlas == AtlasPage.Lobby ? "离开双人大厅会断开连接。练习不影响战役进度。" : StoryLine,small,54);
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
