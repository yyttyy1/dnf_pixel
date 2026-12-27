using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.LanternWalk;

static class Check
{
    static readonly CombatConfig config = JsonSerializer.Deserialize<CombatConfig>(
        File.ReadAllText("Campaign.json"), new JsonSerializerOptions { IncludeFields = true });

    static void Must(bool ok, string why)
    {
        if (!ok) throw new Exception(why);
    }

    static LanternRoute Lead(LanternOrder order, LanternRoute r = null)
    {
        r ??= new LanternRoute(order);
        int dx = order == LanternOrder.CopperFirst ? -1 : 1;
        for (int i = 0; i < 176; i++) r.Step(dx, 0, false, false);
        r.Step(0, 0, true, false);
        Must(!r.InCombat && r.Aid != LanternAid.None && !r.Resolve(r.Attempt, 1, LanternBeat.Theft), "one stand");
        for (int i = 0; i < 352; i++) r.Step(-dx, 0, false, false);
        r.Step(0, 0, true, false);
        Must(r.InCombat && r.Flame == LanternState.Burning, "two stands");
        return r;
    }

    // Inputs come from ordinary directions + attack. Each trace is replayed from the
    // gate with no policy, then compared tick for tick (including timing and pose).
    static CombatCommand Play(LanternDuel d, LanternEnding goal)
    {
        if (!d.Puppet && (goal == LanternEnding.Guarded && d.Tick < 150 ||
            goal == LanternEnding.Reclaimed && d.Tick < 278 || goal == LanternEnding.Uncovered && d.Tick < 440))
            return default;
        int toEnemy = Math.Sign(d.EnemyX - d.X);
        if (d.Puppet && d.SafeSide && Math.Abs(d.SafeX - d.X) > 2)
            return new CombatCommand(Math.Sign(d.SafeX - d.X), Math.Sign(d.SafeY - d.Y));
        int windupReach = d.Carrying && !d.Summoner ? 18 : 46;
        if (Math.Abs(d.Y - d.EnemyY) > 5 || Math.Abs(d.EnemyX - d.X) > windupReach)
            return new CombatCommand(Math.Abs(d.EnemyX - d.X) > windupReach ? toEnemy : 0, Math.Sign(d.EnemyY - d.Y));
        bool attack = (!d.Puppet || d.Phase == MaskPhase.Open) && d.Action == CombatAction.None;
        return new CombatCommand(toEnemy != d.Facing ? toEnemy : 0, 0, basicAttack: attack);
    }

    static string State(LanternDuel d, LanternRoute r, LanternBeat beat) =>
        $"{d.Tick},{d.X},{d.Y},{d.Facing},{d.Hp},{d.Mp},{d.Phase},{d.PhaseTick},{d.EnemyX},{d.EnemyY}," +
        $"{d.EnemyFacing},{d.EnemyHp},{d.SpriteIndex},{d.Action},{d.Segment},{d.Warning},{d.Sealed},{(int)beat},{r.Flame},{r.Ending}";

