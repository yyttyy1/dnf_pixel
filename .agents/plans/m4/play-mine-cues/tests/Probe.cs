using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Adventure;
using UnityEngine;

public static class Probe
{
    static readonly Transform root = new GameObject("View root").transform;
    static readonly MineCues cues = new MineCues(root);
    static int frames, left, right, open, covered, first, clear, stopped;
    static readonly HashSet<string> warnings = new HashSet<string>();
    static readonly Dictionary<string,int> overlaps = new Dictionary<string,int>();
    static IEnumerable<SpriteRenderer> Active => SpriteRenderer.all.Where(s => s.enabled);
    static string Kind(SpriteRenderer s) => s.sprite.texture.name;
    static void Check(bool ok, string reason) { if (!ok) throw new Exception(reason); }
    static string Visible() => string.Join(";", Active.Select(s => Kind(s)+s.flipX+"@"+s.transform.position.x+","+s.transform.position.y));

    public static void Draw(BattleSimulation b)
    {
        ++frames;
        cues.Draw(b, false);
        foreach (var e in b.Enemies)
        {
            Check(!cues.ReplacesWarning(e), "Lost original telegraph");
            if (e.IsWarning) warnings.Add(e.CurrentAttack.id);
        }
        if (!b.RoomActive || !b.EncounterId.StartsWith("C2-"))
        {
            ++clear;
            Check(!Active.Any(), "Cues outside combat");
            return;
        }
        var icons = Active.Where(s => Kind(s) != "Copper link").ToList();
        for (int i = 0; i < icons.Count; ++i)
        for (int j = 0; j < i; ++j)
        {
            var a = icons[i]; var c = icons[j];
            if (Math.Abs(a.transform.position.x - c.transform.position.x)*64 < a.sprite.texture.width + c.sprite.texture.width &&
                Math.Abs(a.transform.position.y - c.transform.position.y)*64 < a.sprite.texture.height + c.sprite.texture.height)
            {
                string key = Kind(a) + "/" + Kind(c);
                if (!overlaps.ContainsKey(key)) overlaps[key]=0;
                overlaps[key]++;
            }
        }
        var chain = Active.Where(s => Kind(s) == "Copper link").ToList();
        Check(chain.Any() == b.MineLinkActive, "Stale or absent chain");
        Check(Active.All(s => s.transform.parent.parent == root), "Outside view hierarchy");
        foreach (var e in b.Enemies.Where(e => e.IsAlive))
        {
            string kind;
            bool face = false;
            switch (e.Definition.id)
            {
                case "mine_shield":
                    face = b.MineShieldRaised(e);
                    kind = face ? "Rail face" : "Rail open";
                    if (!face) ++open; else if (e.Facing == 1) ++right; else ++left;
                    break;
                case "mine_overseer": if (!b.MineLinkActive) continue; kind = "Foreman clasp"; break;
                case "mine_slinger":
                    kind = b.MineLinkActive ? "Rear covered" : "Rear first";
                    if (b.MineLinkActive) ++covered; else ++first;
                    break;
                default: throw new Exception(e.Definition.id);
            }
            var feet = CombatSliceView.Position(e.X,e.Y);
            var icon = icons.Find(s => {
                var pos = s.transform.position;
                float along = (pos.x - feet.x) * 32 * e.Facing;
                float high = (pos.y - feet.y) * 32;
                return Kind(s) == kind && s.flipX == (face && e.Facing < 0) && (face
                    ? along > e.Radius && along < e.Radius + 54 && high > 18 && high < 48
                    : along == 0 && high > 70 && high < 170);
            });
            Check(icon != null, "Lost or misplaced " + kind + " in " + b.EncounterId + " " + Visible());
            icons.Remove(icon);
        }
        Check(icons.Count == 0, "Extra status or duplicate");
        if (frames % 29 == 0)
        {
            string prev = Visible();
            int allocated = SpriteRenderer.all.Count;
            for (int i = 0; i < 3; ++i) cues.Draw(b, true);
            Check(Visible() == prev && SpriteRenderer.all.Count == allocated, "Unstable pause");
            ++stopped;
        }
    }

    public static void Finish(CombatConfig config)
    {
        var b = new BattleSimulation(config);
        b.StartEncounter("C2-04", "C2-B"); Draw(b);
        Check(b.MineLinkActive, "B link");
        b.StartEncounter("C2-03", "C2-A"); Draw(b);
        b.StartEncounter("C2-01"); Draw(b);
        b.StartRoom(0); Draw(b);
        b.StartEncounter("C2-04", "C2-A"); Draw(b);
        cues.Clear(); cues.Clear(); Check(!Active.Any(), "Clear failed");
        cues.Draw(b,true); Check(Active.Any(s => Kind(s) == "Rear covered"), "Cold pause");
        cues.Draw(null,true); Check(!Active.Any(), "Null reset");
        Draw(b);
        for (int i=0; i<50; ++i) b.Tick(new CombatCommand(0,-1));
        Draw(b); Check(!b.MineLinkActive, "Expected lane release");
        b.RetryRoom(); cues.Draw(b,true);
        Check(Active.Any(s => Kind(s) == "Rear covered") && !Active.Any(s => Kind(s) == "Rear first"), "Retry stale cue");
        Check(left > 0 && right > 0 && open > 0 && covered > 0 && first > 0 && clear > 0, "Missing coverage");
        Check(warnings.SetEquals(new[] {"mine_cart","mine_ore","mine_hammer"}), "Warnings");
        Console.WriteLine($"PASS frames={frames} shield L/R/open={left}/{right}/{open} covered/first={covered}/{first} cleared={clear} pause={stopped}");
        Check(overlaps.Count == 0, "Overlapping cues: " + string.Join(", ",overlaps));
        Check(Sprite.all.Count == 6, "Sprite churn");
        foreach (var s in Sprite.all)
        {
            var t = s.texture;
            File.WriteAllBytes(t.name + "_" + t.width + ".rgba",t.colors.SelectMany(c => new byte[] {c.r,c.g,c.b,c.a}).ToArray());
        }
        cues.Dispose(); cues.Dispose(); cues.Draw(b,false);
        Check(!Active.Any() && Sprite.all.All(s => s.destroyed && s.texture.destroyed) && !root.gameObject.destroyed &&
            SpriteRenderer.all.All(s => s.transform.parent.gameObject.destroyed), "Bad cleanup");
        Console.WriteLine($"PASS all warnings retained, switch, retry, cold pause, clear, dispose; pooled renderers={SpriteRenderer.all.Count}");
    }
}
