using System;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using UnityEngine;
using static DnfPixel.Combat.BattleSimulation;

namespace DnfPixel.Combat
{
    // Test-only damage oracle. Uses a fresh fixture battle, never the input replay.
    public sealed partial class BattleSimulation
    {
        internal bool HitAt(CombatEnemy caster, float x, float y)
        {
            At(x, y);
            hurtMs = 0;
            Hp = MaxHp;
            ResolveCourt(caster, caster.CurrentAttack);
            return Hp < MaxHp;
        }
    }
}

public static class CueTests
{
    static CombatConfig config;
    static readonly GameObject root = new GameObject("private capture");
    static readonly CourtCues cues = new CourtCues(root.transform);
    static readonly CombatCommand Strike = new CombatCommand(basicAttack: true);
    static SpriteRenderer[] Named(string label) => SpriteRenderer.All.Where(r => r.Visible &&
        r.sprite.texture.name == label).ToArray();
    static SpriteRenderer One(string label) => Named(label).Single();
    static int X(SpriteRenderer r) => (int)(r.transform.position.x * 32 + Width / 2);
    static int Y(SpriteRenderer r) => (int)(Height / 2 - r.transform.position.y * 32);
    static bool Covered(SpriteRenderer r, float x, float y)
    {
        var t = r.sprite.texture;
        int i = (int)MathF.Floor(x - X(r)), j = (int)MathF.Floor(y - Y(r));
        return i >= 0 && i < t.width && j >= 0 && j < t.height && t.pixels[(t.height - j - 1)*t.width + i].a > 0;
    }

    static void Pause(BattleSimulation battle)
    {
        var snap = SpriteRenderer.All.Select(r => (r.enabled, r.sprite, r.flipX, r.transform.position, r.color)).ToArray();
        int count = Sprite.All.Count;
        float time = battle.ElapsedMs;
        for (int i = 0; i < 60; i++) cues.Draw(battle, true);
        Check(time == battle.ElapsedMs && Sprite.All.Count == count && snap.SequenceEqual(SpriteRenderer.All.Select(
            r => (r.enabled, r.sprite, r.flipX, r.transform.position, r.color))), "paused frame drift or allocation");
    }
    static void Check(bool ok, string detail)
    {
        if (!ok) throw new Exception(detail);
    }

    static BattleSimulation Start(string room, string branch = null)
    {
        var row = config.progression.Single(r => r.level == 84);
        var b = new BattleSimulation(config, true, new CombatBuild { maxHp = row.baseHp, maxMp = row.baseMp,
            attackScale = row.baseAttack / config.progression[0].baseAttack });
        b.StartEncounter(room, branch);
        return b;
    }

    static void Until(BattleSimulation battle, Func<bool> ready)
    {
        for (int i = 0; i < 9000 && !ready() && !battle.Finished; i++) battle.Tick(default);
        Check(ready(), "timeout " + battle.EncounterId);
        cues.Draw(battle, false);
    }

    static void Mirrors()
    {
        var b = Start("C4-01");
        var mirror = b.Enemies[0];
        Until(b, () => mirror.IsWarning);
        Check(b.CourtReflection(mirror, out float x, out float y), "real reflection not generated");
        var copy = One("Shadowless reflection");
        Check(X(copy) == MathF.Round(x) && Y(copy) == MathF.Round(y) && copy.sprite.pivot.y == 0 &&
              X(One("Guarded front")) < mirror.X && !cues.ReplacesWarning(mirror), "true / false mirror position");
        Pause(b);
        b.At(x - 45, y);
        b.Tick(Strike);
        Until(b, () => !b.CourtReflection(mirror, out _, out _));
        Check(!copy.Visible && mirror.IsWarning && !cues.ReplacesWarning(mirror), "cut decoy erased real warning");
        Until(b, () => mirror.State == EnemyState.Recovering);
        Check(Named("Open front").Length == 1 && Named("Guarded front").Length == 0, "wrong mirror opening");
        Console.WriteLine("PASS reflection, facing, cut, surviving glint and front opening");
    }

