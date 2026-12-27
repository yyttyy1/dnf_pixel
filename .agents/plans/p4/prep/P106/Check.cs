using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Input;
using DnfPixel.P102;
using DnfPixel.P103;
using DnfPixel.P106;
using static DnfPixel.Input.InputActionId;

// Minimal host for recording the actual StoneHud partial class without Unity.
namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        sealed class TrailState { internal bool Active {get;set;} }
        sealed class State
        {
            internal bool InRoom, Pending, Cleared;
            internal TrailState Trail = new();
            internal object Party;
            internal bool Departing;
        }
        readonly State game = new(), world = new();
        bool danger;
        readonly int PauseCount = 4;
        int pauseRow, fences;
        string click, NavHelp = "↑ ↓ 选择     Z 确认     Esc 返回";
        void Fence() => ++fences;
        void Panel(int x, int y, int w, int h) { }
        void Label(int x, int y, int w, string txt, string style, int h) { }
        readonly string title = "title", small = "small";
        bool Button(int x, int y, int w, string txt, bool selected) => click == txt;
        internal void Probe()
        {
            click = "护石工坊 · 样品";
            foreach (int flag in Enumerable.Range(0,6))
            {
                danger = flag == 0; game.InRoom = flag == 1; game.Pending = flag == 2;
                game.Cleared = flag == 3; world.Party = flag == 4 ? new object() : null; world.Departing = flag == 5;
                Check.Assert(!StonePauseHud() && stoneWorkshop == null, "entry gate");
            }
            world.Departing = false; game.Trail.Active = true;
            Check.Assert(!StonePauseHud(), "trail gate");
            game.Trail.Active = false;
            Check.Assert(StonePauseKey(MoveUp,-1) && pauseRow == PauseCount && StonePauseKey(Interact,0), "mapped open");
            click = "换砂预览";
            Check.Assert(StonePauseHud() && stoneWorkshop.Panel.Pending != null, "HUD quote");
            Check.Assert(StonePauseKey(Pause,0) && stoneWorkshop.Panel.Pending == null, "Esc cancels");
            Check.Assert(StonePauseKey(Pause,0) && stoneWorkshop == null && fences == 4, "Esc returns");
            click = "护石工坊 · 样品";
            Check.Assert(StonePauseHud() && stoneWorkshop != null, "mouse open");
            click = "返回";
            Check.Assert(StonePauseHud() && stoneWorkshop == null, "mouse close");
        }
    }
}

static class Check
{
    static int assertions;
    static readonly List<string> trace = new() {"scope\toperation\tresult"};
    internal static void Assert(bool ok, string reason)
    {
        if (!ok) throw new Exception(reason);
        ++assertions;
    }
    static void Expect(string actual, string expected, string scope, string op)
    {
        Assert(actual == expected, scope + " / " + op + ": expected " + expected + ", got " + actual);
        trace.Add($"{scope}\t{op}\t{actual}");
    }

    static void Capture(StoneWorkshop view, string name)
    {
        var rows = view.Draw("↑ ↓ 选择     Z 确认     Esc 返回");
        File.WriteAllLines(name+".tsv", rows.Select(x =>
            $"{x.X}\t{x.Y}\t{x.W}\t{(x.Id == null ? 0 : x.Focus ? 3 : x.Selected ? 2 : 1)}\t{x.Text}"));
    }