    static readonly StringBuilder csv = new StringBuilder("class,aid,goal,tick,dx,dy,basic,x,y,facing,hp,mp,phase,age,enemyX,enemyY,front,enemyHp,sprite,action,segment,warning,sealed,flags,flame,ending\n");
    static void Matrix(LanternOrder order, bool summoner, LanternEnding goal)
    {
        var r = Lead(order);
        var d = new LanternDuel(r.Aid, summoner, r.X, r.Y, config);
        var trace = new List<(CombatCommand command, string state)>();
        var beats = new List<LanternBeat>();
        string key = $"{(summoner ? "hand" : "blade")},{r.Aid},{goal}";
        int lastHp = d.Hp;
        while (!d.Done && d.Tick < 3600)
        {
            CombatCommand c = Play(d, goal);
            var b = d.Step(c);
            Must(r.Resolve(r.Attempt, d.Tick, b), "tick rejected");
            Must((r.FirstCopper ? r.Copper : r.Kite) == LanternState.Burning, "lost aid");
            Must(d.SpriteIndex >= 0 && d.SpriteIndex < 64, "atlas");
            if (b != LanternBeat.None)
            {
                Must(d.Hp == lastHp, "flame damaged owner");
                beats.Add(b);
            }
            string state = State(d, r, b);
            if (d.Tick == 1 || c.BasicAttack || d.PhaseTick == 0 || b != 0 || d.LastHitTick == d.Tick || d.Hp != lastHp)
                csv.AppendLine($"{key},{d.Tick},{c.Horizontal},{c.Depth},{c.BasicAttack},{state.Substring(state.IndexOf(',') + 1)}");
            lastHp = d.Hp;
            trace.Add((c, state));
        }
        Must(r.Ending == goal && d.Ending == goal && d.Hp > 0, $"{key} {State(d,r,0)}");
        var sequence = string.Join("/", beats);
        Must(sequence == (goal == LanternEnding.Guarded ? "Cleared" : goal == LanternEnding.Reclaimed ?
            "Theft/Reclaim/Cleared" : "Theft/Sealed/Uncovered/Cleared"), sequence);
        Must(d.Step(new CombatCommand(basicAttack:true)) == 0 && d.Tick == trace.Count, "repeat clear");
        var other = Lead(order);
        var replay = new LanternDuel(other.Aid, summoner, other.X, other.Y, config);
        foreach (var step in trace)
        {
            var b = replay.Step(step.command);
            Must(other.Resolve(other.Attempt, replay.Tick, b) && State(replay, other, b) == step.state, "replay mismatch");
        }
        Console.WriteLine($"{key}: {d.Tick} ticks, HP {d.Hp}, {sequence}, replay identical");
    }

    static LanternDuel Start(LanternRoute r, bool summoner) => new LanternDuel(r.Aid, summoner, r.X, r.Y, config);
    static LanternBeat Tick(LanternRoute r, LanternDuel d, CombatCommand c = default)
    {
        LanternBeat beat = d.Step(c);
        Must(r.Resolve(r.Attempt, d.Tick, beat) && r.Ending == d.Ending, "route/duel drift");
        return beat;
    }

    static void Conflicts(LanternOrder order, bool summoner)
    {
        var r = Lead(order);
        var d = Start(r, summoner);
        while (d.Tick < 235) Tick(r, d, new CombatCommand(basicAttack: !summoner && d.Tick == 206));
        var same = Tick(r, d, new CombatCommand(basicAttack: summoner));
        Must(same == (LanternBeat.Theft | LanternBeat.Reclaim) && r.Flame == LanternState.Recovered &&
            !d.Carrying && !d.Sealed && d.Hp == d.MaxHp && d.EnemyHp == 24, "same-tick priority");
        Must(!r.Resolve(r.Attempt, d.Tick, LanternBeat.Theft), "duplicate");
        while (!d.Done && d.Tick < 2500)
            Must((Tick(r,d,Play(d, LanternEnding.Guarded)) & (LanternBeat.Theft|LanternBeat.Sealed)) == 0,"restolen");
        Must(d.Ending == LanternEnding.Reclaimed, "same-tick ending");

        r = Lead(order);
        d = Start(r,summoner);
        while (d.Tick < 427)
        {
            int dx = d.EnemyX - d.X;
            bool follow = d.Carrying && Math.Abs(dx) > 15;
            Tick(r,d,new CombatCommand(follow ? Math.Sign(dx) : 0, Math.Sign(d.EnemyY-d.Y),
                basicAttack: !summoner && d.Tick == 398));
        }
        Must(Tick(r,d,new CombatCommand(basicAttack:summoner)) == LanternBeat.Reclaim &&
            !r.Sealed && !d.Sealed && r.Flame == LanternState.Recovered, "last pursuit tick");

        r = Lead(order);
        d = Start(r,summoner);
        while (!d.Done && d.Tick < 2400) Tick(r,d);
        Must(d.Hp == 0 && d.Ending == LanternEnding.None && r.Sealed && r.Stage == LanternStage.Defeated,
            "idle player cannot win");
        int old = r.Attempt;
        Must(r.Retry() && !r.Sealed && r.Flame == LanternState.Unlit && r.Aid == LanternAid.None, "retry leaked");
        Lead(order,r);
        Must(!r.Resolve(old, 1, LanternBeat.Theft), "old duel");
        d = Start(r,summoner);
        while (!d.Done && d.Tick < 2500) Tick(r,d,Play(d,LanternEnding.Guarded));
        Must(d.Ending == LanternEnding.Guarded && !d.PartnerActive, "retry did not recover");
    }

