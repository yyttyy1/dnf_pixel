using System;
using System.Collections.Generic;
using System.Globalization;
using DnfPixel.Combat;

namespace F2Check
{
    public static class Fixture
    {
        public static IEnumerable<string> Replay(CombatConfig config)
        {
            yield return "case,tick,x,y,facing,action,segment,progress,hurt,jumping,lift,id,ex,ey,dir,state,state_ms,attack,tx,ty,phase,hp,reset_input,events";
            foreach (string c in new[] { "hit", "whiff", "block", "perfect", "hurt", "air", "back", "repel", "interrupt", "phase", "stun", "vanish", "jump", "reset", "bell" })
            {
                bool stone = c=="block" || c=="perfect" || c=="hurt" || c=="air" || c=="back";
                bool boss = c=="repel" || c=="phase" || c=="stun" || c=="bell" || c=="interrupt";
                var sim = new BattleSimulation(config);
                sim.StartRoom(boss ? 2 : stone || c=="vanish" ? 1 : 0);
                var e = sim.Enemies[0];
                // Only the fixture layout and starting health/state vary. No events are injected.
                if (stone || c=="vanish") sim.Enemies[1].State = EnemyState.Dead;
                if (stone) { e.X=544; e.Y=482; }
                if (c=="back") { e.X=544; e.Y=482; e.AttackSequence=1; }
                if (c=="hit") { e.X=374; e.Y=494; }
                if (c=="vanish") { e.X=352; e.Y=490; e.Health=12; }
                if (boss) { e.X=393; e.Y=488; }
                if (c=="repel" || c=="bell") e.AttackSequence=1;
                if (c=="phase") e.Health=135;
                if (c=="stun") { e.Phase=2; e.Health=95; e.X=326; }
                int total = c=="stun" ? 234 : stone ? 153 : c=="phase" || c=="vanish" ? 150 : 112;
                for (int t=0;t<=total;t++)
                {
                    bool guard=(c=="block" && t==68) || ((c=="perfect" || c=="back") && t==84);
                    bool jump=((c=="jump" || c=="reset") && t==5) || (c=="air" && t==78);
                    bool attack=(c=="hit" || c=="whiff" || c=="vanish") && t==6;
                    bool breaker=(c=="repel" || c=="interrupt" || c=="phase") && t==6;
                    int dx=c=="jump" && t>=5 && t<=72 ? 1 : c=="back" && t==84 ? -1 : 0;
                    int dy=c=="stun" && t<57 ? 1 : 0;
                    if(t>0) sim.Tick(new CombatCommand(dx,dy,attack,false,breaker,guard,jump));
                    if(c=="bell" && t==36 && !sim.RingBell()) throw new Exception("bell failed");
                    bool reset = c=="reset" && t==29;
                    if (reset) sim.ClearPendingInput();
                    var events = new List<string>();
                    while(sim.TryDrainEvent(out var ev)) events.Add(FormattableString.Invariant($"{ev.Type}:{ev.SourceId}:{ev.TargetId}:{ev.Detail}:{ev.X}:{ev.Y}:{ev.Damage}"));
                    yield return FormattableString.Invariant($"{c},{t},{sim.X},{sim.Y},{sim.Facing},{sim.Action},{sim.SegmentId},{sim.ActionProgress},{sim.HurtMs},{sim.IsJumping},{sim.JumpHeight},{e.InstanceId},{e.X},{e.Y},{e.Facing},{e.State},{e.StateMs},{e.CurrentAttack?.id},{e.TargetX},{e.TargetY},{e.Phase},{e.Health},{reset},{string.Join('|',events)}");
                }
            }
        }
    }
}