    static void Play(string job)
    {
        using var ui = new StoneWorkshop(samples:true);
        void Button(string id, string expected = "ok")
        {
            ui.Draw("keys");
            Expect(ui.Press(id), expected, job, id);
        }
        void Key(InputActionId key, string result) => Expect(ui.Key(key), result, job, key.ToString());
        if (job == "summoner") Button("job");
        var s = ui.Store.Read();
        string Id(int i) => s.Inventory[i].InstanceId;
        void Pick(int i) => Button("pick:"+Id(i));
        Assert(s.Job == job && s.Inventory.Length == 5 && s.Sand == 1, "seed");
        if (job == "swordsman")
        {
            foreach (string code in new[]{"level","unlearned","unbound","proposal_only"})
            {
                Button("inspect");
                Expect(ui.Panel.Compatibility, code, job, "wave");
            }
        }
        else Expect(ui.Panel.Compatibility, "no_segment", job, "command");
        Pick(0); Button("slot:0:0"); Button("slot:0:1", "duplicate"); Button("grind", "equipped");
        Pick(1); Button("slot:0:1", "same_skill"); Button("slot:1:0"); Button("grind", "referenced");
        Pick(2); Button("slot:0:1"); Button("slot:1:1");
        Pick(3); Button("slot:0:2"); Button("grind", "equipped");
        Button("remove"); Button("slot:0:2"); Pick(3); Button("grind", "incompatible"); Button("slot:0:2");
        Assert(ui.Store.Read().Presets[0].SequenceEqual(new[] {Id(0),Id(2),Id(3)}), "filled row");
        Button("switch:1"); Button("switch:0"); Button("job");
        Assert(ui.Store.Read().Referenced.All(id => id == null), "character isolation");
        Button("job"); Pick(4);
        Capture(ui, job);
        long before = ui.Store.Read().Revision;
        Button("grind"); Button("job", "hidden"); Button("room", "hidden");
        Assert(ui.Panel.Pending.SandAfter == 2 && ui.Panel.Pending.InstanceId == Id(4), "preview instance");
        Capture(ui, job+"-offer");
        Key(Interact, "ok"); // default is cancel, not confirm
        Assert(ui.Store.Read().Revision == before && ui.Panel.Pending == null, "default cancel");
        Button("grind"); Key(MoveRight, "move"); Key(Interact, "ok");
        Assert(ui.Store.Read().Sand == 2 && ui.Store.Read().Inventory.All(x => x.InstanceId != Id(4)), "salvage");
        Button("confirm", "hidden");
        Button("redeem:" + s.Pool[1]); Key(Pause, "ok");
        Button("redeem:" + s.Pool[2]); Button("confirm");
        string fresh = ui.Panel.Selection;
        Assert(ui.Store.Read().Inventory.Single(x => x.InstanceId == fresh).StoneId == s.Pool[2], "redeem");
        Button("redeem:" + s.Pool[0]); Button("confirm");
        Assert(ui.Draw("").Any(c => c.Id == "pick:" + ui.Panel.Selection), "new item visible");
        Button("prev"); Button("next"); Button("redeem:" + s.Pool[1], "no_sand");
        Button("prev"); Button("room"); Button("job", "hidden");
        foreach (var id in new[] {"slot:0:1", "slot:1:2", "remove", "grind", "redeem:"+s.Pool[1]})
        {
            Button(id, "hidden");
            Expect(ui.Panel.Command(id), "locked", job, "direct:"+id);
        }
        var locked = ui.Store.Read();
        Button("cast"); Button("switch:1", "busy"); Button("step"); Button("switch:1");
        Assert(ui.Panel.Remaining(locked) == 3600, "30s");
        Button("step"); Button("resume"); Button("switch:0", "cooling");
        Assert(ui.Panel.Active(locked) == 1 && ui.Panel.Remaining(locked) == 3480, "resume 29s");
        Capture(ui, job+"-room");
        Button("wait"); Button("switch:0");
        Assert(ui.Store.Read().Revision == locked.Revision && locked.Active == 0, "no combat writes");
        Button("room");
        Assert(!ui.Store.Read().Locked && ui.Store.Read().Referenced.SequenceEqual(locked.Referenced), "town restored");
        Key(Pause,"closed"); Key(Interact,"pool_closed");
    }

    static void Transactions()
    {
        using var disabled = new StoneWorkshop();
        Assert(disabled.Closed && disabled.Draw("").Count == 0, "default disabled");
        using var off = new StoneStore("P","A","swordsman");
        using var a = new StoneStore("P","A","swordsman",true,"合成档");
        Expect(a.SeedSamples(),"ok","tx","seed");
        var exchange = new StoneExchange(a,true);
        bool rejected = false;
        try { new StonePanel(off, exchange, true); } catch (ArgumentException) { rejected = true; }
        Assert(rejected, "wrong owner");
        Expect(new StonePanel(off,new StoneExchange(off,true),true).Command("grind"),"pool_closed","tx","store off");
        Expect(new StonePanel(a,exchange).Command("grind"),"pool_closed","tx","panel off");
        Expect(new StonePanel(a,new StoneExchange(a),true).Command("grind"),"pool_closed","tx","exchange off");
        var p = new StonePanel(a,exchange,true);
        void Act(string id, string expected = "ok") => Expect(p.Command(id),expected,"tx",id);
        foreach (string target in new[]{"mock_C", "mock_a", "sample_sword_3", "edge_storm_echo", "iron_ore", "echo_shard"})
            Act("redeem:"+target,"incompatible");
        Act("pick:other", "missing");
        Act("slot:2:0","invalid"); Act("slot:0:3","invalid");
        var first = a.Read();
        Act("grind"); Act("switch:1","modal");
        Expect(a.TrySet(1,1,null,p.Selection),"ok","tx","external reference");
        Act("confirm","referenced");
        Expect(p.Command("slot:0:1",first.Revision),"stale","tx","painted revision");
        Act("redeem:mock_B");
        Expect(a.TrySwitch(1),"ok","tx","external switch");
        Act("confirm","stale");
        Act("redeem:mock_B");
        Expect(a.SetRoom(true),"ok","tx","external lock");
        Act("confirm","locked"); Act("switch:0","locked");
        Expect(a.SetRoom(false),"ok","tx","unlock");
        Act("redeem:mock_B"); var quote = p.Pending;
        var prior = File.ReadAllBytes(a.SavePath);
        using (File.Open(a.LockPath, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None))
        {
            Act("confirm","write_failed");
            Assert(p.Pending == quote && File.ReadAllBytes(a.SavePath).SequenceEqual(prior), "retry identity");
        }
        Act("confirm"); Act("confirm","invalid");
        Expect(exchange.Confirm(quote),"replay","tx","redelivery");
        using var restored = new StoneStore("P","A","swordsman",true,"合成档");
        var state = restored.Read();
        Assert(state.Inventory.Count(x => x.InstanceId == quote.InstanceId) == 1 && state.Sand == 0
            && state.Active == 1 && state.Equipped[1] == first.Inventory[0].InstanceId && state.Receipts.Count == 1,
            "restored persisted state");
    }

    static void Main()
    {
        new DnfPixel.Adventure.M4Game().Probe();
        Play("swordsman"); Play("summoner"); Transactions();
        File.WriteAllLines("trace.tsv", trace);
        Console.WriteLine($"PASS {assertions} assertions, {trace.Count-1} recorded operations");
    }
}
