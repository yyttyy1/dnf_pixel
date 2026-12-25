using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Adventure;
using UnityEditor;
using UnityEngine;

public static class Probe
{
    const int W = 1194, H = 672, Layer = 24;
    const BindingFlags Hidden = BindingFlags.Instance | BindingFlags.NonPublic;
    static readonly StringBuilder log = new StringBuilder();
    static readonly string output = Environment.GetCommandLineArgs().SkipWhile(a => a != "-output").Skip(1).First();
    static bool turns => Path.GetFileName(output) == "turns";
    static CombatConfig config;
    static Camera cam;
    static Texture2D image;
    static CombatSliceView view;
    static LegacyCombatSliceView legacy;
    static Transform root, oldRoot;
    static void Check(bool ok, string why) { if (!ok) throw new Exception(why); }
    public static void Launch() => EditorApplication.EnterPlaymode();

    static SpriteRenderer[] Markers(Transform parent) => parent.GetComponentsInChildren<SpriteRenderer>(true)
        .Where(r => r.enabled && (r.name == "Enemy warning" || r.name == "Attack landing marker" || r.name == "Charge direction line")).ToArray();
    static Color32[] Capture(BattleSimulation b, string label, bool old)
    {
        legacy.SetVisible(old);
        view.SetVisible(!old);
        if (old) legacy.Draw(b, false); else view.Draw(b, false);
        var marker = Markers(old ? oldRoot : root).Single();
        marker.gameObject.layer = Layer;
        cam.Render();
        RenderTexture.active = cam.targetTexture;
        image.ReadPixels(new Rect(0, 0, W, H), 0, 0);
        image.Apply();
        RenderTexture.active = null;
        if (!turns) File.WriteAllBytes(Path.Combine(output, label + (old ? "-old.png" : "-new.png")), image.EncodeToPNG());
        return image.GetPixels32();
    }
    static BattleSimulation Room(int n)
    {
        var b = new BattleSimulation(config);
        b.StartRoom(n);
        return b;
    }
    static Action<float> Setter(BattleSimulation b, string property) =>
        (Action<float>)typeof(BattleSimulation).GetProperty(property).GetSetMethod(true).CreateDelegate(typeof(Action<float>), b);
    static void Geometry()
    {
        log.AppendLine("label: old miss / excess ; new miss / excess ; occupied pixels ; box inclusive ; endpoint");
        foreach (var a in config.enemyAttacks)
        {
            foreach (int dir in new[] { -1, 1 })
            foreach (int inset in new[] { 480, 51, 0 })
            {
                var b = Room(a.id == "watcher_charge" ? 0 : a.id == "thrower_stone" ? 1 : 2);
                var e = b.Enemies[0];
                if (b.Enemies.Length > 1) b.Enemies[1].NextDecisionMs = 4000;
                e.Phase = a.phase;
                e.AttackSequence = a.id == "gate_slam" ? 1 : 0;
                float x = dir == 1 ? BattleSimulation.Right - inset : BattleSimulation.Left + inset;
                float y = inset == 0 ? (dir == 1 ? BattleSimulation.Front : BattleSimulation.Back) : 500;
                e.X = a.id == "thrower_stone" ? x - dir * 350 : x - dir * e.Radius;
                e.Y = Mathf.Clamp(y, BattleSimulation.Back + 18, BattleSimulation.Front - 18);
                Setter(b, "X")(x);
                Setter(b, "Y")(y);
                b.Tick(default);
                string label = a.id + (dir < 0 ? "_L" : "_R") + inset;
                Check(e.IsWarning && e.CurrentAttack == a, label + " expected warning");
                Compare(label, b, e);
            }
        }
    }
    static void Compare(string name, BattleSimulation b, CombatEnemy e)
    {
        var old = Capture(b, name, true);
        var candidate = Capture(b, name, false);
        var a = e.CurrentAttack;
        float start = e.X;
        for (int i = 0; i < 1000 && (e.IsWarning || e.IsAttacking); i++)
            EnemyBrain.Update(e, b.X, b.Y, BattleSimulation.TickMs, null, null, null, null, null);
        Check(!e.IsAttacking && !e.IsWarning, name + " did not end");
        bool hitWall = a.wallStun && !name.EndsWith("480");
        Check(e.ChargeHitWall == hitWall && (e.State == EnemyState.Staggered) == hitWall, name + " wall");
        Draw(b, 0);
        // Real collision methods, muting ReceiveEnemyHit via its existing hurt guard for point queries.
        var probe = Room(0);
        typeof(BattleSimulation).GetField("hurtMs", Hidden).SetValue(probe, 1f);
        var xAt = Setter(probe, "X");
        var yAt = Setter(probe, "Y");
        var charge = (EnemyBrain.ChargeResolver)typeof(BattleSimulation).GetMethod("ResolveCharge", Hidden)
            .CreateDelegate(typeof(EnemyBrain.ChargeResolver), probe);
        var area = (EnemyBrain.AreaResolver)typeof(BattleSimulation).GetMethod("ResolveArea", Hidden)
            .CreateDelegate(typeof(EnemyBrain.AreaResolver), probe);
        int missing = 0, extra = 0, beforeMiss = 0, beforeExtra = 0, n = 0;
        int l = W, t = H, r = -1, d = -1;
        for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++)
        {
            int i = (H - 1 - y) * W + x;
            bool inside = false;
            if (x >= BattleSimulation.Left && x < BattleSimulation.Right && y >= BattleSimulation.Back && y < BattleSimulation.Front)
            {
                xAt(x + .5f); yAt(y + .5f);
                inside = a.shape == "line" ? charge(e, a, start, e.X) : area(e, a);
            }
            if (old[i].a != 0 && !inside) beforeExtra++;
            if (old[i].a == 0 && inside) beforeMiss++;
            if (candidate[i].a != 0)
            {
                if (!inside) extra++;
                n++;
                l = Math.Min(l,x); r = Math.Max(r,x); t = Math.Min(t,y); d = Math.Max(d,y);
            }
            else if (inside) missing++;
        }
        log.AppendLine($"{name}: {beforeMiss}/{beforeExtra} ; {missing}/{extra} ; {n} ; [{l},{t}..{r},{d}] ; {e.X:F4}");
        Check(missing + extra == 0 && n > 0, name);
    }

    static void Draw(BattleSimulation b, int expected)
    {
        view.Draw(b, false);
        var first = Markers(root);
        Check(first.Length == expected, "Unexpected marker count");
        var sprites = first.Select(r => r.sprite).ToArray();
        view.Draw(b, true);
        Check(Markers(root).Select(r => r.sprite).SequenceEqual(sprites), "Pause changed renderer");
    }
    static int Drain(BattleSimulation b, CombatEventType type)
    {
        int count = 0;
        while (b.TryDrainEvent(out var ev)) if (ev.Type == type) count++;
        return count;
    }
    static void States()
    {
        var b = Room(1);
        Setter(b, "X")(450);
        b.Tick(default);
        Draw(b, 2);
        var stones = Markers(root).Select(r => r.sprite).ToArray();
        var locked = Markers(root).Select(r => r.transform.position).ToArray();
        for (int i = 0; i < 60; ++i) b.Tick(new CombatCommand(1, 1));
        Draw(b, 2);
        Check(Markers(root).Select(r => r.sprite).SequenceEqual(stones) &&
              Markers(root).Select(r => r.transform.position).SequenceEqual(locked), "Moving target changed stone");
        Check(Drain(b, CombatEventType.EnemyWarning) == (turns ? 2 : 0), "view consumed or replayed warnings");
        b.RetryRoom();
        Draw(b, 0);
        b.StartRoom(2);
        Draw(b, 0);
        var boss = b.Enemies.Single();
        boss.X = 330;
        boss.AttackSequence = 1;
        b.Tick(default);
        Draw(b, 1);
        Check(boss.CurrentAttack.id == "gate_slam" && !boss.IsInterruptible, "Expected slam");
        Check(b.RingBell() && !b.RingBell(), "Bell interrupt did not clear warning");
        Draw(b, 0);
        Check(Drain(b, CombatEventType.Interrupted) == 1, "Bell event duplicated");
        log.AppendLine("PASS two simultaneous stones, target lock, pause/redraw, warning queue, retry, pooled slot, forced slam + ring once");
        PlayTransitions();
    }
    static void PlayTransitions()
    {
        var b = Room(2);
        var boss = b.Enemies.Single();
        boss.X = 330;
        b.Tick(default);
        Draw(b, 1);
        var locked = Markers(root).Single().sprite;
        for (int i = 0; i < 38; i++) b.Tick(new CombatCommand(1, 1));
        Draw(b, 1);
        Check(b.X > boss.X && boss.ChargeDirection == -1 && Markers(root).Single().sprite == locked, "Crossing changed charge lock");
        while (boss.IsWarning) b.Tick(default);
        Draw(b, 0);
        Check(boss.IsAttacking, "Expected first active frame");

        foreach (string mode in new[] { "break", "phase", "death" })
        {
            b.RetryRoom();
            boss = b.Enemies.Single();
            boss.X = 330;
            if (mode == "phase") boss.Health = boss.MaxHealth * boss.Definition.phaseThreshold + 1;
            if (mode == "death") boss.Health = 1;
            b.Tick(default);
            Draw(b, 1);
            for (int i = 0; i < 95 && boss.IsWarning; ++i)
                b.Tick(new CombatCommand(basicAttack: mode != "break", @break: mode == "break"));
            Draw(b, 0);
            var expect = mode == "break" ? CombatEventType.Interrupted :
                mode == "phase" ? CombatEventType.EnteredPhase : CombatEventType.EnemyDied;
            Check(Drain(b, expect) == 1, mode);
        }
        log.AppendLine("PASS crossed charged axis, first active frame, player break, half-health phase, death");
        b = Room(2);
        for (int i = 1; i <= 519; ++i) b.Tick(new CombatCommand(i >= 380 && i < 400 ? 1 : 0));
        Draw(b, 1);
        string attack = b.Enemies[0].CurrentAttack.id;
        var warnings = new System.Collections.Generic.List<string>();
        while (b.TryDrainEvent(out var ev)) if (ev.Type == CombatEventType.EnemyWarning) warnings.Add(ev.Detail);
        log.AppendLine($"Natural tick 519: {attack}, queued warnings={warnings.Count} [{string.Join(",", warnings)}]");
        Check(attack == (turns ? "gate_slam" : "gate_charge") && (turns
            ? warnings.SequenceEqual(new[] { "gate_charge", "gate_slam" }) : warnings.Count == 0), "Natural selection");
    }

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Run()
    {
        try
        {
            log.AppendLine($"Unity {Application.unityVersion}, {SystemInfo.graphicsDeviceType}, playing={Application.isPlaying}, turns={turns}");
            config = JsonUtility.FromJson<CombatConfig>(File.ReadAllText("CombatConfig.json"));
            cam = new GameObject("Probe").AddComponent<Camera>();
            cam.enabled = false;
            cam.transform.position = new Vector3(0, 0, -10);
            cam.orthographic = true;
            cam.orthographicSize = H / 64f;
            cam.targetTexture = new RenderTexture(W, H, 16, RenderTextureFormat.ARGB32);
            cam.cullingMask = 1 << Layer;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Color.clear;
            image = new Texture2D(W, H, TextureFormat.RGBA32, false);
            var hero = new GameObject("Test prefab");
            new GameObject("CompositePreview_NotSeparated").AddComponent<SpriteRenderer>().transform.SetParent(hero.transform);
            view = new CombatSliceView(hero, null, null);
            legacy = new LegacyCombatSliceView(hero, null, null);
            root = (Transform)typeof(CombatSliceView).GetField("root", Hidden).GetValue(view);
            oldRoot = (Transform)typeof(LegacyCombatSliceView).GetField("root", Hidden).GetValue(legacy);
            Geometry();
            States();
            view.Dispose();
            legacy.Dispose();
            log.AppendLine("PASS");
            File.WriteAllText(Path.Combine(output, "result.txt"), log.ToString());
            EditorApplication.Exit(0);
        }
        catch (Exception ex)
        {
            Debug.LogError(log.ToString() + ex);
            EditorApplication.Exit(1);
        }
    }
}
