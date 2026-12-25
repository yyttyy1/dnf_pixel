using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using static DnfPixel.Input.InputActionId;

internal static class TrialCueProbe
{
    static void Check(bool ok, string message)
    {
        if (!ok) throw new Exception(message);
    }

    internal static void Run(string folder, CombatConfig config, Campaign g, InputRouter keys, CampaignControls controls)
    {
        var t = g.Trial;
        var ui = new M4Game(g, keys, controls, config);
        var save = Path.Combine(folder, "save.json");
        string Before() => File.ReadAllText(save) + File.ReadAllText(save+".bak") + ProfileCodec.Encode(g.P);
        string before = Before();
        var captures = new List<string>();
        void Press(InputKey key = InputKey.None, int x = 0, int y = 0, float elapsed = CombatFrameClock.TickMs)
        {
            UnityKeyboardAdapter.Down = key;
            UnityKeyboardAdapter.X = x;
            UnityKeyboardAdapter.Y = y;
            controls.Frame(elapsed);
        }
        void Play(CombatCommand c) => Press(c.BasicAttack ? InputKey.J : c.Guard ? InputKey.I : c.Break ? InputKey.L :
            c.Chase ? InputKey.K : c.Jump ? InputKey.C : InputKey.None, c.Horizontal, c.Depth);
        void Map(InputActionId action, InputKey key) => Check(keys.Assign(action,key).Changed, action.ToString());
        void LongKeys()
        {
            Map(BasicAttack, InputKey.LeftShift); Map(Chase, InputKey.LeftControl);
            Map(Guard, InputKey.RightShift); Map(Break, InputKey.RightControl);
            Map(MoveUp, InputKey.PageUp); Map(MoveDown, InputKey.PageDown);
            string text = ui.Draw();
            if (t.Step == 3 && g.Running)
                Check(text.Contains(t.TargetY < t.Y ? "PgUp 向上" : "PgDn 向下"), "Remapped movement: " + text);
            Map(BasicAttack, InputKey.J); Map(Chase, InputKey.K); Map(Guard, InputKey.I); Map(Break, InputKey.L);
            Map(MoveUp, InputKey.UpArrow); Map(MoveDown, InputKey.DownArrow);
        }
        void Freeze()
        {
            var stamp = (t.Elapsed,t.Marks,t.NextPulseIn,t.TicksLeft,t.TargetX,t.TargetY,t.Hp,t.Mp);
            string text = ui.Draw();
            Press(InputKey.P);
            Press(InputKey.J,1,-1,800);
            Press(InputKey.L,0,1,700);
            Check(controls.Paused && ui.Draw() == text &&
                stamp == (t.Elapsed,t.Marks,t.NextPulseIn,t.TicksLeft,t.TargetX,t.TargetY,t.Hp,t.Mp), "Paused HUD changed");
            Press(InputKey.P);
            Check(!controls.Paused && ui.Draw() == text, "Pause released a buffered action");
        }
        void Clean()
        {
            var rule = CampaignTables.Rules.Single();
            Check(g.Running && t.Step == 0 && t.Elapsed == 0 && t.LocalTick == 0 && t.Marks == 0 &&
                t.Failure == null && t.NextPulseIn == 0 && t.Hp == rule.MaxHp && t.Mp == rule.MaxMp &&
                t.BossHp == rule.BossHp && t.Action == CombatAction.None && t.X == rule.SpawnX && t.Y == rule.CenterY &&
                t.PendingEndingId == null && ui.Draw().Contains("印记  0 / 2") && !ui.Draw().Contains("脉冲"), "Dirty retry");
            Check(before == Before(), "Display, retry or failure changed save");
        }
        Press(InputKey.Z);
        Check(t.ExtraSkills == TrialDecision.PendingReview && t.EquippedSkills.All(id => id != null), "Trial F/G/H fixture");
        Check(ui.Draw().Contains("X 普攻") && ui.Draw().Contains("Esc 暂停"), "Default labels");
        Map(BasicAttack,InputKey.J); Map(Chase,InputKey.K); Map(Break,InputKey.L); Map(Guard,InputKey.I);
        Map(Retry,InputKey.T); Map(Interact,InputKey.E); Map(Pause,InputKey.P);
        Check(ui.Draw().Contains("J 普攻") && ui.Draw().Contains("K 追斩") && ui.Draw().Contains("P 暂停"), "Rebind");
        foreach (var key in new[] {InputKey.F, InputKey.Q, InputKey.G, InputKey.H, InputKey.X})
        {
            Press(key);
            Check(t.Action == CombatAction.None && t.Mp == 100, "Inactive key fired: " + key);
        }
        var extra = g.Command(0,0,_ => true);
        Check(extra.EquippedSkillId == null && extra.SecondSkillId == null && extra.ThirdSkillId == null, "Trial slots");
        while (g.Running && t.Elapsed < 4000) Press();
        Check(t.Failure == "Expired:Beat" && ui.Draw().Contains("阶段超时"), "Beat expiry");
        Press(InputKey.R);
        Check(g.Defeated, "Old retry binding fired");
        ui.Draw("T   重新试炼");
        Clean();
        Console.WriteLine("PASS default and remapped keys, F/Q/G/H suppressed, old X/R ignored, click reset");

        void FailAt(int stage, string failure, bool hitFirst = false)
        {
            var script = new TrialInputs("chase");
            while (g.Running && t.Elapsed < 4000)
            {
                if (t.Step < stage || (hitFirst && t.Marks == 0)) Play(script.Next(t));
                else if (failure == "Expired:Drain" && t.LocalTick < 100) Press(y:-1);
                else Press();
                if (failure == "Expired:Drain" && t.Step == 2 && t.LocalTick == 179)
                    Check(ui.Draw().Contains("已在脉冲线外") && !ui.Draw().Contains("向下回中线"), "Unsafe lane prompt");
                if (t.Step == 2 && t.LocalTick == 720 && g.Running)
                    Check(t.NextPulseIn == 180 && ui.Draw().Contains("脉冲已结束"), "Phantom fifth pulse");
            }
            string text = ui.Draw();
            if (stage == 2) LongKeys();
            captures.Add(text);
            Check(t.Step == stage && t.Failure == failure && text.Contains(failure == "Defeated" ? "被脉冲击倒" : "阶段超时") &&
                !text.Contains("倒计时") && text.Contains("E   回镇") && (!hitFirst || text.Contains("印记  1 / 2")), failure + ": " + text);
            Press(InputKey.T);
            Clean();
        }
        FailAt(0,"Expired:Beat",true);
        FailAt(1,"Expired:Beat",true);
        FailAt(2,"Expired:Drain");
        FailAt(2,"Defeated");
        FailAt(3,"Expired:Fold",true);
        FailAt(4,"Expired:Fold",true);
        FailAt(5,"Expired:Core");
        Console.WriteLine("PASS all six phase expiries + actual pulse defeat, no phantom fifth pulse, retry and profile isolation");

        var mirrorY = new HashSet<int>();
        void Win(string replay)
        {
            var script = new TrialInputs(replay);
            int phases = 0, marks = 0, pulses = 0, opens = 0;
            while (g.Running && t.Elapsed < 4000)
            {
                string text = ui.Draw();
                int step = t.Step;
                var cue = CampaignTables.Cues[step];
                Check(text.Contains($"{step+1}/6   {cue.Name}") && !text.Contains("剩余 0.00 秒"), text);
                if (t.LocalTick == 0)
                {
                    LongKeys();
                    captures.Add(text);
                    Check(t.Marks == 0 && t.OpensIn == cue.OpenTick && text.Contains("后开窗"), text);
                    phases++;
                    if (step == 3) mirrorY.Add(t.TargetY);
                    if (step >= 3)
                        Check(text.Contains(t.TargetY < t.Y ? "↑ 向上" : "↓ 向下"), "Depth correction " + text);
                }
                if (t.LocalTick == cue.OpenTick)
                {
                    Check(text.Contains("命中窗口开启"), text);
                    opens++;
                }
                if (step == 2)
                {
                    if (t.LocalTick == 0) Check(t.Mp == 0 && text.Contains("I 正面格挡") && text.Contains("1.50 秒"), text);
                    if (t.LocalTick == 179)
                    {
                        Check(t.NextPulseIn == 1 && text.Contains("脉冲倒计时  0.01 秒"), text);
                        Freeze();
                        captures.Add(text);
                    }
                    if (t.LocalTick == 180)
                    {
                        Check(t.NextPulseIn == 180 && text.Contains("脉冲倒计时  1.50 秒"), text);
                        pulses++;
                    }
                    if (t.LocalTick == 259) Check(text.Contains("L 破势命中"), text);
                }
                else Check(!text.Contains("脉冲"), "Pulse leaked " + text);
                if (step == 3 || step == 4)
                {
                    Check(t.TargetX == (t.Marks == 0 ? cue.TargetX : cue.FarX), "Mirror position");
                    var line = UnityEngine.GUI.Lines.Single(r => r.w == 56);
                    Check(Math.Abs(line.x+28 - t.TargetX*1280f/1194) < 1 && Math.Abs(line.y-8 - t.TargetY*720f/672) < 1,
                          "Target marker detached");
                    Check(text.Contains(t.Marks == 0 ? "第一镜" : "第二镜"), text);
                }
                int previous = t.Marks;
                Play(script.Next(t));
                if (previous == 0 && t.Marks == 1)
                {
                    marks++;
                    Check(ui.Draw().Contains("印记  1 / 2"), "Missed mark");
                    captures.Add(ui.Draw());
                    if (step >= 3) Freeze();
                }
            }
            Check(g.Cleared && t.BossHp == 0 && phases == 6 && opens == 6 && marks == 4 && pulses == 1,
                  $"Replay failed: {g.LastSignal} {phases}/{opens}/{marks}/{pulses}");
            string request = t.PendingEndingId;
            string victory = g.LastSignal;
            Check(victory == t.Elapsed + ":Victory:ENDGAME_TRIAL" && ui.Draw().Contains("战胜抹平者"), victory);
            Press(InputKey.T);
            t.Tick(default);
            Check(g.Cleared && !t.TryDrain(out _) && !t.Retry() && request == t.PendingEndingId && g.LastSignal == victory,
                  "Repeated victory or retry after clear");
            Console.WriteLine($"PASS {replay} tick {t.Elapsed}, HP {t.Hp:0.#}, six windows, four marks, pulse + fold pause");
        }
        Win("chase");
        Check(!g.Ended && t.PendingEndingId != null && before == Before(), "Early save");
        string ticket = t.PendingEndingId;
        using (File.Open(save+".tmp",FileMode.OpenOrCreate,FileAccess.Write,FileShare.None)) Press(InputKey.E);
        Check(!g.Ended && g.Cleared && t.PendingEndingId == ticket && ui.Draw().Contains(g.Message), "Blocked settlement");
        Press(InputKey.E);
        Check(!g.InRoom && g.Ended && !t.TryRecordEnding(ticket,out _), "Missing or repeated ending");
        string saved = Before();
        for (ulong seed = 0; seed < 8 && mirrorY.Count < 2; ++seed)
        {
            Check(t.Enter(seed), "Re-entry");
            Win("guard");
            Check(t.PendingEndingId == null && !t.TryRecordEnding(ticket,out _), "Second ending ticket");
            Press(InputKey.E);
            Check(t.Marks == 0 && t.NextPulseIn == 0 && t.TicksLeft == 0 && t.OpensIn == 0 && t.TargetX == 0 &&
                  t.TargetY == 0 && t.Failure == null && saved == Before(), "Stale room or second save");
        }
        Check(mirrorY.SetEquals(new[] {444,556}), "Missing mirror");
        Check(new Campaign(config, save).P.world.worldFlags.Count(f => f == TrialGate.CompletionFlag) == 1, "Ending count");
        File.WriteAllLines(Path.Combine(folder,"hud.txt"),captures);
        Console.WriteLine("PASS mirror Y 444/556, blocked write + retry, one persisted ending, stale ticket denied");
    }
}