    static void SealedTest(bool summoner, bool guard)
    {
        var r = Lead(LanternOrder.CopperFirst);
        var d = Start(r, summoner);
        while (!d.Puppet && !d.Done && d.Tick < 2000) Tick(r, d, Play(d,LanternEnding.Uncovered));
        Must(d.Sealed && d.Puppet, "missing sealed puppet");
        while (!d.Warning && d.Tick < 2200) Tick(r,d);
        int hp = d.Hp;
        bool close = false;
        while (d.Phase == MaskPhase.Raise)
        {
            // Stand in the locked sweep, face the puppet, test a guard or jump.
            int dx = Math.Sign(d.EnemyX-d.X);
            close |= Math.Abs(d.EnemyX - d.X) <= 32;
            bool press = d.PhaseTick == LanternDuel.RaiseTicks - (guard ? 10 : 34);
            Tick(r,d,new CombatCommand(!close || d.Facing != dx ? dx : 0, Math.Sign(d.EnemyY - d.Y),
                guard: press && guard && !summoner, ward: press && guard && summoner, jump: press && !guard));
        }
        Must(d.Hp == hp && (d.LastGuardTick == d.Tick) == guard, "ward/jump");
        if (summoner && guard) Must(d.LastSummon.Kind == "summon.guard.success" && d.LastSummonTick == d.Tick,"guard pose");
        while (d.Phase == MaskPhase.Swing) Tick(r,d);
        for (int i = 0; i < 100; i++) Tick(r,d,new CombatCommand(basicAttack: i == 22));
        Must(d.Sealed && d.EnemyHp == d.MaxEnemyHp && r.Flame == LanternState.Stolen, "front opened mask");
        while (!d.Done && d.Tick < 4000) Tick(r,d,Play(d,LanternEnding.Uncovered));
        Must(d.Ending == LanternEnding.Uncovered, "missed window deadlock");
    }

    static void PetAndDecoy()
    {
        var r = Lead(LanternOrder.CopperFirst);
        var d = Start(r, true);
        for (int i = 0; i < 85; i++) Tick(r,d,new CombatCommand(depth: Math.Sign(d.DecoyY-d.Y),basicAttack: i == 82));
        Must(d.HasDecoy && d.Y == d.DecoyY && d.EnemyHp == d.MaxEnemyHp,"decoy damage");
        Tick(r,d,new CombatCommand(chase:true));
        Must(d.PartnerActive && d.LastSummon.Outcome == "summon" && d.Mp == 68, "summon");
        while (d.Tick < 236) Tick(r,d,new CombatCommand(depth: Math.Sign(204-d.Y),held:SummonHold.Fox));
        Must(d.PartnerHits == 0 && d.EnemyHp == 36 && d.Carrying && d.Hp == 100, "uncommanded hit");
        Tick(r,d,new CombatCommand(chase:true));
        Must(d.LastSummon.Outcome == "pursuit" && d.PartnerHits == 1 && d.Mp == 48 &&
            d.EnemyHp == 9 && r.Flame == LanternState.Recovered,"commanded pursuit");
        Tick(r,d,new CombatCommand(chase:true));
        Must(d.PartnerHits == 1 && d.Mp == 48,"cooldown duplicated");
        while (!d.Done && d.Tick < 3000) Tick(r,d);
        Must(!d.PartnerActive && d.Hp == 0 && r.Ending == LanternEnding.None,"partner cleared alone");
    }

    static void Main()
    {
        foreach (var order in new[] { LanternOrder.CopperFirst, LanternOrder.KiteFirst })
        foreach (var summoner in new[] { false, true })
        {
            Matrix(order, summoner, LanternEnding.Guarded);
            Matrix(order, summoner, LanternEnding.Reclaimed);
            Matrix(order, summoner, LanternEnding.Uncovered);
            Conflicts(order, summoner);
        }
        SealedTest(false,false);
        SealedTest(false,true);
        SealedTest(true,false);
        SealedTest(true,true);
        PetAndDecoy();
        Console.WriteLine("PASS: 4 simultaneous theft/reclaim + no repeat; 4 last-tick pursuits; 4 idle defeat/retry/stale attempts");
        Console.WriteLine("PASS: 4 frontal rejections, guard/ward/jump and rear recovery; decoy, held pet, command and cooldown");
        File.WriteAllText("replay.csv", csv.ToString());
    }
}
