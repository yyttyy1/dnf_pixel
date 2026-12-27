using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Combat;

namespace DnfPixel.Adventure
{
    internal static partial class ReplayProbe
    {
        internal sealed class Row
        {
            internal int Tick, Frame;
            internal string Command, Lock="", Zone="", State, Damage, Ground="", Label="", Cues="", Signals="";
            internal bool Contact, Covered, Render;
            internal float Before;
        }

        sealed class Trace
        {
            internal string Id, Mode, Build;
            internal int Frame, FirstWarning, Attack, Interrupt, Hurt, Perfect, Block, Accepted, Requests, Contacts;
            internal float Lost;
            internal Mask Mask;
            internal string Lock;
            internal readonly List<Row> Rows = new();
            internal readonly List<(int tick,string id,int ms)> Pending = new();
            internal Row Last => Rows[Rows.Count-1];
            internal int FirstVisible => Rows.FirstOrDefault(r=>r.Render && r.Ground!="")?.Tick ?? 0;
            internal int VisibleCount => Rows.Count(r=>r.Render && r.Ground!="");
        }

        static Trace trace;
        static StreamWriter ticks, events, cases, diff;
        static void Require(bool ok,string message)
        {
            if (!ok) throw new InvalidOperationException($"{trace?.Id}/{trace?.Mode} t={trace?.Rows.Count}: {message}");
        }

        static void Write(StreamWriter writer, params object[] cells) => writer.WriteLine(string.Join(",",
            cells.Select(c => "\""+(c?.ToString() ?? "").Replace("\"","\"\"")+"\"")));

        internal static void Begin(BattleSimulation b,CombatCommand c)
        {
            var row = new Row { Tick=trace.Rows.Count+1, Frame=trace.Frame, Before=b.Hp,
                Command=$"{c.Horizontal}:{c.Depth}|{(c.BasicAttack?"BasicAttack":"")}{(c.Chase?"Chase":"")}{(c.Guard?"Guard":"")}{(c.Break?"Break":"")}{(c.Jump?"Jump":"")}"+
                    $"|{c.Updraft}:{c.Traverse}:{c.TraverseX}:{c.TraverseY}:{c.Ward}:{c.Held}|{c.EquippedSkillId}:{c.SecondSkillId}:{c.ThirdSkillId}" };
            trace.Rows.Add(row);
        }

        // Called at the resolver entry, before guard, invulnerability or knockback move the player's feet.
        internal static void CheckZone(BattleSimulation b,CombatEnemy enemy,EnemyAttackDefinition a,float? from,float? to)
        {
            var r=trace.Last;
            Require(r.Zone=="" && trace.Mask!=null,"unsupported overlapping attack or missing warning");
            r.Covered=trace.Mask.Covers(b.X,b.Y);
            string shape = from.HasValue ? $"sweep:{from}:{to}:{enemy.Radius}:axis={enemy.ChargeAxisY}:dy={Math.Abs(enemy.ChargeAxisY-b.Y)}"
                : $"area:{enemy.TargetX}:{enemy.TargetY}:dx={b.X-enemy.TargetX}:dy={b.Y-enemy.TargetY}";
            r.Zone=$"{a.id}|feet={b.X}:{b.Y}|{shape}|projected={r.Covered}";
        }

        internal static void Contact()
        {
            Require(trace.Last.Zone!="", "unobserved resolver");
            trace.Last.Contact=true;
            trace.Contacts++;
        }

        static void Signal(CombatEvent e)
        {
            var r=trace.Last;
            r.Signals+=$"{e.Type}:{e.SourceId}:{e.TargetId}:{e.Detail}:{e.X}:{e.Y}:{e.Damage};";
            Write(events, trace.Id, trace.Mode, r.Tick, r.Frame, e.Type, e.SourceId, e.TargetId, e.Detail, e.X, e.Y, e.Damage, null, null);
            switch (e.Type)
            {
                case CombatEventType.EnemyWarning:
                    Require(trace.FirstWarning==0,"case must end before second warning");
                    trace.FirstWarning=r.Tick;
                    break;
                case CombatEventType.EnemyAttack: trace.Attack=r.Tick; break;
                case CombatEventType.Interrupted: trace.Interrupt=r.Tick; break;
                case CombatEventType.PlayerHurt: trace.Hurt=r.Tick; break;
                case CombatEventType.PerfectBlocked: trace.Perfect=r.Tick; break;
                case CombatEventType.Blocked: trace.Block=r.Tick; break;
            }
        }

        static void Audio(string id,int ms)
        {
            trace.Last.Cues+=$"{id}:{ms};";
            trace.Pending.Add((trace.Rows.Count,id,ms));
        }

        internal static void End(BattleSimulation b)
        {
            var r=trace.Last;
            var enemy=b.Enemies.Single();
            var a=enemy.CurrentAttack;
            if (enemy.IsWarning && a!=null)
            {
                string key=$"{enemy.InstanceId}:{a.id}:{enemy.X}:{enemy.Y}:{enemy.ChargeAxisY}:{enemy.ChargeDirection}:{enemy.TargetX}:{enemy.TargetY}";
                if (trace.Lock!=key)
                {
                    trace.Mask=Project(enemy);
                    trace.Lock=key;
                }
                r.Ground=trace.Mask.Geometry+"|"+trace.Mask.Digest;
                r.Label=Caption(b,enemy);
            }
            r.Lock=trace.Lock ?? "";
            r.State=$"{b.X}:{b.Y}:{b.Facing}:{b.Action}:{b.SegmentId}:{b.Mp}:{b.HurtMs}:{b.GuardCooldownMs}:{b.BreakCooldownMs}|"+
                    $"{enemy.State}:{enemy.StateMs}:{enemy.X}:{enemy.Y}:{enemy.Health}:{enemy.AttackResolved}";
            r.Damage=$"{r.Before}:{b.Hp}:{r.Before-b.Hp}";
            trace.Lost+=r.Before-b.Hp;
        }
    }
}
