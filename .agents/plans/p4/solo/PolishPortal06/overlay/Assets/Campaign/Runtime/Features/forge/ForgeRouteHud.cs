using System;
using System.Linq;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        ForgeRoute forgeRoute;
        static readonly string[] RouteKeepsakes = { "rail_core", "tide_core", "dial_core" };

        // A town rumour may open a material directly (e.g. the seventh shift -> rail_copper).
        // Keep the original workshop confirmation screen authoritative.
        bool OpenForgeMaterialMap(string itemId)
        {
            if (!game.Walking || forgeTicket != null || craft?.Request != null ||
                !config.recipes.Any(r => r.materialCosts.Any(c => c.itemId == itemId))) return false;
            if (forgeBook?.Profile != game.P) ForgeReload();
            TrailOpen(false);
            ShowForgeRoute(ForgeRoute.ForMaterial(trail, itemId));
            trailSource = itemId;
            SetAtlas(AtlasPage.Forge);
            return true;
        }

        void ShowForgeRoute(ForgeTrail.Goal goal)
        {
            if (goal != trailGoal)
            {
                TrailSelect(goal);
                trailPage = goal.Index / 8;
            }
            forgeRoute = new ForgeRoute(game, trail, goal, forgeRow, trailLines);
        }

        void DrawForgeRoute(bool fromCraft)
        {
            var map = forgeRoute;
            var goal = map.Goal;
            ForgeFill(new Rect(0,0,900,450),new Color32(24,28,44,255));
            ForgeTile(map.Entry.Def.id,10,5,42);
            ForgeLabel(new Rect(59,6,225,41), goal?.Name ?? map.Entry.Def.name,19,Gold);
            for (int i = 0; i < RouteKeepsakes.Length; i++)
            {
                string id = RouteKeepsakes[i];
                var target = ForgeRoute.ForMaterial(trail, id);
                if (target != null && ForgeButton(new Rect(287+202*i,7,198,38),
                    game.Service.Catalog.Item(id).name + " → " + target.Name, goal == target))
                { ShowForgeRoute(target); return; }
            }

            Panel(6,52,464,393);
            Panel(478,52,416,393);
            guideTip ??= Style(17,Jade);
            var site = Array.Find(mapSites, s => s.id == map.Site);
            if (site.id != null)
            {
                GuideMapTo(site.id,site.x,site.y);
                string key = keys.Profile.GetKey(InputActionId.Interact) == InputKey.None ? "点击互动提示" :
                    "按 " + Key(InputActionId.Interact) + " 互动";
                string walk = guidePath.Points.Count == 1 ? "已到附近" : guidePath.Points.Count > 1 ? "沿金线到旗旁" : "靠近地标";
                ForgeLabel(new Rect(16,314,443,29),site.id == "gate" ? "南门" : $"下一步 · {site.name}    {walk}，{key}",16,Jade);
            }
            else
            {
                ForgeTile(map.Entry.Def.id,190,132,96);
                ForgeLabel(new Rect(18,241,438,42),"暂无可指引的固定来源",17,ForgeMuted,true);
            }
            ForgeLabel(new Rect(16,346,444,32),map.Action,18,Gold);
            Label(16,378,444,map.Detail,guideTip,60);

            string blueprint = goal == null ? "无制作配方" : CraftBlueprint(goal.Blueprint);
            int level = goal?.Level ?? map.Entry.Def.requiredLevel;
            ForgeLabel(new Rect(486,59,399,30),$"Lv.{game.P.level} / 需要 {level}    {blueprint}",16,Gold);
            int y = 93;
            foreach (var part in map.Parts)
            {
                ForgeFill(new Rect(485,y,402,27),new Color32(35,48,68,255));
                ForgeTile(part.Item,488,y+1,25);
                string extra = part.Others == 0 ? "" : $"   另留 {part.Others} · 合缺 {part.Short}";
                ForgeLabel(new Rect(518,y,368,27),$"{part.Name}   有 {part.Stock} / 需 {part.Pay} / 缺 {part.Missing}{extra}",15,
                    part.Missing > 0 ? ForgeRose : Jade);
                y += 28;
                foreach (var room in part.Rooms)
                {
                    bool draw = room.Fixed == 0;
                    string count = draw ? "随机" : "×" + room.Fixed;
                    string state = !room.CanStillEarn ? (draw ? "机会已用" : "已领") : room.Backfill ? "待补打" : "未领";
                    ForgeLabel(new Rect(489,y,314,25),$"{room.Node}  {room.Region} · {room.Room}  {count}",15,
                        room.CanStillEarn ? Ivory : ForgeMuted);
                    ForgeLabel(new Rect(802,y,84,25),state,15,room.CanStillEarn ? Gold : ForgeMuted,true);
                    y += 26;
                }
            }

            ForgeLabel(new Rect(486,338,396,27),"每房首胜只领一次 · 钉选仅试算，不扣材料",15,ForgeMuted);
            if (goal != null)
            {
                bool pinned = trailPins.Contains(goal.Key);
                string pin = pinned ? "摘下" : goal.PinAllowed ? "钉住目标" : "已持有";
                if (ForgeButton(new Rect(486,367,191,33),pin,pinned,goal.PinAllowed))
                {
                    if (pinned) trailPins.Remove(goal.Key); else trailPins.Add(goal.Key);
                    TrailSelect(goal);
                    ShowForgeRoute(goal);
                    return;
                }
            }
            var nextPin = trail.Goals.Where(g => g != goal && trailPins.Contains(g.Key))
                .OrderBy(g => g.Index > (goal?.Index ?? -1) ? 0 : 1).FirstOrDefault();
            if (ForgeButton(new Rect(685,367,201,33),$"下个钉选 · 共 {trailPins.Count} 件",false,nextPin != null))
            { ShowForgeRoute(nextPin); return; }
            if (ForgeButton(new Rect(486,405,191,34),"返回留料清单")) { forgeRoute = null; return; }
            string action = map.Previous != null ? "查前置" : fromCraft ? "查看工艺" : "查看装备";
            if (ForgeButton(new Rect(685,405,201,34),action,true))
            {
                if (map.Previous != null) { ShowForgeRoute(map.Previous); return; }
                if (fromCraft) CraftOpen(goal.Index);
                else ForgeSelect(forgeBook.Rows.Single(r => r.Def.id == map.Entry.Def.id));
                trailCraftOpen = trailGearOpen = false;
                forgeRoute = null;
            }
        }
    }
}
