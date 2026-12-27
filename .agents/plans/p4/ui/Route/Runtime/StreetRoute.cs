using System;
using DnfPixel.World;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        // The gate lists the graph's main actions in order before any side offers. A pinned B
        // must not leave A selected. Only move the cursor; pressing confirm is always separate.
        void RouteHighlightGate(JournalTask task)
        {
            if (task?.Site != "gate" || !task.CanTrack || !SiteRoutes) return;
            int choice = task.Category == JournalGroup.Rumor ? PatrolOffer :
                route.Options.Main.FindIndex(s => s.Action == ChapterAction.Choose && s.NodeId == task.Id);
            if (choice >= 0) SelectSiteRow(choice);
        }
    }

    // A projection only: choosing, paying, walking and transferring remain with their original owners.
    internal readonly struct StreetRoute
    {
        internal readonly string Id, Site, Title, Arrival;
        internal readonly bool Manual;
        internal readonly int Bounty;

        internal StreetRoute(Campaign game, WorldDriver world)
        {
            this = default;
            if (!game.Walking || world.AtQuay || world.TravelOpen) return;
            if (game.TrackedSite != null)
            {
                var rumor = game.Rumors.Chapter(game.TrackedChapter);
                Site = rumor.Site; Id = "rumor:" + game.TrackedChapter;
                Title = "引路 · " + rumor.Name; Manual = true;
                Arrival = rumor.Done ? "回看传闻" : "调查线索";
                return;
            }
            if (world.Destination >= 0)
            {
                Site = "south_ring"; Id = QuayMap.Ids[world.Destination]; Manual = true;
                Title = "经南街阵 · " + QuayMap.Names[world.Destination];
                Arrival = "确认前往候钟埠";
                return;
            }
            var task = game.JournalLead;
            if (task == null)
            {
                Title = game.Ended ? "主线已完成 · 可在任务手记查看补遗" : game.Objective;
                return;
            }
            Manual = game.HasJournalPin;
            Site = task.Site; Id = task.Id;
            Title = (Manual ? "追踪 · " : "主线 · ") + task.Title;
            if (Site == "atlas") { Bounty = task.Chapter; return; }
            if (Site == "gate" && Id.Length == 4 && (Id.EndsWith("-A",StringComparison.Ordinal) || Id.EndsWith("-B",StringComparison.Ordinal)))
            {
                if (!Manual) Title = "主线 · 分岔路口，二选一";
                Arrival = Manual ? "选择 " + Id + " · 仅选一路" : "对比两条路线再选";
                return;
            }
            Arrival = Site switch {
                "notice_board" => "选手记下方的委托",
                "bridge" or "clock" => "两处只能修一处",
                "gate" when Id == ChapterGraph.Trial => "山门 → 标路双钟院",
                "gate" when game.GateLead => "进前场，走到东侧白石",
                "gate" when Id == "C1-04" && game.P.world.landmarkChoice == "bridge" => "选哨塔侧路",
                "gate" when Id == "C1-04" && game.P.world.landmarkChoice == "clock" => "选钟楼旧门",
                "gate" when task.Category == JournalGroup.Rumor && game.PatrolOffer >= 0 =>
                    $"补打 · 第{game.PatrolOffer/Campaign.TownRows+1}页第{game.PatrolOffer%Campaign.TownRows+1}项",
                "gate" => "查看出发选项",
                "cracked_wall" => "前往旧塔调查",
                _ => "调查线索"
            };
        }

        internal static bool ClearOfHero(int x, int y, int footX, int footY)
        {
            // Includes the outline of a 12 x 9 marker. A route can double back around a wall.
            int left = footX - TownMotion.FootX*2, top = footY - TownMotion.FootY*2;
            return x+6 <= left || x-6 >= left+2*TownMotion.DrawWidth || y+5 <= top || y-4 >= top+2*TownMotion.DrawHeight;
        }
    }
}
