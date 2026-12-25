using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.SoloTrial;
using static System.Console;

namespace M4.ManualRoute;

public sealed partial class Town
{
    readonly ProgressionService service;
    readonly WorldService world;
    readonly AdventureSession first;
    readonly ChapterRoute region;
    readonly TrialGate trial;
    readonly Cue[] cues;
    readonly RouteRow[] routes;
    readonly RewardRow[] ledger;
    readonly Dictionary<string, string> hints;
    CombatConfig Config => service.Catalog.Config;
    GameProfile P => service.Profile; // 每次成功提交都会替换 Profile。
    bool closing;

    Town(string save, string json, RewardRow[] rewards, RouteRow[] plans, RegionLink[] regions,
        NodeLink[] nodes, string[] tips, TrialRules rules, Cue[] cues)
    {
        var data = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json),
            new JsonSerializerOptions { IncludeFields = true });
        service = new ProgressionService(data, new ProfileStorage(save));
        WriteLine($"暮铃镇 · 分章手操 | 隔离档 {Path.GetFileNameWithoutExtension(save)} | {service.LoadMessage}");
        ledger = rewards;
        routes = plans;
        hints = nodes.Select((n, i) => (n.NodeId, tip: tips[i])).ToDictionary(p => p.NodeId, p => p.tip);
        world = new WorldService(service);
        first = new AdventureSession(data, service, true, world);
        if (!first.OpenChapter(ledger.Where(r => r.RewardId.StartsWith("c1_")).ToArray(), routes,
            new ChapterRoomAdapter(), Array.Empty<string>(), out string reason)) throw new IOException(reason);
        region = RegionalClaims.Open(service, regions, nodes, ledger,
            (id, branch) => battle = ChapterBattle.Start(service, id, branch));
        this.cues = cues;
        trial = new TrialGate(service, region, data, rules, cues);
    }

    public static void Play(string save, string json, RewardRow[] rewards, RouteRow[] plans, RegionLink[] regions,
        NodeLink[] nodes, string[] tips, TrialRules rules, Cue[] cues)
    {
        var town = new Town(save, json, rewards, plans, regions, nodes, tips, rules, cues);
        while (!town.closing) town.Map();
        WriteLine("已退出。下次从最近一次成功结算或整备继续，战斗残局不保留。");
    }

    string Read(string prompt)
    {
        Write(prompt + " > ");
        var text = ReadLine()?.Trim().ToUpperInvariant();
        if (text == null || text == "Q") closing = true;
        return closing ? "Q" : text;
    }

    bool Confirm(string text) => Read(text + "  [Y] 确认 / 其他键取消") == "Y";
    static string Request() => "town:" + Guid.NewGuid().ToString("N");
    static int Index(string text, int count) => int.TryParse(text, out int n) && n > 0 && n <= count ? n - 1 : -1;

    void Map()
    {
        var options = new List<(string text, Action select)>();
        string route = P.world.landmarkChoice == "unselected" ? "standard" : P.world.landmarkChoice;
        string road = route == "bridge" ? "桥路" : route == "clock" ? "钟路" : "山道";
        WriteLine($"\n暮铃镇 · {road}   Lv.{P.level}  经验 {P.experience}   首通 {P.encounterCounter}   {Preset.name}  背包 {P.inventory.Count}/{P.inventoryCapacity}");
        if (region.PendingNode != null)
        {
            WriteLine("待结算：" + region.Message + "（退出将失去未提交的本次结果）");
            options.Add(("重试结算 " + region.PendingNode, () => { region.RetrySettlement(); WriteLine(region.Message); region.ReturnToTown(); }));
        }
        else
        {
            var next = routes.Where(r => r.Route == route).OrderBy(r => r.Step).FirstOrDefault(r => !P.claimedRewards.Contains(r.RewardId));
            if (next != null) FirstOptions(options, next);
            else LaterOptions(options);

            // 勘察补领经验不等于两次实战首通。允许按山道顺序回来拿首次掉落。
            if (route != "standard" && P.claimedRewards.Contains("c1_q03_tower_route"))
            {
                var missing = routes.Where(r => r.Route == "standard" && r.Trigger.StartsWith("clear:") &&
                    P.claimedRewards.Contains(r.RewardId) && !world.HasFlag(r.Trigger)).OrderBy(r => r.Step).FirstOrDefault();
                if (missing != null) options.Add(("回山道补打 " + Room(missing) + " · 首通掉落，无重复经验", () => FirstFight(missing)));
            }
        }
        for (int i = 0; i < options.Count; i++) WriteLine($"  {i+1}. {options[i].text}");
        string input = Read("选编号 | W 工坊  E 装备  P 预设  K 技能  Q 退出");
        if (input == "W") Workshop();
        else if (input == "E") Equipment();
        else if (input == "P") Presets();
        else if (input == "K") Skills();
        else
        {
            int selected = Index(input, options.Count);
            if (selected >= 0) options[selected].select();
        }
    }

    string Room(RouteRow row) => row.Trigger[6..] + " " + Config.chapterRooms.Single(r => r.nodeId == row.Trigger[6..]).name;

    void FirstOptions(List<(string, Action)> options, RouteRow row)
    {
        if (row.Trigger.StartsWith("clear:")) options.Add(("出发 · " + Room(row), () => FirstFight(row)));
        else
        {
            string task = row.Trigger switch {
                "claim:patrol_report" => "交回巡山记录", "claim:slope_survey" => "回报碎石坡落点",
                "claim:tower_route" => "提交哨塔勘察", "claim:route_survey" => "提交捷径勘察（只补经验，掉落须回山道实战）",
                "claim:tower_briefing" => "领取旧门作战简报", "claim:chapter_close" => "交付旧门委托，前往矿区",
                _ => row.Trigger };
            var ids = routes.Where(r => r.Route == row.Route && r.Trigger == row.Trigger).Select(r => r.RewardId);
            int xp = ledger.Where(r => ids.Contains(r.RewardId) && !P.claimedRewards.Contains(r.RewardId)).Sum(r => r.XP);
            options.Add(($"{task} · {xp} 经验", () => {
                if (Confirm(task)) WriteLine(first.ClaimChapter(row.Route, row.Trigger, Request()).Message);
            }));
        }
        if (row.Trigger != "clear:C1-02") return;
        foreach (string id in new[] { "bridge", "clock" })
        {
            var preview = world.PreviewRepair(id);
            if (preview.CanConfirm) options.Add(($"修复{preview.Title} · {preview.Consequence}", () => {
                if (Confirm(preview.Cost + "；两路只能修一处")) WriteLine(world.Repair(id, Request()).Message);
            }));
        }
    }

    void LaterOptions(List<(string, Action)> options)
    {
        var map = region.Options;
        if (map.LockedReason.Length > 0) WriteLine(map.LockedReason);
        foreach (var step in map.Main.Concat(map.Side))
        {
            string text = step.Action switch {
                ChapterAction.Fight => "出发", ChapterAction.Choose => "选路（互斥）", ChapterAction.Resolve => "支线",
                ChapterAction.Deliver => "交付委托", _ => "挑战" };
            string tip = step.Action == ChapterAction.Deliver ? "" : hints.GetValueOrDefault(step.NodeId);
            options.Add(($"{text} · {step.NodeId} {step.Name} {tip}", () => Visit(step)));
        }
    }

    void Visit(ChapterStep step)
    {
        if (step.Action == ChapterAction.EnterTrial)
        {
            if (trial.Enter((ulong)P.seed)) Fight(Mode.Trial);
            else WriteLine("暂不能挑战试炼，请检查章末委托与装配。");
            return;
        }
        if (!region.Enter(step.NodeId)) { WriteLine("当前路线已变化，请重新选择。"); return; }
        if (step.Action == ChapterAction.Fight) { Fight(Mode.Region); return; }
        if (Confirm(step.Name + " · 确认交互并领取奖励"))
        {
            bool ok = region.OnInteraction(step.NodeId, step.Trigger);
            WriteLine(region.Message);
            if (ok) WriteLine(region.Options.Changes.GetValueOrDefault(step.NodeId));
        }
        region.ReturnToTown();
    }

    void FirstFight(RouteRow row)
    {
        if (!first.EnterChapter(row.Route, row.Trigger[6..], out string reason)) { WriteLine(reason); return; }
        battle = first.Battle;
        Fight(Mode.First);
    }
}
