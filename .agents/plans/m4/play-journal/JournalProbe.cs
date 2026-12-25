// Test only. Use the same pilot and gear operations as unity-join. No progress injection.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

public sealed class JournalProbe
{
    readonly CombatConfig config;
    readonly string folder;
    readonly string[] operations;
    M4Game ui;
    Campaign game => ui.game;
    int checks;

    JournalProbe(CombatConfig config, string folder, string[] operations)
    {
        this.config = config;
        this.folder = folder;
        this.operations = operations;
        Directory.CreateDirectory(folder);
        Load();
    }
    void Check(bool ok, string reason)
    {
        if (!ok) throw new Exception($"{reason} / {game.Objective} / {game.Message}");
    }
    void Load()
    {
        var campaign = new Campaign(config,Path.Combine(folder,"save.json"));
        campaign.Signal = _ => {};
        ui = new M4Game(campaign,new InputRouter(new InputSettingsStore(Path.Combine(folder,"input.json"))));
    }
    void Choose(string name)
    {
        int index = game.Options.FindIndex(o => o.name.Contains(name));
        Check(index >= 0,"Not offered: " + name);
        for (int i = 0; i < game.Options.Count && game.Selected != index; ++i) ui.Press(InputKey.DownArrow);
        Check(index == game.Selected,"Selection");
        ui.Press(ui.keys.Profile.GetKey(InputActionId.Interact));
    }
    string Snapshot() => ProfileCodec.Encode(game.P) + string.Join("|",Directory.GetFiles(folder).OrderBy(f=>f)
        .Select(f => f + File.GetLastWriteTimeUtc(f).Ticks + Convert.ToBase64String(File.ReadAllBytes(f))));

    string Inspect(int chapter = 0)
    {
        var before = Snapshot();
        var actions = game.Options.ToArray();
        var selected = game.Selected;
        var message = game.Message;
        ui.Draw("冒险手记");
        Check(ui.tab == 4,"Journal closed");
        string text = ui.Draw(chapter == 0 ? null : "第" + "一二三四"[chapter-1] + "章");
        Check(actions.All(a => text.Contains(a.name)),"Missing town option: " + text);
        foreach (var key in new[]{InputKey.Z,InputKey.Q,InputKey.F5,InputKey.LeftArrow,InputKey.DownArrow})
            ui.Press(key);
        Check(ui.tab == 4 && ui.Draw() == text,"Journal changed after input");
        if (++checks % 2 == 0) ui.Draw("返回"); else ui.Press(InputKey.Escape);
        ui.Press(); // no buffered confirmation after closing
        Check(ui.tab == 0 && !game.InRoom && !game.Pending && message == game.Message &&
            game.Options.SequenceEqual(actions) && game.Selected == selected && Snapshot() == before,
            "Journal changed route, profile or files");
        return text;
    }

    void Prepare(string node)
    {
        var service = game.Service;
        foreach (var op in operations.Where(x=>x.StartsWith(node+":")))
        {
            var parts = op.Split(':');
            string id = parts[2];
            if (parts[1] == "craft") Check(service.Craft(id,op).Ok,op);
            else if (parts[1] == "equip") Check(service.Equip(parts[3],service.Catalog.Item(id).slot).Ok,op);
            else if (parts[1] == "ascend") Check(service.Ascend(CombatBuildFactory.ActivePreset(game.P).Get("shoulder"),id,op).Ok,op);
            else
            {
                var slot = Enum.Parse<InputActionId>(parts[1]);
                Check(game.SetSkill(slot,game.P.skillLoadout.Resolve(slot,service.CreateBuild()),id),op);
            }
        }
    }
    void Fight(string id)
    {
        Prepare(id);
        Choose(id);
        Check(game.Running && game.Battle.EncounterId == id,"Not fighting: " + id);
        for (int t=0; t<21600 && game.Running; ++t)
        {
            var c = BattlePilot.Next(game.Battle,t);
            ui.Press(c.BasicAttack ? InputKey.X : c.Guard ? InputKey.D : c.Break ? InputKey.S :
                c.Chase ? InputKey.A : c.Jump ? InputKey.C : InputKey.None,c.Horizontal,c.Depth);
        }
        Check(game.Cleared,"Failed " + id);
        ui.Press(ui.keys.Profile.GetKey(InputActionId.Interact));
        Check(!game.InRoom && game.P.world.worldFlags.Contains("clear:"+id),"Clear evidence");
    }

