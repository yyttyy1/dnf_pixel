using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Threading;
using DnfPixel.Combat;
using DnfPixel.Input;
using Key = DnfPixel.Input.InputActionId;

namespace M4.SoloTrial
{
    // Local, interactive terminal harness. An arrow tap travels for 20 ticks.
    public static class ConsoleTrial
    {
        static void Draw(TrialRoom r, bool paused, string last)
        {
            Console.SetCursorPosition(0, 0);
            string tip = r.Phase == Mechanic.Beat ? "开窗后对准目标打两下；也可普攻接追斩" :
                r.Phase == Mechanic.Drain ? "对准目标普攻或正面格挡回蓝，攒够 25 后破势" :
                r.Phase == Mechanic.Fold ? "纵深换线，先破第一镜，再突进或转身走位打第二镜" : "回中线打掉剩余核心";
            Console.WriteLine($"抹平者  {r.Name}  {(paused ? "暂停" : r.State.ToString()),-12} {r.Failure,-20}");
            Console.WriteLine($"HP {r.Hp,5:0.#}  MP {r.Mp,4}  核心 {r.BossHp,4}  {r.Action,-15}");
            Console.WriteLine($"角色 {r.X,4:0},{r.Y,4:0}  目标 {r.TargetX,4},{r.TargetY,4}  印记 {r.Marks}/2   ");
            Console.WriteLine($"开窗 {r.OpensIn/120f,4:0.00}s  剩余 {r.TicksLeft/120f,4:0.00}s  脉冲 {r.NextPulseIn/120f,4:0.00}s   ");
            Console.WriteLine(tip + "                            ");
            Console.WriteLine(last.PadRight(52));
            Console.WriteLine("失败后重试键从头开始，交互键离场。     ");
        }

        static Key Read(InputProfile keys)
        {
            var key = Console.ReadKey(true).Key;
            string name = key == ConsoleKey.Spacebar ? "Space" : key.ToString();
            if (key >= ConsoleKey.D0 && key <= ConsoleKey.D9) name = "Digit" + name.Substring(1);
            return InputKeyCatalog.TryParse(name, out var input) ? keys.Resolve(input) : Key.None;
        }

        public static void Play(TrialRoom room, CombatBuild build, InputProfile keys)
        {
            if (Console.IsInputRedirected || Console.IsOutputRedirected)
                throw new InvalidOperationException("Use an interactive terminal for -Play");
            Console.WriteLine("抹平者 · 试炼练习（使用候选满级档，不写盘）");
            foreach (var id in new[] { Key.MoveUp, Key.MoveDown, Key.MoveLeft, Key.MoveRight, Key.BasicAttack,
                Key.Chase, Key.Break, Key.Guard, Key.Jump, Key.Pause, Key.Retry, Key.Interact })
                Console.Write(InputActionCatalog.Get(id).DisplayName + "=" + keys.GetKey(id) + "  ");
            Console.WriteLine("\n方向轻点约 48 横 / 28 深。交互开始或离开；暂停键切换暂停。\n");
            while (Read(keys) != Key.Interact) { }
            var cleared = new HashSet<string> { "C4-04" };
            if (!room.Enter("ENDGAME_TRIAL", TrialChecks.Fixture(), cleared, build, Array.Empty<string>(), 20261225))
                throw new InvalidOperationException("Trial entry failed");
            var clock = Stopwatch.StartNew();
            var frames = new CombatFrameClock();
            int dx = 0, dy = 0, ticks = 0;
            string last = "";
            bool paused = false;
            int drawnAt = -1;
            bool drewPause = false;
            Console.Clear();
            while (true)
            {
                Thread.Sleep(8);
                int count = frames.AccumulateMs((float)clock.Elapsed.TotalMilliseconds);
                clock.Restart();
                if (count == 0) continue;
                var key = Console.KeyAvailable ? Read(keys) : Key.None;
                if (key == Key.Interact) { room.Leave(); Console.WriteLine(); return; }
                if (key == Key.Pause) { paused = !paused; ticks = 0; }
                if (key == Key.Retry && room.Retry()) { paused = false; ticks = 0; }
                if (!paused && room.State == TrialState.Fighting)
                {
                    if (key == Key.MoveLeft || key == Key.MoveRight || key == Key.MoveUp || key == Key.MoveDown)
                    {
                        dx = key == Key.MoveLeft ? -1 : key == Key.MoveRight ? 1 : 0;
                        dy = key == Key.MoveUp ? -1 : key == Key.MoveDown ? 1 : 0;
                        ticks = 20;
                    }
                    for (int i = 0; i < count; i++)
                    {
                        room.Tick(new CombatCommand(ticks > 0 ? dx : 0, ticks > 0 ? dy : 0,
                            key == Key.BasicAttack, key == Key.Chase, key == Key.Break, key == Key.Guard, key == Key.Jump));
                        if (ticks > 0) ticks--;
                        key = Key.None;
                    }
                }
                while (room.TryDrain(out var ev)) last = ev;
                if (drawnAt < 0 || paused != drewPause || drawnAt > room.Elapsed || room.Elapsed - drawnAt >= 4 ||
                    (room.State != TrialState.Fighting && room.Elapsed != drawnAt))
                {
                    Draw(room, paused, last);
                    drawnAt = room.Elapsed;
                    drewPause = paused;
                }
            }
        }
    }
}
