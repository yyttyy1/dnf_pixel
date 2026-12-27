using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.SummonTactics;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        internal readonly TacticFeedback Feedback = new TacticFeedback();
        BattleSimulation currentBattle;
        internal BattleSimulation Battle
        {
            get => currentBattle;
            private set
            {
                if (currentBattle != value) Feedback.Reset(null, null, null);
                currentBattle = value;
            }
        }
    }

    // Audio and text share the accepted event, never the audio device or its volume.
    internal sealed class TacticFeedback
    {
        internal readonly struct Mark
        {
            internal readonly string Id, Text, Target;
            internal readonly int Until;
            internal readonly float Damage;
            internal Mark(string id, string text, string target, int until, float damage)
            { Id = id; Text = text; Target = target; Until = until; Damage = damage; }
        }

        readonly List<Mark> recent = new List<Mark>(5);
        internal IReadOnlyList<Mark> Recent => recent;
        readonly HashSet<(long run, long cmd, string leg, string target)> seen =
            new HashSet<(long, long, string, string)>();
        readonly HashSet<string> postSounds = new HashSet<string>();
        readonly List<string> aggregates = new List<string>();
        BattleSimulation battle;
        RangeDrill range;
        Action<string,int> play;
        int clock;
        long run;
        bool blocked, advancing;

        // Closing a live room and losing focus also dismiss pets. Those out-of-step
        // cancellations should not play a stale cue back in town or after refocus.
        internal readonly struct Step : IDisposable
        {
            readonly TacticFeedback feedback;
            internal Step(TacticFeedback value) => feedback = value;
            public void Dispose() => feedback.advancing = false;
        }

        internal void Reset(BattleSimulation next, RangeDrill drill, Action<string,int> sound)
        {
            if (battle != null) battle.OrderSignal -= Order;
            if (range != null) { range.Signal -= Room; range.Contact -= Contact; }
            battle = next; range = drill; play = sound;
            Clear();
            if (battle != null) battle.OrderSignal += Order;
            if (range != null) { range.Signal += Room; range.Contact += Contact; }
        }

        void Clear()
        {
            run = battle?.Summon?.RunId ?? 0;
            clock = 0; recent.Clear(); seen.Clear();
            blocked = false; aggregates.Clear(); postSounds.Clear();
        }

        internal Step BeginTick()
        {
            if ((battle?.Summon?.RunId ?? 0) != run) Clear(); // lost focus, fresh contracts
            advancing = true;
            blocked = false; aggregates.Clear(); postSounds.Clear();
            clock++;
            while (recent.Count > 0 && recent[0].Until <= clock) recent.RemoveAt(0);
            return new Step(this);
        }

        // Filter only the redundant sound after Campaign.Signal has seen the raw combat event.
        // A basic hand strike or another pet on the very same tick remains audible.
        internal bool Replaces(CombatEvent e)
        {
            switch (e.Type)
            {
                case CombatEventType.ActionStarted:
                    return e.Detail == "summon.command.return_arc" || e.Detail == "summon.command.step_wall";
                case CombatEventType.Hit:
                    return range != null || e.TargetId == null && aggregates.Remove(e.SourceId);
                case CombatEventType.Blocked:
                    if (e.SourceId != "player") return false;
                    if (range != null) return true;
                    if (blocked && (e.Detail == "thrower_stone" || e.Detail == "mine_ore"))
                    { blocked = false; return true; }
                    break;
                case CombatEventType.PerfectBlocked:
                case CombatEventType.PlayerHurt:
                case CombatEventType.Defeated:
                    return range != null;
            }
            return false;
        }

        static string Who(string target) => target == "near" ? "近桩" : target == "far" ? "远桩" : "";
        void Show(string id, string text, bool audible = true, string target = null,
            float damage = 0, bool killed = false, int deadline = 0)
        {
            if (recent.Count == 5) recent.RemoveAt(0);
            if (damage > 0) text += $"  {Who(target)} −{damage:0.##}" + (killed ? "  击倒" : "");
            recent.Add(new Mark(id, text, target, clock + 84, damage));
            if (audible) play(id, deadline);
        }

        void Order(OrderEvent e)
        {
            if (range?.Done == true || e.RunId != run || !advancing && e.Phase == "cancel") return;
            bool fox = e.SkillId == OrderState.Arc;
            if (!fox && e.SkillId != OrderState.Wall) return;
            bool first = seen.Add((run,e.CommandSequence,e.Phase,null));
            bool hit = e.Amount > 0 && e.TargetId != null && e.AttackSequence > 0;
            if (hit)
            {
                if (!seen.Add((run,e.CommandSequence,e.Phase,e.TargetId))) return;
                if (first) aggregates.Add((fox ? "pet.ember." : "pet.stone.") + e.PetInstanceId);
            }
            else if (!first) return;
            switch (e.Phase)
            {
                case "cast":
                    Show(fox ? "V12FoxCast" : "V12StoneCast", fox ? "火狐  ·  折返令" : "矿甲犰  ·  踏垒令");
                    break;
                case "out": case "back": case "step":
                    string dir = e.ToX > e.FromX ? "→" : e.ToX < e.FromX ? "←" : e.ToY > e.FromY ? "↓" : e.ToY < e.FromY ? "↑" : "·";
                    string label = (e.Phase == "step" ? "立垒 " : e.Phase == "back" ? "回程 " : "去程 ") + dir;
                    string id = e.Phase == "step" ? (hit ? "V12StoneStep" : "V12StonePlant") :
                        e.Phase == "back" ? (hit ? "V12FoxBack" : "V12FoxBackAir") : (hit ? "V12FoxOut" : "V12FoxOutAir");
                    Show(id, label + (hit ? "" : "  未命中"), first, e.TargetId, hit ? e.Amount : 0, e.Killed);
                    break;
                case "block": blocked = true; Show("V12StoneBlock", "护垒挡下  ·  已消耗"); break;
                case "expire": Show("V12Expire", fox ? "收令超时  ·  火狐归队" : "护垒消散"); break;
                case "cancel": Show("V12Cancel", fox ? "折返中止" : "踏垒中止"); break;
            }
        }

        void Contact(RangeHit h)
        {
            // P41 emits Signal(hit) BEFORE P39 resolves the order. Contact arrives after the
            // grouped receipt, with actual attribution. Never infer a hit from the last cast.
            if (h.Outcome == "out" || h.Outcome == "back" || h.Outcome == "step") return;
            Show(h.Target == "near" ? "V12Near" : "V12Far", "命中", postSounds.Add(h.Target), h.Target, h.Amount, h.Killed);
        }

        void Room(RangeCue e)
        {
            switch (e.Kind)
            {
                case "open": Show("V12Open", "三桩阵  ·  开始"); break;
                case "swap": Show("V12Swap", range.Mode == RangeMode.Relay ? "远桩前移" : e.Y > 500 ? "远桩换到下路 ↓" : "远桩换到上路 ↑"); break;
                case "warning": Show("V12Volley", e.Y > 500 ? "下路来箭  ←" : "上路来箭  ←", deadline:(int)Math.Ceiling(e.Amount*1000.0/120)); break;
                case "block": if (!blocked) Show("V12Guard", "已挡箭"); break;
                case "hurt": Show("V12Hurt", $"中箭  ·  生命 −{e.Amount:0.##}"); break;
                case "escort": Show("V12Lamp", $"漏箭  ·  灯火 −{e.Amount:0.##}"); break;
                case "clear": Show("V12Clear", "练习达成"); break;
                case "fail": Show("V12Fail", "练习未达成"); break;
            }
        }
    }
}
