using System;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using static DnfPixel.Input.InputKey;

// Test-only. Create once per encounter or retry; call Read once per 120 Hz tick.
internal sealed class EchoPilot
{
    InputKey previous;
    internal CombatCommand Read(Campaign game,int tick,bool tactical=false)
    {
        var (x,y,k)=Keys(game,tick,tactical);
        var edge=previous==k ? None : k;
        previous=k;
        var hold=k switch { X=>SummonHold.Attack, A=>SummonHold.Fox, S=>SummonHold.Owl, D=>SummonHold.Stone, _=>SummonHold.None };
        return new CombatCommand(x,y,edge==X,edge==A,edge==S,edge==D,edge==C,ward:edge==Z,held:hold);
    }
    internal (int x,int y,InputKey key) Keys(Campaign game,int tick,bool tactical)
    {
        var b=game.Battle;
        var e=b.Enemies.Single(enemy=>enemy.Definition.kind=="boss");
        bool mage=b.Summon!=null;
        if (!e.IsAlive) return default;
        (int,int,InputKey) input=default;
        void Frame(int x=0,int y=0,InputKey key=None) => input=(x,y,key);
        static int To(float a,float z,int near=2) => Math.Abs(a-z)<=near ? 0 : Math.Sign(z-a);
        if (tactical && e.Phase==2 && !game.Echo.Counter)
        {
            switch (game.Echo.Index)
            {
                case 0:
                    Frame(y:b.BellStep==GateBellStep.Locked ? (e.Y>503 ? -1 : 1) :
                        b.BellStep==GateBellStep.Lure ? To(b.Y,b.BellY) : 0);
                    return input;
                case 1:
                    Frame(key:b.MineVenting && e.IsWarning && e.StateDurationMs-e.StateMs<225 ? C : None);
                    return input;
                case 2:
                    if (b.RiftStamp && b.RiftSealed) Frame(b.RiftAimX>600 ? -1 : 1);
                    else if (e.CurrentAttack?.id=="rift_flash" && e.IsWarning) Frame(y:e.TargetY>503 ? -1 : 1);
                    else Frame(To(b.X,e.X,45),To(b.Y,e.Y,6));
                    return input;
                default:
                    if (!b.CourtEchoPending) Frame();
                    else if (b.CourtWall!=null && !b.CourtWall.Active) Frame(y:To(b.Y,b.CourtWall.GapTop+28));
                    else Frame(To(b.X,b.CourtDialX),To(b.Y,b.CourtDialY));
                    return input;
            }
        }
        int face=Math.Sign(e.X-b.X), depth=To(b.Y,e.Y,7);
        float dx=Math.Abs(e.X-b.X), dy=Math.Abs(e.Y-b.Y);
        int walk=dx>53 || face!=b.Facing ? face : 0;
        bool near=dx<83 && dy<22;
        InputKey k=None;
        if (!mage)
        {
            if (b.BreakCooldownMs<=0 && e.IsInterruptible && near) k=S;
            else if (e.IsWarning && !e.IsInterruptible && e.WarningProgress>.86f && b.GuardCooldownMs<=0) k=D;
            else if (b.CanChase) k=A;
            else if (near && tick%5==0) k=X;
        }
        else
        {
            var s=b.Summon;
            if (s.OwlCooldown==0 && b.Mp>=25 && dx<650 && dy<80 && e.IsInterruptible) k=S;
            else if (s.WardCooldown==0 && e.IsWarning && e.StateDurationMs-e.StateMs<100) k=Z;
            else if (!s.IsActive(2) && b.Mp>=22) k=D;
            else if (!s.IsActive(0) && b.Mp>=32) k=A;
            else if (!s.IsActive(1) && b.Mp>=25 && dx<600 && dy<80) k=S;
            else if (s.Bond==100 && s.Active>0 && dx<600 && dy<70) k=X;
            else if (s.IsActive(0) && s.FoxCooldown==0 && b.Mp>=20 && dx<=300 && dy<=40) k=A;
            else if (s.IsActive(2) && near && s.StoneCooldown==0) k=D;
            else if (dx<115 && dy<23 && s.Hand==0 && tick%5==0 && (e.Health>12*b.AttackScale || s.Active==0)) k=X;
            if (k==X && s.Bond==100 && s.Active>0) { Frame(walk,depth,X); return input; }
        }
        return (walk,depth,previous==k ? None : k);
    }
    internal void Held(InputKey key) => previous=key;
}