    static void Gates(string route)
    {
        var b = Start("C4-03", route);
        Until(b, () => b.CourtWall != null);
        var gate = b.CourtWall;
        var preview = One("Court gate").sprite;
        Check(cues.ReplacesWarning(gate.Owner) && !cues.ReplacesWarning(null), "missing preview");
        Pause(b);
        Check(Named("Passage").Length == 2 && Named("Passage").All(p => Y(p) == (gate.GapBottom + gate.GapTop)/2),
            "missing passage markers");
        Until(b, () => gate.Active);
        var live = One("Court gate");
        Check(!cues.ReplacesWarning(gate.Owner) && preview.destroyed && live.sprite != preview, "stale wall preview");
        Pause(b);
        int clear = 0;
        for (float y = Back; y <= Front; y++)
        {
            b.At(gate.LeftX - 1, y);
            b.ProbeMove(b.X + 90, y);
            bool passable = b.X > gate.RightX;
            if (passable) clear++;
            // At an integer seam both adjacent cells must be filled to mark it blocked.
            float x = (gate.LeftX + gate.RightX)/2;
            bool sealedAt = Covered(live, x, MathF.Max(Back + .5f, y - .5f)) &&
                            Covered(live, x, MathF.Min(Front - .5f, y + .5f));
            Check(passable != sealedAt, "seam at " + y);
        }
        Check(clear == 57, "inclusive passage");
        Until(b, () => b.CourtWall != null && b.CourtWall != gate);
        Check(Named("Passage").All(p => Y(p) != (gate.GapBottom + gate.GapTop)/2), "gap did not rotate");
        var prior = b.CourtWall.Owner;
        b.RetryRoom();
        cues.Draw(b, true);
        Check(!cues.ReplacesWarning(prior) && Named("Court gate").Length == 0 && Named("Passage").Length == 0,
            "stale retry preview");
        Until(b, () => b.CourtWall != null);
        Check(b.CourtWall.GapTop == gate.GapTop && cues.ReplacesWarning(b.CourtWall.Owner), "retry wrong route");
        Console.WriteLine($"PASS {route}: 159 rendered integer seams, {clear} passable; rotate, pause, retry");
    }

    static void CutGates()
    {
        foreach (int cut in new[] { -1, 0, 1 })
        {
            var b = Start("C4-02");
            Until(b, () => b.CourtWall?.Active == true);
            var g = b.CourtWall;
            b.At(g.LeftX - 20, (g.GapTop + g.GapBottom) / 2 + 28 * cut);
            b.Tick(Strike);
            Until(b, () => !g.Upper || !g.Lower);
            if (cut == 0)
                Check(Named("Court gate").Length == 0 && Named("Passage").Length == 0, "double cut residue");
            else
            {
                var plate = One("Court gate");
                for (float y = Back + .5f; y < Front; y++)
                    for (float x = X(plate) - .5f; x < X(plate) + plate.sprite.texture.width + 1; x++)
                        Check(Covered(plate,x,y) == (x > g.LeftX && x < g.RightX && g.SealedAt(y)), "cut wall bounds");
            }
        }
        var fight = Start("C4-02");
        for (int i = 0; i < 95; i++) fight.Tick(new CombatCommand(1));
        cues.Draw(fight, false);
        var owner = fight.CourtWall.Owner;
        fight.Tick(new CombatCommand(@break:true));
        Until(fight, () => owner.State == EnemyState.Staggered);
        Check(!cues.ReplacesWarning(owner) && Named("Court gate").Length == 0, "interrupted gate residue");
        Console.WriteLine("PASS upper / lower / double cut and interrupted gate");
    }

    static void Arcs()
    {
        int samples = 0;
        foreach (var point in new[] { (600f, 500f, 1), (600f, 500f, -1),
                                      (Left+53.25f, Back+13.25f, -1), (Right-77.75f, Front-21.75f, 1) })
        {
            var b = Start("C4-04", "C4-A");
            var keeper = b.Enemies[0];
            Until(b, () => keeper.CurrentAttack?.id == "court_arc");
            Check(cues.ReplacesWarning(keeper) && cues.ReplacesWarning(b.CourtWall.Owner), "arc plus wall");
            (keeper.TargetX, keeper.TargetY, keeper.Facing) = point;
            cues.Draw(b, false);
            Pause(b);
            var arc = One("Court arc");
            var attack = keeper.CurrentAttack;
            for (float y = Back + .5f; y < Front; y++)
                for (float x = Left + .5f; x < Right; x++)
                {
                    bool hit = b.HitAt(keeper, x, y);
                    if (hit != Covered(arc,x,y)) throw new Exception($"arc {point} at {x},{y}: hit={hit}");
                    samples++;
                }
            Check(b.HitAt(keeper, keeper.TargetX, keeper.TargetY) &&
                !b.HitAt(keeper, keeper.TargetX - keeper.Facing * .01f, keeper.TargetY), "forward diameter");
            if (point.Item1 == 600)
            {
                float end = keeper.TargetX + keeper.Facing * attack.rangeX;
                Check(b.HitAt(keeper, end, keeper.TargetY) && !b.HitAt(keeper,end + keeper.Facing*.01f,keeper.TargetY),
                    "arc end");
            }
            b.StartEncounter("C2-01");
            cues.Draw(b, true);
            Check(!cues.ReplacesWarning(keeper) && !SpriteRenderer.All.Any(r => r.Visible), "old caster on switch");
        }
        Console.WriteLine($"PASS {samples} arc samples vs ResolveCourt, forward/back, cropped edges, room switch");
    }