    void MainRoute()
    {
        var fresh = Inspect();
        Check(fresh.Contains("第一章 · 当前") && fresh.Contains("第四章 · 未到达") &&
            !new[]{"C1-02","守门人","点灯人","第七班","迟归渡口","无名星位","修桥"}.Any(fresh.Contains),"Spoiled first page");
        for (int i=0; i<36; ++i)
        {
            string title = game.Options[0].name;
            string node = title.Split(' ')[0];
            if (title.Contains("出发")) Fight(node); else Choose(title);
            Load();
            string text = Inspect();
            Check(game.P.claimedRewards.Count(r => !r.Contains("_h01_")) == i+1,"Main claims");
            if (title.Contains("出发")) Check(text.Contains("实战已通关 · 待交付"),"Premature delivery: " + text);
            if (title.Contains("选路")) Check(text.Contains("已选路 · 已领") && !text.Contains(node.Substring(0,3)+"B"),"Branch evidence");
            if (node == "C2-03") Check(title.Contains("交付") ? text.Contains("第七班") && text.Contains("可调查") :
                !text.Contains("第七班") && !text.Contains("班次牌"),"Mine rumor");
            if (node == "C3-03" && title.Contains("交付")) Check(text.Contains("无灯船号") && !text.Contains("迟归渡口") &&
                !text.Contains("缆绳") && text.Contains("精挡反击") && text.Contains("旋风双扫"),"Early ferry or missing drills");
            if (node == "C3-04" && title.Contains("出发")) Check(!text.Contains("迟归渡口"),"Ferry before delivery");
            if (node == "C4-03") Check(title.Contains("交付") ? text.Contains("无名星位") && text.Contains("可调查") :
                !text.Contains("无名星位") && !text.Contains("暗点"),"Star rumor");
        }
        Check(game.P.level == 90 && game.P.encounterCounter == 16 && Inspect().Contains("可挑战"),"Trial offer");
        Check(ui.keys.Assign(InputActionId.Interact,InputKey.Q).Changed,"Rebind");
        for (int i=1; i<=4; ++i)
        {
            var chapter = Inspect(i);
            Check(chapter.Contains("实战首胜  4/4") && chapter.Contains("委托完成  5/5"),"Chapter count");
            if (i == 1) continue;
            string name = new[]{"第七班","迟归渡口","无名星位"}[i-2];
            Check(chapter.Contains(name + "    可补做"),"Missing side: " + name);
            Choose(name);
            Load();
            Check(Inspect(i).Contains(name + " · 已领") && !game.Options.Any(o => o.name.Contains(name)),"Side receipt");
        }
        Console.WriteLine($"PASS 16 real wins, 36 deliveries/choices/wins with reload, 3 late investigations, drills, rumor gates, {checks} journal visits including remapped Q");
    }

    void Shortcut(bool clock)
    {
        Fight("C1-01");
        Choose("交巡山记录");
        Check(Inspect().Contains("只能选其一"),"Choice");
        Choose(clock ? "修复钟楼" : "修复断桥");
        ui.Press(InputKey.DownArrow);
        Check(Inspect().Contains("确认修复") && game.Selected == 1 && game.P.world.landmarkChoice == "unselected","Confirm leaked");
        Choose("确认修复");
        Load();
        Check(Inspect().Contains(clock ? "钟楼已修 · 本局不能修桥" : "断桥已修 · 本局不能修钟楼"),"Repair lock");
        Choose("勘察");
        var survey = Inspect();
        Check(survey.Contains("实战首胜  1/4") && survey.Contains("委托完成  3/5") && survey.Contains("勘察已领经验 · 可补打") &&
            survey.Contains("勘察已领经验 · 待补前一战"),"Survey evidence: " + survey);
        Choose("简报");
        Fight("C1-04");
        Choose("交付首章");
        Load();
        Check(Inspect(1).Contains("实战首胜  2/4") && Inspect().Contains("第二章 · 当前"),"Chapter handoff");
        int claims = game.P.claimedRewards.Count;
        Fight("C1-02");
        Check(Inspect(1).Contains("实战首胜  3/4") && !Inspect(1).Contains("待补前一战"),"First replay");
        Fight("C1-03");
        Load();
        var complete = Inspect(1);
        Check(complete.Contains("实战首胜  4/4") && !complete.Contains("可补打") && game.P.claimedRewards.Count == claims,"Replay");
        Console.WriteLine($"PASS {game.P.world.landmarkChoice}: confirmation protected, survey only, 2/4 wins at chapter close, backfill to 4/4, {checks} journal visits");
    }

    public static void Run(string folder, string json, string[] operations)
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json), new JsonSerializerOptions { IncludeFields = true });
        new JournalProbe(config,Path.Combine(folder,"standard"),operations).MainRoute();
        foreach (bool clock in new[]{false,true})
            new JournalProbe(config,Path.Combine(folder,clock ? "clock" : "bridge"),Array.Empty<string>()).Shortcut(clock);
    }
}
