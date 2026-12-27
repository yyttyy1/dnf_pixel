using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using UnityEngine;
using static DnfPixel.Combat.CombatEventType;

static class Replay
{
    static readonly Dictionary<Sprite, (string kind, string detail, string anchor)> sprites = new();
    static readonly HashSet<(string kind, string detail, string anchor)> observed = new();
    static ChapterSkillFx fx;
    static BattleSimulation b;
    static IEnumerable<SpriteRenderer> Visible => SpriteRenderer.All.Where(r => r.enabled);

    static void Check(bool ok, string reason)
    {
        if (!ok) throw new Exception(reason + " @ " + b.EncounterId + "/" + b.ElapsedMs);
    }

    static void Install(string key, string room)
    {
        string json = File.ReadAllText(key + ".json");
        var sheet = JsonDocument.Parse(json).RootElement;
        int w = sheet.GetProperty("frameWidth").GetInt32(), h = sheet.GetProperty("frameHeight").GetInt32();
        int cols = sheet.GetProperty("columns").GetInt32(), rows = sheet.GetProperty("rows").GetInt32();
        string path = "P4/chapterfx/" + key;
        Resources.Files[path + "-clips"] = new TextAsset { text = json };
        Resources.Files[path] = new Texture2D { key = key, width = cols*w, height = rows*h };
        b.StartEncounter(room);
        int n = Sprite.Created.Count;
        fx.Draw(b);
        foreach (var c in sheet.GetProperty("clips").EnumerateArray())
        {
            int start = c.GetProperty("start").GetInt32(), count = c.GetProperty("count").GetInt32();
            int px = c.GetProperty("pivotX").GetInt32(), py = c.GetProperty("pivotY").GetInt32();
            for (int i = start; i < start + count; i++)
            {
                var s = Sprite.Created[n++];
                Check(s.rect == new Rect(w * (i % cols), h * (rows - 1 - i / cols), w, h), "row conversion");
                Check(Math.Abs(s.pivot.x * w - px) < .001f && Math.Abs((1 - s.pivot.y)*h - py) < .001f, "pivot");
                sprites.Add(s, (c.GetProperty("event").GetString(), c.GetProperty("detail").GetString(),
                                c.GetProperty("anchor").GetString()));
            }
        }
        Check(n == Sprite.Created.Count && !Visible.Any(), "unexpected load");
    }

    static void Draw()
    {
        fx.Draw(b);
        foreach (var v in Visible)
        {
            observed.Add(sprites[v.sprite]);
            Check(v.sortingOrder > -100 && v.sortingOrder < (v.sprite.key == "rift" ? -6 : 2), "occlusion");
        }
    }

    static SpriteRenderer Find(string detail, string anchor = null, string kind = null) => Visible.FirstOrDefault(v =>
    {
        var id = sprites[v.sprite];
        return id.detail.Split('|').Contains(detail) && (anchor == null || id.anchor == anchor) &&
            (kind == null || id.kind == kind);
    });

    static void Tick(CombatCommand cmd = default, bool draw = true)
    {
        b.Tick(cmd);
        while (b.TryDrainEvent(out var e)) fx.Signal(b, e);
        if (draw) Draw();
    }

    static void Until(Func<bool> ready, int ticks = 960)
    {
        while (!ready() && --ticks >= 0) Tick();
        Check(ready(), "timeout");
    }

    static void Mine()
    {
        b.StartEncounter("C2-02");
        Until(() => Find("mine_cart") != null);
        var cart = b.Enemies[0];
        float x = cart.X;
        for (int i = 0; i < 12; ++i) Tick();
        var trail = Find("mine_cart");
        Check(trail.flipX && cart.X < x && trail.transform.position.x == cart.X, "cart follow");
        var frame = trail.sprite;
        for (int i = 0; i < 30; ++i) Draw();
        Check(trail.sprite == frame, "pause advanced");
        Until(() => Find("mine_ore", "source") != null);
        Check(Find("mine_ore", "target") == null, "ore impact too early");
        var ore = b.MineSlinger;
        Tick();
        Check(Find("mine_ore", "target").transform.position == new Vector3(ore.TargetX, ore.TargetY), "ore target");
        Check(Find("mine_ore", "source").transform.position == new Vector3(ore.X, ore.Y), "ore source");
        b.RetryRoom(); Draw();
        Check(!Visible.Any(), "retry retained ore");
        b.StartEncounter("C2-01");
        Until(() => Find("mine_cart") != null);
        EnemyBrain.Interrupt(b.Enemies[0], 500); Draw();
        Check(!Visible.Any(), "interrupted cart");
        b.StartEncounter("C2-04", "C2-A");
        b.MineForeman.X = 540;
        fx.Signal(b, new CombatEvent(WallStunned, b.MineForeman.InstanceId, null, 1, 0, 0, "mine.pin"));
        Draw();
        Check(!Visible.Any(), "uncut pin");
        for (int i = 0; i < 30; i++) Tick(new CombatCommand(depth: -1));
        Until(() => Find("mine_hammer") != null);
        Until(() => Find("mine.pin") != null);
        Check(Find("mine.pin").transform.position == new Vector3(BattleSimulation.MinePinX, b.MinePinY), "pin");
        Check(Find("mine.recoil") == null, "pin mistaken for heat counter");
        foreach (bool jump in new[] {false, true})
        {
            b.RetryRoom();
            var boss = b.MineForeman;
            boss.Phase = 2;
            b.MineSlinger.Health = 0;
            Until(() => b.MineVenting && boss.IsWarning && boss.StateMs > 700);
            Tick(new CombatCommand(jump: jump));
            Until(() => Find("mine_vent") != null);
            Check(Find("mine.recoil") == null, "steam awards counter early");
            Until(() => !b.MineVenting);
            Check((Find("mine.recoil") != null) == jump, "steam counter mismatch");
        }
    }

