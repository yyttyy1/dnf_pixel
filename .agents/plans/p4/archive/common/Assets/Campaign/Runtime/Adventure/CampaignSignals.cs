using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.World;
using M4.SoloTrial;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        internal Action<string,int> AudioCue;
        static readonly HashSet<string> Bosses = new HashSet<string>(CampaignTables.Nodes
            .Where(x=>x.EncounterKind=="boss").Select(x=>x.NodeId)) { "C1-04" };
        internal Score SceneScore => InTrial ? Score.Boss : Practice!=null ? Score.Field : Battle==null ? Score.Town :
            Bosses.Contains(Battle.EncounterId) ? Score.Boss : Score.Field;
        internal void Sound(string id,int ms=0) => AudioCue?.Invoke(id,ms);
        readonly HashSet<string> stepSounds=new HashSet<string>();
        readonly HashSet<string> committedSounds=new HashSet<string>();
        int nextPulse;
        bool rescued,won;

        internal void ResultSound(bool ok,string cue,string request=null)
        {
            if (!ok) { Sound("UiError"); return; }
            if (request==null || committedSounds.Add(request)) Sound(cue);
        }
        void NewRound()
        {
            stepSounds.Clear(); nextPulse=0; won=false;
            rescued=P.claimedRewards.Contains("c1_h01_lamplighter");
            Sound("Reset");
        }
        void Win(string cue)
        {
            if (!won) Sound(cue);
            won=true;
        }
        void Settled(ChapterAction action,string node,string request,bool alreadyCleared)
        {
            if (action==ChapterAction.Fight)
            {
                if (!alreadyCleared && P.world.worldFlags.Contains("clear:"+node)) Win("RoomClear");
                return;
            }
            ResultSound(true,action==ChapterAction.Deliver?"DeliverySuccess":"Resolved",request);
        }
        void DrainChapter()
        {
            while (First.TryDrainEvent(out var e)) ObserveAudio(e);
            if (First.RewardBlocked) Sound("UiError");
        }
        void ObserveAudio(CombatEvent e)
        {
            Signal?.Invoke(e);
            string id=null;
            switch (e.Type)
            {
                case CombatEventType.ActionStarted:
                    if (e.Detail!="Guard" && e.Detail!="BasicAttack") id="Swing";
                    break;
                case CombatEventType.Swing: id="Swing"; break;
                case CombatEventType.Hit:
                    if (e.Detail!="Break" || !stepSounds.Contains("BreakSuccess")) id="Hit";
                    break;
                case CombatEventType.EnemyWarning:
                    if (stepSounds.Add("Warning:"+e.SourceId+":"+e.Detail))
                    {
                        // Phase attacks may change the cast length or have no CSV row at all.
                        float ms = e.Detail=="court_echo" ? Battle?.CourtEchoMs ?? 0 : 0;
                        if (ms<=0 && Battle!=null)
                            foreach (var enemy in Battle.Enemies)
                                if (enemy.InstanceId==e.SourceId && enemy.IsWarning && enemy.CurrentAttack?.id==e.Detail)
                                { ms=enemy.StateDurationMs-enemy.StateMs; break; }
                        if (ms<=0)
                            foreach (var attack in config.enemyAttacks) if (attack.id==e.Detail) { ms=attack.warningMs; break; }
                        Sound(SoundBank.Resolve("Warning",e.Detail),Math.Max(1,(int)Math.Ceiling(ms)));
                    }
                    return;
                case CombatEventType.Blocked:
                    if (e.SourceId!="player") id="EnemyShieldBlock";
                    else if (!stepSounds.Contains("Perfect")) id="PlayerBlock";
                    break;
                case CombatEventType.PlayerHurt: id="Hurt"; break;
                case CombatEventType.PerfectBlocked: id="Perfect"; break;
                case CombatEventType.EnteredPhase: id="Phase"; break;
                case CombatEventType.Interrupted:
                    if (e.SourceId=="world.bell" || e.SourceId=="world.gate_chime") id="Bell";
                    else if (e.SourceId=="player" && e.TargetId!="player") id="BreakSuccess";
                    break;
                case CombatEventType.BreakFailed: if (e.Detail=="armored") id="BreakFailed"; break;
                case CombatEventType.Defeated: if (Practice==null) id="Defeat"; break;
                case CombatEventType.WallStunned:
                    if (!rescued && First.Active && First.WorldBoss && P.claimedRewards.Contains("c1_h01_lamplighter"))
                    { rescued=true; id="Rescue"; }
                    else id="WallStun";
                    break;
                case CombatEventType.RoomCleared:
                    if (First.Active && !First.RewardBlocked && P.world.worldFlags.Contains("clear:"+First.ChapterNode)) Win("RoomClear");
                    break; // Regional clears require the settlement callback, not this raw event.
            }
            if (id!=null && stepSounds.Add(id)) Sound(id);
        }
        void ObserveTrial()
        {
            bool interrupted=false;
            while (Trial.TryDrain(out string signal))
            {
                LastSignal=signal;
                var a=signal.Split(':');
                if (a.Length<2) continue;
                switch (a[1])
                {
                    case "Cue": if (!interrupted) Sound("TrialStage"); break;
                    case "Open": Sound("TrialOpen"); break;
                    case "Beat": case "Fold": if (a.Length>2 && a[2]=="1") Sound("TrialMark"); break;
                    case "Interrupt": Sound("StopPulse"); Sound("BreakSuccess"); interrupted=true; break;
                    case "Evade": Sound("Evade"); break;
                    case "Block": Sound("PlayerBlock"); break;
                    case "PerfectBlock": Sound("Perfect"); break;
                    case "Hurt": if (Trial.State!=TrialState.Failed) Sound("Hurt"); break;
                    case "Failed": Sound("TrialFailure"); break;
                    case "Victory": if (Ended) Win("TrialVictory"); break;
                }
            }
            if (Trial.State!=TrialState.Fighting || CampaignTables.Cues[Trial.Step].Kind!=Mechanic.Drain) return;
            int inTicks=Trial.NextPulseIn;
            if (inTicks<=0 || inTicks>Trial.TicksLeft || inTicks*CombatFrameClock.TickMs>500 || nextPulse==inTicks+Trial.LocalTick) return;
            nextPulse=inTicks+Trial.LocalTick;
            Sound("TrialPulseWarning",(int)(inTicks*CombatFrameClock.TickMs));
        }
    }
}
