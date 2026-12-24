using System;
using DnfPixel.Combat;
using DnfPixel.Training;

// 只通过玩家输入推进房间，读取实际导表结果，不改写房间、目标或技能状态。
public static class TrainingRoomTests
{
    private static void Check(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    private static void Hold(TrainingRoom room, int ticks, int x, int y)
    {
        var move = new PlayerCommand(x, y, false);
        for (int i = 0; i < ticks; i++) room.Tick(move);
    }

    private static void Until(TrainingRoom room, Func<bool> done, string action, bool mash = false)
    {
        for (int i = 0; i < 960 && !done(); i++)
            room.Tick(new PlayerCommand(0, 0, mash && i % 12 == 0));
        Check(done(), $"Timeout: {action}, wave={room.Wave}, phase={room.Phase}, hits={room.Hits}");
    }

    private static void WalkTo(TrainingRoom room, float x, float y)
    {
        for (int i = 0; i < 600; i++)
        {
            if (Math.Abs(room.Y - y) > 1.5f) room.Tick(new PlayerCommand(0, Math.Sign(y - room.Y), false));
            else if (Math.Abs(room.X - x) > 1.5f) room.Tick(new PlayerCommand(Math.Sign(x - room.X), 0, false));
            else return;
        }
        throw new InvalidOperationException($"Cannot reach ({x}, {y}) from ({room.X}, {room.Y})");
    }

    private static void Swing(TrainingRoom room, int aim = 0)
    {
        room.Tick(new PlayerCommand(0, 0, true, aim));
        Check(room.Skill.IsCasting, "Attack did not start");
        Until(room, () => !room.Skill.IsCasting, "swing");
    }

    private static void CheckMovementAndHits(TrainingRoom room)
    {
        Hold(room, 700, -1, -1);
        Check(room.X == TrainingRoom.Left && room.Y == TrainingRoom.Back, "Left/back bounds");
        Hold(room, 700, 1, 1);
        Check(room.X == TrainingRoom.Right && room.Y == TrainingRoom.Front, "Right/front bounds");
        room.Reset();
        var target = room.Targets[0];
        Swing(room);
        Check(room.Hits == 0, "Hit from outside sword reach");
        room.Tick(new PlayerCommand(0, 0, true));
        Hold(room, 39, 0, 0);
        room.Tick(new PlayerCommand(-1, 0, true));
        Hold(room, 10, 0, 0);
        Check(room.Facing == -1 && room.Skill.SegmentId == "windup", "Buffered attack lost its facing");
        room.Reset();
        target = room.Targets[0];
        WalkTo(room, target.X - 65, target.Y - 35);
        Swing(room);
        Check(room.Hits == 0, "Hit across depth lanes");
        WalkTo(room, room.X, target.Y);
        Swing(room, -1);
        Check(room.Hits == 0 && room.Facing == -1, "Aim away from the dummy should miss");
        float x = room.X, y = room.Y;
        room.Tick(new PlayerCommand(-1, 1, true, 1));
        Hold(room, 30, -1, 1);
        Check(room.X == x && room.Y == y && room.Facing == 1 && room.Skill.IsFrozen,
            "Attack must lock movement, respect explicit aim and freeze on contact");
        Until(room, () => !room.Skill.IsCasting, "right attack");
        Check(room.Hits == 1 && target.Health == target.MaxHealth - 12, "Wrong damage or duplicate hit");
        WalkTo(room, target.X + 65, target.Y);
        Swing(room, -1);
        Check(room.Hits == 2 && target.Health == target.MaxHealth - 24, "Left attack missed");
    }

    private static void StartSecondWave(TrainingRoom room)
    {
        room.Reset();
        var target = room.Targets[0];
        WalkTo(room, target.X - 70, target.Y);
        for (int i = 0; i < 3; i++) Swing(room);
        Check(room.Phase == RoomPhase.Intermission && room.Hits == 3, "Wave 1 did not end");
        Until(room, () => room.Wave == 2, "second wave");
        Check(room.Phase == RoomPhase.Fighting && room.Targets[0].Armed, "No active trap in wave 2");
    }

    private static void CheckDefeatAndReset(TrainingRoom room)
    {
        StartSecondWave(room);
        var target = room.Targets[0];
        WalkTo(room, target.X, target.Y);
        Check(target.Warning > 0 && room.Hearts == 3, "Missing warning before damage");
        Until(room, () => room.Hearts < 3, "first pulse");
        Check(room.Hearts == 2 && room.HurtMs > 0 && Math.Abs(room.X - target.X) > 30,
            "A pulse should cost one heart and knock the player away");
        Until(room, () => room.Finished, "defeat after repeated pulses");
        Check(room.Phase == RoomPhase.Defeated && room.Hearts == 0, "Invalid defeat");
        float elapsed = room.ElapsedMs;
        Hold(room, 120, 1, 1);
        Check(room.ElapsedMs == elapsed, "Defeated room is still running");
        room.Reset();
        Check(room.Phase == RoomPhase.Fighting && room.Wave == 1 && room.Hearts == 3 && room.Hits == 0
            && room.HurtMs == 0 && room.ElapsedMs == 0 && !room.Skill.IsCasting && room.Skill.CooldownMs == 0
            && room.Targets[0].Health == room.Targets[0].MaxHealth, "Restart leaked previous state");
    }

    private static void CheckClear(TrainingRoom room)
    {
        StartSecondWave(room);
        for (int wave = 2; wave <= TrainingRoom.WaveCount; wave++)
        {
            foreach (var target in room.Targets)
            {
                // 贴近出一刀，向场地中央纵向躲开预警，在机关冷却时回来补刀。
                int depth = target.Y < 500 ? 1 : -1;
                float x = target.X - Math.Sign(target.X - room.X) * 75;
                float y = target.Y + depth * 16;
                WalkTo(room, x, y);
                Check(target.Warning > 0, "Approaching the trap did not start a warning");
                Swing(room);
                WalkTo(room, x, target.Y + depth * 56);
                Until(room, () => target.PulseMs > 0, "dodge pulse");
                Check(room.Hearts == 3, "Player outside the pulse took damage");
                WalkTo(room, x, y);
                Until(room, () => target.Health == 0, "finish target", true);
                Until(room, () => !room.Skill.IsCasting, "finish recovery");
            }
            Until(room, () => room.Finished || room.Wave > wave, "wave transition");
        }
        Check(room.Phase == RoomPhase.Cleared && room.Hearts == 3 && room.Hits == 14,
            "Expected a no-damage clear in 14 hits");
    }

    public static void Run(CombatConfig config)
    {
        var room = new TrainingRoom(config);
        CheckMovementAndHits(room);
        CheckDefeatAndReset(room);
        CheckClear(room);
        room.Reset();
        WalkTo(room, room.Targets[0].X - 70, room.Targets[0].Y);
        Until(room, () => room.Wave == 2, "continued attack input after clearing wave 1", true);
    }
}
