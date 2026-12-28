using System;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        string routeLastId, routeLastSite;
        double routeChangedUntil;
        string RouteKey => keys.Profile.GetKey(Interact) == InputKey.None ? "点击" : Key(Interact);

        string RouteDirections(StreetRoute target, bool overview)
        {
            if (target.Site == null) return game.Ended ? "可回看各章记录，或从南门再次出发。" : "暂无路线 · 请查看任务条件";
            if (target.Site == "atlas") return "回街上打开冒险册 → 委托册领章";
            // The portal is its own street marker. Keep quest progress but no trail,
            // arrival toast, directions or interaction key. The map is still opt-in.
            bool gate = target.Site == "gate";
            if (gate && !overview) return game.JournalLead?.Progress ?? "";
            var site = Array.Find(mapSites, s => s.id == target.Site);
            if (site.id == null || !MapSiteVisible(target.Site)) return "目标尚未开放 · 请重新查看任务";
            var nav = world.Nav;
            double dx = nav.X-site.x, dy = nav.Y-site.y;
            // Nearby() deliberately goes blank when a map freezes the controls. Find() tests the same
            // exclusive interaction radius at the real foot position, including subpixel offsets.
            if (overview || guidePath == null || guideDestination != site.id || guideBridge != world.Visual.BridgeOpen ||
                (guidePath.Points.Count == 1) != (dx*dx+dy*dy < 1600) || Now >= j01NextPath)
            {
                UpdateGuidePath(site.id,site.x,site.y);
                j01NextPath = Now + .14;
            }
            var path = guidePath.Points;
            if (path.Count == 0) return site.name + "不可达 · 请在暂停菜单脱困后重试";
            if (gate)
            {
                if (path.Count > 1 && Event.current.type == EventType.Repaint) RouteOverview();
                return site.name;
            }
            // Only the nearby action owns a live keycap on the street. The map must
            // still explain how to interact when the player returns to town.
            if (path.Count == 1) return overview
                ? "已到达" + site.name + " · 回街上后" + JournalInteract + " · " + target.Arrival
                : "已到" + site.name + " · " + target.Arrival;
            if (Event.current.type == EventType.Repaint)
            {
                if (overview) RouteOverview();
                else RouteFootsteps(nav.Lens);
            }
            int step = path[1]-path[0];
            string turn = Math.Abs(step) >= TownWalkV02.Width ? (step < 0 ? "向上" : "向下") : (step < 0 ? "向左" : "向右");
            return turn + (overview ? " · 沿金线到" : " · 沿金点到") + site.name + (overview ? " · " + JournalInteract : "");
        }

        void RouteStreet(int y)
        {
            var target = new StreetRoute(game,world);
            string directions = RouteDirections(target,false);
            Panel(18,y,1244,84);
            if (routeLastId != target.Id || routeLastSite != target.Site)
            {
                if (routeLastId != null) routeChangedUntil = Now+3;
                routeLastId = target.Id; routeLastSite = target.Site;
            }
            string notice = GateAdvice();
            if (notice != journalNotice) { journalNotice = notice; journalUntil = Now+5; }
            if (!string.IsNullOrWhiteSpace(notice) && Now < journalUntil)
            {
                int top = y < 300 ? y+88 : world.Nav.Lens.FootY > 235 ? 94 : y-70;
                Panel(18,top,704,66);
                Label(40,top,660,notice,small,66);
            }
            int width = target.Manual ? 518 : 685;
            Label(40,y+1,width,(Now < routeChangedUntil ? "更新 · " : "")+target.Title,body,32);
            if (target.Bounty != 0)
            {
                if (Button(40,y+33,450,"打开冒险册 · 委托册领章"))
                { bountyRegion = target.Bounty-1; SetAtlas(AtlasPage.Bounty); }
            }
            else Label(40,y+37,width,directions,small,44);
            if (target.Manual && Button(571,y+17,148,game.HasJournalPin ? "取消追踪" : "停止引路"))
            { world.UnmarkDoor(); game.StopTracking(); }
        }

        void RouteDot(int x, int y)
        {
            TrialLine(x-6,y-4,12,9,Ink);
            TrialLine(x-4,y-2,8,5,Gold);
            TrialLine(x-2,y-2,4,2,Ivory);
        }

        void RouteFootsteps(TownWalkV02.Window lens)
        {
            var path = guidePath.Points;
            int stride = Math.Abs(path[1]-path[0]);
            int spacing = 12 / (stride >= TownWalkV02.Width ? stride / TownWalkV02.Width : stride);
            for (int i = path.Count-1; i >= 0; i -= spacing)
            {
                int x = (path[i]%TownWalkV02.Width-lens.X)*2, y = (path[i]/TownWalkV02.Width-lens.Y)*2;
                if (x < 8 || x > 1272 || y < 90 || y > 712) continue;
                if (StreetRoute.ClearOfHero(x,y,2*lens.FootX,2*lens.FootY)) RouteDot(x,y);
            }
        }

        void RouteOverview()
        {
            // Compact only collinear runs. Stop on reachable ground, never connect to a building centre.
            int Map(int n) => (int)Math.Round(n*.625);
            var path = guidePath.Points;
            const int w = TownWalkV02.Width;
            for (int pass = 0; pass < 2; ++pass)
            {
                int r = pass == 0 ? 4 : 2;
                for (int i = 0; i+1 < path.Count; )
                {
                    int a = path[i], step = path[i+1]-a;
                    do ++i; while (i+1 < path.Count && path[i+1]-path[i] == step);
                    int b = path[i];
                    int x = Map(a%w), y = Map(a/w), u = Map(b%w), v = Map(b/w);
                    TrialLine(160+Math.Min(x,u)-r,90+Math.Min(y,v)-r,Math.Abs(u-x)+2*r+1,Math.Abs(v-y)+2*r+1,pass==0 ? Ink : Gold);
                }
            }
            int end = path[path.Count-1];
            RouteDot(160+Map(end%w),90+Map(end/w));
        }

        void RouteWhiteStone(WhiteStoneTrail trail)
        {
            if (trail.Near == TrailStop.Stone) return;
            // The lamp path widens southwards. Return to the clear east-west lane before turning.
            int x = (int)trail.X, y = (int)trail.Y;
            int lane = WhiteStoneTrail.StoneY, end = WhiteStoneTrail.StoneX-28;
            for (int v = lane; Math.Abs(y-v) > 10; v += Math.Sign(y-lane)*10) RouteDot(2*x,2*v);
            for (int u = end; u >= x; u -= 10) RouteDot(2*u,2*lane);
        }
    }
}
