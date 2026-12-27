using System;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    public static class RaidHudAdapter
    {
        public static RaidHudFrame Project(RaidFrame snapshot, int seat, RaidHudKeys keys, ExpeditionLink link = null)
        {
            var s = snapshot ?? throw new ArgumentNullException(nameof(snapshot));
            if (s.State == TrialState.Town || s.Seats == null || s.Seats.Length < 1 || s.Seats.Length > 2 ||
                seat < 0 || seat >= s.Seats.Length || (link != null && link.LocalSeat != seat))
                throw new ArgumentException("Formal raid sample / local seat mismatch");
            var f = new RaidHudFrame {
                Seat = seat, HostSeat = link?.HostSeat ?? 0, Keys = keys ?? throw new ArgumentNullException(nameof(keys)),
                State = s.State == TrialState.Fighting ? RaidHudOutcome.Fighting :
                    s.State == TrialState.Cleared ? RaidHudOutcome.Cleared : RaidHudOutcome.Failed,
                Step = s.Step, Elapsed = s.Elapsed, LocalTick = s.LocalTick, OpenTick = s.OpenTick,
                LastTick = s.LastTick, Marks = s.Marks, Failure = s.Failure, TargetX = s.TargetX,
                TargetY = s.TargetY, BossHp = s.BossHp, MaxBossHp = s.MaxBossHp,
                PulseIn = s.PulseIn, LaneY = s.LaneY, LockedSeat = s.LockedSeat, Hold = s.Hold,
                HoldRequired = s.HoldRequired, RescueRequired = s.RescueRequired, Flank = s.Flank,
                ExtraTicks = s.ExtraTicks, Seats = new RaidHudMember[s.Seats.Length],
                Link = link == null ? RaidHudLink.Offline : link.Closed ? RaidHudLink.Closed :
                    link.Reconnecting ? RaidHudLink.Reconnecting : !link.Joined ? RaidHudLink.Joining :
                    link.WaitingRelease ? RaidHudLink.Release : RaidHudLink.Online,
                ReconnectMs = link?.ReconnectMs ?? 0, RttMs = link?.RttMs ?? -1
            };
            for (int i = 0; i < s.Seats.Length; ++i)
            {
                var p = s.Seats[i];
                f.Seats[i] = new RaidHudMember {
                    Summoner = p.Job == "summoner", X = p.X, Y = p.Y, Facing = p.Facing,
                    Hp = p.Hp, MaxHp = p.MaxHp, Mp = p.Mp, MaxMp = p.MaxMp, Cost = p.InterruptCost,
                    Cooldown = p.InterruptCooldown, BasicReach = p.BasicReach, InterruptReach = p.InterruptReach,
                    Bond = p.Bond, FoxLife = p.FoxLife, OwlLife = p.OwlLife, StoneLife = p.StoneLife,
                    PadX = p.PadX, PadY = p.PadY, Lit = p.Lit, Marked = p.Marked, Airborne = p.Airborne,
                    Rescue = p.Rescue, Beats = p.Beats, Interrupts = p.Interrupts, Swaps = p.Swaps,
                    Saves = p.Saves, Blocks = p.Blocks, Flanks = p.Flanks, CoreDamage = p.CoreDamage,
                    Feedback = p.Feedback
                };
            }
            return f;
        }
    }
}
