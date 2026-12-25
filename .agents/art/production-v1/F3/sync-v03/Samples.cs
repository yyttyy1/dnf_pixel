using System.Collections.Generic;
using DnfPixel.Combat;
public static class F3Samples
{
    static readonly List<object> samples = new List<object>();
    public static void Push(string scenario, int tick, BattleSimulation battle)
    {
        foreach (var e in battle.Enemies)
        {
            samples.Add(new {
                scenario, tick, enemy=e.InstanceId, seq=e.AttackSequence,
                state=e.State.ToString(), ms=e.StateMs, attack=e.CurrentAttack?.id,
                ex=e.X, ey=e.Y, px=battle.X, py=battle.Y, dir=e.ChargeDirection,
                axis=e.ChargeAxisY, tx=e.TargetX, ty=e.TargetY, progress=e.WarningProgress,
                canBreak=e.IsInterruptible, facing=e.Facing
            });
        }
    }
    public static void Save(string path) => System.IO.File.WriteAllText(path, System.Text.Json.JsonSerializer.Serialize(samples));
}