    static void Rift()
    {
        b.StartEncounter("C3-01");
        var post = b.Enemies[0];
        fx.Signal(b, new CombatEvent(MpDrained, post.InstanceId, "player", 0, b.X, b.Y, "rift_ebb"));
        Draw();
        Check(!Visible.Any(), "zero drain");
        Until(() => Find("rift_ebb") != null);
        Check(b.Mp < b.MaxMp && !Find("rift_ebb").flipX && Find("rift_ebb").transform.position == new Vector3(b.X, b.Y), "positive drain");
        b.StartEncounter("C3-02");
        Until(() => Find("rift_hammer") != null);
        Until(() => !b.Enemies[1].IsAttacking);
        Check(Find("rift_hammer") == null, "ram continued after braking");
        b.StartEncounter("C3-04", "C3-A");
        var boss = b.Enemies[0];
        Until(() => Find("rift_flash") != null);
        while (boss.IsAttacking) Tick(default, false);
        for (int i = 0; i < 3; ++i) Tick(default, false);
        Draw();
        Check(!boss.IsAttacking && Find("rift_flash") != null, "lost flash tail");
        Until(() => boss.IsWarning && boss.CurrentAttack.id == "rift_reflux");
        fx.Signal(b, new CombatEvent(Interrupted, "player", boss.InstanceId, 0, boss.X, boss.Y, "rift_rebound"));
        Draw();
        Check(Find("rift_rebound") == null, "unearned seal");
        boss.X = b.X - 60;
        boss.Y = b.Y;
        Until(() => b.RiftRebounded);
        Check(Find("rift_rebound") != null && Find("rift_reflux") == null, "reversal also drained MP");
    }

    static void Court()
    {
        b.StartEncounter("C4-03", "C4-A");
        Draw();
        Check(!Visible.Any(), "room switch retained a success");
        var first = b.Enemies[0];
        var second = b.Enemies[2];
        first.X = b.X - 110; second.X = b.X + 110;
        first.Y = second.Y = b.Y;
        second.NextDecisionMs = 0;
        Tick();
        var pair = Visible.Where(r => sprites[r.sprite].detail == "court_glint").ToArray();
        Check(pair.Length == 2 && pair.Count(r => r.flipX) == 1, "casts not per instance");
        first.Health = 0; Draw();
        Check(Find("court_glint").transform.position.x == second.X &&
            Visible.Count(r => sprites[r.sprite].detail == "court_glint") == 1, "death affected peer");
        second.Phase = 2; Draw();
        Check(Find("court_glint") == null, "phase change retained warning");
        b.StartEncounter("C4-02");
        var scribe = b.Enemies[0];
        scribe.X = b.X + 60;
        Tick();
        Check(Find("court_script", kind:"EnemyWarning") != null, "missing tell");
        Tick(new CombatCommand(@break:true));
        Until(() => scribe.State == EnemyState.Staggered);
        Check(Find("court_script", kind:"Interrupted")?.flipX == true && Find("court_script", kind:"EnemyWarning") == null, "script interrupt");
        b.RetryRoom();
        Until(() => Find("court_script", kind:"EnemyAttack") != null);
        Until(() => Find("court_glint", kind:"EnemyAttack") != null);
        b.StartEncounter("C4-04", "C4-B");
        var boss = b.CourtKeeper;
        b.Enemies[1].Health = 0;
        Until(() => Find("court_arc", kind:"EnemyAttack") != null);
        Until(() => Find("court_drain", kind:"EnemyAttack") != null);
        Until(() => Find("court_seal", kind:"EnemyAttack") != null);
        Check(Find("") == null, "opened before recovery");
        Until(() => b.CourtCoreOpen);
        Check(Find("") != null, "missing core");
        for (int i = 0; i < 90; i++) Tick();
        Check(Find("") == null, "core repeated");
        b.RetryRoom();
        b.CourtKeeper.Phase = 2;
        b.Enemies[1].Health = 0;
        Until(() => b.CourtEchoPending);
        Until(() => !b.CourtEchoPending);
        Check(Find("court_echo") != null && Find("") == null, "old footprint confused with reversal");
        fx.Clear();
        Check(!Visible.Any(), "hide");
    }

    static void Main(string[] args)
    {
        var config = JsonUtility.FromJson<CombatConfig>(File.ReadAllText(args[0]));
        b = new BattleSimulation(config, true, new CombatBuild { maxHp = 5000 });
        b.StartEncounter("C2-01");
        string path = "P4/chapterfx/mine";
        foreach (var invalid in new[] {null, "{", "{}", "{\"columns\":2,\"frameWidth\":32,\"frameHeight\":32,\"clips\":[]}"})
        {
            if (invalid != null)
            {
                Resources.Files[path + "-clips"] = new TextAsset { text = invalid };
                Resources.Files[path] = new Texture2D { width = 128, height = 64 };
            }
            using var missing = new ChapterSkillFx(new Transform());
            missing.Draw(b);
            Check(!Visible.Any() && Sprite.Created.Count == 0, "missing or invalid atlas");
        }
        fx = new ChapterSkillFx(new Transform());
        Install("mine", "C2-01");
        Install("rift", "C3-01");
        Install("court", "C4-01");
        Mine(); Rift(); Court();
        b.StartEncounter("C1-01"); Draw();
        Check(!Visible.Any(), "affected chapter 1");
        fx.Dispose();
        Check(Sprite.Created.All(x => !x), "sprite leak");
        Check(observed.Count == 24, string.Join(", ",sprites.Values.Except(observed)));
        Console.WriteLine($"PASS: {observed.Count} cue bindings; {sprites.Count} slices; {SpriteRenderer.All.Count} renderers");
    }
}
