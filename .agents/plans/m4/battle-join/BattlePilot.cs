using System;
using System.Linq;
using DnfPixel.Combat;

// Test recorder only. Never installed into Assets. The second pass consumes the recorded
// commands verbatim and does not look at the enemies to choose inputs.
public static class BattlePilot
{
    public static CombatCommand Next(BattleSimulation b, int tick)
    {
        var live = b.Enemies.Where(e => e.IsAlive);
        var e = live.FirstOrDefault(x => x.Definition.id == "mine_slinger" || x.Definition.id == "court_scribe")
            ?? live.FirstOrDefault();
        if (e == null) return new CombatCommand(basicAttack: tick % 7 == 0);
        if (b.EncounterId == "C2-03" && tick < 213)
        {
            bool upper = b.EncounterBranch == "C2-A";
            int turn = upper ? 32 : 46;
            return new CombatCommand(1, tick >= turn && tick < turn + 45 ? (upper ? 1 : -1) : 0);
        }
        float dx = e.X - b.X, dy = e.Y - b.Y;
        int face = Math.Sign(dx), depth = Math.Abs(dy) > 12 ? Math.Sign(dy) : 0;
        float distance = Math.Abs(dx);
        bool near = distance <= 65 + e.Radius && Math.Abs(dy) < 25;
        if (e.Definition.id == "court_mirror" && e.IsWarning && dx * e.Facing <= 0)
            return new CombatCommand(-e.Facing, depth);
        if (e.Definition.id == "mine_shield" && b.MineShieldRaised(e) && b.BreakCooldownMs > 0 &&
            e.IsWarning && e.StateDurationMs - e.StateMs < 150 && b.GuardCooldownMs <= 0)
            return new CombatCommand(face, guard:true);
        if (b.CourtWall?.Active == true && b.CourtWall.SealedAt(b.Y) &&
            ((dx > 0 && b.X <= b.CourtWall.LeftX && e.X > b.CourtWall.LeftX) ||
             (dx < 0 && b.X >= b.CourtWall.RightX && e.X < b.CourtWall.RightX)) && !near)
            return new CombatCommand(face, Math.Sign((b.CourtWall.GapBottom + b.CourtWall.GapTop) / 2 - b.Y));
        if (!near) return new CombatCommand(distance > 52 ? face : 0, depth);
        if (b.Action == CombatAction.None && b.HurtMs <= 0 && b.BreakCooldownMs <= 0 && b.Mp >= 25 &&
            (b.MineShieldRaised(e) || (e.IsInterruptible && e.StateDurationMs - e.StateMs > 370)))
            return new CombatCommand(face, @break:true);
        return new CombatCommand(face, depth, basicAttack: tick % 7 == 0);
    }
}