    static void Replay()
    {
        var control = Start("C4-04", "C4-B");
        var b = Start("C4-04", "C4-B");
        int frames = 0, events = 0, opened = 0, drains = 0, arcs = 0;
        void Hold(int count, CombatCommand command = default)
        {
            for (int i = 0; i < count && !control.Finished; i++)
            {
                control.Tick(command);
                b.Tick(command);
                frames++;
                cues.Draw(b, false);
                Check((b.Hp, b.Mp, b.Phase, b.ElapsedMs, b.X, b.Y) ==
                      (control.Hp, control.Mp, control.Phase, control.ElapsedMs, control.X, control.Y), "simulation drift");
                while (control.TryDrainEvent(out var e))
                {
                    Check(b.TryDrainEvent(out var shown) && e.Equals(shown), "consumed or changed event");
                    events++;
                }
                Check(!b.TryDrainEvent(out _), "spurious event");
                var keeper = b.Enemies[0];
                Check(Named("Core open").Length == (b.CourtCoreOpen && b.RoomActive ? 1 : 0), "wrong opening");
                if (b.CourtCoreOpen && b.RoomActive)
                {
                    if (opened == 0) Pause(b);
                    opened++;
                }
                if (keeper.IsWarning && keeper.CurrentAttack.id == "court_drain") drains++;
                if (keeper.IsWarning && keeper.CurrentAttack.id == "court_arc") arcs++;
                foreach (var enemy in b.Enemies)
                    Check(cues.ReplacesWarning(enemy) == (b.RoomActive && enemy.IsAlive && enemy.IsWarning &&
                        (enemy.CurrentAttack.shape == "court_wall" || enemy.CurrentAttack.id == "court_arc")),
                        "wrong warning suppression");
            }
        }
        var right = new CombatCommand(1);
        Hold(18, new CombatCommand(1, 1)); Hold(111, right); Hold(1080, Strike);
        Hold(45); Hold(33, right); Hold(980, Strike); Hold(70); Hold(30, right); Hold(995, Strike);
        Hold(72); Hold(28, right); Hold(36); Hold(1, new CombatCommand(@break:true)); Hold(1100, Strike);
        Check(b.Phase == BattlePhase.Completed && !SpriteRenderer.All.Any(r => r.Visible) &&
            opened > 0 && drains > 0 && arcs > 0 && b.Hp == 176 && b.Mp == 405, "replay did not cover cues");
        Console.WriteLine($"PASS replay {frames} frames, {events} unchanged events; core={opened}, drain={drains}, arc={arcs}");
    }

    static void Lifetime()
    {
        var b = Start("C4-04", "C4-A");
        Until(b, () => b.Enemies[0].IsWarning);
        cues.Clear(); cues.Clear();
        Check(!cues.ReplacesWarning(b.Enemies[0]) && !SpriteRenderer.All.Any(r => r.Visible), "clear");
        cues.Draw(b, true);
        Check(cues.ReplacesWarning(b.Enemies[0]), "first draw paused");
        Until(b, () => b.Finished);
        Check(b.Phase == BattlePhase.Defeated && !SpriteRenderer.All.Any(r => r.Visible), "defeat");
        b.RetryRoom();
        Until(b, () => b.Enemies[0].IsWarning);
        cues.Draw(null, false);
        Check(!cues.ReplacesWarning(b.Enemies[0]) && !SpriteRenderer.All.Any(r => r.Visible), "null snapshot");
        cues.Draw(b, false);
        cues.Dispose(); cues.Dispose(); cues.Draw(b, false);
        Check(!root.destroyed && Sprite.All.All(s => s.destroyed && s.texture.destroyed) &&
              SpriteRenderer.All.All(r => !r.Visible && r.transform.parent.gameObject.destroyed), "leaked resource");
        Console.WriteLine("PASS defeat / retry / clear / null / repeated dispose and resource lifetime");
    }

    public static void Run(CombatConfig cfg)
    {
        config = cfg;
        Mirrors();
        Gates("C4-A");
        Gates("C4-B");
        CutGates();
        Arcs();
        Replay();
        Lifetime();
    }
}
