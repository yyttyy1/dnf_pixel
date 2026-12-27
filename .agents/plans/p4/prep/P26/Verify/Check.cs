using System;
using System.IO;
using DnfPixel.Combat;
using DnfPixel.SideHunts;

static class ShellChecks
{
    static int checks;
    static void Expect(bool ok, string name)
    {
        if (!ok) throw new Exception(name);
        checks++;
    }

    static void Advance(HuntBattle r, int tick, CombatCommand command = default)
    {
        while (r.Frame.Tick < tick && r.State == HuntState.Fighting) r.Step(command);
        if (r.Frame.Tick != tick) throw new Exception($"Stopped at {r.Frame.Tick}: {r.State}");
    }

    static HuntBattle Near(bool pet, float mana = 100, float cooldown = 1)
    {
        var r = new HuntBattle(new Elite3(), pet, HuntBattle.Fixture, new CombatBuild { cooldownScale = cooldown });
        r.Frame.Drain(100 - mana); // Synthetic entry MP. Input from here goes through BattleSimulation.
        Advance(r, 46, new CombatCommand(horizontal: 1));
        return r;
    }

    static void BreakAt(HuntBattle r, int impact)
    {
        Advance(r, impact - (r.Frame.Summoner ? 1 : 42));
        r.Step(new CombatCommand(@break: true));
        while (!r.Frame.Interrupted && r.Frame.Tick <= impact + 2) r.Step(default);
        var f = r.Frame;
        Expect(f.Interrupted && f.Tick == impact, $"break wanted {impact}, got {f.Tick}, hp {f.EnemyHp}, mp {f.Mp}, {f.Cue}");
    }

    static void Windows(bool pet)
    {
        foreach (int t in new[] { 91, 138, 139, 140, 187, 188, 252 })
        {
            var r = Near(pet);
            BreakAt(r, t);
            var f = r.Frame;
            int taken = t <= 91 ? 0 : t <= 139 ? 12 : t <= 187 ? 24 : 36;
            Expect(f.Mp == 75 && f.Cue.Contains($"返还 {taken} 蓝"), "only actual MP, no skill refund");
            Expect(f.Pose == 40 && f.Marks.Count == 0 && f.DamageScale > 1, "break removes water and opens pearl");
            Advance(r, t + 180, new CombatCommand(@break: true));
            Expect(f.Mp == 75 && f.Hp == 100 && f.DamageScale == 1 && f.Pose == 0, "no second credit or lingering buff");
        }
        var early = Near(pet);
        BreakAt(early, 90);
        Advance(early, 187);
        Expect(early.Frame.Mp == 39 && early.Frame.Pose < 24, "pre-cast did not bank a break");
        var late = Near(pet);
        BreakAt(late, 253);
        Expect(late.Frame.Mp == 39 && late.Frame.Pose == 24, "seal is too late");
        Advance(late, 360);
        Expect(late.Frame.Mp == 39 && late.Frame.Hp == 58, "one wave, no timeout credit");
        var half = Near(pet, 50);
        BreakAt(half, 138);
        Expect(half.Frame.Mp == 25, "half MP");
        // Drain less than one pulse. Independent recovery before the break cannot
        // turn a 7.25-point deposit into the nominal 36, even across the cap.
        foreach (int recovered in new[] { 0, 40, 98 })
        {
            var small = Near(pet, 7.25f);
            Advance(small, 187);
            var f = small.Frame;
            Expect(f.Mp == 0 && f.Cue.Contains("池 7"), "fractional pulse exhausted");
            f.Refund(25); // Cover the cast, then simulate independent recovery after payment.
            small.Step(new CombatCommand(@break: true), e => {
                if (e.Type == CombatEventType.ActionStarted) f.Refund(recovered);
            });
            Advance(small, 235);
            float expected = Math.Min(100, recovered + 7.25f);
            Expect(f.Mp == expected && f.Pose >= 40, $"partial actual / cap {f.Mp} vs {expected}");
            if (recovered == 98) Expect(f.Cue.Contains("返还 2 蓝"), "show credited amount at cap");
        }
        var twice = Near(pet, 100, .2f);
        BreakAt(twice, 140);
        BreakAt(twice, 460);
        Expect(twice.Frame.Mp == 50, "two independent deposits");
    }

    static void Avoid(bool pet)
    {
        foreach (int dir in new[] { 1, -1 })
        {
            var r = Near(pet);
            Advance(r, 91, new CombatCommand(depth: dir));
            Advance(r, 253);
            var f = r.Frame;
            Expect(f.Mp == 100 && f.Marks.Count == 1, "both banks avoid the drain");
            var locked = f.Marks[0];
            Advance(r, 292, new CombatCommand(depth: -dir));
            Expect(locked.Equals(f.Marks[0]), "wave does not turn");
            Advance(r, 360);
            Expect(f.Hp == 100 && f.Marks.Count == 0, "walk out of locked wave");
        }
        var dry = Near(pet, 0);
        Advance(dry, 253, new CombatCommand(@break: true));
        Advance(dry, 337, new CombatCommand(depth: 1));
        Expect(dry.Frame.Hp == 100 && dry.Frame.Mp == 0, "zero MP escape");
        var one = Near(pet);
        Advance(one, 91);
        Advance(one, 140, new CombatCommand(depth: -1));
        Advance(one, 360);
        Expect(one.Frame.Hp == 66 && one.Frame.Mp == 88, "one pulse powers smaller wave");
        var miss = Near(pet);
        Advance(miss, 132);
        miss.Step(new CombatCommand(horizontal: -1, @break: true));
        Advance(miss, 250);
        Expect(miss.Frame.Mp == 39 && miss.Frame.DamageScale == 1, "wrong facing: cost but no refund");
    }

