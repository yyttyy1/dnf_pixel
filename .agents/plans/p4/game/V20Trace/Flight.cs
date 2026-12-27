using System;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.StoneReview;
using DnfPixel.MirrorTrace;
using static DnfPixel.P53.EchoBench;

namespace DnfPixel.MirrorTrace
{
    public sealed partial class TraceRecorder
    {
        // Capture the acceptance serial before the actor can switch to a different action.
        internal CastId WaveSource(string owner)
        {
            if (disposed || sword.Skill != Skill) throw new InvalidOperationException("missing cast");
            return new CastId(run.ToString(),seat,owner,checked((int)sword.Action));
        }

        internal void WaveEvent(CastId cast, string kind, Pose origin, int index=-1, string target=null, float loss=0)
        {
            if (disposed || cast.RunId!=run.ToString() || cast.Seat!=seat) throw new InvalidOperationException("wrong room");
            Add(new Origin(Skill,cast.Cast),"entity",kind,"edge_storm_echo",Segment,attack:index+1,
                target:target,amount:loss,x:origin.X,y:origin.Y);
        }
    }
}

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        // One offline drill in an ordinary room. No public config, saved toggle, or new skill.
        internal sealed class WaveTrial
        {
            internal string Owner;
            internal CastId Source;
            internal Pose Anchor;
            internal SkillTimeline Recovery, Flight;
            internal int Pulses, Transfers;
            internal bool Closed;
            internal readonly HashSet<HitId> Hits = new();
            internal readonly List<float> Stops = new();
            internal HitId Open;
            internal bool Claim(HitId hit) => hit!=null && hit==Open && !Closed && Flight!=null && hit.Source==Source && hit.Segment==Segment &&
                hit.Event==Pulses-1 && Hits.Add(hit);
        }

        internal WaveTrial Trial { get; private set; }
        bool trialOpening;
        internal bool TryWave(string owner,int level)
        {
            if (Trial!=null || Review==null || string.IsNullOrWhiteSpace(owner) || !RoomActive || Room>1 || encounter!=null ||
                !trialOpening || level<44 || level>50 || Summon!=null || ManaRules.Policy!="original" ||
                GetSkillAvailability(Skill)!=SkillAvailability.Ready ||
                !SegmentDiff.Inspect(config,"swordsman",Skill,Segment).Proposal) return false;
            Trial=new WaveTrial { Owner=owner };
            return true;
        }

        void HandOff(SkillTimeline time)
        {
            var t=Trial;
            if (t==null || t.Closed || t.Transfers!=0 || EquippedSkillId!=Skill || time.SegmentId!=Segment) return;
            t.Source=Review.WaveSource(t.Owner);
            t.Anchor=new Pose(X,Y,Facing);
            t.Recovery=time.ForkRecovery(config);
            t.Flight=time;
            ++t.Transfers;
            Review.WaveEvent(t.Source,"transfer",t.Anchor);
        }

        internal void CloseWave()
        {
            if (Trial==null) return;
            Trial.Closed=true;
            Trial.Flight?.CancelCurrent();
            Trial.Recovery?.CancelCurrent();
            Trial.Flight=Trial.Recovery=null;
            Trial=null;
        }

        static bool OrdinaryMiss(float y, CombatEnemy enemy, float center, float reach) =>
            Math.Abs(y-enemy.Y)>32 || Math.Abs(center-enemy.X)>reach+enemy.Radius;

        void AdvanceWave(float deltaMs)
        {
            var t=Trial;
            t.Flight.Advance(deltaMs,hit=>{
                int index=Array.IndexOf(config.Skill(Skill).segments[1].events,hit);
                if (index!=t.Pulses++) throw new InvalidOperationException("out-of-order wave");
                var p=t.Anchor;
                Review.WaveEvent(t.Source,"swing",p,index);
                float center=p.X+p.Facing*hit.offset[0], power=hit.damage*Math.Max(0,build.attackScale);
                bool landed=false;
                foreach(var e in enemies.OrderBy(x=>x.InstanceId,StringComparer.Ordinal))
                {
                    if (!e.IsAlive || OrdinaryMiss(p.Y,e,center,hit.size[0]*.5f) || MineBlocked(e)) continue;
                    var ticket=new HitId(t.Source,Segment,index,e.InstanceId);
                    t.Open=ticket;
                    bool fresh=t.Claim(ticket);
                    t.Open=null;
                    if (!fresh) continue;
                    float loss=Math.Min(power,e.Health);
                    // A tagged DamageEnemy bypasses the *current* sword action's trace and MP/CD bonuses.
                    DamageEnemy(e,loss,Skill);
                    Review.WaveEvent(t.Source,"hit",p,index,e.InstanceId,loss);
                    landed=true;
                }
                if (landed) Emit(CombatEventType.Hit,"player",null,power,p.X,p.Y,Skill);
                t.Stops.Add(landed?hit.hitstopMs:0);
                return landed;
            });
            if (t.Flight.SegmentId==Segment) return;
            t.Flight.CancelCurrent(); // retain CD; the actor already ran its own recovery
            t.Flight=null;
            Review.WaveEvent(t.Source,"expire",t.Anchor);
        }
    }
}
