using System;
using System.Diagnostics;
using System.Linq;
using System.Threading;
using DnfPixel.Combat;
using DnfPixel.Input;
using Key = DnfPixel.Input.InputActionId;
using static System.Console;

namespace M4.ManualRoute;

public sealed partial class Town
{
    readonly InputProfile keys = InputProfile.CreateDefault();
    Key Resolve(string name) => InputKeyCatalog.TryParse(name, out var key) ? keys.Resolve(key) : Key.None;

    // Exactly one edge per line. A duration extends only the direction, never the attack.
    void Step(string text)
    {
        var words = text.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        string press = words.Length == 0 ? "." : words[0];
        int hold = 24;
        int dir = press[0] - '0';
        bool moving = dir >= 1 && dir <= 9;
        string button = moving ? press[1..] : press;
        if (words.Length > 2 || words.Length == 2 && !int.TryParse(words[1], out hold) || hold < 1 || hold > 120 ||
            button.Length > 1 || !".XASDCFGHZ".Contains(button))
        {
            WriteLine("输入格式：方向 1–9 + 一次动作，可选空格和步数 1–120。如 6X 24、D、. 60。时间未推进。");
            return;
        }
        int dx = moving ? (dir-1)%3 - 1 : 0, dy = moving ? 1 - (dir-1)/3 : 0;
        var action = button == "." || button.Length == 0 ? Key.None : Resolve(button);
        for (int i = 0; i < hold && Running; i++) Tick(dx, dy, i == 0 ? action : Key.None);
    }

    // A terminal reports key-down, not key-up. Arrow taps move for 20 ticks like ConsoleTrial.
    void Live()
    {
        if (IsInputRedirected || IsOutputRedirected || WindowWidth < 76 || WindowHeight < 16)
        {
            WriteLine("实时模式需要 76×16 以上的交互终端。仍可逐拍操作。");
            return;
        }
        try
        {
            Clear();
            int dx = 0, dy = 0, hold = 0, drawn = -10;
            var frames = new CombatFrameClock();
            var clock = Stopwatch.StartNew();
            while (Running)
            {
                if (tick - drawn >= 6)
                {
                    if (WindowWidth < 76 || WindowHeight < 16) break;
                    SetCursorPosition(0, 0);
                    var lines = Hud().Prepend("实时 · 方向键移动  X/A/S/D/C/F/G/H  Z 敲钟  Esc 暂停并返回逐拍").ToArray();
                    for (int i = 0; i < 14; i++)
                    {
                        string line = i < lines.Length ? lines[i] : "";
                        int width = line.Sum(c => c < 128 ? 1 : 2);
                        WriteLine(line + new string(' ', Math.Max(0, WindowWidth - width - 1)));
                    }
                    drawn = tick;
                }
                Thread.Sleep(5);
                int count = frames.AccumulateMs((float)clock.Elapsed.TotalMilliseconds);
                clock.Restart();
                for (int i = 0; i < count && Running; i++)
                {
                    var action = KeyAvailable ? Resolve(ReadKey(true).Key.ToString()) : Key.None;
                    if (action == Key.Pause) return;
                    if (action is Key.MoveLeft or Key.MoveRight or Key.MoveUp or Key.MoveDown)
                    {
                        dx = action == Key.MoveLeft ? -1 : action == Key.MoveRight ? 1 : 0;
                        dy = action == Key.MoveUp ? -1 : action == Key.MoveDown ? 1 : 0;
                        hold = 20;
                    }
                    Tick(hold > 0 ? dx : 0, hold > 0 ? dy : 0, action);
                    if (hold > 0) hold--;
                }
            }
        }
        catch (Exception e) when (e is System.IO.IOException or InvalidOperationException or ArgumentOutOfRangeException)
        {
            WriteLine("实时终端不可用，已暂停并回到逐拍。" + e.Message);
        }
    }
}