    // Only the source label is synthesized, on a genuine landed basic. These are
    // negative adapter cases, not a claim to have loaded P23's pending skill patch.
    sealed class SourceProbe : IElite
    {
        readonly Elite3 shell = new Elite3();
        readonly HuntHit source;
        public SourceProbe(HuntHit source) { this.source = source; }
        public int Chapter => shell.Chapter;
        public string Name => shell.Name;
        public string Guide => shell.Guide;
        public float MaxHp => shell.MaxHp;
        public bool Landed;
        public void Reset(HuntFrame f) => shell.Reset(f);
        public void Step(HuntFrame f)
        {
            if (f.HitDamage > 0)
            {
                Landed = true;
                if (source != HuntHit.None) { f.Staggered = true; f.HitSource = source; }
            }
            shell.Step(f);
        }
    }

    static void NoCredit(bool pet)
    {
        foreach (var kind in new[] { HuntHit.None, HuntHit.Other, HuntHit.StarLift,
                 HuntHit.FarArc, pet ? HuntHit.Break : HuntHit.Owl })
        {
            var probe = new SourceProbe(kind);
            var r = new HuntBattle(probe, pet);
            Advance(r, 50, new CombatCommand(horizontal: 1));
            Advance(r, 100);
            r.Step(new CombatCommand(basicAttack: true));
            Advance(r, 253);
            Expect(probe.Landed && r.Frame.Mp == 72 && r.Frame.Pose == 24, $"no refund: {kind}");
        }
    }

    static void Lifecycle(bool pet)
    {
        var shell = new Elite3();
        var quit = new HuntBattle(shell, pet);
        Advance(quit, 150);
        Expect(quit.Retreat() && quit.State == HuntState.Retreated && quit.Frame.Marks.Count == 0, "retreat");
        quit.Step(new CombatCommand(@break: true));
        Expect(quit.Frame.Mp == 76 && quit.Frame.Tick == 150 && !quit.Retry(), "retreat terminal");
        var r = new HuntBattle(shell, pet);
        Advance(r, 150);
        Expect(r.Frame.Mp == 76 && r.Frame.Cue.Contains("池 24"), "fresh visit");
        for (int i = 0; i < 2000 && r.State == HuntState.Fighting; i++) r.Step(default);
        Expect(r.State == HuntState.Lost && r.Frame.Hp == 0 && r.Frame.Marks.Count == 0, "loss");
        int death = r.Frame.Tick;
        Expect(r.Retry() && r.Frame.Tick == 0 && r.Frame.Mp == 100 && r.Frame.Hp == 100 && r.Frame.EnemyHp == shell.MaxHp, "retry");
        Advance(r, 50, new CombatCommand(horizontal: 1));
        BreakAt(r, 208);
        Expect(r.Frame.Mp == 75 && r.Frame.Cue.Contains("返还 36 蓝"), "retry ledger");
        // Manual input replay: stay close, leave the wave vertically, return, issue
        // one basic at a time. No settlement, forced kill, invincibility or stat edits.
        bool empowered = false;
        int waterTicks = 0;
        for (int i = 0; i < 5000 && r.State == HuntState.Fighting; i++)
        {
            var f = r.Frame;
            bool evade = f.Marks.Count > 0 && f.Marks[0].Kind == "danger";
            int dy = evade ? (f.Y < 558 ? 1 : 0) : f.Y > 501 ? -1 : 0;
            int dx = f.X < 396 ? 1 : 0;
            waterTicks = f.Marks.Count > 0 && !evade ? waterTicks + 1 : 0;
            bool attack = !evade && dy == 0 && waterTicks < 185;
            r.Step(new CombatCommand(dx, dy, basicAttack: attack && i % 45 == 0));
            empowered |= f.HitDamage > 12 && f.Pose >= 40;
        }
        Expect(empowered && r.State == HuntState.Won && r.Frame.Hp > 0, $"manual win: {r.State} enemy {r.Frame.EnemyHp}");
        Console.WriteLine($"{(pet ? "summoner" : "sword")} loss={death} retry_break=208 credit=36 win={r.Frame.Tick} hp={r.Frame.Hp} mp={r.Frame.Mp}");
    }

    static void Trace(bool pet)
    {
        var shell = new Elite3();
        var r = new HuntBattle(shell, pet);
        File.WriteAllText("guide.txt", shell.Guide);
        using var file = new StreamWriter(pet ? "intercept.csv" : "wave.csv");
        file.WriteLine("tick,pose,mp,hp,kind,x,y,hw,hd,playerX,playerY,enemyX,enemyY,cue");
        for (int t = 1; t <= 432; ++t)
        {
            r.Step(new CombatCommand(@break: pet && t == 208));
            var f = r.Frame;
            var m = f.Marks.Count > 0 ? f.Marks[0] : default;
            file.WriteLine(FormattableString.Invariant($"{t},{f.Pose},{f.Mp},{f.Hp},{m.Kind},{m.X},{m.Y},{m.HalfWidth},{m.HalfDepth},{f.X},{f.Y},{f.EnemyX},{f.EnemyY},{f.Cue}"));
        }
    }

    static void Main()
    {
        foreach (bool pet in new[] { false, true }) { Windows(pet); Avoid(pet); NoCredit(pet); Lifecycle(pet); Trace(pet); }
        Console.WriteLine($"P26 PASS: {checks} assertions");
    }
}
