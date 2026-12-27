using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using static DnfPixel.Input.InputKey;

internal sealed partial class Replay
{
    bool TestChoices => mage && route=="clock" && stage!="j23" && stage!="preview";
    readonly int[] requiredLevel={14,22,32,44};
    readonly string[] choice={"drive","recall","feather","shelter"};
    readonly InputKey[] slots={F,G,H,F};
    int chosen;
    readonly HashSet<int> cast=new(), sweeps=new();
    void Prepare()
    {
        if(!TestChoices) return;
        var build=game.Service.CreateBuild();
        for(int i=0;i<4;++i)
            Check(build.HasUnlockedSkill("summoner_"+choice[i])==(P.level>=requiredLevel[i]),"skill gate "+choice[i]);
        if(chosen==4 || P.level<requiredLevel[chosen]) return;
        int k=chosen++, slotIndex=k%3;
        string next="summoner_"+choice[k], prior=k==3?"summoner_drive":null;
        InputActionId slot=Campaign.Slots[slotIndex];
        Check(game.SetSkill(slot,prior,next),"learn "+next);
        Load();
        Check(P.skillLoadout.Resolve(slot,game.Service.CreateBuild())==next,"skill not persisted");
        skills.WriteLine($"{id},town,{P.level},0,equip,{slots[k]},{choice[k]},{prior}");
    }
    void SkillEvent(SummonEvent e)
    {
        if(!TestChoices || attempt=="withdraw") return;
        if(e.Kind.StartsWith("summon.command."))
        {
            int k=Array.IndexOf(choice,e.Kind.Split('.').Last());
            if(k<0) return;
            Check(cast.Add(k) && UnityKeyboardAdapter.IsDown(slots[k]) && level>=requiredLevel[k],"unexpected choice");
            skills.WriteLine($"{id},{node},{level},{tick},cast,{slots[k]},{choice[k]},{e.Amount}");
        }
        if(e.Kind.StartsWith("summon.hit.") && (e.Outcome=="drive" || e.Outcome=="feather"))
        {
            int k=Array.IndexOf(choice,e.Outcome);
            Check(cast.Contains(k) && sweeps.Add(k),"invalid group attack");
            skills.WriteLine($"{id},{node},{level},{tick},hit,{slots[k]},{choice[k]},{e.Amount}");
        }
    }
    bool linked,rebounded,through,onDial,reversed,opened,punished;
    void ResetMechanics() => linked=rebounded=through=onDial=reversed=opened=punished=false;
    void Observe(bool wasOpen,float hp)
    {
        if(B.RiftStamp && B.RiftLinked && B.RiftSealed && !linked)
        { linked=true; Milestone("tide-locked",$"{B.RiftAimX}:{B.RiftAimY}"); }
        if(B.RiftRebounded && linked && !rebounded)
        { rebounded=true; Milestone("tide-rebound"); }
        if(B.CourtEchoPending && B.CourtWall?.Active==true)
        {
            var w=B.CourtWall;
            if(!through && B.X>w.LeftX && B.X<w.RightX && !w.SealedAt(B.Y))
            { through=true; Milestone("gate-cross",$"{w.LeftX}:{w.RightX}:{w.GapTop}:{w.GapBottom}"); }
            if(!onDial && B.CourtOnDial)
            { onDial=true; Milestone("on-dial",$"{B.CourtDialX}:{B.CourtDialY}"); }
        }
        if(B.CourtCoreOpen && !wasOpen)
        {
            if(B.CourtCounter=="汲能中断") opened=true;
            if(B.CourtResult==CourtEchoResult.Reversed) reversed=true;
            Milestone("open",B.CourtCounter);
        }
        if(reversed && wasOpen && B.CourtKeeper.Health<hp && !punished)
        { punished=true; Milestone("core-hit",(hp-B.CourtKeeper.Health).ToString()); }
    }
    void ValidateMechanics()
    {
        if(node=="C2-04" || node=="C3-04" || node=="C4-04") Check(interrupts>0,"missing interrupt");
        if(node=="C3-04") Check(linked && rebounded,"tide");
        if(node=="C4-04") Check(opened && through && onDial && reversed && punished,"core");
    }
    static int Move(float delta,float stop=2) => Math.Abs(delta)>stop?Math.Sign(delta):0;
    void Pilot()
    {
        var e=B.MineSlinger ?? B.Enemies.FirstOrDefault(a=>a.IsAlive);
        if(e==null){ Frame(); return; }
        int face=Math.Sign(e.X-B.X), depth=Move(e.Y-B.Y,10);
        float dx=Math.Abs(e.X-B.X),dy=Math.Abs(e.Y-B.Y);
        int walk=dx>56 || face!=B.Facing ? face : 0;
        if(game.First.BellAvailable && e.CurrentAttack!=null && (e.IsWarning||e.IsAttacking))
        { Frame(walk,depth,Z); return; }
        if(B.MineVenting && B.MineForeman.IsWarning) { Frame(0,B.MineExitDirection); return; }
        if(node=="C3-04" && phase2>0 && !rebounded)
        {
            if(B.RiftStamp && B.RiftSealed) Frame(0,B.RiftEscaped?0:B.RiftExitDepth);
            else Frame(Move(e.X-B.X,36),Move(e.Y-B.Y));
            return;
        }
        if(B.CourtEchoPending)
        {
            // Wait outside the preview, then walk through the actual solid wall's gap.
            bool ready=B.CourtWall?.Active==true && Math.Abs(B.CourtDialY-B.Y)<4;
            Frame(ready?Move(B.CourtDialX-B.X):0,Move(B.CourtDialY-B.Y));
            return;
        }
        if(!mage)
        {
            bool near=dx<=65+e.Radius && dy<25;
            bool cut=B.HurtMs<=0 && B.BreakCooldownMs<=0 && B.Mp>=25 &&
                e.IsInterruptible && e.StateDurationMs-e.StateMs>370;
            Frame(walk,depth,!near || tick%5!=0?None:cut?S:X);
            return;
        }
        var s=B.Summon;
        InputKey key=None;
        bool hand=dx<=115 && dy<23;
        if(TestChoices && node=="C2-03" && !cast.Contains(0) && s.IsActive(0) && dx<205 && dy<50 && !B.MineShieldFacingPlayer(e)) key=F;
        else if(TestChoices && node=="C3-02" && !cast.Contains(1) && s.Active>0) key=G;
        else if(TestChoices && node=="C4-02" && !cast.Contains(2)) key=s.IsActive(1)?H:S;
        else if(TestChoices && node=="C4-03" && !cast.Contains(3) && s.IsActive(2)) key=F;
        else if(e.IsInterruptible && s.OwlCooldown==0 && dx<660 && dy<80) key=S;
        else if(!s.IsActive(2)) key=D;
        else if(!s.IsActive(0)) key=A;
        else if(s.FoxCooldown==0 && dx<=300 && dy<=40) key=A;
        else if(s.Bond==100 && s.Active>0 && dx<=600 && dy<=70) key=X;
        else if(hand && s.StoneCooldown==0) key=D;
        else if(hand && s.Hand==0 && tick%5==0) key=X;
        else if(!game.First.BellAvailable && s.WardCooldown==0 && e.IsWarning && e.StateDurationMs-e.StateMs<100) key=Z;
        if(key!=X && UnityKeyboardAdapter.IsHeld(key)) key=None;
        Frame(walk,depth,key);
    }
}
