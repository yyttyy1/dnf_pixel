using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        ForgeTrail trail;
        ForgeTrail.Goal trailGoal;
        ForgeTrail.Line[] trailLines;
        readonly HashSet<string> trailPins = new HashSet<string>();
        bool trailCraftOpen, trailGearOpen;
        int trailPage, trailLinePage;
        string trailSource;

        bool FirstForgeReceipt()
        {
            var reward = game.First.LastReward;
            if (!game.First.Active || game.First.ChapterNode != "C1-01" || reward == null || !game.Cleared ||
                game.Pending || game.Defeated || !game.P.world.worldFlags.Contains("clear:C1-01")) return false;
            var receipt = ForgeTrail.FirstReceipt(game.Service, reward);
            Label(617,192,328,$"经验 +{reward.experience}    Lv.{reward.levelBefore} → Lv.{reward.levelAfter}",small);
            Label(335,240,379,"固定获得",small,31);
            Label(720,240,224,"随机获得",small,31);
            Label(335,271,379,receipt.fixedText,small,58);
            Label(720,271,224,receipt.drawnText,body,58);
            Label(335,333,611,"回镇 → 铃庭公告栏交巡山记录 → 东北工坊查看暮铁长剑",small,36);
            return true;
        }

        void TrailOpen(bool fromCraft)
        {
            forgeRoute = null;
            if (trail?.Service != game.Service) trailPins.Clear();
            if (trail?.Book.Profile != game.P || trail.Service != game.Service)
            {
                var book = forgeBook?.Profile == game.P ? forgeBook : new ForgeBook(game.Service);
                trail = new ForgeTrail(game.Service, book);
                trailPins.RemoveWhere(k => !trail.Goals.Any(g => g.Key == k && g.PinAllowed));
            }
            trailCraftOpen = fromCraft;
            trailGearOpen = !fromCraft;
            var step = fromCraft ? null : ForgeStep();
            var goal = fromCraft ? trail.Goals[craft.Index] : trail.Goals.FirstOrDefault(g =>
                g.Row.Def.id == forgeRow.Def.id && g.Step == step);
            TrailSelect(goal);
            trailPage = (goal?.Index ?? 0) / 8;
        }

        void TrailSelect(ForgeTrail.Goal goal)
        {
            trailGoal = goal;
            trailLines = goal == null ? Array.Empty<ForgeTrail.Line>() : trail.Plan(goal, trailPins);
            var focus = trailLines.FirstOrDefault(l => l.Missing > 0) ?? trailLines.FirstOrDefault();
            trailSource = focus?.Id ?? goal?.Row.Def.id ?? forgeRow.Def.id;
            trailLinePage = Math.Max(0, Array.IndexOf(trailLines, focus)) / 4;
        }

        bool DrawTrail(bool fromCraft)
        {
            if (!(fromCraft ? trailCraftOpen : trailGearOpen)) return false;
            if (trail.Service != game.Service || trail.Book.Profile != game.P || game.InRoom || game.Pending)
            { trailCraftOpen = trailGearOpen = false; return false; }
            if (forgeText == null)
            {
                forgeText = Style(16,Ivory);
                forgeText.wordWrap = false;
                forgeText.clipping = TextClipping.Clip;
                forgeTiles = Resources.Load<Texture2D>("P4/forge/items");
            }
            if (fromCraft) GUI.BeginGroup(new Rect(190,135,900,450));
            try { if (forgeRoute == null) TrailBody(fromCraft); else DrawForgeRoute(fromCraft); }
            finally { if (fromCraft) GUI.EndGroup(); }
            return true;
        }

        void TrailBody(bool fromCraft)
        {
            ForgeFill(new Rect(0,0,900,450),new Color32(24,28,44,255));
            ForgeLabel(new Rect(9,4,216,31),$"留料目标  ·  已钉 {trailPins.Count}",18,Gold);
            for (int i = trailPage * 8; i < Math.Min(trailPage * 8 + 8,trail.Goals.Length); i++)
            {
                var goal = trail.Goals[i];
                int y = 39 + i % 8 * 41;
                if (ForgeButton(new Rect(7,y,150,37),goal.Name,trailGoal == goal))
                { TrailSelect(goal); return; }
                bool pinned = trailPins.Contains(goal.Key);
                string mark = pinned ? "摘下" : goal.Done ? "完成" : goal.Owned ? "持有" : goal.PinAllowed ? "钉住" : "禁用";
                if (ForgeButton(new Rect(161,y,60,37),mark,pinned,goal.PinAllowed))
                {
                    if (pinned) trailPins.Remove(goal.Key); else trailPins.Add(goal.Key);
                    TrailSelect(trailGoal);
                    return;
                }
            }
            int pages = (trail.Goals.Length + 7) / 8;
            if (ForgeButton(new Rect(7,373,73,32),"上页",false,trailPage > 0)) trailPage--;
            ForgeLabel(new Rect(82,373 - TownFrames.ButtonTextLift(16),65,32),$"{trailPage+1}/{pages}",16,Ivory,true);
            if (ForgeButton(new Rect(148,373,73,32),"下页",false,trailPage + 1 < pages)) trailPage++;
            if (ForgeButton(new Rect(7,410,214,34),"返回原页"))
            { trailCraftOpen = trailGearOpen = false; return; }

            var selected = trailGoal;
            var row = selected?.Row ?? forgeRow;
            ForgeLabel(new Rect(237,4,192,31),selected?.Name ?? row.Def.name,18,Gold);
            ForgeLabel(new Rect(430,4,324,31),"穿戴   " + (selected?.Wear ?? ForgeTrail.Wear(row)),16,Ivory);
            if (selected != null && ForgeButton(new Rect(757,5,134,31),fromCraft ? "查看工艺" : "查看装备",true))
            {
                if (fromCraft) CraftOpen(selected.Index);
                else ForgeSelect(forgeBook.Rows.Single(r => r.Def.id == row.Def.id));
                trailCraftOpen = trailGearOpen = false;
                return;
            }
            if (selected != null) TrailTable(selected);
            else ForgeLabel(new Rect(237,41,644,48),"没有制作配方 · 可从左侧选一件装备试算留料。",16,ForgeMuted);
            TrailSources();
            ForgeLabel(new Rect(237,412,511,30),trail.CordNote(),15,Gold);
            if (ForgeButton(new Rect(747,410,144,34),"追料与交付地图",true)) ShowForgeRoute(selected);
        }

        void TrailTable(ForgeTrail.Goal goal)
        {
            string action = goal.Step == null ? "制作" : "升阶";
            string status = goal.Blocked ?? "可" + action;
            ForgeLabel(new Rect(237,37,530,28),$"{action} Lv.{goal.Level} · {CraftBlueprint(goal.Blueprint)} · {status}",
                16,goal.Blocked == null ? Jade : ForgeRose);
            if (ForgeButton(new Rect(757,38,134,28),"查成品来源",trailSource == goal.Row.Def.id)) trailSource = goal.Row.Def.id;
            var cols = new[] { "库存", "本次", "拟扣", "耗后", "另留", "合计", "还差" };
            ForgeLabel(new Rect(238,66,146,28),"点材料查来源",15,ForgeMuted);
            for (int i = 0; i < cols.Length; i++)
                ForgeLabel(new Rect(407+i*69,66,69,28),cols[i],15,ForgeMuted,true);
            for (int i = trailLinePage*4; i < Math.Min(trailLinePage*4+4,trailLines.Length); i++)
            {
                var line = trailLines[i];
                int y = 95+i%4*30;
                if (ForgeButton(new Rect(237,y,162,28),line.Name,line.Id == trailSource)) trailSource = line.Id;
                var values = new[] { line.Stock, line.ThisCost, line.Pay, line.Remaining, line.Others, line.Total, line.Missing };
                for (int n=0; n<values.Length; n++)
                {
                    bool deficit = n == 6 && line.Missing > 0;
                    string amount = n == 3 && line.Stock < line.Pay ? "不足" : values[n].ToString();
                    ForgeLabel(new Rect(407+n*69,y,69,28),amount,16,deficit ? ForgeRose : n == 3 ? Jade : Ivory,true);
                }
            }
            bool more = trailLines.Length > 4;
            string hint = trailLines.Any(l => l.Credit > 0) ? "拟扣已减旧炉抵扣；另留按原价估算，下笔重新核对。" :
                "试算本次＋其他钉选各一件，不锁库存。换角或退出后清空。";
            ForgeLabel(new Rect(237,216,more ? 519 : 658,27),hint,15,ForgeMuted);
            if (more && ForgeButton(new Rect(757,216,134,27),$"材料 {trailLinePage+1}/{(trailLines.Length+3)/4} ›"))
            {
                trailLinePage = (trailLinePage+1) % ((trailLines.Length+3)/4);
                trailSource = trailLines[trailLinePage*4].Id;
            }
        }

        void TrailSources()
        {
            var sources = trail.Sources(trailSource);
            ForgeFill(new Rect(232,248,662,161),new Color32(35,44,63,255));
            string name = game.Service.Catalog.Item(trailSource).name;
            int remaining = sources.Where(s => s.CanStillEarn).Sum(s => s.Fixed);
            string total = sources.Any(s => s.CanStillEarn) ? $"未领固定 {remaining}" : "没有剩余首胜来源";
            ForgeLabel(new Rect(238,248,325,30),$"{name}  ·  {total}",16,Gold);
            ForgeLabel(new Rect(556,248,334,30),"每房只发一次 · 随机抽取不计入保底",15,ForgeMuted);
            if (sources.Length == 0)
            {
                string origin = (trailSource == "worn_sword" || trailSource == "worn_staff") ? "启程时获得" : "无首胜直掉 · 由工坊制作";
                ForgeLabel(new Rect(239,284,639,46),origin,16,Ivory);
                return;
            }
            ForgeLabel(new Rect(238,277,191,25),"地区 / 房间",15,ForgeMuted);
            ForgeLabel(new Rect(430,277,48,25),"固定",15,ForgeMuted,true);
            ForgeLabel(new Rect(478,277,90,25),"随机",15,ForgeMuted,true);
            ForgeLabel(new Rect(576,277,314,25),"领取状态 / 前置",15,ForgeMuted);
            for (int i = 0; i < sources.Length; i++)
            {
                var s = sources[i];
                int y = 303+i*26;
                var tint = s.CanStillEarn ? Ivory : ForgeMuted;
                ForgeLabel(new Rect(238,y,191,26),s.Region+" · "+s.Room,15,tint);
                ForgeLabel(new Rect(430,y,48,26),s.Fixed == 0 ? "—" : "×"+s.Fixed,15,tint,true);
                ForgeLabel(new Rect(478,y,90,26),s.Random == "" ? "—" : s.Random,15,tint,true);
                ForgeLabel(new Rect(576,y,314,26),s.State,14,tint);
            }
        }
    }
}
