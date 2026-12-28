using System;
using System.Collections.Generic;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        enum VisitPage { Closed, Summit, SouthGate, Rumors }
        VisitPage visitPage;
        int visitIndex;
        string visitNote;
        SummitPass visitPass;
        readonly List<(string text, Action choose)> visitChoices = new List<(string, Action)>(7);
        partial void OpenEchoHunt();

        bool BeginVisit(VisitPage next)
        {
            if (world.AtQuay || world.TravelOpen || !game.Walking || controls.Paused || settingsOpen) return false;
            if (atlas != AtlasPage.Closed) SetAtlas(AtlasPage.Closed);
            visitIndex = 0;
            visitPage = next;
            visitChoices.Clear();
            visitNote = "";
            Fence();
            return true;
        }

        void CloseVisit()
        {
            visitPage = VisitPage.Closed;
            visitChoices.Clear();
            Fence();
        }

        void OpenSummit()
        {
            if (!BeginVisit(VisitPage.Summit)) return;
            visitPass = game.ReadSummit();
            visitNote = visitPass.Hint;
            if (visitPass.Ready)
            {
                visitChoices.Add((game.Ended ? "标路 · 再战抹平者" : "标路 · 双钟院", StartFromSummit));
                visitChoices.Add(("回响追件", () => { CloseVisit(); OpenEchoHunt(); }));
                visitChoices.Add(("回镇补遗", OpenRumorList));
                visitChoices.Add(("更换装备预设", () => { CloseVisit(); Shortcut(1); }));
            }
            else visitChoices.Add(("查看冒险手记", () => { CloseVisit(); Shortcut(4); }));
            if (game.Ended) visitChoices.Add(("重读尾页", () => OpenHomecoming(false)));
            visitChoices.Add(("返回街上", CloseVisit));
        }

        void StartFromSummit()
        {
            if (!world.MarkDoor(QuayMap.Summit)) { visitNote = game.ReadSummit().Hint; game.Sound("UiError"); return; }
            CloseVisit();
            DrawStage();
        }

        void OpenHomecoming(bool first)
        {
            if (!game.Ended || !BeginVisit(VisitPage.SouthGate)) return;
            var book = ReadStory();
            storyIndex = book.Pages.Count - 1;
            visitNote = first ? "首胜纪念已保存。以后可从暮铃镇志卷末回到这里。" : "传闻有了新进展，镇志尾页也会随之改写，无需再战。";
            visitChoices.Add(("再战  ·  标路双钟院", StartFromSummit));
            if (world.Party != null)
            {
                visitChoices.Add(("返回街上 · 继续组队", CloseVisit));
                visitChoices.Add(("离队 · 回暮铃镇", () => { CloseVisit(); ReturnExpedition(DnfPixel.Expedition.ExpeditionDestination.Town); }));
                return;
            }
            visitChoices.Add(("补遗  ·  回访四域", OpenRumorList));
            visitChoices.Add(("换角色  ·  打开名册", () => {
                CloseVisit();
                rosterArchive = false;
                rosterPage = 0;
                RosterPick(RosterId);
                SetAtlas(AtlasPage.Roster);
            }));
            visitChoices.Add(("返回街上", CloseVisit));
        }

        void OpenRumorList()
        {
            if (!BeginVisit(VisitPage.Rumors)) return;
            visitNote = "可先问居民，再回原址。勘察过的山道可补打，只补首胜物品。";
            for (int i = 1; i <= 4; i++)
            {
                int chapter = i;
                var rumor = game.Rumors.Chapter(i);
                if (rumor.Available) visitChoices.Add(("引路  ·  " + rumor.Name, () => {
                    CloseVisit();
                    if (!game.TrackRumor(chapter)) SetAtlas(AtlasPage.Residents);
                }));
            }
            if (game.PatrolOffer >= 0)
            {
                var patrol = game.ReadJournal().Tasks.Find(t => t.CanTrack && t.Site == "gate" && t.Category == JournalGroup.Rumor);
                if (patrol != null) visitChoices.Add(("追踪  ·  补打山道", () => {
                    CloseVisit();
                    if (game.TrackJournal(patrol.Id)) world.UnmarkDoor();
                }));
            }
            visitChoices.Add(("询问居民", () => { CloseVisit(); SetAtlas(AtlasPage.Residents); }));
            visitChoices.Add(("返回街上", CloseVisit));
        }

        bool TickHomecoming()
        {
            if (visitPage == VisitPage.Closed) return false;
            if (!game.Walking) { CloseVisit(); return false; }
            if (PreferencesFrame()) return true;
            var key = MenuKeys.Read(keys);
            int count = visitChoices.Count;
            if (key == Pause) CloseVisit();
            else if (key == Mute) ToggleSfx();
            else if (key == Interact) visitChoices[visitIndex].choose();
            else if (key == MoveDown || key == MoveRight) visitIndex = (visitIndex + 1) % count;
            else if (key == MoveUp || key == MoveLeft) visitIndex = (visitIndex + count - 1) % count;
            return true;
        }
    }
}
