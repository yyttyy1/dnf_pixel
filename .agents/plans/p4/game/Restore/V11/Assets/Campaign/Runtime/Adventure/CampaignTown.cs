using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Input;
using DnfPixel.World;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    // Always project from the committed world, including after profile replacement or reload.
    internal readonly struct TownVisualState
    {
        internal readonly bool BridgeOpen, ClockRinging, InnOpen, GateLit, AllLit, LamplighterRescued, ClueHidden;

        internal TownVisualState(WorldService world)
        {
            BridgeOpen = world.Facility("town.bridge") == "repaired";
            ClockRinging = world.Facility("town.clock") == "ringing";
            InnOpen = world.Facility("town.inn") == "open";
            AllLit = world.Facility("town.lamp") == "all_lit";
            GateLit = AllLit || world.Facility("town.lamp.gate") == "lit";
            LamplighterRescued = world.Facility("town.lamplighter") == "rescued";
            ClueHidden = world.HasEvent(WorldService.HiddenEventId);
        }
    }

    internal sealed partial class Campaign
    {
        WorldService townWorld;
        WorldService TownWorld => townWorld ??= new WorldService(Service);
        internal TownVisualState TownVisualState => new TownVisualState(TownWorld);

        // Register the actual offer at creation. No title matching, duplicated gates or retained callbacks.
        readonly List<(string site, int index)> siteOffers = new List<(string, int)>();
        void MarkSiteOffer(string site) => siteOffers.Add((site, Options.Count));
        void ResetSiteOffers()
        {
            trailOffer = -1;
            siteOffers.Clear();
            leadSource = null;
            EndSite();
        }

        readonly List<(string title, string hint, int option, int tab)> dialog =
            new List<(string, string, int, int)>();
        int dialogIndex;
        internal string ActiveSite { get; private set; }
        internal int SiteTab { get; private set; }
        internal bool Walking => !Trail.Active && !InRoom && !Pending && ActiveSite == null;
        internal bool SiteMenu => !InRoom && !Pending && ActiveSite != null && SiteTab == 0;
        internal bool SiteRoutes => SiteMenu && dialog.Count == 0;
        internal int SiteCount => SiteRoutes ? Options.Count : SiteMenu ? dialog.Count : 0;
        internal int SiteIndex => SiteRoutes ? Selected : dialogIndex;

        internal (string title, string hint) SiteRow(int i) => SiteRoutes
            ? (Options[i].name, Options[i].hint) : (dialog[i].title, dialog[i].hint);

        void EndSite()
        {
            HuntOffer = null;
            ActiveSite = null;
            SiteTab = dialogIndex = 0;
            dialog.Clear();
            inspectingRumor = false;
        }

        internal void CloseSite()
        {
            if (ActiveSite != null && !InRoom && !Pending) { Sound("UiCancel"); Refresh(); } // also discard a repair review
        }

        internal string SitePrompt(string id)
        {
            if (!Walking || id == null || !LandmarkVisible(id)) return "";
            int chapter = SiteChapter(id);
            if (chapter != 0) return LandmarkPrompt(chapter);
            var row = TownWorld.Interactables.FirstOrDefault(r => r.id == id);
            if (row == null || (id == "cracked_wall" && TownVisualState.ClueHidden)) return "";
            if (row.kind == "repair" && P.world.landmarkChoice != "unselected")
            {
                if (P.world.landmarkChoice != row.outcomeValue) return "查看本局已封锁的另一处修复选择";
                if (!siteOffers.Any(offer => offer.site == id)) return "查看已修通地标与路线";
                return id == "bridge" ? "哨塔侧路 · 查看出发选项" : "钟楼旧门 · 查看出发选项";
            }
            if (id == "gate" && GateLead) return "查看南门路牌";
            return row.prompt;
        }

        internal bool OpenSite(string id)
        {
            if (!Walking || id == null || !LandmarkVisible(id)) return false;
            int chapter = SiteChapter(id);
            if (id == TrackedSite) ReleaseRumorLead();
            if (chapter > 1 || chapter == 1 && Rumors.Chapter(1).Done)
            {
                Refresh();
                ActiveSite = id;
                Sound("UiConfirm");
                InspectLandmark(chapter);
                return true;
            }
            var row = TownWorld.Interactables.FirstOrDefault(r => r.id == id);
            if (row == null || (id == "cracked_wall" && TownVisualState.ClueHidden)) return false;
            Refresh(); // rebuild Offers from the current profile, including OfferFirstChapter
            ActiveSite = id;
            Sound("UiConfirm");
            switch (id)
            {
                case "gate": break; // show the complete original Options with original paging
                case "storage": SiteTab = 1; break;
                case "workshop": SiteTab = 2; break;
                case "notice_board":
                case "dojo":
                    bool journal = id == "notice_board";
                    int tab = journal ? 4 : 3;
                    dialog.Add((journal ? "冒险手记" : "技能装配", journal ? "查看各章进度与传闻" : "查看和装配已学技能", -1, tab));
                    foreach (var offer in siteOffers)
                        if (offer.site == id) AddSiteOption(offer.index);
                    if (dialog.Count == 1) SiteTab = tab;
                    break;
                case "inn":
                    dialog.Add(("返回街上", row.description, -1, 0));
                    dialog.Add(("休整", row.description, -1, 0));
                    break;
                case "clock":
                case "bridge":
                    if (P.world.landmarkChoice == row.outcomeValue)
                    {
                        Message = row.successText;
                        dialog.Add(("返回街上", Message, -1, 0));
                        foreach (var offer in siteOffers)
                            if (offer.site == id) AddSiteOption(offer.index);
                        break;
                    }
                    foreach (var offer in siteOffers)
                    {
                        if (offer.site != id) continue;
                        Selected = offer.index;
                        Confirm(); // the existing ReviewFirstRepair opens with cancel selected
                        return true;
                    }
                    var preview = TownWorld.PreviewRepair(id);
                    Message = preview.CanConfirm ? "当前没有修复委托，请先查看公告栏。" : preview.Reason;
                    dialog.Add(("返回街上", Message, -1, 0));
                    break;
                case "cracked_wall":
                    Message = row.successText;
                    dialog.Add(("返回街上", row.description, -1, 0));
                    if (Rumors.Chapter(1).Available)
                        foreach (var offer in siteOffers)
                            if (offer.site == id) AddSiteOption(offer.index);
                    break;
                default: EndSite(); return false;
            }
            return true;
        }

        void AddSiteOption(int index) => dialog.Add((Options[index].name, Options[index].hint, index, 0));

        internal void SelectSiteRow(int index)
        {
            if (index < 0 || index >= SiteCount) return;
            if (SiteRoutes) Selected = index;
            else dialogIndex = index;
        }

        internal void PickSiteRow(int index)
        {
            if (index < 0 || index >= SiteCount) return;
            if (SiteRoutes)
            {
                if (EnterTrail(index)) return;
                Selected = index;
                EndSite();
                Confirm(); // entering repair review replaces the menu and sets ActiveSite again
                return;
            }
            if (index == 1 && HuntOffer != null) { EnterHunt(); return; }
            if (RumorPanel > 1) { RespondAtLandmark(RumorPanel, index); return; }
            var item = dialog[index];
            if (item.tab != 0) { SiteTab = item.tab; return; }
            bool rest = ActiveSite == "inn" && index == 1;
            EndSite();
            if (rest)
            {
                var result = TownWorld.RestAtInn("rest:" + Guid.NewGuid().ToString("N"));
                Message=result.Message;
                ResultSound(result.Ok && result.Code==WorldCode.Ok,"Rest");
                Refresh();
            }
            else if (item.option >= 0)
            {
                Selected = item.option;
                Confirm(); // practice, delivery and tower entry re-use the offered action
            }
        }
    }

    // One poll per frame. Never run CampaignControls in parallel with this adapter.
    internal sealed class TownInput
    {
        readonly Campaign game;
        readonly CampaignControls controls;
        readonly InputRouter keys;

        internal Action<string> Touch;
        internal TownInput(Campaign game, CampaignControls controls, InputRouter keys)
        {
            this.game = game;
            this.controls = controls;
            this.keys = keys;
        }

        internal bool CanWalk => game.Walking && !controls.Paused;

        // true means the caller may move the feet this frame. An interaction always returns false.
        internal bool Frame(float elapsedMs, bool blocked, string nearby, out int x, out int y)
        {
            x = y = 0;
            if (blocked) { controls.Flush(); return false; }
            if (!game.Pending && (controls.Paused || game.InRoom))
            {
                controls.Frame(elapsedMs);
                return false;
            }
            keys.Poll();
            try
            {
                if (game.Pending)
                {
                    if (keys.IsPressed(Interact)) { game.Confirm(); controls.Flush(); }
                    return false;
                }
                if (keys.IsPressed(Mute)) controls.ToggleSound?.Invoke();
                if (keys.IsPressed(Pause))
                {
                    if (game.ActiveSite != null) game.CloseSite();
                    else controls.SetPaused(true);
                    return false;
                }
                if (game.SiteTab != 0) return false;
                if (game.SiteMenu)
                {
                    int count = game.SiteCount, i = game.SiteIndex;
                    if (count == 0) return false;
                    // Do not allow a simultaneous direction + confirm to select and buy a repair.
                    if (keys.IsPressed(Interact)) { game.PickSiteRow(i); controls.Flush(); }
                    else if (keys.IsPressed(MoveUp)) game.SelectSiteRow((i + count - 1) % count);
                    else if (keys.IsPressed(MoveDown)) game.SelectSiteRow((i + 1) % count);
                    else if (keys.IsPressed(MoveLeft)) game.SelectSiteRow(i - 1);
                    else if (keys.IsPressed(MoveRight)) game.SelectSiteRow(i + 1);
                    return false;
                }
                if (keys.IsPressed(Interact)) { if (Touch == null) game.OpenSite(nearby); else Touch(nearby); controls.Flush(); return false; }
                if (keys.IsPressed(QuickSave)) { game.ResultSound(game.Service.SaveNow(out game.Message),"Saved"); return false; }
                x = keys.Axis(MoveLeft, MoveRight);
                y = keys.Axis(MoveUp, MoveDown);
                return true;
            }
            finally { keys.ClearUnconsumed(); }
        }
    }
}
